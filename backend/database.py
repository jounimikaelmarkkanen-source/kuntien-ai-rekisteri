from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import aiosqlite

from .config import settings

# Tietokannan polku
DB_PATH = settings.db_path

SCHEMA = """
CREATE TABLE IF NOT EXISTS organizations (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    municipality TEXT NOT NULL,
    contact_email TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ai_systems (
    id TEXT PRIMARY KEY,
    org_id TEXT NOT NULL REFERENCES organizations(id),
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    purpose TEXT NOT NULL,
    department TEXT NOT NULL,
    risk_level TEXT NOT NULL CHECK(risk_level IN ('prohibited','high','limited','minimal')),
    status TEXT NOT NULL CHECK(status IN ('active','planned','retired')),
    data_sources TEXT DEFAULT '[]',
    transparency_info TEXT DEFAULT '',
    responsible_person TEXT DEFAULT '',
    vendor TEXT DEFAULT '',
    human_oversight TEXT DEFAULT '',
    deployment_date TEXT DEFAULT '',
    last_reviewed TEXT DEFAULT '',
    legal_basis TEXT DEFAULT '',
    impact_assessment TEXT DEFAULT '',
    annex_iii_category TEXT DEFAULT '',
    transparency_score INTEGER DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fria_assessments (
    id TEXT PRIMARY KEY,
    system_id TEXT REFERENCES ai_systems(id),
    system_name TEXT NOT NULL,
    system_description TEXT NOT NULL,
    assessor TEXT DEFAULT '',
    assessment_date TEXT NOT NULL,
    assessment_type TEXT DEFAULT 'manual',
    overall_score REAL DEFAULT 0.0,
    overall_risk_level TEXT DEFAULT 'acceptable',
    categories TEXT NOT NULL DEFAULT '{}',
    answers TEXT NOT NULL DEFAULT '{}',
    recommendations TEXT DEFAULT '[]',
    status TEXT DEFAULT 'draft' CHECK(status IN ('draft','completed','approved')),
    pdf_path TEXT DEFAULT '',
    dpia_reference TEXT DEFAULT '',
    dpia_date TEXT DEFAULT '',
    dpia_covers TEXT DEFAULT '[]',
    mitigations TEXT DEFAULT '[]',
    version INTEGER DEFAULT 1,
    previous_version_id TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS calendar_reminders (
    id TEXT PRIMARY KEY,
    org_id TEXT NOT NULL REFERENCES organizations(id),
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    due_date TEXT NOT NULL,
    articles TEXT DEFAULT '[]',
    completed INTEGER DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    org_id TEXT NOT NULL REFERENCES organizations(id),
    username TEXT UNIQUE NOT NULL,
    email TEXT DEFAULT '',
    hashed_password TEXT NOT NULL,
    role TEXT DEFAULT 'user' CHECK(role IN ('admin','user')),
    active INTEGER DEFAULT 1,
    created_at TEXT NOT NULL
);
"""

