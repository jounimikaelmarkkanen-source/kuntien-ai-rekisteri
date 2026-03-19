from __future__ import annotations

"""Muutoshistoria (audit trail) -palvelu.

Kirjaa kaikki merkittävät toimenpiteet tietokantaan.
Noudattaa EU AI Act Art. 12 ja Art. 17 vaatimuksia lokikirjanpidosta.
"""

import json
import logging
from typing import Any

import aiosqlite

from ..database import new_id, now_iso, row_to_dict

logger = logging.getLogger(__name__)


async def log_action(
    db: aiosqlite.Connection,
    org_id: str,
    user_id: str,
    username: str,
    entity_type: str,
    entity_id: str,
    action: str,
    changes: dict[str, Any] | None = None,
    ip_address: str = "",
) -> None:
    """Kirjaa toimenpiteen muutoshistoriaan.

    Args:
        db: Tietokantayhteys.
        org_id: Organisaation tunniste.
        user_id: Toimenpiteen suorittajan tunniste.
        username: Toimenpiteen suorittajan käyttäjätunnus.
        entity_type: Kohteen tyyppi: 'system', 'fria', 'reminder', 'user', 'settings'.
        entity_id: Kohteen tunniste.
        action: Toimenpide: 'create', 'update', 'delete', 'approve', 'login'.
        changes: Muutosdata (valinnainen) — tallennetaan JSON-muodossa.
        ip_address: Pyyntöä lähettävän asiakkaan IP-osoite (valinnainen).
    """
    try:
        await db.execute(
            """INSERT INTO audit_log
               (id, org_id, user_id, username, entity_type, entity_id,
                action, changes, ip_address, timestamp)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                new_id(),
                org_id,
                user_id,
                username,
                entity_type,
                entity_id,
                action,
                json.dumps(changes or {}),
                ip_address,
                now_iso(),
            ),
        )
        await db.commit()
    except Exception as exc:
        # Lokikirjaus ei saa kaataa varsinaista toimenpidettä
        logger.error(f"audit_log: kirjaus epäonnistui: {exc}")


async def audit_list(
    db: aiosqlite.Connection,
    org_id: str,
    entity_type: str | None = None,
    entity_id: str | None = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Hae muutoshistoriarivit organisaatiolle.

    Args:
        db: Tietokantayhteys.
        org_id: Organisaation tunniste.
        entity_type: Suodatin kohteen tyypille (valinnainen).
        entity_id: Suodatin kohteen tunnisteelle (valinnainen).
        limit: Maksimimäärä palautettavia rivejä.

    Returns:
        Lista muutoshistoriariveistä, uusimmat ensin.
    """
    query = "SELECT * FROM audit_log WHERE org_id=?"
    params: list[Any] = [org_id]

    if entity_type:
        query += " AND entity_type=?"
        params.append(entity_type)

    if entity_id:
        query += " AND entity_id=?"
        params.append(entity_id)

    query += " ORDER BY timestamp DESC LIMIT ?"
    params.append(limit)

    async with db.execute(query, params) as cur:
        rows = await cur.fetchall()

    result = []
    for row in rows:
        rec = row_to_dict(row)
        # Parsi changes JSON:sta takaisin sanakirjaksi
        if isinstance(rec.get("changes"), str):
            try:
                rec["changes"] = json.loads(rec["changes"])
            except (json.JSONDecodeError, TypeError):
                rec["changes"] = {}
        result.append(rec)

    return result
