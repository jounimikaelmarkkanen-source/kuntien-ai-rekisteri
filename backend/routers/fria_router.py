from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse

from ..auth import get_current_user, require_admin, require_scope
from ..database import fria_approve, fria_create, fria_get, fria_list, fria_update, get_db
from ..models import FRIACreate, FRIAOut, FRIAUpdate, HeuristicRequest
from ..services.audit import log_action
from ..services.fria_engine import assess_system, get_template, process_wizard_answers
from ..services.llm_fria import llm_assess_fria
from ..services.pdf_generator import FITZ_AVAILABLE, save_fria_pdf
from ..services.webhook_service import trigger_webhooks

router = APIRouter(prefix="/api/fria", tags=["fria"])


def _flatten_answers(answers: dict[str, Any]) -> dict[str, Any]:
    """Flatten nested tai kategorioitu muoto -> flat {question_id: value}.

    Tukee kolmea muotoa:
    1. Flat uusi: {hd_1: {likelihood: 2, severity: 3}, ...}
    2. Flat vanha: {hd_1: 2, pr_1: 1, ...}
    3. Nested: {human_dignity: {hd_1: 2, ...}, ...}
    """
    if not answers:
        return {}

    first_key = next(iter(answers), "")
    first_val = answers.get(first_key)

    # Flat muoto — arvo on numero tai {likelihood/severity} -sanakirja
    if isinstance(first_val, (int, float)):
        return answers
    if isinstance(first_val, dict) and ("likelihood" in first_val or "severity" in first_val):
        return answers

    # Nested muoto — avain on kategoria (human_dignity, privacy_data, ...)
    from ..services.fria_engine import FRIA_CATEGORIES

    flat: dict[str, Any] = {}
    for cat_id, cat_data in FRIA_CATEGORIES.items():
        cat_answers = answers.get(cat_id, {})
        if not isinstance(cat_answers, dict):
            continue
        questions = cat_data["questions"]
        frontend_keys = list(cat_answers.keys())
        for i, q in enumerate(questions):
            if i < len(frontend_keys):
                flat[q["id"]] = cat_answers[frontend_keys[i]]
    return flat


def _to_fria_out(f: dict[str, Any]) -> FRIAOut:
    return FRIAOut(
        id=f["id"],
        system_id=f.get("system_id"),
        system_name=f["system_name"],
        system_description=f["system_description"],
        assessor=f.get("assessor", ""),
        assessment_date=f["assessment_date"],
        assessment_type=f.get("assessment_type", "manual"),
        overall_score=f.get("overall_score", 0.0),
        overall_risk_level=f.get("overall_risk_level", "acceptable"),
        categories=f.get("categories", {}),
        answers=f.get("answers", {}),
        recommendations=f.get("recommendations", []),
        status=f.get("status", "draft"),
        pdf_path=f.get("pdf_path", ""),
        dpia_reference=f.get("dpia_reference", ""),
        dpia_date=f.get("dpia_date", ""),
        dpia_covers=f.get("dpia_covers", []),
        mitigations=f.get("mitigations", []),
        version=f.get("version", 1),
        created_at=f["created_at"],
        updated_at=f["updated_at"],
    )


