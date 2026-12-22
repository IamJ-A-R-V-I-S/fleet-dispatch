"""OTP login, JWT refresh, profile, and FCM token endpoints."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.api.deps import CurrentUserDep, DbDep
from app.core.config import settings
from app.core.security import (
    TokenError,
    create_token,
    decode_token,
    generate_otp_code,
    hash_otp,
    hash_password,
    verify_otp_hash,
    verify_password,
)
from app.models.entities import OtpSession, User
from app.models.enums import UserRole
from app.schemas.auth import (
    FcmTokenIn,
    OtpRequestIn,
    OtpRequestOut,
    OtpVerifyIn,
    PasswordLoginIn,
    PasswordSignupIn,
    RefreshIn,
    TokenPairOut,
    UserOut,
)
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select, update

router = APIRouter(prefix="/auth", tags=["auth"])


def _issue_pair(user: User) -> TokenPairOut:
    return TokenPairOut(
        access_token=create_token(user.id, user.role, "access"),
        refresh_token=create_token(user.id, user.role, "refresh"),
        user_id=user.id,
        role=user.role,
    )


@router.post("/request-otp", response_model=OtpRequestOut)
async def request_otp(
    body: OtpRequestIn,
    db: DbDep,
) -> OtpRequestOut:
    now = datetime.now(UTC)
    code = generate_otp_code()

    # Invalidate older active OTP sessions for this phone.
    await db.execute(
        update(OtpSession)
        .where(OtpSession.phone == body.phone, OtpSession.consumed_at.is_(None))
        .values(consumed_at=now)
    )
    session = OtpSession(
        phone=body.phone,
        code_hash=hash_otp(body.phone, code),
        expires_at=now + timedelta(seconds=settings.otp_ttl_seconds),
    )
    db.add(session)
    await db.commit()

    # Production SMS dispatch (MSG91) plugs in via ARQ job; expose code only in dev.
    debug_code = code if settings.app_env == "development" else None
    return OtpRequestOut(
        expires_in_seconds=settings.otp_ttl_seconds,
        debug_code=debug_code,
    )


@router.post("/verify-otp", response_model=TokenPairOut)
async def verify_otp(
    body: OtpVerifyIn,
    db: DbDep,
) -> TokenPairOut:
    now = datetime.now(UTC)
    result = await db.execute(
        select(OtpSession)
        .where(OtpSession.phone == body.phone, OtpSession.consumed_at.is_(None))
        .order_by(OtpSession.created_at.desc())
        .limit(1)
    )
    otp_session = result.scalar_one_or_none()
    if otp_session is None or otp_session.expires_at <= now:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="OTP missing or expired",
        )
    if otp_session.attempts >= settings.otp_max_attempts:
        otp_session.consumed_at = now
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many OTP attempts",
        )

    if not verify_otp_hash(body.phone, body.code, otp_session.code_hash):
        otp_session.attempts += 1
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid OTP",
        )

    otp_session.consumed_at = now

    user_result = await db.execute(select(User).where(User.phone == body.phone))
    user = user_result.scalar_one_or_none()
    if user is None:
        if body.role == UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin accounts cannot self-register",
            )
        user = User(phone=body.phone, full_name=body.full_name.strip(), role=body.role)
        db.add(user)
        await db.flush()
    elif not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )

    await db.commit()
    await db.refresh(user)
    return _issue_pair(user)


@router.post("/signup", response_model=TokenPairOut, status_code=status.HTTP_201_CREATED)
async def signup_with_password(
    body: PasswordSignupIn,
    db: DbDep,
) -> TokenPairOut:
    if body.role == UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin accounts cannot self-register",
        )
    existing = await db.execute(select(User).where(User.phone == body.phone))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Phone number already registered",
        )
    user = User(
        phone=body.phone,
        full_name=body.full_name.strip(),
        role=body.role,
        password_hash=hash_password(body.password),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return _issue_pair(user)


@router.post("/login", response_model=TokenPairOut)
async def login_with_password(
    body: PasswordLoginIn,
    db: DbDep,
) -> TokenPairOut:
    result = await db.execute(select(User).where(User.phone == body.phone))
    user = result.scalar_one_or_none()
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid phone number or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )
    return _issue_pair(user)


@router.post("/refresh", response_model=TokenPairOut)
async def refresh_token(
    body: RefreshIn,
    db: DbDep,
) -> TokenPairOut:
    try:
        payload = decode_token(body.refresh_token, expected_type="refresh")
        user_id = UUID(payload["sub"])
    except (TokenError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        ) from exc

    user = await db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )
    return _issue_pair(user)


@router.get("/me", response_model=UserOut)
async def get_me(current_user: CurrentUserDep) -> User:
    return current_user


@router.post("/fcm-token", response_model=UserOut)
async def register_fcm_token(
    body: FcmTokenIn,
    current_user: CurrentUserDep,
    db: DbDep,
) -> User:
    current_user.fcm_token = body.fcm_token
    await db.commit()
    await db.refresh(current_user)
    return current_user
