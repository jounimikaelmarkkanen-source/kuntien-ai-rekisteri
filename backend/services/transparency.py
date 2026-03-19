from __future__ import annotations

"""Läpinäkyvyyspisteytys tekoälyjärjestelmille.

Pisteytys 0-100 sen perusteella, kuinka monta kenttää on täytetty.
"""

from typing import Any

# Kentät joista pisteet lasketaan — jokainen kenttä on tasan 1/N painolla
SCORED_FIELDS: list[str] = [
    "name",
    "description",
    "purpose",
    "department",
    "risk_level",
    "data_sources",
    "transparency_info",
    "responsible_person",
    "status",
    "last_reviewed",
    "vendor",
    "impact_assessment",
    "human_oversight",
    "deployment_date",
    "legal_basis",
]


def calculate_transparency_score(entry: dict[str, Any]) -> int:
    """Laskee läpinäkyvyyspisteet 0-100.

    Pisteet perustuvat täytettyjen kenttien osuuteen SCORED_FIELDS-listasta.

    Args:
        entry: AI-järjestelmän tietue sanakirjana.

    Returns:
        Kokonaisluku 0-100.
    """
    filled = 0
    for field in SCORED_FIELDS:
        val = entry.get(field, "")
        if isinstance(val, list):
            if val:
                filled += 1
        elif isinstance(val, str) and val.strip():
            filled += 1
    return round(100 * filled / len(SCORED_FIELDS))


# Yhteensopivuus vanhojen kutsujen kanssa — säilytä _FIELDS_UNIQUE
_FIELDS_UNIQUE: dict[str, tuple[int, str]] = {
    f: (round(100 / len(SCORED_FIELDS)), f.replace("_", " ").capitalize())
    for f in SCORED_FIELDS
}


def get_transparency_breakdown(system: dict[str, Any]) -> list[dict[str, Any]]:
    """Palauttaa yksityiskohtaisen erittelyn läpinäkyvyyspisteistä.

    Returns:
        Lista sanakirjoja {field, description, points, earned, filled}.
    """
    points_each = round(100 / len(SCORED_FIELDS))
    breakdown = []
    for field in SCORED_FIELDS:
        description = field.replace("_", " ").capitalize()
        value = system.get(field)
        filled = False
        if isinstance(value, list) and value:
            filled = True
        elif isinstance(value, str) and value.strip():
            filled = True

        breakdown.append(
            {
                "field": field,
                "description": description,
                "points": points_each,
                "earned": points_each if filled else 0,
                "filled": filled,
            }
        )
    return breakdown


def transparency_label(score: int) -> str:
    """Palauttaa tekstuaalisen kuvauksen pisteistä."""
    if score >= 80:
        return "Erinomainen"
    if score >= 60:
        return "Hyvä"
    if score >= 40:
        return "Kohtalainen"
    if score >= 20:
        return "Heikko"
    return "Puutteellinen"
