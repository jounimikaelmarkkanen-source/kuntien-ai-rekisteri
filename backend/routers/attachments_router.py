"""Liitetiedostojen reititin.

Tukee tiedostojen latausta (upload/download), listausta ja poistoa
FRIA-arviointi- ja tekoälyjärjestelmä-entiteeteille.

Tietoturvatoiminnot:
- Magic bytes -validointi (ei pelkkä Content-Type)
- Polunläpäisytarkistus
- Organisaatiokohtainen tallennustilan rajoitus
- Käyttöoikeustarkistus
"""
from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse

from ..auth import get_current_user, require_admin
from ..config import settings
from ..database import (
    attachment_create,
    attachment_delete,
    attachment_get,
    attachment_list,
    attachment_storage_size,
    get_db,
)
from ..security import check_path_traversal, log_security_event, validate_file_magic

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/attachments", tags=["attachments"])

# Sallitut tiedostotyypit
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "image/png",
    "image/jpeg",
}

# Tiedostopäätteiden varmuustarkistus (MIME-tyypit voidaan väärentää)
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".xlsx", ".png", ".jpg", ".jpeg"}

# Enimmäiskoko 10 Mt per tiedosto
MAX_SIZE = 10 * 1024 * 1024


def _safe_filename(original: str, attachment_id: str) -> str:
    """Luo turvallinen tiedostonimi UUID:n ja alkuperäisen päätteen perusteella."""
    suffix = Path(original).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        suffix = ".bin"
    return f"{attachment_id}{suffix}"


