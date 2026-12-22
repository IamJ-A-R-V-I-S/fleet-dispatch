"""OTP hashing and minimal HS256 JWT helpers using Python stdlib only."""

import base64
import hashlib
import hmac
import json
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any, Literal
from uuid import UUID

from app.core.config import settings
from app.models.enums import UserRole

TokenType = Literal["access", "refresh"]


class TokenError(ValueError):
    """Raised when a JWT is malformed, tampered with, expired, or has the wrong type."""


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode((data + padding).encode("ascii"))


def generate_otp_code(length: int = 6) -> str:
    if length < 4 or length > 8:
        raise ValueError("OTP length must be between 4 and 8 digits")
    upper = 10**length
    return f"{secrets.randbelow(upper):0{length}d}"


def hash_otp(phone: str, code: str) -> str:
    msg = f"{phone.strip()}:{code.strip()}".encode()
    key = settings.otp_pepper.encode()
    return hmac.new(key, msg, hashlib.sha256).hexdigest()


def verify_otp_hash(phone: str, code: str, expected_hash: str) -> bool:
    computed = hash_otp(phone, code)
    return hmac.compare_digest(computed, expected_hash)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1)
    return f"scrypt${salt.hex()}${derived.hex()}"


def verify_password(password: str, stored_hash: str | None) -> bool:
    if not stored_hash:
        return False
    parts = stored_hash.split("$")
    if len(parts) != 3 or parts[0] != "scrypt":
        return False
    try:
        salt = bytes.fromhex(parts[1])
        expected = bytes.fromhex(parts[2])
    except ValueError:
        return False
    computed = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1)
    return hmac.compare_digest(computed, expected)


def _sign_hs256(signing_input: str) -> str:
    sig = hmac.new(
        settings.jwt_signing_key.encode(),
        signing_input.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return _b64url_encode(sig)


def create_token(
    user_id: UUID | str,
    role: UserRole | str,
    token_type: TokenType,
    now: datetime | None = None,
) -> str:
    issued = datetime.now(UTC) if now is None else now
    if token_type == "access":
        expires = issued + timedelta(minutes=settings.jwt_access_ttl_minutes)
    else:
        expires = issued + timedelta(days=settings.jwt_refresh_ttl_days)

    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(user_id),
        "role": role.value if isinstance(role, UserRole) else str(role),
        "typ": token_type,
        "iat": int(issued.timestamp()),
        "exp": int(expires.timestamp()),
    }
    encoded_header = _b64url_encode(json.dumps(header, separators=(",", ":")).encode())
    encoded_payload = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode())
    signing_input = f"{encoded_header}.{encoded_payload}"
    signature = _sign_hs256(signing_input)
    return f"{signing_input}.{signature}"


def decode_token(
    token: str,
    expected_type: TokenType,
    now: datetime | None = None,
) -> dict[str, Any]:
    parts = token.split(".")
    if len(parts) != 3:
        raise TokenError("Invalid token format")

    encoded_header, encoded_payload, signature = parts
    signing_input = f"{encoded_header}.{encoded_payload}"
    expected_sig = _sign_hs256(signing_input)
    if not hmac.compare_digest(signature, expected_sig):
        raise TokenError("Invalid token signature")

    try:
        header = json.loads(_b64url_decode(encoded_header))
        payload = json.loads(_b64url_decode(encoded_payload))
    except (ValueError, UnicodeDecodeError) as exc:
        raise TokenError("Malformed token payload") from exc

    if header.get("alg") != "HS256":
        raise TokenError("Unsupported token algorithm")
    if payload.get("typ") != expected_type:
        raise TokenError("Unexpected token type")

    current_ts = int((datetime.now(UTC) if now is None else now).timestamp())
    exp = payload.get("exp")
    if not isinstance(exp, int) or exp <= current_ts:
        raise TokenError("Token expired")

    if not payload.get("sub") or not payload.get("role"):
        raise TokenError("Token missing required claims")
    return payload