# Migraatiot — lisätään uudet sarakkeet vanhoihin tietokantoihin
MIGRATIONS = [
    # Migraatio 1: DPIA- ja lieventämiskentät
    "ALTER TABLE fria_assessments ADD COLUMN dpia_reference TEXT DEFAULT ''",
    "ALTER TABLE fria_assessments ADD COLUMN dpia_date TEXT DEFAULT ''",
    "ALTER TABLE fria_assessments ADD COLUMN dpia_covers TEXT DEFAULT '[]'",
    "ALTER TABLE fria_assessments ADD COLUMN mitigations TEXT DEFAULT '[]'",
    "ALTER TABLE fria_assessments ADD COLUMN version INTEGER DEFAULT 1",
    "ALTER TABLE fria_assessments ADD COLUMN previous_version_id TEXT DEFAULT ''",
    # Migraatio 2: Sähköposti-ilmoitusten seurantataulukko
    """CREATE TABLE IF NOT EXISTS email_notifications (
        id TEXT PRIMARY KEY,
        org_id TEXT NOT NULL,
        recipient TEXT NOT NULL,
        subject TEXT NOT NULL,
        template_type TEXT NOT NULL,
        reference_id TEXT DEFAULT '',
        sent_at TEXT NOT NULL,
        status TEXT DEFAULT 'sent'
    )""",
    # Migraatio 3: Liitetiedostot
    """CREATE TABLE IF NOT EXISTS attachments (
        id TEXT PRIMARY KEY,
        org_id TEXT NOT NULL,
        entity_type TEXT NOT NULL,
        entity_id TEXT NOT NULL,
        filename TEXT NOT NULL,
        original_filename TEXT NOT NULL,
        mime_type TEXT NOT NULL,
        size INTEGER NOT NULL,
        uploaded_by TEXT NOT NULL,
        uploaded_at TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_attachments_entity ON attachments(entity_type, entity_id)",
    # Migraatio 4: Muutoshistoria (audit trail)
    """CREATE TABLE IF NOT EXISTS audit_log (
        id TEXT PRIMARY KEY,
        org_id TEXT NOT NULL,
        user_id TEXT NOT NULL,
        username TEXT NOT NULL,
        entity_type TEXT NOT NULL,
        entity_id TEXT NOT NULL,
        action TEXT NOT NULL,
        changes TEXT DEFAULT '{}',
        ip_address TEXT DEFAULT '',
        timestamp TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_audit_org ON audit_log(org_id)",
    "CREATE INDEX IF NOT EXISTS idx_audit_entity ON audit_log(entity_type, entity_id)",
    "CREATE INDEX IF NOT EXISTS idx_audit_time ON audit_log(timestamp)",
    # Migraatio 5: API-avaimet
    """CREATE TABLE IF NOT EXISTS api_keys (
        id TEXT PRIMARY KEY,
        org_id TEXT NOT NULL,
        name TEXT NOT NULL,
        key_hash TEXT NOT NULL,
        key_prefix TEXT NOT NULL,
        scopes TEXT DEFAULT '[]',
        created_by TEXT NOT NULL,
        created_at TEXT NOT NULL,
        last_used_at TEXT DEFAULT '',
        active INTEGER DEFAULT 1
    )""",
    "CREATE INDEX IF NOT EXISTS idx_api_keys_org ON api_keys(org_id)",
    "CREATE INDEX IF NOT EXISTS idx_api_keys_hash ON api_keys(key_hash)",
    # Migraatio 6: Webhookit
    """CREATE TABLE IF NOT EXISTS webhooks (
        id TEXT PRIMARY KEY,
        org_id TEXT NOT NULL,
        url TEXT NOT NULL,
        events TEXT DEFAULT '[]',
        secret TEXT NOT NULL,
        active INTEGER DEFAULT 1,
        created_at TEXT NOT NULL,
        last_triggered_at TEXT DEFAULT '',
        failure_count INTEGER DEFAULT 0
    )""",
    "CREATE INDEX IF NOT EXISTS idx_webhooks_org ON webhooks(org_id)",
    # Migraatio 7: Selkokielinen tiivistelmä ja yhteystieto ai_systems-tauluun
    "ALTER TABLE ai_systems ADD COLUMN plain_summary TEXT DEFAULT ''",
    "ALTER TABLE ai_systems ADD COLUMN contact_email TEXT DEFAULT ''",
    # Migraatio 8: Kuntalaisten palaute
    """CREATE TABLE IF NOT EXISTS citizen_feedback (
        id TEXT PRIMARY KEY,
        system_id TEXT NOT NULL,
        feedback_type TEXT NOT NULL CHECK(feedback_type IN ('question','concern','suggestion','complaint')),
        message TEXT NOT NULL,
        contact_email TEXT DEFAULT '',
        status TEXT DEFAULT 'new' CHECK(status IN ('new','read','responded','closed')),
        admin_response TEXT DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_feedback_system ON citizen_feedback(system_id)",
    "CREATE INDEX IF NOT EXISTS idx_feedback_status ON citizen_feedback(status)",
    # Migraatio 9: Art. 27(1)(b-c) kentät — käyttötiheys, kohderyhmät, maantieteellinen laajuus
    "ALTER TABLE ai_systems ADD COLUMN usage_frequency TEXT DEFAULT ''",
    "ALTER TABLE ai_systems ADD COLUMN usage_volume TEXT DEFAULT ''",
    "ALTER TABLE ai_systems ADD COLUMN affected_groups TEXT DEFAULT '[]'",
    "ALTER TABLE ai_systems ADD COLUMN geographic_scope TEXT DEFAULT ''",
    # Migraatio 10: Salasananvaihdon pakotus ensimmäisellä kirjautumisella
    "ALTER TABLE users ADD COLUMN must_change_password INTEGER DEFAULT 0",
]


def now_iso() -> str:
    """Palauttaa nykyhetken ISO 8601 -muodossa (UTC)."""
    return datetime.now(timezone.utc).isoformat()


def new_id() -> str:
    """Generoi UUID4 ilman tavuviivoja."""
    return str(uuid.uuid4())


from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

@asynccontextmanager
async def get_db() -> AsyncGenerator[aiosqlite.Connection, None]:
    """Palauttaa tietokantayhteyden kontekstinhallintana."""
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")
    try:
        yield db
    finally:
        await db.close()


async def _run_migrations(db: aiosqlite.Connection) -> None:
    """Ajaa migraatiot jotka eivät vielä ole ajettuja.

    Jokainen migraatio yritetään erikseen — jos sarake on jo olemassa,
    SQLite heittää OperationalError joka sivuutetaan hiljaa.
    """
    for sql in MIGRATIONS:
        try:
            await db.execute(sql)
            await db.commit()
        except Exception:
            # Sarake on jo olemassa tai muu virheetön tilanne
            pass


async def init_db() -> None:
    """Luo skeema ja aja migraatiot."""
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript(SCHEMA)
        await db.commit()
        await _run_migrations(db)


def row_to_dict(row: aiosqlite.Row) -> dict[str, Any]:
    """Muuntaa SQLite-rivin sanakirjaksi."""
    return dict(row)


def parse_json_fields(record: dict[str, Any], fields: list[str]) -> dict[str, Any]:
    """Parsi JSON-merkkijonot listaksi/sanakirjaksi tietueen kentissä."""
    for field in fields:
        if field in record and isinstance(record[field], str):
            try:
                record[field] = json.loads(record[field])
            except (json.JSONDecodeError, TypeError):
                record[field] = [] if field not in ("categories", "answers") else {}
    return record


# ---------------------------------------------------------------------------
# Organization CRUD
# ---------------------------------------------------------------------------


async def org_get_or_create(db: aiosqlite.Connection, name: str, municipality: str) -> str:
    """Palauttaa olemassa olevan tai luo uuden organisaation, palauttaa id:n."""
    async with db.execute("SELECT id FROM organizations LIMIT 1") as cur:
        row = await cur.fetchone()
    if row:
        return row["id"]
    org_id = new_id()
    await db.execute(
        "INSERT INTO organizations (id, name, municipality, contact_email, created_at) VALUES (?,?,?,?,?)",
        (org_id, name, municipality, "", now_iso()),
    )
    await db.commit()
    return org_id


async def org_get(db: aiosqlite.Connection) -> dict[str, Any] | None:
    async with db.execute("SELECT * FROM organizations LIMIT 1") as cur:
        row = await cur.fetchone()
    return row_to_dict(row) if row else None


# ---------------------------------------------------------------------------
# User CRUD
# ---------------------------------------------------------------------------


async def user_create(
    db: aiosqlite.Connection,
    org_id: str,
    username: str,
    email: str,
    hashed_password: str,
    role: str = "user",
    must_change_password: bool = False,
) -> dict[str, Any]:
    uid = new_id()
    ts = now_iso()
    await db.execute(
        "INSERT INTO users (id,org_id,username,email,hashed_password,role,active,must_change_password,created_at) VALUES (?,?,?,?,?,?,1,?,?)",
        (uid, org_id, username, email, hashed_password, role, 1 if must_change_password else 0, ts),
    )
    await db.commit()
    return {
        "id": uid,
        "org_id": org_id,
        "username": username,
        "email": email,
        "role": role,
        "active": True,
        "must_change_password": must_change_password,
        "created_at": ts,
    }


async def user_get_by_username(db: aiosqlite.Connection, username: str) -> dict[str, Any] | None:
    async with db.execute("SELECT * FROM users WHERE username=?", (username,)) as cur:
        row = await cur.fetchone()
    return row_to_dict(row) if row else None


async def user_get_by_id(db: aiosqlite.Connection, uid: str) -> dict[str, Any] | None:
    async with db.execute("SELECT * FROM users WHERE id=?", (uid,)) as cur:
        row = await cur.fetchone()
    return row_to_dict(row) if row else None


async def user_list(db: aiosqlite.Connection) -> list[dict[str, Any]]:
    async with db.execute("SELECT * FROM users ORDER BY created_at DESC") as cur:
        rows = await cur.fetchall()
    return [row_to_dict(r) for r in rows]


async def user_exists(db: aiosqlite.Connection) -> bool:
    async with db.execute("SELECT COUNT(*) as c FROM users") as cur:
        row = await cur.fetchone()
    return row["c"] > 0 if row else False


# ---------------------------------------------------------------------------
# AI Systems CRUD
# ---------------------------------------------------------------------------


async def system_create(db: aiosqlite.Connection, org_id: str, data: dict[str, Any]) -> dict[str, Any]:
    sid = new_id()
    ts = now_iso()
    await db.execute(
        """INSERT INTO ai_systems
        (id,org_id,name,description,purpose,department,risk_level,status,
         data_sources,transparency_info,responsible_person,vendor,human_oversight,
         deployment_date,last_reviewed,legal_basis,impact_assessment,annex_iii_category,
         transparency_score,plain_summary,contact_email,
         usage_frequency,usage_volume,affected_groups,geographic_scope,
         created_at,updated_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            sid, org_id,
            data["name"], data["description"], data["purpose"], data["department"],
            data.get("risk_level", "minimal"), data.get("status", "planned"),
            json.dumps(data.get("data_sources", [])),
            data.get("transparency_info", ""), data.get("responsible_person", ""),
            data.get("vendor", ""), data.get("human_oversight", ""),
            data.get("deployment_date", ""), data.get("last_reviewed", ""),
            data.get("legal_basis", ""), data.get("impact_assessment", ""),
            data.get("annex_iii_category", ""),
            data.get("transparency_score", 0),
            data.get("plain_summary", ""),
            data.get("contact_email", ""),
            data.get("usage_frequency", ""),
            data.get("usage_volume", ""),
            json.dumps(data.get("affected_groups", [])),
            data.get("geographic_scope", ""),
            ts, ts,
        ),
    )
    await db.commit()
    return await system_get(db, sid)  # type: ignore[return-value]


async def system_get(db: aiosqlite.Connection, sid: str) -> dict[str, Any] | None:
    async with db.execute("SELECT * FROM ai_systems WHERE id=?", (sid,)) as cur:
        row = await cur.fetchone()
    if not row:
        return None
    rec = row_to_dict(row)
    return parse_json_fields(rec, ["data_sources"])


async def system_list(
    db: aiosqlite.Connection,
    org_id: str,
    risk_level: str | None = None,
    status: str | None = None,
    department: str | None = None,
) -> list[dict[str, Any]]:
    query = "SELECT * FROM ai_systems WHERE org_id=?"
    params: list[Any] = [org_id]
    if risk_level:
        query += " AND risk_level=?"
        params.append(risk_level)
    if status:
        query += " AND status=?"
        params.append(status)
    if department:
        query += " AND department LIKE ?"
        params.append(f"%{department}%")
    query += " ORDER BY created_at DESC"
    async with db.execute(query, params) as cur:
        rows = await cur.fetchall()
    return [parse_json_fields(row_to_dict(r), ["data_sources"]) for r in rows]


async def system_update(
    db: aiosqlite.Connection, sid: str, updates: dict[str, Any]
) -> dict[str, Any] | None:
    if not updates:
        return await system_get(db, sid)
    # JSON-kentät serialisoidaan
    if "data_sources" in updates and isinstance(updates["data_sources"], list):
        updates["data_sources"] = json.dumps(updates["data_sources"])
    updates["updated_at"] = now_iso()
    set_clause = ", ".join(f"{k}=?" for k in updates)
    values = list(updates.values()) + [sid]
    await db.execute(f"UPDATE ai_systems SET {set_clause} WHERE id=?", values)
    await db.commit()
    return await system_get(db, sid)


async def system_retire(db: aiosqlite.Connection, sid: str) -> None:
    await db.execute(
        "UPDATE ai_systems SET status='retired', updated_at=? WHERE id=?",
        (now_iso(), sid),
    )
    await db.commit()


async def system_list_public(db: aiosqlite.Connection) -> list[dict[str, Any]]:
    """Julkinen rekisteri — ei retired-järjestelmiä."""
    async with db.execute(
        "SELECT * FROM ai_systems WHERE status != 'retired' ORDER BY name ASC"
    ) as cur:
        rows = await cur.fetchall()
    return [parse_json_fields(row_to_dict(r), ["data_sources"]) for r in rows]


async def system_count_by_risk(db: aiosqlite.Connection, org_id: str) -> dict[str, int]:
    async with db.execute(
        "SELECT risk_level, COUNT(*) as c FROM ai_systems WHERE org_id=? GROUP BY risk_level",
        (org_id,),
    ) as cur:
        rows = await cur.fetchall()
    return {r["risk_level"]: r["c"] for r in rows}


async def system_count_by_status(db: aiosqlite.Connection, org_id: str) -> dict[str, int]:
    async with db.execute(
        "SELECT status, COUNT(*) as c FROM ai_systems WHERE org_id=? GROUP BY status",
        (org_id,),
    ) as cur:
        rows = await cur.fetchall()
    return {r["status"]: r["c"] for r in rows}


async def system_avg_transparency(db: aiosqlite.Connection, org_id: str) -> float:
    async with db.execute(
        "SELECT AVG(transparency_score) as avg FROM ai_systems WHERE org_id=? AND status != 'retired'",
        (org_id,),
    ) as cur:
        row = await cur.fetchone()
    return round(row["avg"] or 0.0, 1)


async def system_count_high_risk_without_fria(db: aiosqlite.Connection, org_id: str) -> int:
    """Korkean riskin järjestelmät joilla ei ole hyväksyttyä FRIA-arviointia."""
    async with db.execute(
        """SELECT COUNT(*) as c FROM ai_systems s
           WHERE s.org_id=? AND s.risk_level='high' AND s.status='active'
           AND NOT EXISTS (
               SELECT 1 FROM fria_assessments f
               WHERE f.system_id=s.id AND f.status='approved'
           )""",
        (org_id,),
    ) as cur:
        row = await cur.fetchone()
    return row["c"] if row else 0


# ---------------------------------------------------------------------------
# FRIA CRUD
# ---------------------------------------------------------------------------

# JSON-kentät joita parsitaan kannasta
_FRIA_JSON_FIELDS = ["categories", "answers", "recommendations", "dpia_covers", "mitigations"]


async def fria_create(db: aiosqlite.Connection, data: dict[str, Any]) -> dict[str, Any]:
    fid = new_id()
    ts = now_iso()
    await db.execute(
        """INSERT INTO fria_assessments
        (id,system_id,system_name,system_description,assessor,assessment_date,
         assessment_type,overall_score,overall_risk_level,categories,answers,
         recommendations,status,pdf_path,
         dpia_reference,dpia_date,dpia_covers,mitigations,version,previous_version_id,
         created_at,updated_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            fid,
            data.get("system_id"),
            data["system_name"],
            data["system_description"],
            data.get("assessor", ""),
            data.get("assessment_date", ts),
            data.get("assessment_type", "manual"),
            data.get("overall_score", 0.0),
            data.get("overall_risk_level", "acceptable"),
            json.dumps(data.get("categories", {})),
            json.dumps(data.get("answers", {})),
            json.dumps(data.get("recommendations", [])),
            data.get("status", "draft"),
            data.get("pdf_path", ""),
            data.get("dpia_reference", ""),
            data.get("dpia_date", ""),
            json.dumps(data.get("dpia_covers", [])),
            json.dumps(data.get("mitigations", [])),
            data.get("version", 1),
            data.get("previous_version_id", ""),
            ts, ts,
        ),
    )
    await db.commit()
    return await fria_get(db, fid)  # type: ignore[return-value]


async def fria_get(db: aiosqlite.Connection, fid: str) -> dict[str, Any] | None:
    async with db.execute("SELECT * FROM fria_assessments WHERE id=?", (fid,)) as cur:
        row = await cur.fetchone()
    if not row:
        return None
    rec = row_to_dict(row)
    rec = parse_json_fields(rec, _FRIA_JSON_FIELDS)
    # Varmista oletusarvot uusille kentille
    rec.setdefault("dpia_reference", "")
    rec.setdefault("dpia_date", "")
    rec.setdefault("dpia_covers", [])
    rec.setdefault("mitigations", [])
    rec.setdefault("version", 1)
    rec.setdefault("previous_version_id", "")
    return rec


async def fria_list(db: aiosqlite.Connection, org_id: str | None = None) -> list[dict[str, Any]]:
    if org_id:
        # Linkitetään org_id ai_systems-taulun kautta
        query = """SELECT f.* FROM fria_assessments f
                   LEFT JOIN ai_systems s ON f.system_id = s.id
                   WHERE s.org_id=? OR f.system_id IS NULL
                   ORDER BY f.assessment_date DESC"""
        params = (org_id,)
    else:
        query = "SELECT * FROM fria_assessments ORDER BY assessment_date DESC"
        params = ()
    async with db.execute(query, params) as cur:
        rows = await cur.fetchall()
    result = []
    for r in rows:
        rec = parse_json_fields(row_to_dict(r), _FRIA_JSON_FIELDS)
        rec.setdefault("dpia_reference", "")
        rec.setdefault("dpia_date", "")
        rec.setdefault("dpia_covers", [])
        rec.setdefault("mitigations", [])
        rec.setdefault("version", 1)
        rec.setdefault("previous_version_id", "")
        result.append(rec)
    return result


async def fria_update(
    db: aiosqlite.Connection, fid: str, updates: dict[str, Any]
) -> dict[str, Any] | None:
    if not updates:
        return await fria_get(db, fid)
    # JSON-kentät serialisoidaan
    for field in ("categories", "answers", "recommendations", "dpia_covers", "mitigations"):
        if field in updates and not isinstance(updates[field], str):
            updates[field] = json.dumps(updates[field])
    updates["updated_at"] = now_iso()
    set_clause = ", ".join(f"{k}=?" for k in updates)
    values = list(updates.values()) + [fid]
    await db.execute(f"UPDATE fria_assessments SET {set_clause} WHERE id=?", values)
    await db.commit()
    return await fria_get(db, fid)


async def fria_approve(db: aiosqlite.Connection, fid: str) -> dict[str, Any] | None:
    await db.execute(
        "UPDATE fria_assessments SET status='approved', updated_at=? WHERE id=?",
        (now_iso(), fid),
    )
    await db.commit()
    return await fria_get(db, fid)


async def fria_count(db: aiosqlite.Connection) -> dict[str, int]:
    async with db.execute(
        "SELECT status, COUNT(*) as c FROM fria_assessments GROUP BY status"
    ) as cur:
        rows = await cur.fetchall()
    return {r["status"]: r["c"] for r in rows}


# ---------------------------------------------------------------------------
# Calendar CRUD
# ---------------------------------------------------------------------------


async def reminder_create(
    db: aiosqlite.Connection, org_id: str, data: dict[str, Any]
) -> dict[str, Any]:
    rid = new_id()
    ts = now_iso()
    await db.execute(
        "INSERT INTO calendar_reminders (id,org_id,title,description,due_date,articles,completed,created_at) VALUES (?,?,?,?,?,?,0,?)",
        (
            rid, org_id,
            data["title"], data.get("description", ""),
            data["due_date"], json.dumps(data.get("articles", [])),
            ts,
        ),
    )
    await db.commit()
    return await reminder_get(db, rid)  # type: ignore[return-value]


async def reminder_get(db: aiosqlite.Connection, rid: str) -> dict[str, Any] | None:
    async with db.execute("SELECT * FROM calendar_reminders WHERE id=?", (rid,)) as cur:
        row = await cur.fetchone()
    if not row:
        return None
    rec = row_to_dict(row)
    return parse_json_fields(rec, ["articles"])


async def reminder_list(db: aiosqlite.Connection, org_id: str) -> list[dict[str, Any]]:
    async with db.execute(
        "SELECT * FROM calendar_reminders WHERE org_id=? ORDER BY due_date ASC",
        (org_id,),
    ) as cur:
        rows = await cur.fetchall()
    return [parse_json_fields(row_to_dict(r), ["articles"]) for r in rows]


async def reminder_update(
    db: aiosqlite.Connection, rid: str, updates: dict[str, Any]
) -> dict[str, Any] | None:
    if not updates:
        return await reminder_get(db, rid)
    if "articles" in updates and isinstance(updates["articles"], list):
        updates["articles"] = json.dumps(updates["articles"])
    if "completed" in updates:
        updates["completed"] = 1 if updates["completed"] else 0
    set_clause = ", ".join(f"{k}=?" for k in updates)
    values = list(updates.values()) + [rid]
    await db.execute(f"UPDATE calendar_reminders SET {set_clause} WHERE id=?", values)
    await db.commit()
    return await reminder_get(db, rid)


# ---------------------------------------------------------------------------
# Email notifications CRUD
# ---------------------------------------------------------------------------


async def notification_create(
    db: aiosqlite.Connection,
    org_id: str,
    recipient: str,
    subject: str,
    template_type: str,
    reference_id: str = "",
) -> dict[str, Any]:
    """Luo uusi sähköposti-ilmoitusmerkintä."""
    nid = new_id()
    ts = now_iso()
    await db.execute(
        """INSERT INTO email_notifications
        (id, org_id, recipient, subject, template_type, reference_id, sent_at, status)
        VALUES (?,?,?,?,?,?,?,?)""",
        (nid, org_id, recipient, subject, template_type, reference_id, ts, "sent"),
    )
    await db.commit()
    return {
        "id": nid,
        "org_id": org_id,
        "recipient": recipient,
        "subject": subject,
        "template_type": template_type,
        "reference_id": reference_id,
        "sent_at": ts,
        "status": "sent",
    }


async def notification_exists(
    db: aiosqlite.Connection,
    org_id: str,
    template_type: str,
    reference_id: str,
) -> bool:
    """Tarkista onko ilmoitus jo lähetetty (duplikaattisuoja)."""
    async with db.execute(
        """SELECT COUNT(*) as c FROM email_notifications
           WHERE org_id=? AND template_type=? AND reference_id=?""",
        (org_id, template_type, reference_id),
    ) as cur:
        row = await cur.fetchone()
    return (row["c"] > 0) if row else False


async def notification_list(
    db: aiosqlite.Connection, org_id: str, limit: int = 50
) -> list[dict[str, Any]]:
    """Listaa organisaation viimeisimmät ilmoitukset."""
    async with db.execute(
        "SELECT * FROM email_notifications WHERE org_id=? ORDER BY sent_at DESC LIMIT ?",
        (org_id, limit),
    ) as cur:
        rows = await cur.fetchall()
    return [row_to_dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Attachments CRUD
# ---------------------------------------------------------------------------


async def attachment_create(
    db: aiosqlite.Connection,
    org_id: str,
    entity_type: str,
    entity_id: str,
    filename: str,
    original_filename: str,
    mime_type: str,
    size: int,
    uploaded_by: str,
) -> dict[str, Any]:
    """Luo uusi liitetiedostomerkintä."""
    aid = new_id()
    ts = now_iso()
    await db.execute(
        """INSERT INTO attachments
        (id, org_id, entity_type, entity_id, filename, original_filename, mime_type, size, uploaded_by, uploaded_at)
        VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (aid, org_id, entity_type, entity_id, filename, original_filename, mime_type, size, uploaded_by, ts),
    )
    await db.commit()
    return {
        "id": aid,
        "org_id": org_id,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "filename": filename,
        "original_filename": original_filename,
        "mime_type": mime_type,
        "size": size,
        "uploaded_by": uploaded_by,
        "uploaded_at": ts,
    }


async def attachment_list(
    db: aiosqlite.Connection, entity_type: str, entity_id: str
) -> list[dict[str, Any]]:
    """Listaa entiteetin liitetiedostot."""
    async with db.execute(
        "SELECT * FROM attachments WHERE entity_type=? AND entity_id=? ORDER BY uploaded_at DESC",
        (entity_type, entity_id),
    ) as cur:
        rows = await cur.fetchall()
    return [row_to_dict(r) for r in rows]


async def attachment_get(
    db: aiosqlite.Connection, attachment_id: str
) -> dict[str, Any] | None:
    """Hae yksittäinen liitetiedosto."""
    async with db.execute(
        "SELECT * FROM attachments WHERE id=?", (attachment_id,)
    ) as cur:
        row = await cur.fetchone()
    return row_to_dict(row) if row else None


async def attachment_delete(db: aiosqlite.Connection, attachment_id: str) -> None:
    """Poista liitetiedostomerkintä tietokannasta."""
    await db.execute("DELETE FROM attachments WHERE id=?", (attachment_id,))
    await db.commit()


# ---------------------------------------------------------------------------
# API Keys CRUD
# ---------------------------------------------------------------------------


async def api_key_create(
    db: aiosqlite.Connection,
    org_id: str,
    name: str,
    key_hash: str,
    key_prefix: str,
    scopes: list[str],
    created_by: str,
) -> dict[str, Any]:
    """Luo uusi API-avain."""
    kid = new_id()
    ts = now_iso()
    await db.execute(
        """INSERT INTO api_keys (id, org_id, name, key_hash, key_prefix, scopes, created_by, created_at, last_used_at, active)
           VALUES (?,?,?,?,?,?,?,?,?,1)""",
        (kid, org_id, name, key_hash, key_prefix, json.dumps(scopes), created_by, ts, ""),
    )
    await db.commit()
    return {
        "id": kid,
        "org_id": org_id,
        "name": name,
        "key_hash": key_hash,
        "key_prefix": key_prefix,
        "scopes": scopes,
        "created_by": created_by,
        "created_at": ts,
        "last_used_at": "",
        "active": True,
    }


async def api_key_list(db: aiosqlite.Connection, org_id: str) -> list[dict[str, Any]]:
    """Listaa organisaation API-avaimet."""
    async with db.execute(
        "SELECT * FROM api_keys WHERE org_id=? AND active=1 ORDER BY created_at DESC",
        (org_id,),
    ) as cur:
        rows = await cur.fetchall()
    result = []
    for r in rows:
        rec = row_to_dict(r)
        rec = parse_json_fields(rec, ["scopes"])
        rec["active"] = bool(rec.get("active", 1))
        result.append(rec)
    return result


async def api_key_get_by_hash(db: aiosqlite.Connection, key_hash: str) -> dict[str, Any] | None:
    """Hae API-avain hajautusarvon perusteella."""
    async with db.execute(
        "SELECT * FROM api_keys WHERE key_hash=? AND active=1", (key_hash,)
    ) as cur:
        row = await cur.fetchone()
    if not row:
        return None
    rec = row_to_dict(row)
    rec = parse_json_fields(rec, ["scopes"])
    rec["active"] = bool(rec.get("active", 1))
    return rec


async def api_key_delete(db: aiosqlite.Connection, key_id: str) -> None:
    """Poista API-avain (deaktivoi)."""
    await db.execute("UPDATE api_keys SET active=0 WHERE id=?", (key_id,))
    await db.commit()


async def api_key_update_last_used(db: aiosqlite.Connection, key_id: str) -> None:
    """Päivitä API-avaimen viimeinen käyttöaika."""
    await db.execute(
        "UPDATE api_keys SET last_used_at=? WHERE id=?", (now_iso(), key_id)
    )
    await db.commit()


# ---------------------------------------------------------------------------
# Webhooks CRUD
# ---------------------------------------------------------------------------


async def webhook_create(
    db: aiosqlite.Connection,
    org_id: str,
    url: str,
    events: list[str],
    secret: str,
) -> dict[str, Any]:
    """Luo uusi webhook."""
    wid = new_id()
    ts = now_iso()
    await db.execute(
        """INSERT INTO webhooks (id, org_id, url, events, secret, active, created_at, last_triggered_at, failure_count)
           VALUES (?,?,?,?,?,1,?,?,0)""",
        (wid, org_id, url, json.dumps(events), secret, ts, ""),
    )
    await db.commit()
    return {
        "id": wid,
        "org_id": org_id,
        "url": url,
        "events": events,
        "secret": secret,
        "active": True,
        "created_at": ts,
        "last_triggered_at": "",
        "failure_count": 0,
    }


async def webhook_list(db: aiosqlite.Connection, org_id: str) -> list[dict[str, Any]]:
    """Listaa organisaation webhookit."""
    async with db.execute(
        "SELECT * FROM webhooks WHERE org_id=? ORDER BY created_at DESC",
        (org_id,),
    ) as cur:
        rows = await cur.fetchall()
    result = []
    for r in rows:
        rec = row_to_dict(r)
        rec = parse_json_fields(rec, ["events"])
        rec["active"] = bool(rec.get("active", 1))
        result.append(rec)
    return result


async def webhook_get(db: aiosqlite.Connection, webhook_id: str) -> dict[str, Any] | None:
    """Hae yksittäinen webhook."""
    async with db.execute("SELECT * FROM webhooks WHERE id=?", (webhook_id,)) as cur:
        row = await cur.fetchone()
    if not row:
        return None
    rec = row_to_dict(row)
    rec = parse_json_fields(rec, ["events"])
    rec["active"] = bool(rec.get("active", 1))
    return rec


async def webhook_delete(db: aiosqlite.Connection, webhook_id: str) -> None:
    """Poista webhook."""
    await db.execute("DELETE FROM webhooks WHERE id=?", (webhook_id,))
    await db.commit()


async def webhook_update_triggered(
    db: aiosqlite.Connection, webhook_id: str, success: bool
) -> None:
    """Päivitä webhookin viimeinen laukaisuaika ja virheiden määrä."""
    if success:
        await db.execute(
            "UPDATE webhooks SET last_triggered_at=?, failure_count=0 WHERE id=?",
            (now_iso(), webhook_id),
        )
    else:
        await db.execute(
            "UPDATE webhooks SET last_triggered_at=?, failure_count=failure_count+1 WHERE id=?",
            (now_iso(), webhook_id),
        )
    await db.commit()


# ---------------------------------------------------------------------------
# Citizen Feedback CRUD
# ---------------------------------------------------------------------------


async def feedback_create(
    db: aiosqlite.Connection,
    system_id: str,
    feedback_type: str,
    message: str,
    contact_email: str = "",
) -> dict[str, Any]:
    """Luo uusi kuntalaispalaute."""
    fid = new_id()
    ts = now_iso()
    await db.execute(
        """INSERT INTO citizen_feedback
        (id, system_id, feedback_type, message, contact_email, status, admin_response, created_at, updated_at)
        VALUES (?,?,?,?,?,'new','',?,?)""",
        (fid, system_id, feedback_type, message, contact_email, ts, ts),
    )
    await db.commit()
    return {
        "id": fid,
        "system_id": system_id,
        "feedback_type": feedback_type,
        "message": message,
        "contact_email": contact_email,
        "status": "new",
        "admin_response": "",
        "created_at": ts,
        "updated_at": ts,
    }


async def feedback_list(
    db: aiosqlite.Connection,
    system_id: str | None = None,
    status: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """Listaa palautteet, optionaalisesti suodatettuna."""
    query = "SELECT * FROM citizen_feedback WHERE 1=1"
    params: list[Any] = []
    if system_id:
        query += " AND system_id=?"
        params.append(system_id)
    if status:
        query += " AND status=?"
        params.append(status)
    query += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)
    async with db.execute(query, params) as cur:
        rows = await cur.fetchall()
    return [row_to_dict(r) for r in rows]


async def feedback_get(db: aiosqlite.Connection, feedback_id: str) -> dict[str, Any] | None:
    """Hae yksittäinen palaute."""
    async with db.execute("SELECT * FROM citizen_feedback WHERE id=?", (feedback_id,)) as cur:
        row = await cur.fetchone()
    return row_to_dict(row) if row else None


async def feedback_update_status(
    db: aiosqlite.Connection,
    feedback_id: str,
    status: str,
    admin_response: str = "",
) -> dict[str, Any] | None:
    """Päivitä palautteen tila ja admin-vastaus."""
    ts = now_iso()
    await db.execute(
        "UPDATE citizen_feedback SET status=?, admin_response=?, updated_at=? WHERE id=?",
        (status, admin_response, ts, feedback_id),
    )
    await db.commit()
    return await feedback_get(db, feedback_id)


# ---------------------------------------------------------------------------
# GDPR-tietojen säilytysaikatoiminnot
# ---------------------------------------------------------------------------


async def audit_log_purge_old(db: aiosqlite.Connection, retention_days: int) -> int:
    """Poistaa vanhat audit-lokirivit GDPR-säilytysajan perusteella.

    Args:
        db: Tietokantayhteys.
        retention_days: Säilytysaika päivinä. 0 = ei poisteta.

    Returns:
        Poistettujen rivien määrä.
    """
    if retention_days <= 0:
        return 0
    from datetime import timedelta
    cutoff = (datetime.now(timezone.utc) - timedelta(days=retention_days)).isoformat()
    async with db.execute(
        "SELECT COUNT(*) as c FROM audit_log WHERE timestamp < ?", (cutoff,)
    ) as cur:
        row = await cur.fetchone()
    count = row["c"] if row else 0
    if count > 0:
        await db.execute("DELETE FROM audit_log WHERE timestamp < ?", (cutoff,))
        await db.commit()
    return count


async def attachment_storage_size(db: aiosqlite.Connection, org_id: str) -> int:
    """Laskee organisaation liitetiedostojen kokonaiskoon tavuina."""
    async with db.execute(
        "SELECT COALESCE(SUM(size), 0) as total FROM attachments WHERE org_id=?",
        (org_id,),
    ) as cur:
        row = await cur.fetchone()
    return int(row["total"]) if row else 0


async def user_set_must_change_password(
    db: aiosqlite.Connection,
    user_id: str,
    must_change: bool,
) -> None:
    """Aseta tai poista salasananvaihtopakko käyttäjältä."""
    await db.execute(
        "UPDATE users SET must_change_password=? WHERE id=?",
        (1 if must_change else 0, user_id),
    )
    await db.commit()
