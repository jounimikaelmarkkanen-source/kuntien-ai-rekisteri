from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends

from ..auth import get_current_user
from ..database import (
    fria_count,
    get_db,
    system_avg_transparency,
    system_count_by_risk,
    system_count_by_status,
    system_count_high_risk_without_fria,
    system_list,
)
from ..models import DashboardStats, MilestoneOut
from .calendar_router import EU_MILESTONES, _is_past

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def _upcoming_milestones(limit: int = 3) -> list[MilestoneOut]:
    """Palauttaa seuraavat tulevat virstanpylväät."""
    now = datetime.now(timezone.utc)
    upcoming = []
    for m in EU_MILESTONES:
        try:
            d = datetime.strptime(m["date"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
            if d >= now:
                upcoming.append(
                    MilestoneOut(
                        date=m["date"],
                        title=m["title"],
                        description=m["description"],
                        articles=m["articles"],
                        category=m["category"],
                        is_past=False,
                    )
                )
        except ValueError:
            continue
    upcoming.sort(key=lambda x: x.date)
    return upcoming[:limit]


@router.get("", response_model=DashboardStats)
async def get_dashboard(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> DashboardStats:
    """Hae koontinäytön yhteenvetotilastot."""
    org_id = current_user["org_id"]

    async with get_db() as db:
        by_risk = await system_count_by_risk(db, org_id)
        by_status = await system_count_by_status(db, org_id)
        fria_counts = await fria_count(db)
        transparency_avg = await system_avg_transparency(db, org_id)
        high_risk_no_fria = await system_count_high_risk_without_fria(db, org_id)

    total = sum(by_status.values())
    fria_total = sum(fria_counts.values())
    fria_completed = fria_counts.get("completed", 0) + fria_counts.get("approved", 0)
    # "pending approval" tarkoittaa completed-tilassa olevia (ei vielä hyväksyttyjä)
    fria_pending = fria_counts.get("completed", 0)

    # Onboarding-opastus uusille kunnille
    getting_started = None
    if total == 0:
        getting_started = [
            {"id": "prescreen", "title": "Tee esitarkistus", "description": "Selvitä tarvitseeko organisaatiosi FRIA-arviointia", "path": "/prescreen"},
            {"id": "register", "title": "Rekisteröi AI-järjestelmät", "description": "Lisää organisaatiosi tekoälyjärjestelmät rekisteriin", "path": "/systems/new"},
            {"id": "fria", "title": "Tee FRIA-arviointi", "description": "Arvioi korkean riskin järjestelmien perusoikeusvaikutukset", "path": "/fria/new"},
        ]
    elif fria_total == 0 and by_risk.get("high", 0) > 0:
        getting_started = [
            {"id": "fria", "title": "Tee FRIA-arviointi", "description": "Sinulla on korkean riskin järjestelmiä ilman FRIA-arviointia", "path": "/fria/new"},
        ]

    return DashboardStats(
        total_systems=total,
        by_risk_level={
            "prohibited": by_risk.get("prohibited", 0),
            "high": by_risk.get("high", 0),
            "limited": by_risk.get("limited", 0),
            "minimal": by_risk.get("minimal", 0),
        },
        by_status={
            "active": by_status.get("active", 0),
            "planned": by_status.get("planned", 0),
            "retired": by_status.get("retired", 0),
        },
        fria_total=fria_total,
        fria_completed=fria_completed,
        fria_pending_approval=fria_pending,
        upcoming_milestones=_upcoming_milestones(3),
        transparency_avg=transparency_avg,
        high_risk_without_fria=high_risk_no_fria,
        getting_started=getting_started,
    )