@router.post("")
async def upload_attachment(
    entity_type: str = Form(...),
    entity_id: str = Form(...),
    file: UploadFile = File(...),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Lataa liitetiedosto palvelimelle.

    Tukee: PDF, DOCX, XLSX, PNG, JPEG. Enimmäiskoko 10 Mt.
    Tiedosto tallennetaan hakemistoon data/attachments/{org_id}/.

    Tietoturva:
    - Magic bytes -validointi (ei pelkkä Content-Type)
    - Polunläpäisytarkistus tiedostonimessä
    - Organisaatiokohtainen tallennustilan rajoitus
    """
    org_id = current_user["org_id"]
    client_ip = ""

    # Validoi entiteettityyppi (ei käyttäjäsyötettä suoraan SQL:ään)
    if entity_type not in ("system", "fria"):
        raise HTTPException(status_code=400, detail="entity_type täytyy olla 'system' tai 'fria'")

    if not entity_id or not entity_id.strip():
        raise HTTPException(status_code=400, detail="entity_id puuttuu")

    # Validoi MIME-tyyppi Content-Type-headerista
    content_type = file.content_type or ""
    if content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Tiedostotyyppi '{content_type}' ei ole sallittu. "
                   "Sallitut: PDF, DOCX, XLSX, PNG, JPEG.",
        )

    # Validoi tiedostopääte
    original_name = file.filename or "attachment"

    # Polunläpäisytarkistus — hyökkääjä voi yrittää ../../../etc/passwd
    if not check_path_traversal(original_name):
        log_security_event(
            "path_traversal_attempt",
            {"filename": original_name, "entity_type": entity_type},
            severity="critical",
            ip_address=client_ip,
            user_id=current_user.get("sub", ""),
        )
        raise HTTPException(
            status_code=400,
            detail="Tiedostonimi sisältää kiellettyjä merkkejä",
        )

    suffix = Path(original_name).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail=f"Tiedostopääte '{suffix}' ei ole sallittu.",
        )

    # Lue tiedosto ja tarkista koko
    content = await file.read()
    if len(content) > MAX_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"Tiedosto on liian suuri ({len(content) // 1024} KB). Enimmäiskoko on 10 MB.",
        )
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Tiedosto on tyhjä")

    # Magic bytes -validointi — tarkistaa todelliset tavut, ei pelkkää headeria
    if not validate_file_magic(content, content_type):
        log_security_event(
            "file_magic_mismatch",
            {
                "claimed_mime": content_type,
                "filename": original_name,
                "magic_bytes_hex": content[:8].hex(),
            },
            severity="critical",
            ip_address=client_ip,
            user_id=current_user.get("sub", ""),
        )
        raise HTTPException(
            status_code=415,
            detail="Tiedoston sisältö ei vastaa ilmoitettua tiedostotyyppiä",
        )

    # Tarkista organisaation tallennustilan rajoitus
    async with get_db() as db:
        current_storage = await attachment_storage_size(db, org_id)

    if current_storage + len(content) > settings.max_storage_per_org_bytes:
        raise HTTPException(
            status_code=413,
            detail=(
                f"Organisaation tallennustila täynnä "
                f"({current_storage // 1024 // 1024} / "
                f"{settings.max_storage_per_org_bytes // 1024 // 1024} Mt käytetty)"
            ),
        )

    # Luo hakemisto
    org_dir = settings.attachments_path / org_id
    org_dir.mkdir(parents=True, exist_ok=True)

    # Tallenna tiedosto tietokantaan — ID saadaan CRUD-funktiosta
    async with get_db() as db:
        record = await attachment_create(
            db,
            org_id=org_id,
            entity_type=entity_type,
            entity_id=entity_id,
            filename="",  # Päivitetään ID:n saamisen jälkeen
            original_filename=original_name,
            mime_type=content_type,
            size=len(content),
            uploaded_by=current_user["username"],
        )

    # Tallenna tiedosto levylle turvallisella nimellä
    safe_name = _safe_filename(original_name, record["id"])
    file_path = org_dir / safe_name

    try:
        file_path.write_bytes(content)
        # Aseta rajoitetut käyttöoikeudet (omistaja luku+kirjoitus, muut ei mitään)
        os.chmod(file_path, 0o600)
    except OSError as exc:
        logger.error(f"Tiedoston tallennus epäonnistui: {exc}")
        # Poistetaan tietokantamerkintä jos tallennus epäonnistui
        async with get_db() as db:
            await attachment_delete(db, record["id"])
        raise HTTPException(status_code=500, detail="Tiedoston tallennus epäonnistui") from exc

    # Päivitä tiedostonimi tietokantaan
    async with get_db() as db:
        await db.execute(
            "UPDATE attachments SET filename=? WHERE id=?",
            (safe_name, record["id"]),
        )
        await db.commit()

    record["filename"] = safe_name
    logger.info(
        f"Liitetiedosto tallennettu: {safe_name} ({len(content)} tavua) "
        f"org={org_id} entity={entity_type}/{entity_id}"
    )
    return record


@router.get("")
async def list_attachments(
    entity_type: str = Query(...),
    entity_id: str = Query(...),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> list[dict[str, Any]]:
    """Listaa entiteetin liitetiedostot."""
    if entity_type not in ("system", "fria"):
        raise HTTPException(status_code=400, detail="entity_type täytyy olla 'system' tai 'fria'")

    async with get_db() as db:
        attachments = await attachment_list(db, entity_type=entity_type, entity_id=entity_id)

    return attachments


@router.get("/{attachment_id}")
async def download_attachment(
    attachment_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> FileResponse:
    """Lataa liitetiedosto selaimelle.

    Palauttaa tiedoston alkuperäisellä nimellä Content-Disposition-otsikolla.
    Tarkistaa käyttöoikeudet org_id-vertailulla.
    """
    async with get_db() as db:
        record = await attachment_get(db, attachment_id)

    if not record:
        raise HTTPException(status_code=404, detail="Liitetiedostoa ei löydy")

    # Varmista että käyttäjä kuuluu samaan organisaatioon
    if record["org_id"] != current_user["org_id"]:
        log_security_event(
            "unauthorized_attachment_access",
            {"attachment_id": attachment_id, "record_org": record["org_id"]},
            severity="warning",
            user_id=current_user.get("sub", ""),
        )
        raise HTTPException(status_code=403, detail="Ei käyttöoikeutta")

    file_path = settings.attachments_path / record["org_id"] / record["filename"]
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Tiedostoa ei löydy levyltä")

    return FileResponse(
        path=str(file_path),
        media_type=record["mime_type"],
        filename=record["original_filename"],
    )


@router.delete("/{attachment_id}", status_code=204)
async def delete_attachment(
    attachment_id: str,
    current_user: dict[str, Any] = Depends(require_admin),
) -> None:
    """Poista liitetiedosto (vain admin)."""
    async with get_db() as db:
        record = await attachment_get(db, attachment_id)

    if not record:
        raise HTTPException(status_code=404, detail="Liitetiedostoa ei löydy")

    if record["org_id"] != current_user["org_id"]:
        raise HTTPException(status_code=403, detail="Ei käyttöoikeutta")

    # Poista tiedosto levyltä
    file_path = settings.attachments_path / record["org_id"] / record["filename"]
    if file_path.exists():
        try:
            file_path.unlink()
        except OSError as exc:
            logger.warning(f"Tiedoston poisto levyltä epäonnistui: {exc}")

    # Poista tietokantamerkintä
    async with get_db() as db:
        await attachment_delete(db, attachment_id)

    logger.info(f"Liitetiedosto poistettu: {attachment_id}")
