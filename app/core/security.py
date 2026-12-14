"""API key authentication for protected application endpoints."""

import hmac

from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader

from app.core.config import settings

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(api_key: str | None = Depends(api_key_header)) -> None:  # noqa: B008
    """Reject requests unless a configured API key is supplied correctly."""
    expected_key = settings.api_key
    if not expected_key or len(expected_key) < 32:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="API-adgangskontrol er ikke konfigureret korrekt.",
        )
    if not api_key or not hmac.compare_digest(api_key, expected_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Ugyldig eller manglende API-nøgle.",
            headers={"WWW-Authenticate": "ApiKey"},
        )
