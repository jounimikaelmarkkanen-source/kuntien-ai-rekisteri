"""Sähköpostimuistutukset EU AI Act -deadlineista.

Käyttää Pythonin standardikirjastoa (smtplib + email).
Tukee SMTP ja STARTTLS.
"""
from __future__ import annotations

import logging
import smtplib
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import TYPE_CHECKING

from ..config import settings

if TYPE_CHECKING:
    import aiosqlite

logger = logging.getLogger(__name__)

# Muistutusikkunat päivinä ennen deadlineä
REMINDER_WINDOWS = [30, 7, 1]


def render_deadline_email(title: str, date: str, days_left: int, articles: list[str]) -> str:
    """Luo HTML-sähköpostipohja deadline-muistutukselle.

    Args:
        title: Deadlinen otsikko.
        date: Päivämäärä ISO-muodossa (2026-08-02).
        days_left: Päivien määrä deadlineen.
        articles: Lista EU AI Act -artikloista.

    Returns:
        HTML-merkkijono.
    """
    articles_html = "".join(f"<li>{a}</li>" for a in articles) if articles else ""
    articles_section = (
        f"""
        <div style="margin-top:16px;">
          <strong style="color:#374151;">Relevantit artiklat:</strong>
          <ul style="margin:8px 0 0 0; padding-left:20px; color:#4b5563;">
            {articles_html}
          </ul>
        </div>
        """
        if articles
        else ""
    )

    urgency_color = "#dc2626" if days_left <= 1 else "#d97706" if days_left <= 7 else "#2563eb"
    urgency_text = (
        "HUOMIO: Deadline huomenna!" if days_left <= 1
        else f"Deadline {days_left} päivän kuluttua"
    )

    return f"""<!DOCTYPE html>
<html lang="fi">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin:0; padding:0; background:#f9fafb; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#f9fafb; padding:32px 16px;">
    <tr>
      <td align="center">
        <table width="600" cellpadding="0" cellspacing="0" style="background:#ffffff; border-radius:8px; border:1px solid #e5e7eb; overflow:hidden; max-width:600px; width:100%;">
          <!-- Otsikkoalue -->
          <tr>
            <td style="background:{urgency_color}; padding:20px 32px;">
              <p style="margin:0; color:#ffffff; font-size:12px; font-weight:600; text-transform:uppercase; letter-spacing:0.05em;">
                EU AI Act — Deadline-muistutus
              </p>
              <p style="margin:8px 0 0 0; color:#ffffff; font-size:18px; font-weight:700;">
                {urgency_text}
              </p>
            </td>
          </tr>
          <!-- Sisältö -->
          <tr>
            <td style="padding:32px;">
              <h2 style="margin:0 0 8px 0; font-size:20px; color:#111827;">{title}</h2>
              <p style="margin:0 0 16px 0; font-size:24px; font-weight:700; color:{urgency_color};">
                {date}
              </p>
              <p style="margin:0; font-size:15px; color:#4b5563; line-height:1.6;">
                Tämä on automaattinen muistutus Kuntien AI-rekisteristä.
                EU AI Act -deadline lähestyy. Varmistakaa, että organisaationne
                vaatimustenmukaisuustoimenpiteet ovat ajan tasalla.
              </p>
              {articles_section}
              <div style="margin-top:24px; padding:16px; background:#f3f4f6; border-radius:6px;">
                <p style="margin:0; font-size:13px; color:#6b7280;">
                  Hallinnoi muistutuksiasi kirjautumalla Kuntien AI-rekisteriin.
                  Tämä viesti on lähetetty automaattisesti — älä vastaa siihen suoraan.
                </p>
              </div>
            </td>
          </tr>
          <!-- Alatunniste -->
          <tr>
            <td style="padding:16px 32px; border-top:1px solid #e5e7eb; background:#f9fafb;">
              <p style="margin:0; font-size:12px; color:#9ca3af;">
                Kuntien AI-rekisteri &mdash; EU AI Act -vaatimustenmukaisuustyökalu
              </p>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


async def send_email(to: str, subject: str, body_html: str) -> bool:
    """Lähetä sähköpostiviesti SMTP:n kautta.

    Args:
        to: Vastaanottajan sähköpostiosoite.
        subject: Viestin aihe.
        body_html: HTML-muotoinen viestisisältö.

    Returns:
        True jos lähetys onnistui, False muutoin.
    """
    if not settings.smtp_enabled:
        logger.debug("Sähköpostilähetys ohitettu — smtp_enabled=False")
        return False

    if not settings.smtp_host or not settings.smtp_from:
        logger.warning("SMTP ei konfiguroitu — tarkista AIR_SMTP_HOST ja AIR_SMTP_FROM")
        return False

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.smtp_from
    msg["To"] = to
    msg.attach(MIMEText(body_html, "html", "utf-8"))

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
            server.ehlo()
            if settings.smtp_port == 587:
                server.starttls()
                server.ehlo()
            if settings.smtp_user and settings.smtp_password:
                server.login(settings.smtp_user, settings.smtp_password)
            server.sendmail(settings.smtp_from, [to], msg.as_string())
        logger.info(f"Sähköposti lähetetty: {to} — {subject}")
        return True
    except smtplib.SMTPAuthenticationError:
        logger.error("SMTP-autentikointi epäonnistui — tarkista käyttäjätunnus ja salasana")
        return False
    except smtplib.SMTPConnectError:
        logger.error(f"SMTP-yhteys epäonnistui: {settings.smtp_host}:{settings.smtp_port}")
        return False
    except TimeoutError:
        logger.error(f"SMTP-yhteys aikakatkaistiin: {settings.smtp_host}")
        return False
    except smtplib.SMTPException as exc:
        logger.error(f"SMTP-virhe: {exc}")
        return False


async def check_and_send_deadline_reminders(db: "aiosqlite.Connection") -> int:
    """Tarkista lähestyvät deadlinet ja lähetä muistutukset.

    Käy läpi EU AI Act -kiinteät virstanpylväät sekä mukautetut muistutukset.
    Lähettää sähköpostin 30/7/1 päivää ennen deadlineä (jos ei jo lähetetty).

    Args:
        db: Tietokantayhteys.

    Returns:
        Lähetettyjen sähköpostien lukumäärä.
    """
    # Vältetään syklinen import
    from ..database import notification_create, notification_exists, org_get, reminder_list
    from ..routers.calendar_router import EU_MILESTONES

    org = await org_get(db)
    if not org:
        logger.warning("Organisaatiota ei löydy — muistutuksia ei lähetetä")
        return 0

    org_id: str = org["id"]
    contact_email: str = org.get("contact_email", "")

    if not contact_email:
        logger.warning("Organisaatiolla ei ole yhteyssähköpostia — muistutuksia ei lähetetä")
        return 0

    now = datetime.now(timezone.utc)
    sent_count = 0

    # EU AI Act -kiinteät virstanpylväät
    all_deadlines: list[dict] = []
    for m in EU_MILESTONES:
        all_deadlines.append({
            "id": f"milestone_{m['date']}_{m['title'][:20].replace(' ', '_')}",
            "title": m["title"],
            "date": m["date"],
            "articles": m.get("articles", []),
            "source": "milestone",
        })

    # Mukautetut muistutukset
    reminders = await reminder_list(db, org_id)
    for r in reminders:
        if not r.get("completed"):
            all_deadlines.append({
                "id": f"reminder_{r['id']}",
                "title": r["title"],
                "date": r["due_date"],
                "articles": r.get("articles", []),
                "source": "reminder",
            })

    for deadline in all_deadlines:
        try:
            deadline_dt = datetime.strptime(deadline["date"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            continue

        # Ei lähetetä menneistä deadlineistä
        if deadline_dt < now:
            continue

        delta_days = (deadline_dt - now).days

        for window in REMINDER_WINDOWS:
            if delta_days > window:
                continue

            template_type = f"deadline_{window}d"
            reference_id = deadline["id"]

            already_sent = await notification_exists(db, org_id, template_type, reference_id)
            if already_sent:
                continue

            subject = f"EU AI Act -muistutus: {deadline['title']} — {delta_days + 1} päivää jäljellä"
            body_html = render_deadline_email(
                title=deadline["title"],
                date=deadline["date"],
                days_left=delta_days + 1,
                articles=deadline["articles"],
            )

            success = await send_email(contact_email, subject, body_html)
            if success:
                await notification_create(
                    db,
                    org_id=org_id,
                    recipient=contact_email,
                    subject=subject,
                    template_type=template_type,
                    reference_id=reference_id,
                )
                sent_count += 1
            # Kerrataan vain ensimmäinen soveltuvasta ikkunasta
            break

    logger.info(f"Deadline-muistutukset tarkistettu — lähetetty {sent_count} viestiä")
    return sent_count
