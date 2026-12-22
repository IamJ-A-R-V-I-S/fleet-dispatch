from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import app.main as main_module
import pytest
from app.api.deps import get_current_user, require_roles
from app.core.db import get_db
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
from fastapi import HTTPException
from fastapi.testclient import TestClient


class _FakeResult:
    def __init__(self, value):
        self._value = value

    def scalar_one_or_none(self):
        return self._value


def test_otp_code_and_hmac_verification() -> None:
    code = generate_otp_code()
    assert len(code) == 6
    assert code.isdigit()
    digest = hash_otp("+919876543210", code)
    assert verify_otp_hash("+919876543210", code, digest) is True
    assert verify_otp_hash("+919876543210", "000000" if code != "000000" else "111111", digest) is False


def test_jwt_roundtrip_and_rejections() -> None:
    user_id = uuid4()
    now = datetime.now(UTC)
    access = create_token(user_id, UserRole.DRIVER, "access", now=now)
    payload = decode_token(access, "access", now=now)
    assert payload["sub"] == str(user_id)
    assert payload["role"] == "driver"

    with pytest.raises(TokenError):
        decode_token(access, "refresh", now=now)
    with pytest.raises(TokenError):
        decode_token(access + "x", "access", now=now)
    with pytest.raises(TokenError):
        decode_token(access, "access", now=now + timedelta(hours=2))


def test_request_otp_stores_hashed_session() -> None:
    added = []
    fake_db = SimpleNamespace(
        execute=AsyncMock(return_value=_FakeResult(None)),
        add=added.append,
        commit=AsyncMock(),
    )
    main_module.app.dependency_overrides[get_db] = lambda: fake_db
    try:
        res = TestClient(main_module.app).post(
            "/v1/auth/request-otp", json={"phone": "+91 98765 43210"}
        )
    finally:
        main_module.app.dependency_overrides.clear()

    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "sent"
    assert len(added) == 1
    assert isinstance(added[0], OtpSession)
    assert added[0].code_hash != body["debug_code"]


def test_verify_otp_blocks_admin_self_registration() -> None:
    now = datetime.now(UTC)
    code = "123456"
    otp_session = OtpSession(
        phone="+919876543210",
        code_hash=hash_otp("+919876543210", code),
        expires_at=now + timedelta(minutes=5),
        attempts=0,
    )
    fake_db = SimpleNamespace(
        execute=AsyncMock(side_effect=[_FakeResult(otp_session), _FakeResult(None)]),
        add=lambda _: None,
        flush=AsyncMock(),
        commit=AsyncMock(),
        refresh=AsyncMock(),
    )
    main_module.app.dependency_overrides[get_db] = lambda: fake_db
    try:
        res = TestClient(main_module.app).post(
            "/v1/auth/verify-otp",
            json={"phone": "+919876543210", "code": code, "role": "admin"},
        )
    finally:
        main_module.app.dependency_overrides.clear()

    assert res.status_code == 403


def test_me_requires_bearer_token() -> None:
    res = TestClient(main_module.app).get("/v1/auth/me")
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_require_roles_rejects_wrong_role() -> None:
    checker = require_roles(UserRole.ADMIN)
    driver = User(id=uuid4(), phone="+919876543210", full_name="D", role=UserRole.DRIVER)
    with pytest.raises(HTTPException) as exc:
        await checker(driver)
    assert exc.value.status_code == 403


def _make_user(role: UserRole = UserRole.SHIPPER, full_name: str = "Test") -> User:
    return User(
        id=uuid4(),
        phone="+919876543210",
        full_name=full_name,
        role=role,
        is_active=True,
    )


def test_me_returns_authenticated_user() -> None:
    user = _make_user(role=UserRole.SHIPPER, full_name="Shipper")
    main_module.app.dependency_overrides[get_current_user] = lambda: user
    try:
        res = TestClient(main_module.app).get("/v1/auth/me")
    finally:
        main_module.app.dependency_overrides.clear()

    assert res.status_code == 200
    assert res.json()["role"] == "shipper"
    assert res.json()["phone"] == "+919876543210"


def test_verify_otp_success_issues_tokens() -> None:
    now = datetime.now(UTC)
    code = "654321"
    otp_session = OtpSession(
        phone="+919876543210",
        code_hash=hash_otp("+919876543210", code),
        expires_at=now + timedelta(minutes=5),
        attempts=0,
    )
    user = _make_user(role=UserRole.DRIVER, full_name="D")
    fake_db = SimpleNamespace(
        execute=AsyncMock(side_effect=[_FakeResult(otp_session), _FakeResult(user)]),
        add=lambda _: None,
        flush=AsyncMock(),
        commit=AsyncMock(),
        refresh=AsyncMock(),
    )
    main_module.app.dependency_overrides[get_db] = lambda: fake_db
    try:
        res = TestClient(main_module.app).post(
            "/v1/auth/verify-otp",
            json={"phone": "+919876543210", "code": code, "role": "driver"},
        )
    finally:
        main_module.app.dependency_overrides.clear()

    assert res.status_code == 200
    body = res.json()
    assert body["token_type"] == "bearer"
    assert body["role"] == "driver"
    assert decode_token(body["access_token"], "access")["sub"] == str(user.id)
    assert decode_token(body["refresh_token"], "refresh")["sub"] == str(user.id)
    assert otp_session.consumed_at is not None


