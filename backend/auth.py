from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from .config import settings

_bearer = HTTPBearer(auto_error=False)


# ---------------------------------------------------------------------------
# Salasanan hajautus — PBKDF2 + hashlib (ei passlib, Python 3.14 compat)
# ---------------------------------------------------------------------------


def hash_password(password: str) -> str:
    """Luo PBKDF2-SHA256 hasherin satunnaissalalla.

    Returns:
        Merkkijono muodossa "salt$hash" (molemmat hex).
    """
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 260_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, hashed: str) -> bool:
    """Tarkistaa salasanan PBKDF2-hashia vasten."""
    try:
        salt, stored_hash = hashed.split("$", 1)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 260_000)
        return secrets.compare_digest(dk.hex(), stored_hash)
    except (ValueError, AttributeError):
        return False


# ---------------------------------------------------------------------------
# JWT-tokenit
# ---------------------------------------------------------------------------


def create_access_token(
    user_id: str,
    username: str,
    role: str,
    org_id: str,
    must_change_password: bool = False,
) -> tuple[str, str]:
    """Luo JWT-token annetuille käyttäjätiedoille.

    Args:
        user_id: Käyttäjän tunniste.
        username: Käyttäjänimi.
        role: Käyttäjärooli ('admin' tai 'user').
        org_id: Organisaation tunniste.
        must_change_password: Onko salasanan vaihtaminen pakollista.

    Returns:
        Tuple (token_string, jti) — JTI tarvitaan blacklistiä varten.
    """
    jti = secrets.token_hex(16)  # JWT ID — yksilöivä tunniste blacklistiä varten
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload: dict[str, Any] = {
        "sub": user_id,
        "username": username,
        "role": role,
        "org_id": org_id,
        "exp": expire,
        "iat": datetime.now(timezone.utc),  # Myöntämisaika
        "jti": jti,  # JWT ID blacklistiä varten
        "must_change_password": must_change_password,
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, jti


def decode_token(token: str) -> dict[str, Any]:
    """Purkaa ja validoi JWT-tokenin.

    Tarkistaa:
    - Allekirjoituksen oikeellisuuden
    - Vanhentumisajan (exp)
    - Token blacklistin (jti)

    Raises:
        HTTPException: Jos token on virheellinen, vanhentunut tai revoked.
    """
    from .security import is_token_revoked  # Vältetään sirkularinen import

    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Virheellinen tai vanhentunut token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    # Tarkista JTI blacklist
    jti = payload.get("jti", "")
    if jti and is_token_revoked(jti):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token on peruutettu — kirjaudu uudelleen",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Varmista että exp-väite on olemassa
    if "exp" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token ei sisällä vanhentumisaikaa",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return payload


# ---------------------------------------------------------------------------
# FastAPI-riippuvuudet
# ---------------------------------------------------------------------------


async def _authenticate_api_key(api_key: str) -> dict[str, Any]:
    """Todentaa X-API-Key headerin ja palauttaa pseudokäyttäjän."""
    from .database import get_db, api_key_get_by_hash, api_key_update_last_used  # noqa: PLC0415
    from .security import log_security_event  # noqa: PLC0415

    key_hash = hashlib.sha256(api_key.encode()).hexdigest()
    async with get_db() as db:
        record = await api_key_get_by_hash(db, key_hash)
        if not record:
            log_security_event(
                "api_key_invalid",
                {"key_prefix": api_key[:8] + "..."},
                severity="warning",
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Virheellinen API-avain",
            )
        await api_key_update_last_used(db, record["id"])
    # Palautetaan JWT-yhteensopiva rakenne
    return {
        "sub": record["id"],
        "username": f"api:{record['name']}",
        "role": "api",
        "org_id": record["org_id"],
        "scopes": record["scopes"],
        "auth_type": "api_key",
    }


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    x_api_key: str | None = Header(None, alias="X-API-Key"),
) -> dict[str, Any]:
    """FastAPI dependency — tukee sekä JWT Bearer- että X-API-Key -todennusta."""
    if x_api_key:
        return await _authenticate_api_key(x_api_key)
    if credentials:
        return decode_token(credentials.credentials)
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Kirjautuminen vaaditaan",
        headers={"WWW-Authenticate": "Bearer"},
    )


async def require_admin(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    """FastAPI dependency — vaatii admin-roolin."""
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tämä toiminto vaatii järjestelmänvalvojan oikeudet",
        )
    return current_user


def require_scope(scope: str):
    """FastAPI dependency — tarkistaa että käyttäjällä on vaadittu scope.

    JWT-käyttäjillä (admin/user) on kaikki scopet.
    API-avain-käyttäjillä on vain avaimeen määritetyt scopet.
    """
    async def _check(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
        # JWT-käyttäjät (admin/user) saavat kaikki scopet
        if current_user.get("role") in ("admin", "user"):
            return current_user
        # API-avain-käyttäjillä rajoitetut scopet
        user_scopes = current_user.get("scopes", [])
        if scope not in user_scopes:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"API-avain ei sisällä tarvittavaa oikeutta: {scope}",
            )
        return current_user
    return _check
