from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from ..auth import get_current_user, require_admin, require_scope
from ..database import get_db, system_create, system_get, system_list, system_retire, system_update
from ..models import SystemCreate, SystemOut, SystemUpdate
from ..services.audit import log_action
from ..services.transparency import calculate_transparency_score
from ..services.webhook_service import trigger_webhooks

router = APIRouter(prefix="/api/systems", tags=["systems"])


def _to_system_out(s: dict[str, Any]) -> SystemOut:
    return SystemOut(
        id=s["id"],
        org_id=s["org_id"],
        name=s["name"],
        description=s["description"],
        purpose=s["purpose"],
        department=s["department"],
        risk_level=s["risk_level"],
        status=s["status"],
        data_sources=s.get("data_sources", []),
        transparency_info=s.get("transparency_info", ""),
        responsible_person=s.get("responsible_person", ""),
        vendor=s.get("vendor", ""),
        human_oversight=s.get("human_oversight", ""),
        deployment_date=s.get("deployment_date", ""),
        last_reviewed=s.get("last_reviewed", ""),
        legal_basis=s.get("legal_basis", ""),
        impact_assessment=s.get("impact_assessment", ""),
        annex_iii_category=s.get("annex_iii_category", ""),
        transparency_score=s.get("transparency_score", 0),
        created_at=s["created_at"],
        updated_at=s["updated_at"],
    )


@router.get("", response_model=list[SystemOut])
async def list_systems(
    risk_level: str | None = Query(None),
    status: str | None = Query(None, alias="status"),
    department: str | None = Query(None),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> list[SystemOut]:
    """Listaa organisaation AI-järjestelmät."""
    async with get_db() as db:
        systems = await system_list(
            db,
            org_id=current_user["org_id"],
            risk_level=risk_level,
            status=status,
            department=department,
        )
    return [_to_system_out(s) for s in systems]


@router.post("", response_model=SystemOut, status_code=201)
async def create_system(
    data: SystemCreate,
    request: Request,
    current_user: dict[str, Any] = Depends(require_admin),
) -> SystemOut:
    """Lisää uusi AI-järjestelmä rekisteriin (vain admin)."""
    system_data = data.model_dump()
    # Lasketaan läpinäkyvyyspisteet ennen tallennusta
    system_data["transparency_score"] = calculate_transparency_score(system_data)
    async with get_db() as db:
        system = await system_create(db, org_id=current_user["org_id"], data=system_data)
        await log_action(
            db,
            org_id=current_user["org_id"],
            user_id=current_user["sub"],
            username=current_user["username"],
            entity_type="system",
            entity_id=system["id"],
            action="create",
            changes={
                "name": data.name,
                "risk_level": data.risk_level,
                "department": data.department,
            },
            ip_address=request.client.host if request.client else "",
        )
        await trigger_webhooks(
            db,
            org_id=current_user["org_id"],
            event="system.created",
            payload={"id": system["id"], "name": system["name"], "risk_level": system["risk_level"]},
        )
    return _to_system_out(system)


@router.get("/{system_id}", response_model=SystemOut)
async def get_system(
    system_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> SystemOut:
    """Hae yksittäinen AI-järjestelmä."""
    async with get_db() as db:
        system = await system_get(db, system_id)
    if not system:
        raise HTTPException(status_code=404, detail="Järjestelmää ei löydy")
    if system["org_id"] != current_user["org_id"]:
        raise HTTPException(status_code=403, detail="Ei käyttöoikeutta")
    return _to_system_out(system)


@router.put("/{system_id}", response_model=SystemOut)
async def update_system(
    system_id: str,
    data: SystemUpdate,
    request: Request,
    current_user: dict[str, Any] = Depends(require_admin),
) -> SystemOut:
    """Päivitä AI-järjestelmän tiedot (vain admin)."""
    async with get_db() as db:
        system = await system_get(db, system_id)
        if not system:
            raise HTTPException(status_code=404, detail="Järjestelmää ei löydy")
        if system["org_id"] != current_user["org_id"]:
            raise HTTPException(status_code=403, detail="Ei käyttöoikeutta")

        updates = {k: v for k, v in data.model_dump().items() if v is not None}
        if updates:
            # Päivitä läpinäkyvyyspisteet
            merged = {**system, **updates}
            updates["transparency_score"] = calculate_transparency_score(merged)

        updated = await system_update(db, system_id, updates)
        if not updated:
            raise HTTPException(status_code=404, detail="Järjestelmää ei löydy")

        change_keys = [k for k in updates if k not in ("updated_at", "transparency_score")]
        await log_action(
            db,
            org_id=current_user["org_id"],
            user_id=current_user["sub"],
            username=current_user["username"],
            entity_type="system",
            entity_id=system_id,
            action="update",
            changes={"updated_fields": change_keys},
            ip_address=request.client.host if request.client else "",
        )
        await trigger_webhooks(
            db,
            org_id=current_user["org_id"],
            event="system.updated",
            payload={"id": system_id, "updated_fields": change_keys},
        )
    return _to_system_out(updated)


@router.delete("/{system_id}", status_code=204)
async def delete_system(
    system_id: str,
    request: Request,
    current_user: dict[str, Any] = Depends(require_admin),
) -> None:
    """Poista järjestelmä (muutetaan 'retired'-tilaan, vain admin)."""
    async with get_db() as db:
        system = await system_get(db, system_id)
        if not system:
            raise HTTPException(status_code=404, detail="Järjestelmää ei löydy")
        if system["org_id"] != current_user["org_id"]:
            raise HTTPException(status_code=403, detail="Ei käyttöoikeutta")
        await system_retire(db, system_id)
        await log_action(
            db,
            org_id=current_user["org_id"],
            user_id=current_user["sub"],
            username=current_user["username"],
            entity_type="system",
            entity_id=system_id,
            action="delete",
            changes={"name": system.get("name", "")},
            ip_address=request.client.host if request.client else "",
        )
        await trigger_webhooks(
            db,
            org_id=current_user["org_id"],
            event="system.deleted",
            payload={"id": system_id, "name": system.get("name", "")},
        )
