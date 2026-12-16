"""Authentication helpers: signed browser sessions and legacy API-key access."""

import base64
import hashlib
import hmac
import json
import secrets
import time

from fastapi import Cookie, Depends, HTTPException, status
from fastapi.security import APIKeyHeader

from app.core.config import settings

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
SESSION_COOKIE = "rb_session"
SESSION_SECONDS = 8 * 60 * 60


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return (
        "scrypt$"
        + base64.urlsafe_b64encode(salt).decode()
        + "$"
        + base64.urlsafe_b64encode(digest).decode()
    )


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, salt_text, digest_text = stored.split("$", 2)
        if algorithm != "scrypt":
            return False
        salt = base64.urlsafe_b64decode(salt_text.encode())
        expected = base64.urlsafe_b64decode(digest_text.encode())
        actual = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def _signing_key() -> bytes:
    key = settings.api_key
    if not key or len(key) < 32:
        raise HTTPException(
            status_code=503,
            detail="Session-signering er ikke konfigureret. Kontrollér API_KEY.",
        )
    return key.encode()


def create_session_token(user_id: int, email: str, role: str) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "exp": int(time.time()) + SESSION_SECONDS,
    }
    encoded = (
        base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode())
        .decode()
        .rstrip("=")
    )
    signature = hmac.new(_signing_key(), encoded.encode(), hashlib.sha256).hexdigest()
    return encoded + "." + signature


def read_session_token(token: str | None) -> dict | None:
    if not token:
        return None
    try:
        encoded, signature = token.rsplit(".", 1)
        expected = hmac.new(
            _signing_key(), encoded.encode(), hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return None
        payload = json.loads(
            base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
        )
        if int(payload.get("exp", 0)) <= int(time.time()):
            return None
        return payload
    except (ValueError, TypeError, json.JSONDecodeError, HTTPException):
        return None


def require_api_key(
    api_key: str | None = Depends(api_key_header),  # noqa: B008
    session: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> dict | None:
    """Accept an authenticated browser session or the existing service API key."""
    if session:
        user = read_session_token(session)
        if user:
            return user
    expected_key = settings.api_key
    if (
        expected_key
        and len(expected_key) >= 32
        and api_key
        and hmac.compare_digest(api_key, expected_key)
    ):
        return None
    if not expected_key or len(expected_key) < 32:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="API-adgangskontrol er ikke konfigureret korrekt.",
        )
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Log ind for at få adgang.",
        headers={"WWW-Authenticate": "Bearer"},
    )
