from __future__ import annotations

"""Raportointi- ja analytiikkareititin — EU AI Act -vaatimustenmukaisuusraportit."""

from datetime import date, datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends

from ..auth import get_current_user
from ..database import (
    fria_list,
    get_db,
    system_list,
)

router = APIRouter(prefix="/api/reports", tags=["reports"])


def _days_until(date_str: str) -> int:
    """Laskee päivien lukumäärän annettuun päivämäärään."""
    try:
        target = date.fromisoformat(date_str[:10])
        today = date.today()
        return (target - today).days
    except (ValueError, TypeError):
        return 9999


# Laki-/sääntelyaikataulun kiinteät takarajat
_FIXED_DEADLINES = [
    {
        "title": "EU AI Act — yleiset velvoitteet",
        "date": "2026-08-02",
        "articles": ["Art. 6", "Art. 27", "Art. 49"],
        "category": "regulatory",
    },
    {
        "title": "FRIA-arvioinnit pakollisia korkean riskin järjestelmille",
        "date": "2026-08-02",
        "articles": ["Art. 27"],
        "category": "fria",
    },
    {
        "title": "Algoritmirekisteri julkaistava (Art. 49)",
        "date": "2026-08-02",
        "articles": ["Art. 49"],
        "category": "registry",
    },
]


def _compute_compliance_score(
    high_risk_count: int,
    high_risk_with_fria: int,
    transparency_avg: float,
    total_systems: int,
    approved_fria_count: int,
    total_fria_count: int,
) -> int:
    """Laskee kokonaisvaatimustenmukaisuuspisteet (0-100).

    Painotus:
    - FRIA-kattavuus korkean riskin järjestelmille: 50 p (kriittisin, deadline 2.8.2026)
    - Hyväksyttyjen FRIA-arviointien osuus: 20 p
    - Läpinäkyvyyspisteiden keskiarvo: 20 p
    - Rekisterin kattavuus: 10 p
    """
    score = 0.0

    # FRIA-kattavuus (50 p) — painotetaan eniten koska deadline lähestyy
    if high_risk_count > 0:
        coverage = high_risk_with_fria / high_risk_count
        score += coverage * 50.0
    else:
        score += 50.0  # Ei korkean riskin järjestelmiä = täydet pisteet

    # Hyväksyttyjen FRIA-arviointien osuus (20 p)
    if total_fria_count > 0:
        approved_ratio = approved_fria_count / total_fria_count
        score += approved_ratio * 20.0
    elif total_systems == 0:
        score += 20.0  # Ei järjestelmiä = täydet pisteet

    # Läpinäkyvyyspisteet (20 p) — transparency_avg on 0–10
    score += min(transparency_avg / 10.0, 1.0) * 20.0

    # Rekisterin kattavuus (10 p) — onko järjestelmiä rekisterissä
    if total_systems > 0:
        score += 10.0

    return round(score)


