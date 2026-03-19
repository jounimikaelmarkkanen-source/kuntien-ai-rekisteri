"""Sähköposti-ilmoitusten reititin.

Tarjoaa endpointit deadline-muistutusten tarkistamiseen ja
viimeisimpien ilmoitusten listaamiseen.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse

from ..auth import get_current_user, require_admin
from ..config import settings
from ..database import get_db, notification_list
from ..services.email_service import check_and_send_deadline_reminders, send_email

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("/email-status")
async def get_email_status(
    _: dict[str, Any] = Depends(get_current_user),
) -> JSONResponse:
    """Palauttaa sähköpostiasetusten tilan (ei salasanoja).

    Kertoo onko SMTP konfiguroitu ja käytössä.
    """
    return JSONResponse({
        "smtp_enabled": settings.smtp_enabled,
        "smtp_configured": bool(settings.smtp_host and settings.smtp_from),
        "smtp_host": settings.smtp_host or "",
        "smtp_port": settings.smtp_port,
        "smtp_from": settings.smtp_from or "",
    })


@router.post("/check-deadlines")
async def trigger_deadline_check(
    current_user: dict[str, Any] = Depends(require_admin),
) -> JSONResponse:
    """Tarkista deadlinet ja lähetä muistutukset (vain admin).

    Ajaa manuaalisesti saman logiikan kuin automaattinen ajastus.
    Palauttaa lähetettyjen sähköpostien lukumäärän.
    """
    async with get_db() as db:
        sent = await check_and_send_deadline_reminders(db)
    return JSONResponse({
        "sent": sent,
        "message": f"Lähetetty {sent} muistutusviestiä",
    })


@router.post("/test-email")
async def send_test_email(
    current_user: dict[str, Any] = Depends(require_admin),
) -> JSONResponse:
    """Lähetä testisähköposti admin-käyttäjälle (vain admin).

    Käyttää käyttäjän omaa sähköpostiosoitetta testiin.
    Vaatii, että SMTP on konfiguroitu.
    """
    if not settings.smtp_enabled:
        raise HTTPException(
            status_code=400,
            detail="Sähköpostilähetys ei ole käytössä. Aseta AIR_SMTP_ENABLED=true.",
        )

    if not settings.smtp_host or not settings.smtp_from:
        raise HTTPException(
            status_code=400,
            detail="SMTP ei ole konfiguroitu. Aseta AIR_SMTP_HOST ja AIR_SMTP_FROM.",
        )

    # Haetaan admin-käyttäjän sähköposti tietokannasta
    async with get_db() as db:
        from ..database import user_get_by_id
        user = await user_get_by_id(db, current_user["sub"])

    recipient = (user or {}).get("email", "") if user else ""
    if not recipient:
        raise HTTPException(
            status_code=400,
            detail="Admin-käyttäjällä ei ole sähköpostiosoitetta. Lisää se käyttäjäasetuksiin.",
        )

    body_html = """<!DOCTYPE html>
<html lang="fi">
<head><meta charset="UTF-8"></head>
<body style="font-family:sans-serif; padding:32px; background:#f9fafb;">
  <div style="max-width:480px; margin:0 auto; background:#fff; border:1px solid #e5e7eb; border-radius:8px; padding:32px;">
    <h2 style="color:#111827; margin:0 0 16px 0;">Testisähköposti</h2>
    <p style="color:#4b5563; line-height:1.6;">
      Kuntien AI-rekisterin sähköpostiintegraatio toimii oikein.
      Tämä on automaattisesti lähetetty testisähköposti.
    </p>
    <p style="color:#6b7280; font-size:13px; margin-top:24px;">
      Kuntien AI-rekisteri &mdash; EU AI Act -vaatimustenmukaisuustyökalu
    </p>
  </div>
</body>
</html>"""

    success = await send_email(
        to=recipient,
        subject="Kuntien AI-rekisteri — sähköpostitesti",
        body_html=body_html,
    )

    if not success:
        raise HTTPException(
            status_code=500,
            detail="Sähköpostin lähetys epäonnistui. Tarkista SMTP-asetukset.",
        )

    return JSONResponse({"message": f"Testisähköposti lähetetty osoitteeseen {recipient}"})


@router.get("/recent")
async def list_recent_notifications(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> list[dict[str, Any]]:
    """Hae organisaation viimeisimmät lähetetyt ilmoitukset."""
    async with get_db() as db:
        notifications = await notification_list(db, org_id=current_user["org_id"], limit=50)
    return notifications
