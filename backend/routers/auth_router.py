from __future__ import annotations

import time
from collections import defaultdict
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status

from ..auth import (
    create_access_token,
    decode_token,
    get_current_user,
    hash_password,
    require_admin,
    verify_password,
)
from ..database import get_db, user_create, user_get_by_id, user_get_by_username, user_list
from ..models import LoginRequest, TokenResponse, UserCreate, UserOut
from ..security import log_security_event, register_session, remove_session, revoke_token
from ..services.audit import log_action

router = APIRouter(prefix="/api/auth", tags=["auth"])

# ---------------------------------------------------------------------------
# Yksinkertainen muistissa oleva rate limiter kirjautumisyrityksille
# ---------------------------------------------------------------------------

_login_attempts: dict[str, list[float]] = defaultdict(list)
_MAX_ATTEMPTS = 5
_WINDOW_SECONDS = 300  # 5 minuuttia


def _check_rate_limit(identifier: str) -> bool:
    """Tarkistaa onko kirjautumisyrityksiä liikaa. Palauttaa True jos rajoitettu."""
    now = time.time()
    _login_attempts[identifier] = [t for t in _login_attempts[identifier] if now - t < _WINDOW_SECONDS]
    return len(_login_attempts[identifier]) >= _MAX_ATTEMPTS


def _record_attempt(identifier: str) -> None:
    """Kirjaa epäonnistuneen kirjautumisyrityksen."""
    _login_attempts[identifier].append(time.time())


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, request: Request) -> TokenResponse:
    """Kirjaudu sisään ja hae JWT-token."""
    client_ip = request.client.host if request.client else "unknown"

    # Rate limiting IP-osoitteen perusteella
    if _check_rate_limit(client_ip):
        log_security_event(
            "login_rate_limited",
            {"username": data.username},
            severity="warning",
            ip_address=client_ip,
        )
        raise HTTPException(
            status_code=429,
            detail="Liian monta kirjautumisyritystä. Yritä uudelleen 5 minuutin kuluttua.",
        )

    async with get_db() as db:
        user = await user_get_by_username(db, data.username)

        if not user or not verify_password(data.password, user["hashed_password"]):
            _record_attempt(client_ip)
            # Kirjataan epäonnistunut kirjautuminen turvallisuuslokiin
            log_security_event(
                "login_failed",
                {"username": data.username},
                severity="warning",
                ip_address=client_ip,
            )
            # Kirjataan myös audit-logiin
            await log_action(
                db,
                org_id="",  # Ei tiedossa ennen autentikointia
                user_id="unknown",
                username=data.username,
                entity_type="user",
                entity_id="",
                action="login_failed",
                changes={"reason": "invalid_credentials"},
                ip_address=client_ip,
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Väärä käyttäjätunnus tai salasana",
            )

        if not user.get("active", True):
            log_security_event(
                "login_inactive_account",
                {"username": data.username, "user_id": user["id"]},
                severity="warning",
                ip_address=client_ip,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Käyttäjätili on poistettu käytöstä",
            )

        # Tarkistetaan onko salasanan vaihto pakollista
        must_change = bool(user.get("must_change_password", False))

        token, jti = create_access_token(
            user_id=user["id"],
            username=user["username"],
            role=user["role"],
            org_id=user["org_id"],
            must_change_password=must_change,
        )

        # Rekisteröi istunto session managementiin
        register_session(user["id"], jti, time.time())

        # Kirjaa onnistunut kirjautuminen audit-logiin
        await log_action(
            db,
            org_id=user["org_id"],
            user_id=user["id"],
            username=user["username"],
            entity_type="user",
            entity_id=user["id"],
            action="login",
            changes={},
            ip_address=client_ip,
        )

        # Kirjaa turvallisuuslokiin
        log_security_event(
            "login_success",
            {"username": user["username"], "user_id": user["id"], "role": user["role"]},
            severity="info",
            ip_address=client_ip,
            user_id=user["id"],
        )

    return TokenResponse(
        access_token=token,
        must_change_password=must_change,
    )


@router.post("/logout")
async def logout(
    request: Request,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, str]:
    """Kirjaudu ulos — lisää token blacklistiin."""
    jti = current_user.get("jti", "")
    user_id = current_user.get("sub", "")

    if jti:
        # Lisää token blacklistiin
        revoke_token(jti)
        # Poista istunto session managementista
        remove_session(user_id, jti)

    client_ip = request.client.host if request.client else "unknown"
    log_security_event(
        "logout",
        {"username": current_user.get("username", ""), "user_id": user_id},
        severity="info",
        ip_address=client_ip,
        user_id=user_id,
    )

    async with get_db() as db:
        await log_action(
            db,
            org_id=current_user.get("org_id", ""),
            user_id=user_id,
            username=current_user.get("username", ""),
            entity_type="user",
            entity_id=user_id,
            action="logout",
            changes={},
            ip_address=client_ip,
        )

    return {"message": "Uloskirjautuminen onnistui"}


@router.get("/me", response_model=UserOut)
async def me(current_user: dict[str, Any] = Depends(get_current_user)) -> UserOut:
    """Hae nykyisen käyttäjän tiedot."""
    async with get_db() as db:
        user = await user_get_by_id(db, current_user["sub"])
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Käyttäjää ei löydy")
    return UserOut(
        id=user["id"],
        org_id=user["org_id"],
        username=user["username"],
        email=user["email"],
        role=user["role"],
        active=bool(user["active"]),
        created_at=user["created_at"],
        must_change_password=bool(user.get("must_change_password", False)),
    )


@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def create_user(
    data: UserCreate,
    request: Request,
    current_user: dict[str, Any] = Depends(require_admin),
) -> UserOut:
    """Luo uusi käyttäjä (vain admin)."""
    async with get_db() as db:
        existing = await user_get_by_username(db, data.username)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Käyttäjätunnus '{data.username}' on jo käytössä",
            )
        user = await user_create(
            db,
            org_id=current_user["org_id"],
            username=data.username,
            email=data.email,
            hashed_password=hash_password(data.password),
            role=data.role,
        )
        await log_action(
            db,
            org_id=current_user["org_id"],
            user_id=current_user["sub"],
            username=current_user["username"],
            entity_type="user",
            entity_id=user["id"],
            action="create",
            changes={"new_username": data.username, "role": data.role},
            ip_address=request.client.host if request.client else "",
        )
    return UserOut(
        id=user["id"],
        org_id=user["org_id"],
        username=user["username"],
        email=user["email"],
        role=user["role"],
        active=bool(user.get("active", True)),
        created_at=user["created_at"],
        must_change_password=bool(user.get("must_change_password", False)),
    )


@router.get("/users", response_model=list[UserOut])
async def list_users(
    current_user: dict[str, Any] = Depends(require_admin),
) -> list[UserOut]:
    """Listaa kaikki käyttäjät (vain admin)."""
    async with get_db() as db:
        users = await user_list(db)
    return [
        UserOut(
            id=u["id"],
            org_id=u["org_id"],
            username=u["username"],
            email=u["email"],
            role=u["role"],
            active=bool(u["active"]),
            created_at=u["created_at"],
            must_change_password=bool(u.get("must_change_password", False)),
        )
        for u in users
    ]
