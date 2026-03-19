from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status

from ..auth import get_current_user, require_admin
from ..database import get_db, reminder_create, reminder_get, reminder_list, reminder_update
from ..models import MilestoneOut, ReminderCreate, ReminderOut, ReminderUpdate
from ..services.audit import log_action

router = APIRouter(prefix="/api/calendar", tags=["calendar"])

# ---------------------------------------------------------------------------
# EU AI Act -aikataulu (kiinteät virstanpylväät)
# ---------------------------------------------------------------------------

EU_MILESTONES: list[dict[str, Any]] = [
    {
        "date": "2024-08-01",
        "title": "EU AI Act voimaantulo",
        "description": "Asetus (EU) 2024/1689 tuli voimaan 1.8.2024.",
        "articles": ["Art. 1", "Art. 2"],
        "category": "voimaantulo",
    },
    {
        "date": "2025-02-02",
        "title": "Kiellettyjen käytäntöjen kielto voimaan",
        "description": "EU AI Act Art. 5 kiellettyjen tekoälykäytäntöjen soveltaminen alkoi.",
        "articles": ["Art. 5"],
        "category": "velvoite",
    },
    {
        "date": "2025-08-02",
        "title": "GPAI-säännöt ja hallintosäännöt voimaan",
        "description": "Yleistarkoitteisia tekoälymalleja koskevat säännöt (Art. 51-56) sekä hallintosäännöt.",
        "articles": ["Art. 51", "Art. 52", "Art. 53", "Art. 54", "Art. 55", "Art. 56"],
        "category": "velvoite",
    },
    {
        "date": "2026-08-02",
        "title": "Yleiset velvoitteet voimaan — KRIITTINEN PÄIVÄMÄÄRÄ",
        "description": (
            "Kaikki EU AI Act -velvoitteet tulevat voimaan. Korkean riskin järjestelmät (Annex III): "
            "vaatimustenmukaisuusarviointi (Art. 43), rekisteröinti (Art. 49), FRIA (Art. 27), "
            "riskienhallintajärjestelmä (Art. 9), tekninen dokumentaatio (Art. 11)."
        ),
        "articles": ["Art. 9", "Art. 11", "Art. 27", "Art. 43", "Art. 49"],
        "category": "kriittinen",
    },
    {
        "date": "2026-08-02",
        "title": "FRIA pakollinen julkishallinnossa",
        "description": (
            "Perusoikeusvaikutusten arviointi (Art. 27) pakollinen julkishallinnon "
            "korkean riskin tekoälyjärjestelmille. Traficom valvoo (markkinavalvontaviranomainen)."
        ),
        "articles": ["Art. 27"],
        "category": "kriittinen",
    },
    {
        "date": "2026-08-02",
        "title": "EU-tietokantaan rekisteröinti (Art. 49)",
        "description": (
            "Korkean riskin tekoälyjärjestelmät rekisteröitävä EU:n julkiseen tietokantaan "
            "ennen käyttöönottoa."
        ),
        "articles": ["Art. 49"],
        "category": "velvoite",
    },
    {
        "date": "2027-08-02",
        "title": "Annex I -tuotteiden siirtymäaika päättyy",
        "description": "Olemassa olevien korkean riskin tekoälyjärjestelmien (Annex I) vaatimustenmukaisuuden siirtymäaika.",
        "articles": ["Art. 111"],
        "category": "siirtymaika",
    },
    {
        "date": "2030-08-02",
        "title": "Julkisen vallan järjestelmien siirtymäaika",
        "description": "Julkisen vallan käyttämien käyttöönotettujen järjestelmien pidennetty siirtymäaika.",
        "articles": ["Art. 111(3)"],
        "category": "siirtymaika",
    },
]


def _is_past(date_str: str) -> bool:
    try:
        d = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        return d < datetime.now(timezone.utc)
    except ValueError:
        return False


@router.get("/milestones", response_model=list[MilestoneOut])
async def get_milestones(
    _: dict[str, Any] = Depends(get_current_user),
) -> list[MilestoneOut]:
    """Hae EU AI Act -aikataulu (kiinteät virstanpylväät)."""
    return [
        MilestoneOut(
            date=m["date"],
            title=m["title"],
            description=m["description"],
            articles=m["articles"],
            category=m["category"],
            is_past=_is_past(m["date"]),
        )
        for m in EU_MILESTONES
    ]


@router.get("/reminders", response_model=list[ReminderOut])
async def list_reminders(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> list[ReminderOut]:
    """Hae organisaation mukautetut muistutukset."""
    async with get_db() as db:
        reminders = await reminder_list(db, org_id=current_user["org_id"])
    return [
        ReminderOut(
            id=r["id"],
            org_id=r["org_id"],
            title=r["title"],
            description=r.get("description", ""),
            due_date=r["due_date"],
            articles=r.get("articles", []),
            completed=bool(r.get("completed", 0)),
            created_at=r["created_at"],
        )
        for r in reminders
    ]


@router.post("/reminders", response_model=ReminderOut, status_code=201)
async def create_reminder(
    data: ReminderCreate,
    request: Request,
    current_user: dict[str, Any] = Depends(require_admin),
) -> ReminderOut:
    """Lisää uusi muistutus (vain admin)."""
    async with get_db() as db:
        reminder = await reminder_create(db, org_id=current_user["org_id"], data=data.model_dump())
        await log_action(
            db,
            org_id=current_user["org_id"],
            user_id=current_user["sub"],
            username=current_user["username"],
            entity_type="reminder",
            entity_id=reminder["id"],
            action="create",
            changes={"title": data.title, "due_date": data.due_date},
            ip_address=request.client.host if request.client else "",
        )
    return ReminderOut(
        id=reminder["id"],
        org_id=reminder["org_id"],
        title=reminder["title"],
        description=reminder.get("description", ""),
        due_date=reminder["due_date"],
        articles=reminder.get("articles", []),
        completed=bool(reminder.get("completed", 0)),
        created_at=reminder["created_at"],
    )


@router.put("/reminders/{reminder_id}", response_model=ReminderOut)
async def update_reminder(
    reminder_id: str,
    data: ReminderUpdate,
    request: Request,
    current_user: dict[str, Any] = Depends(require_admin),
) -> ReminderOut:
    """Päivitä tai merkitse muistutus tehdyksi (vain admin)."""
    async with get_db() as db:
        existing = await reminder_get(db, reminder_id)
        if not existing:
            raise HTTPException(status_code=404, detail="Muistutusta ei löydy")
        if existing["org_id"] != current_user["org_id"]:
            raise HTTPException(status_code=403, detail="Ei käyttöoikeutta")
        updates = {k: v for k, v in data.model_dump().items() if v is not None}
        reminder = await reminder_update(db, reminder_id, updates)
        if not reminder:
            raise HTTPException(status_code=404, detail="Muistutusta ei löydy")
        change_keys = list(updates.keys())
        await log_action(
            db,
            org_id=current_user["org_id"],
            user_id=current_user["sub"],
            username=current_user["username"],
            entity_type="reminder",
            entity_id=reminder_id,
            action="update",
            changes={"updated_fields": change_keys},
            ip_address=request.client.host if request.client else "",
        )
    return ReminderOut(
        id=reminder["id"],
        org_id=reminder["org_id"],
        title=reminder["title"],
        description=reminder.get("description", ""),
        due_date=reminder["due_date"],
        articles=reminder.get("articles", []),
        completed=bool(reminder.get("completed", 0)),
        created_at=reminder["created_at"],
    )