@router.get("/compliance-summary")
async def compliance_summary(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Kokonaisvaltainen vaatimustenmukaisuusraportti.

    Palauttaa organisaation EU AI Act -vaatimustenmukaisuuden tilan,
    puutteet ja lähestyvät takarajat.
    """
    org_id = current_user["org_id"]

    async with get_db() as db:
        systems = await system_list(db, org_id)
        fria_assessments = await fria_list(db, org_id)

    # Laskenta
    total_systems = len(systems)
    by_risk: dict[str, int] = {}
    by_status: dict[str, int] = {}
    transparency_scores: list[int] = []

    for s in systems:
        rl = s.get("risk_level", "minimal")
        st = s.get("status", "active")
        by_risk[rl] = by_risk.get(rl, 0) + 1
        by_status[st] = by_status.get(st, 0) + 1
        ts = s.get("transparency_score", 0)
        if isinstance(ts, int):
            transparency_scores.append(ts)

    transparency_avg = (
        round(sum(transparency_scores) / len(transparency_scores), 1)
        if transparency_scores
        else 0.0
    )

    # FRIA-kattavuus korkean riskin aktiivisille järjestelmille
    high_risk_active = [
        s for s in systems if s.get("risk_level") == "high" and s.get("status") == "active"
    ]
    high_risk_ids = {s["id"] for s in high_risk_active}
    approved_fria_ids = {
        f["system_id"]
        for f in fria_assessments
        if f.get("status") == "approved" and f.get("system_id")
    }
    high_risk_with_approved_fria = len(high_risk_ids & approved_fria_ids)

    fria_approved_count = sum(1 for f in fria_assessments if f.get("status") == "approved")
    total_fria = len(fria_assessments)

    fria_coverage_pct = (
        round(high_risk_with_approved_fria / len(high_risk_active) * 100)
        if high_risk_active
        else 100
    )

    # Compliance score
    compliance_score = _compute_compliance_score(
        high_risk_count=len(high_risk_active),
        high_risk_with_fria=high_risk_with_approved_fria,
        transparency_avg=transparency_avg,
        total_systems=total_systems,
        approved_fria_count=fria_approved_count,
        total_fria_count=total_fria,
    )

    # Puutteet
    gaps: list[str] = []
    missing_fria = len(high_risk_active) - high_risk_with_approved_fria
    if missing_fria > 0:
        gaps.append(
            f"{missing_fria} korkean riskin järjestelmällä puuttuu hyväksytty FRIA-arviointi"
        )
    if transparency_avg < 5:
        gaps.append(
            f"Läpinäkyvyyspisteiden keskiarvo matala ({transparency_avg}/10) — täytä järjestelmien tiedot"
        )
    draft_fria = sum(1 for f in fria_assessments if f.get("status") == "draft")
    if draft_fria > 0:
        gaps.append(f"{draft_fria} FRIA-arviointia on vielä luonnoksena — viimeistele ne")

    # Lähestyvät takarajat (seuraavat 3)
    upcoming: list[dict[str, Any]] = []
    for dl in _FIXED_DEADLINES:
        days = _days_until(dl["date"])
        if days >= 0:
            upcoming.append({**dl, "days_remaining": days})
    upcoming.sort(key=lambda x: x["days_remaining"])
    upcoming = upcoming[:3]

    return {
        "total_systems": total_systems,
        "by_risk": by_risk,
        "by_status": by_status,
        "fria_coverage": fria_coverage_pct,
        "transparency_avg": transparency_avg,
        "compliance_score": compliance_score,
        "gaps": gaps,
        "upcoming_deadlines": upcoming,
        "fria_approved": fria_approved_count,
        "fria_total": total_fria,
        "high_risk_active": len(high_risk_active),
    }


@router.get("/fria-trends")
async def fria_trends(
    months: int = 6,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """FRIA-pisteiden kehitys ajassa.

    Returns:
        monthly_data: kuukausittaiset tiedot
        trend: "improving" | "stable" | "declining"
    """
    org_id = current_user["org_id"]
    months = max(1, min(months, 24))

    async with get_db() as db:
        fria_assessments = await fria_list(db, org_id)

    # Rakenna kuukausidata
    today = date.today()
    monthly: dict[str, list[float]] = {}

    for i in range(months - 1, -1, -1):
        # Kuukausi taaksepäin
        target = today.replace(day=1) - timedelta(days=i * 28)
        key = target.strftime("%Y-%m")
        monthly[key] = []

    for f in fria_assessments:
        try:
            d = f.get("assessment_date", "")[:7]  # "YYYY-MM"
            if d in monthly and f.get("overall_score") is not None:
                monthly[d].append(float(f["overall_score"]))
        except (ValueError, TypeError):
            continue

    monthly_data = []
    for month_key in sorted(monthly.keys()):
        scores = monthly[month_key]
        monthly_data.append(
            {
                "month": month_key,
                "count": len(scores),
                "avg_score": round(sum(scores) / len(scores), 2) if scores else 0.0,
                "max_score": max(scores) if scores else 0.0,
                "min_score": min(scores) if scores else 0.0,
            }
        )

    # Trendi — vertaa ensimmäistä ja viimeistä kolmannesta
    non_empty = [m for m in monthly_data if m["count"] > 0]
    trend = "stable"
    if len(non_empty) >= 3:
        first_avg = sum(m["avg_score"] for m in non_empty[: len(non_empty) // 3]) / max(
            len(non_empty) // 3, 1
        )
        last_avg = sum(m["avg_score"] for m in non_empty[-(len(non_empty) // 3) :]) / max(
            len(non_empty) // 3, 1
        )
        if last_avg > first_avg + 0.3:
            trend = "improving"
        elif last_avg < first_avg - 0.3:
            trend = "declining"

    return {"monthly_data": monthly_data, "trend": trend}


@router.get("/risk-heatmap")
async def risk_heatmap(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Osastokohtainen riskikartta.

    Returns:
        departments: lista osastojen riskiprofiileista
    """
    org_id = current_user["org_id"]

    async with get_db() as db:
        systems = await system_list(db, org_id)
        fria_assessments = await fria_list(db, org_id)

    approved_fria_ids = {
        f["system_id"]
        for f in fria_assessments
        if f.get("status") == "approved" and f.get("system_id")
    }

    # Ryhmittele osaston mukaan
    dept_map: dict[str, dict[str, Any]] = {}
    for s in systems:
        dept = s.get("department") or "Ei osastoa"
        if dept not in dept_map:
            dept_map[dept] = {
                "name": dept,
                "systems": 0,
                "high_risk": 0,
                "limited_risk": 0,
                "minimal_risk": 0,
                "prohibited": 0,
                "active": 0,
                "fria_covered": 0,
                "transparency_scores": [],
            }
        d = dept_map[dept]
        d["systems"] += 1
        rl = s.get("risk_level", "minimal")
        d[f"{rl}_risk" if rl != "prohibited" else "prohibited"] += (
            1 if rl == "prohibited" else d.get(f"{rl}_risk", 0) + 1 - d.get(f"{rl}_risk", 0)
        )
        if rl == "high":
            d["high_risk"] += 1
        elif rl == "limited":
            d["limited_risk"] += 1
        elif rl == "minimal":
            d["minimal_risk"] += 1
        elif rl == "prohibited":
            d["prohibited"] += 1
        if s.get("status") == "active":
            d["active"] += 1
        if s["id"] in approved_fria_ids:
            d["fria_covered"] += 1
        ts = s.get("transparency_score", 0)
        if isinstance(ts, (int, float)):
            d["transparency_scores"].append(float(ts))

    departments = []
    for dept_data in dept_map.values():
        scores = dept_data.pop("transparency_scores")
        avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0
        departments.append({**dept_data, "avg_transparency": avg_score})

    departments.sort(key=lambda x: (-x["high_risk"], -x["systems"]))

    return {"departments": departments}
