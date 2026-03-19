from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException

from ..database import feedback_create, feedback_list, get_db, system_get, system_list_public
from ..models import FeedbackCreate, FeedbackOut, PublicSystemOut

router = APIRouter(prefix="/api/public", tags=["public"])


def _to_public(s: dict[str, Any]) -> PublicSystemOut:
    return PublicSystemOut(
        id=s["id"],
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
        annex_iii_category=s.get("annex_iii_category", ""),
        transparency_score=s.get("transparency_score", 0),
        plain_summary=s.get("plain_summary", ""),
        contact_email=s.get("contact_email", ""),
    )


@router.get("/register", response_model=list[PublicSystemOut])
async def public_register() -> list[PublicSystemOut]:
    """Julkinen algoritmirekisteri — ei vaadi kirjautumista.

    Listaa kaikki aktiiviset ja suunnitteilla olevat AI-järjestelmät.
    Ei sisällä sisäisiä tai arkaluonteisia tietoja.
    """
    async with get_db() as db:
        systems = await system_list_public(db)
    return [_to_public(s) for s in systems]


@router.get("/register/{system_id}", response_model=PublicSystemOut)
async def public_system(system_id: str) -> PublicSystemOut:
    """Hae yksittäinen järjestelmä julkisesta rekisteristä."""
    async with get_db() as db:
        system = await system_get(db, system_id)
    if not system or system.get("status") == "retired":
        raise HTTPException(status_code=404, detail="Järjestelmää ei löydy julkisesta rekisteristä")
    return _to_public(system)


@router.post("/register/{system_id}/feedback", response_model=FeedbackOut, status_code=201)
async def submit_feedback(system_id: str, data: FeedbackCreate) -> FeedbackOut:
    """Kuntalaisen palaute — ei vaadi kirjautumista."""
    async with get_db() as db:
        # Tarkista että järjestelmä on olemassa julkisessa rekisterissä
        system = await system_get(db, system_id)
        if not system or system.get("status") == "retired":
            raise HTTPException(status_code=404, detail="Järjestelmää ei löydy julkisesta rekisteristä")
        record = await feedback_create(
            db,
            system_id=system_id,
            feedback_type=data.feedback_type,
            message=data.message,
            contact_email=data.contact_email,
        )
    return FeedbackOut(**record)
