from __future__ import annotations

import ipaddress
import secrets
from typing import Any
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel

from ..auth import get_current_user, hash_password, require_admin
from ..database import (
    api_key_create,
    api_key_delete,
    api_key_list,
    feedback_list,
    feedback_update_status,
    get_db,
    org_get,
    user_create,
    user_get_by_username,
    user_list,
    webhook_create,
    webhook_delete,
    webhook_get,
    webhook_list,
)
from ..models import ApiKeyCreate, ApiKeyCreated, ApiKeyOut, FeedbackOut, UserCreate, UserOut, WebhookCreate, WebhookOut
from ..services.api_keys import VALID_SCOPES, generate_api_key
from ..services.audit import audit_list, log_action
from ..services.webhook_service import SUPPORTED_EVENTS, trigger_webhooks

router = APIRouter(prefix="/api/settings", tags=["settings"])


# ---------------------------------------------------------------------------
# Mallit
# ---------------------------------------------------------------------------


class OrgSettingsOut(BaseModel):
    """Organisaatioasetukset — palautusmuoto."""

    name: str
    municipality: str
    contact_email: str


class OrgSettingsUpdate(BaseModel):
    """Organisaatioasetukset — päivitysmuoto."""

    name: str | None = None
    municipality: str | None = None
    contact_email: str | None = None


# ---------------------------------------------------------------------------
# Organisaatioasetukset
# ---------------------------------------------------------------------------


@router.get("", response_model=OrgSettingsOut)
async def get_settings(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> OrgSettingsOut:
    """Hae organisaation asetukset."""
    async with get_db() as db:
        org = await org_get(db)
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organisaatiota ei löydy",
        )
    return OrgSettingsOut(
        name=org["name"],
        municipality=org["municipality"],
        contact_email=org.get("contact_email", ""),
    )


@router.put("", response_model=OrgSettingsOut)
async def update_settings(
    data: OrgSettingsUpdate,
    request: Request,
    current_user: dict[str, Any] = Depends(require_admin),
) -> OrgSettingsOut:
    """Päivitä organisaation asetukset (vain admin)."""
    async with get_db() as db:
        org = await org_get(db)
        if not org:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organisaatiota ei löydy",
            )
        updates: dict[str, Any] = {}
        if data.name is not None:
            updates["name"] = data.name
        if data.municipality is not None:
            updates["municipality"] = data.municipality
        if data.contact_email is not None:
            updates["contact_email"] = data.contact_email

        if updates:
            set_clause = ", ".join(f"{k}=?" for k in updates)
            values = list(updates.values()) + [org["id"]]
            await db.execute(
                f"UPDATE organizations SET {set_clause} WHERE id=?",
                values,
            )
            await db.commit()

            await log_action(
                db,
                org_id=current_user["org_id"],
                user_id=current_user["sub"],
                username=current_user["username"],
                entity_type="settings",
                entity_id=org["id"],
                action="update",
                changes={"updated_fields": list(updates.keys())},
                ip_address=request.client.host if request.client else "",
            )

        # Hae päivitetty organisaatio
        updated_org = await org_get(db)

    return OrgSettingsOut(
        name=updated_org["name"],
        municipality=updated_org["municipality"],
        contact_email=updated_org.get("contact_email", ""),
    )


# ---------------------------------------------------------------------------
# Käyttäjähallinta
# ---------------------------------------------------------------------------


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
        )
        for u in users
    ]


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
    )


@router.delete("/users/{username}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    username: str,
    request: Request,
    current_user: dict[str, Any] = Depends(require_admin),
) -> None:
    """Poista käyttäjä (vain admin). Admin ei voi poistaa itseään."""
    if username == current_user.get("username"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Et voi poistaa omaa käyttäjätiliäsi",
        )
    async with get_db() as db:
        user = await user_get_by_username(db, username)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Käyttäjää '{username}' ei löydy",
            )
        await db.execute("DELETE FROM users WHERE username=?", (username,))
        await db.commit()
        await log_action(
            db,
            org_id=current_user["org_id"],
            user_id=current_user["sub"],
            username=current_user["username"],
            entity_type="user",
            entity_id=user["id"],
            action="delete",
            changes={"deleted_username": username},
            ip_address=request.client.host if request.client else "",
        )