def test_verify_otp_wrong_code_increments_attempts() -> None:
    now = datetime.now(UTC)
    otp_session = OtpSession(
        phone="+919876543210",
        code_hash=hash_otp("+919876543210", "111111"),
        expires_at=now + timedelta(minutes=5),
        attempts=0,
    )
    fake_db = SimpleNamespace(
        execute=AsyncMock(return_value=_FakeResult(otp_session)),
        commit=AsyncMock(),
    )
    main_module.app.dependency_overrides[get_db] = lambda: fake_db
    try:
        res = TestClient(main_module.app).post(
            "/v1/auth/verify-otp",
            json={"phone": "+919876543210", "code": "222222", "role": "shipper"},
        )
    finally:
        main_module.app.dependency_overrides.clear()

    assert res.status_code == 401
    assert otp_session.attempts == 1


def test_refresh_rotates_token_pair() -> None:
    user = _make_user(role=UserRole.SHIPPER, full_name="S")
    refresh = create_token(user.id, user.role, "refresh")
    fake_db = SimpleNamespace(get=AsyncMock(return_value=user))
    main_module.app.dependency_overrides[get_db] = lambda: fake_db
    try:
        res = TestClient(main_module.app).post(
            "/v1/auth/refresh", json={"refresh_token": refresh}
        )
    finally:
        main_module.app.dependency_overrides.clear()

    assert res.status_code == 200
    assert decode_token(res.json()["access_token"], "access")["sub"] == str(user.id)


def test_fcm_token_updates_user() -> None:
    user = _make_user(role=UserRole.DRIVER, full_name="D")
    fake_db = SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock())
    main_module.app.dependency_overrides[get_current_user] = lambda: user
    main_module.app.dependency_overrides[get_db] = lambda: fake_db
    try:
        res = TestClient(main_module.app).post(
            "/v1/auth/fcm-token", json={"fcm_token": "fcm_token_sample_123456"}
        )
    finally:
        main_module.app.dependency_overrides.clear()

    assert res.status_code == 200
    assert user.fcm_token == "fcm_token_sample_123456"


def test_password_hash_and_verify() -> None:
    hashed = hash_password("StrongPass123!")
    assert hashed.startswith("scrypt$")
    assert "StrongPass123!" not in hashed
    assert verify_password("StrongPass123!", hashed) is True
    assert verify_password("WrongPass!", hashed) is False
    assert verify_password("anything", None) is False


def test_signup_with_password_creates_user_and_tokens() -> None:
    added = []

    async def _refresh(obj):
        obj.id = uuid4()

    fake_db = SimpleNamespace(
        execute=AsyncMock(return_value=_FakeResult(None)),
        add=added.append,
        commit=AsyncMock(),
        refresh=AsyncMock(side_effect=_refresh),
    )
    main_module.app.dependency_overrides[get_db] = lambda: fake_db
    try:
        res = TestClient(main_module.app).post(
            "/v1/auth/signup",
            json={
                "phone": "+919876500001",
                "password": "MyPassword99",
                "role": "driver",
                "full_name": "Arjun",
            },
        )
    finally:
        main_module.app.dependency_overrides.clear()

    assert res.status_code == 201
    assert len(added) == 1
    assert verify_password("MyPassword99", added[0].password_hash) is True
    assert res.json()["role"] == "driver"


def test_signup_rejects_admin_and_duplicate_phone() -> None:
    existing = _make_user(role=UserRole.SHIPPER)
    fake_db = SimpleNamespace(execute=AsyncMock(return_value=_FakeResult(existing)))
    main_module.app.dependency_overrides[get_db] = lambda: fake_db
    try:
        admin_res = TestClient(main_module.app).post(
            "/v1/auth/signup",
            json={"phone": "+919876500002", "password": "MyPassword99", "role": "admin"},
        )
        assert admin_res.status_code == 403

        dup_res = TestClient(main_module.app).post(
            "/v1/auth/signup",
            json={"phone": "+919876543210", "password": "MyPassword99", "role": "shipper"},
        )
        assert dup_res.status_code == 409
    finally:
        main_module.app.dependency_overrides.clear()


def test_login_with_password_success_and_failure() -> None:
    user = _make_user(role=UserRole.SHIPPER)
    user.password_hash = hash_password("SecretPass123")
    fake_db = SimpleNamespace(execute=AsyncMock(return_value=_FakeResult(user)))
    main_module.app.dependency_overrides[get_db] = lambda: fake_db
    try:
        ok = TestClient(main_module.app).post(
            "/v1/auth/login",
            json={"phone": "+919876543210", "password": "SecretPass123"},
        )
        assert ok.status_code == 200
        assert decode_token(ok.json()["access_token"], "access")["sub"] == str(user.id)

        bad = TestClient(main_module.app).post(
            "/v1/auth/login",
            json={"phone": "+919876543210", "password": "WrongPassword"},
        )
        assert bad.status_code == 401
    finally:
        main_module.app.dependency_overrides.clear()
