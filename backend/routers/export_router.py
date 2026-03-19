from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse, StreamingResponse

from ..auth import get_current_user
from ..database import fria_list, get_db, org_get, system_list
from ..models import EURegistrationExport

router = APIRouter(prefix="/api/export", tags=["export"])


@router.get("/eu-registration")
async def export_eu_registration(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> JSONResponse:
    """Vie EU AI Act Art. 49 -mukainen rekisteröintidokumentti JSON-muodossa.

    Sisältää kaikki korkean riskin järjestelmät ja niiden FRIA-arvioinnit.
    Tämä toimii pohjana EU:n viralliseen tietokantaan rekisteröinnille.
    """
    org_id = current_user["org_id"]

    async with get_db() as db:
        org = await org_get(db)
        # Vie vain korkean riskin aktiiviset järjestelmät
        systems = await system_list(db, org_id=org_id, risk_level="high", status="active")
        fria_assessments = await fria_list(db, org_id=org_id)

    # Vain hyväksytyt FRIA:t
    approved_frias = [f for f in fria_assessments if f.get("status") == "approved"]

    export_data: dict[str, Any] = {
        "schema_version": "EU-AI-Act-Art49-v1",
        "export_date": datetime.now(timezone.utc).isoformat(),
        "organization": org["name"] if org else "",
        "municipality": org["municipality"] if org else "",
        "systems": [
            {
                "id": s["id"],
                "name": s["name"],
                "description": s["description"],
                "purpose": s["purpose"],
                "department": s["department"],
                "risk_level": s["risk_level"],
                "annex_iii_category": s.get("annex_iii_category", ""),
                "vendor": s.get("vendor", ""),
                "deployment_date": s.get("deployment_date", ""),
                "responsible_person": s.get("responsible_person", ""),
                "legal_basis": s.get("legal_basis", ""),
                "human_oversight": s.get("human_oversight", ""),
                "transparency_info": s.get("transparency_info", ""),
                # Art. 49 pakollinen kenttä
                "conformity_assessment": "internal_control",
                "eu_database_id": "",  # Täytetään EU:n järjestelmässä
            }
            for s in systems
        ],
        "fria_assessments": [
            {
                "id": f["id"],
                "system_id": f.get("system_id"),
                "system_name": f["system_name"],
                "assessment_date": f["assessment_date"],
                "overall_risk_level": f.get("overall_risk_level", ""),
                "overall_score": f.get("overall_score", 0.0),
                "assessor": f.get("assessor", ""),
                "status": f.get("status", ""),
                "recommendations_count": len(f.get("recommendations", [])),
            }
            for f in approved_frias
        ],
        "statistics": {
            "total_high_risk_systems": len(systems),
            "total_approved_frias": len(approved_frias),
        },
    }

    return JSONResponse(
        content=export_data,
        headers={
            "Content-Disposition": f"attachment; filename=eu-ai-act-registration-{datetime.now(timezone.utc).strftime('%Y%m%d')}.json"
        },
    )


@router.get("/systems-csv")
async def export_systems_csv(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> StreamingResponse:
    """Vie kaikki AI-järjestelmät CSV-tiedostona."""
    org_id = current_user["org_id"]

    async with get_db() as db:
        systems = await system_list(db, org_id=org_id)

    output = io.StringIO()
    writer = csv.writer(output, dialect="excel")

    # Otsikkorivi
    writer.writerow([
        "ID", "Nimi", "Kuvaus", "Käyttötarkoitus", "Osasto",
        "Riskitaso", "Tila", "Toimittaja", "Vastuuhenkilö",
        "Oikeusperusta", "Annex III -kategoria", "Läpinäkyvyyspisteet",
        "Käyttöönottopäivä", "Viimeisin tarkistus", "Luotu",
    ])

    risk_fi = {
        "prohibited": "Kielletty",
        "high": "Korkea riski",
        "limited": "Rajallinen riski",
        "minimal": "Minimaalinen riski",
    }
    status_fi = {
        "active": "Aktiivinen",
        "planned": "Suunnitteilla",
        "retired": "Poistettu käytöstä",
    }

    for s in systems:
        writer.writerow([
            s["id"],
            s["name"],
            s["description"][:200],
            s["purpose"],
            s["department"],
            risk_fi.get(s["risk_level"], s["risk_level"]),
            status_fi.get(s["status"], s["status"]),
            s.get("vendor", ""),
            s.get("responsible_person", ""),
            s.get("legal_basis", ""),
            s.get("annex_iii_category", ""),
            s.get("transparency_score", 0),
            s.get("deployment_date", ""),
            s.get("last_reviewed", ""),
            s.get("created_at", "")[:10],
        ])

    output.seek(0)
    filename = f"ai-rekisteri-{datetime.now(timezone.utc).strftime('%Y%m%d')}.csv"

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