# ---------------------------------------------------------------------------
# Muutoshistoria
# ---------------------------------------------------------------------------


@router.get("/audit", response_model=list[dict])
async def get_audit_log(
    entity_type: str | None = None,
    entity_id: str | None = None,
    limit: int = 50,
    current_user: dict[str, Any] = Depends(require_admin),
) -> list[dict[str, Any]]:
    """Hae muutoshistoria (vain admin).

    Palauttaa muutoslokin organisaation kaikista toimenpiteistä,
    uusimmat ensin. Tukee suodatusta kohdetyypin ja -tunnisteen mukaan.
    """
    limit = max(1, min(limit, 500))
    async with get_db() as db:
        entries = await audit_list(
            db,
            org_id=current_user["org_id"],
            entity_type=entity_type,
            entity_id=entity_id,
            limit=limit,
        )
    return entries


# ---------------------------------------------------------------------------
# API-avaimet
# ---------------------------------------------------------------------------


@router.post("/api-keys", response_model=ApiKeyCreated, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    data: ApiKeyCreate,
    current_user: dict[str, Any] = Depends(require_admin),
) -> ApiKeyCreated:
    """Luo uusi API-avain (vain admin). Avain palautetaan vain kerran — tallenna se turvallisesti."""
    # Validoi scopet
    invalid = set(data.scopes) - VALID_SCOPES
    if invalid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Virheelliset scopet: {', '.join(invalid)}",
        )
    full_key, prefix, key_hash = generate_api_key()
    async with get_db() as db:
        record = await api_key_create(
            db,
            org_id=current_user["org_id"],
            name=data.name,
            key_hash=key_hash,
            key_prefix=prefix,
            scopes=data.scopes,
            created_by=current_user["username"],
        )
    return ApiKeyCreated(
        id=record["id"],
        name=record["name"],
        key_prefix=record["key_prefix"],
        scopes=record["scopes"],
        created_by=record["created_by"],
        created_at=record["created_at"],
        last_used_at=record["last_used_at"],
        active=record["active"],
        key=full_key,
    )


@router.get("/api-keys", response_model=list[ApiKeyOut])
async def list_api_keys(
    current_user: dict[str, Any] = Depends(require_admin),
) -> list[ApiKeyOut]:
    """Listaa API-avaimet (vain etuliite näkyvissä, ei koko avain)."""
    async with get_db() as db:
        keys = await api_key_list(db, current_user["org_id"])
    return [
        ApiKeyOut(
            id=k["id"],
            name=k["name"],
            key_prefix=k["key_prefix"],
            scopes=k["scopes"],
            created_by=k["created_by"],
            created_at=k["created_at"],
            last_used_at=k.get("last_used_at", ""),
            active=k["active"],
        )
        for k in keys
    ]


@router.delete("/api-keys/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_api_key(
    key_id: str,
    current_user: dict[str, Any] = Depends(require_admin),
) -> None:
    """Peruuta API-avain (vain admin)."""
    async with get_db() as db:
        await api_key_delete(db, key_id)


# ---------------------------------------------------------------------------
# Webhookit
# ---------------------------------------------------------------------------

_BLOCKED_HOSTNAMES = {"localhost", "127.0.0.1", "0.0.0.0", "169.254.169.254", "[::1]"}