@router.get("/template")
async def get_fria_template(
    _: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Hae tyhjä FRIA-wizard-lomakepohja kaikkine kysymyksineen."""
    return get_template()


@router.post("/heuristic")
async def heuristic_assess(
    data: HeuristicRequest,
    _: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Automaattinen heuristinen FRIA-arviointi kuvauksesta (Art. 27).

    Ei tallenna kantaan — käytä POST /api/fria tallennukseen.
    """
    result = assess_system(data.description, data.system_name)
    return result


@router.post("/llm-assess")
async def llm_assess(
    data: HeuristicRequest,
    _: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """AI-avusteinen FRIA-arviointi Ollama LLM:llä (Art. 27).

    Käyttää qwen3:8b-mallia perusoikeusvaikutusten analysointiin.
    Fallback heuristiseen arviointiin jos Ollama ei ole saatavilla.
    Ei tallenna kantaan — käytä POST /api/fria tallennukseen.
    """
    result = await llm_assess_fria(
        system_name=data.system_name,
        description=data.description,
        purpose="",
    )
    return result


@router.get("", response_model=list[FRIAOut])
async def list_fria(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> list[FRIAOut]:
    """Listaa kaikki FRIA-arvioinnit."""
    async with get_db() as db:
        assessments = await fria_list(db, org_id=current_user["org_id"])
    return [_to_fria_out(f) for f in assessments]


@router.post("", response_model=FRIAOut, status_code=201)
async def create_fria(
    data: FRIACreate,
    request: Request,
    current_user: dict[str, Any] = Depends(require_scope("write:fria")),
) -> FRIAOut:
    """Luo uusi FRIA-arviointi."""
    computed: dict[str, Any] = {}
    flat_answers = _flatten_answers(data.answers)
    if flat_answers:
        computed = process_wizard_answers(flat_answers)

    record: dict[str, Any] = {
        "system_id": data.system_id,
        "system_name": data.system_name,
        "system_description": data.system_description,
        "assessor": data.assessor,
        "assessment_type": data.assessment_type,
        "answers": data.answers,
        "categories": computed.get("categories", {}),
        "overall_score": computed.get("overall_score", 0.0),
        "overall_risk_level": computed.get("overall_risk_level", "acceptable"),
        "recommendations": computed.get("recommendations", []),
        "status": "completed" if flat_answers else "draft",
        # Uudet kentät
        "dpia_reference": data.dpia_reference,
        "dpia_date": data.dpia_date,
        "dpia_covers": data.dpia_covers,
        "mitigations": data.mitigations,
        "version": 1,
        "previous_version_id": "",
    }

    async with get_db() as db:
        assessment = await fria_create(db, record)
        await log_action(
            db,
            org_id=current_user["org_id"],
            user_id=current_user["sub"],
            username=current_user["username"],
            entity_type="fria",
            entity_id=assessment["id"],
            action="create",
            changes={
                "system_name": data.system_name,
                "assessment_type": data.assessment_type,
            },
            ip_address=request.client.host if request.client else "",
        )
        event = "fria.completed" if assessment.get("status") == "completed" else "fria.created"
        await trigger_webhooks(
            db,
            org_id=current_user["org_id"],
            event=event,
            payload={
                "id": assessment["id"],
                "system_name": assessment["system_name"],
                "status": assessment.get("status"),
            },
        )
    return _to_fria_out(assessment)


@router.get("/{fria_id}", response_model=FRIAOut)
async def get_fria(
    fria_id: str,
    _: dict[str, Any] = Depends(get_current_user),
) -> FRIAOut:
    """Hae yksittäinen FRIA-arviointi."""
    async with get_db() as db:
        assessment = await fria_get(db, fria_id)
    if not assessment:
        raise HTTPException(status_code=404, detail="Arviointia ei löydy")
    return _to_fria_out(assessment)


@router.put("/{fria_id}", response_model=FRIAOut)
async def update_fria(
    fria_id: str,
    data: FRIAUpdate,
    request: Request,
    current_user: dict[str, Any] = Depends(require_scope("write:fria")),
) -> FRIAOut:
    """Päivitä FRIA-arviointi. Jos answers päivitetään, pisteet lasketaan uudelleen."""
    async with get_db() as db:
        existing = await fria_get(db, fria_id)
        if not existing:
            raise HTTPException(status_code=404, detail="Arviointia ei löydy")

        updates: dict[str, Any] = {k: v for k, v in data.model_dump().items() if v is not None}

        # Laske pisteet uudelleen jos vastauksia päivitettiin
        if "answers" in updates and updates["answers"]:
            flat = _flatten_answers(updates["answers"])
            if flat:
                computed = process_wizard_answers(flat)
                updates["categories"] = computed.get("categories", {})
                updates["overall_score"] = computed.get("overall_score", 0.0)
                updates["overall_risk_level"] = computed.get("overall_risk_level", "acceptable")
                updates["recommendations"] = computed.get("recommendations", [])

        updated = await fria_update(db, fria_id, updates)
        if not updated:
            raise HTTPException(status_code=404, detail="Arviointia ei löydy")

        # Muutosdata auditlokiin — kirjataan vain muuttuneet kentät
        change_keys = [k for k in updates if k not in ("updated_at", "categories", "answers")]
        await log_action(
            db,
            org_id=current_user["org_id"],
            user_id=current_user["sub"],
            username=current_user["username"],
            entity_type="fria",
            entity_id=fria_id,
            action="update",
            changes={"updated_fields": change_keys},
            ip_address=request.client.host if request.client else "",
        )
    return _to_fria_out(updated)


@router.post("/{fria_id}/approve", response_model=FRIAOut)
async def approve_fria(
    fria_id: str,
    request: Request,
    current_user: dict[str, Any] = Depends(require_admin),
) -> FRIAOut:
    """Hyväksy FRIA-arviointi (vain admin). Muuttaa statuksen 'approved'."""
    async with get_db() as db:
        existing = await fria_get(db, fria_id)
        if not existing:
            raise HTTPException(status_code=404, detail="Arviointia ei löydy")
        approved = await fria_approve(db, fria_id)
        if not approved:
            raise HTTPException(status_code=404, detail="Arviointia ei löydy")
        await log_action(
            db,
            org_id=current_user["org_id"],
            user_id=current_user["sub"],
            username=current_user["username"],
            entity_type="fria",
            entity_id=fria_id,
            action="approve",
            changes={"system_name": existing.get("system_name", "")},
            ip_address=request.client.host if request.client else "",
        )
        await trigger_webhooks(
            db,
            org_id=current_user["org_id"],
            event="fria.approved",
            payload={
                "id": fria_id,
                "system_name": existing.get("system_name", ""),
                "system_id": existing.get("system_id"),
            },
        )
    return _to_fria_out(approved)


@router.get("/{fria_id}/history")
async def get_fria_history(
    fria_id: str,
    _: dict[str, Any] = Depends(get_current_user),
) -> list[FRIAOut]:
    """Hae FRIA-arvioinnin versiohistoria (Art. 27(2))."""
    history: list[FRIAOut] = []
    current_id: str | None = fria_id
    while current_id:
        async with get_db() as db:
            fria = await fria_get(db, current_id)
        if not fria:
            break
        history.append(_to_fria_out(fria))
        prev = fria.get("previous_version_id", "")
        current_id = prev if prev else None
    return history


@router.post("/{fria_id}/new-version", response_model=FRIAOut, status_code=201)
async def create_new_version(
    fria_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> FRIAOut:
    """Luo uusi versio olemassa olevasta FRIA-arvioinnista (Art. 27(2))."""
    async with get_db() as db:
        original = await fria_get(db, fria_id)
        if not original:
            raise HTTPException(status_code=404, detail="Arviointia ei löydy")
        new_data = {**original}
        new_data.pop("id", None)
        new_data.pop("created_at", None)
        new_data.pop("updated_at", None)
        new_data["previous_version_id"] = fria_id
        new_data["version"] = original.get("version", 1) + 1
        new_data["status"] = "draft"
        new_data["pdf_path"] = ""
        new_version = await fria_create(db, new_data)
    return _to_fria_out(new_version)


@router.get("/{fria_id}/pdf")
async def download_fria_pdf(
    fria_id: str,
    _: dict[str, Any] = Depends(get_current_user),
) -> FileResponse:
    """Lataa FRIA-raportti PDF-muodossa."""
    if not FITZ_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="PDF-generointi ei ole käytettävissä (PyMuPDF puuttuu)",
        )

    async with get_db() as db:
        assessment = await fria_get(db, fria_id)
    if not assessment:
        raise HTTPException(status_code=404, detail="Arviointia ei löydy")

    # Generoi tai hae olemassa oleva PDF
    pdf_path_str = assessment.get("pdf_path", "")
    if pdf_path_str and Path(pdf_path_str).exists():
        pdf_path = Path(pdf_path_str)
    else:
        # Generoi uusi PDF
        pdf_path_str = save_fria_pdf(assessment)
        pdf_path = Path(pdf_path_str)
        # Tallenna polku kantaan
        async with get_db() as db:
            await fria_update(db, fria_id, {"pdf_path": pdf_path_str})

    filename = f"fria_{assessment['system_name'].replace(' ', '_')[:30]}_{fria_id[:8]}.pdf"
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename=filename,
    )
