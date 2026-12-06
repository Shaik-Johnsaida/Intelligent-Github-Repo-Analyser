import hmac
from typing import Optional
from fastapi import Header, HTTPException
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import settings

limiter = Limiter(key_func=get_remote_address)


def verify_api_key(
    x_api_key: Optional[str] = Header(default=None, alias="X-API-Key")
) -> None:
    """Enforces optional API key authentication when settings.API_KEY is configured."""
    configured_key = (settings.API_KEY or "").strip()
    if not configured_key:
        return
    if not x_api_key or not hmac.compare_digest(x_api_key, configured_key):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key."
        )