def _validate_webhook_url(url: str) -> None:
    """Tarkistaa ettei webhook-URL osoita sisäiseen osoitteeseen (SSRF-suojaus)."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise HTTPException(400, "Webhook URL:n on käytettävä http tai https -protokollaa")
    hostname = parsed.hostname or ""
    if hostname.lower() in _BLOCKED_HOSTNAMES:
        raise HTTPException(400, "Webhook URL ei saa osoittaa sisäiseen osoitteeseen")
    try:
        ip = ipaddress.ip_address(hostname)
        if ip.is_private or ip.is_loopback or ip.is_link_local:
            raise HTTPException(400, "Webhook URL ei saa osoittaa yksityiseen IP-osoitteeseen")
    except ValueError:
        pass  # hostname ei ole IP-osoite — sallittu


@router.post("/webhooks", response_model=WebhookOut, status_code=status.HTTP_201_CREATED)
async def create_webhook(
    data: WebhookCreate,
    current_user: dict[str, Any] = Depends(require_admin),
) -> WebhookOut:
    """Luo uusi webhook (vain admin)."""
    _validate_webhook_url(data.url)
    # Validoi tapahtumat
    invalid = set(data.events) - SUPPORTED_EVENTS
    if invalid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Virheelliset tapahtumat: {', '.join(invalid)}",
        )
    webhook_secret = secrets.token_hex(32)
    async with get_db() as db:
        hook = await webhook_create(
            db,
            org_id=current_user["org_id"],
            url=data.url,
            events=data.events,
            secret=webhook_secret,
        )
    return WebhookOut(
        id=hook["id"],
        url=hook["url"],
        events=hook["events"],
        active=hook["active"],
        created_at=hook["created_at"],
        last_triggered_at=hook.get("last_triggered_at", ""),
        failure_count=hook.get("failure_count", 0),
    )


@router.get("/webhooks", response_model=list[WebhookOut])
async def list_webhooks(
    current_user: dict[str, Any] = Depends(require_admin),
) -> list[WebhookOut]:
    """Listaa webhookit (vain admin)."""
    async with get_db() as db:
        hooks = await webhook_list(db, current_user["org_id"])
    return [
        WebhookOut(
            id=h["id"],
            url=h["url"],
            events=h["events"],
            active=h["active"],
            created_at=h["created_at"],
            last_triggered_at=h.get("last_triggered_at", ""),
            failure_count=h.get("failure_count", 0),
        )
        for h in hooks
    ]


@router.delete("/webhooks/{webhook_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_webhook(
    webhook_id: str,
    current_user: dict[str, Any] = Depends(require_admin),
) -> None:
    """Poista webhook (vain admin)."""
    async with get_db() as db:
        await webhook_delete(db, webhook_id)


@router.post("/webhooks/{webhook_id}/test")
async def test_webhook(
    webhook_id: str,
    current_user: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    """Lähetä testipyynto webhookille."""
    async with get_db() as db:
        hook = await webhook_get(db, webhook_id)
        if not hook or hook["org_id"] != current_user["org_id"]:
            raise HTTPException(status_code=404, detail="Webhookia ei löydy")
        sent = await trigger_webhooks(
            db,
            org_id=current_user["org_id"],
            event="system.created",
            payload={
                "test": True,
                "message": "Testipyynto kuntien-ai-rekisterista",
                "webhook_id": webhook_id,
            },
        )
    return {"success": sent > 0, "message": "Testipyynto lähetetty" if sent > 0 else "Lähetys epäonnistui"}


# ---------------------------------------------------------------------------
# Kuntalaisten palautteet (admin)
# ---------------------------------------------------------------------------


class FeedbackStatusUpdate(BaseModel):
    """Palautteen tilan päivitys."""

    status: str
    admin_response: str = ""


@router.get("/feedback", response_model=list[FeedbackOut])
async def list_feedback(
    system_id: str | None = None,
    status: str | None = None,
    current_user: dict[str, Any] = Depends(require_admin),
) -> list[FeedbackOut]:
    """Listaa kuntalaisten palautteet (vain admin)."""
    async with get_db() as db:
        entries = await feedback_list(db, system_id=system_id, status=status)
    return [FeedbackOut(**e) for e in entries]


@router.put("/feedback/{feedback_id}", response_model=FeedbackOut)
async def update_feedback_status(
    feedback_id: str,
    data: FeedbackStatusUpdate,
    current_user: dict[str, Any] = Depends(require_admin),
) -> FeedbackOut:
    """Päivitä palautteen tila ja admin-vastaus (vain admin)."""
    valid_statuses = ("new", "read", "responded", "closed")
    if data.status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Virheellinen tila. Sallitut: {', '.join(valid_statuses)}",
        )
    async with get_db() as db:
        updated = await feedback_update_status(
            db,
            feedback_id=feedback_id,
            status=data.status,
            admin_response=data.admin_response,
        )
    if not updated:
        raise HTTPException(status_code=404, detail="Palautetta ei löydy")
    return FeedbackOut(**updated)
