from __future__ import annotations

"""Webhook-palvelu — ilmoitukset ulkoisille järjestelmille.

Tapahtumat:
- system.created, system.updated, system.deleted
- fria.created, fria.completed, fria.approved
- deadline.approaching (30/7/1 päivää ennen)

Allekirjoitus: HMAC-SHA256 X-Webhook-Signature headerissa.
"""

import hashlib
import hmac
import json
import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)

# Kaikki tuetut tapahtumat
SUPPORTED_EVENTS = {
    "system.created",
    "system.updated",
    "system.deleted",
    "fria.created",
    "fria.completed",
    "fria.approved",
    "deadline.approaching",
}


def _sign_payload(payload: bytes, secret: str) -> str:
    """Luo HMAC-SHA256 allekirjoitus payloadille."""
    return hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()


async def trigger_webhooks(
    db: Any,
    org_id: str,
    event: str,
    payload: dict[str, Any],
) -> int:
    """Lähetä webhook kaikille tapahtuman tilaajille.

    Args:
        db: Tietokantayhteys.
        org_id: Organisaation tunniste.
        event: Tapahtuman nimi (esim. "system.created").
        payload: Tapahtuman data.

    Returns:
        Onnistuneiden lähetysten lukumäärä.
    """
    from ..database import webhook_list, webhook_update_triggered  # noqa: PLC0415

    hooks = await webhook_list(db, org_id)
    if not hooks:
        return 0

    body = json.dumps({"event": event, "data": payload}, ensure_ascii=False).encode()
    sent = 0

    async with httpx.AsyncClient(timeout=10.0) as client:
        for hook in hooks:
            if not hook.get("active"):
                continue
            events: list[str] = hook.get("events", [])
            if events and event not in events:
                continue
            signature = _sign_payload(body, hook["secret"])
            try:
                resp = await client.post(
                    hook["url"],
                    content=body,
                    headers={
                        "Content-Type": "application/json",
                        "X-Webhook-Event": event,
                        "X-Webhook-Signature": signature,
                    },
                )
                success = resp.status_code < 400
                await webhook_update_triggered(db, hook["id"], success)
                if success:
                    sent += 1
                else:
                    logger.warning(
                        "Webhook %s vastasi virheellä: %d", hook["url"], resp.status_code
                    )
            except httpx.RequestError as exc:
                logger.error("Webhook %s epäonnistui: %s", hook["url"], exc)
                await webhook_update_triggered(db, hook["id"], False)

    return sent
