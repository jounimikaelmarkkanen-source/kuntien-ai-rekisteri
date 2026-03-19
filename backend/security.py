"""Security utilities and middleware for production deployment.

Tämä moduuli keskittää kaikki tietoturvatoiminnot:
- HTTP-tietoturvaotsikoiden middleware
- Token blacklist (uloskirjautuminen)
- Pyyntöjen kokora joitus
- Turvallisuustapahtumien lokitus
- GDPR-tietosuojatyökalut
- Tiedosto magic bytes -validointi
"""

from __future__ import annotations

import hashlib
import io
import logging
import secrets
import struct
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

logger = logging.getLogger("kuntien-ai-rekisteri.security")

# ---------------------------------------------------------------------------
# Token blacklist — muistissa pidetty lista vanhennetuista JWT-tokeneista
# ---------------------------------------------------------------------------

# Set jossa revoked JTI-arvot (JWT ID). Tyhjentyvät palvelimen käynnistyessä.
# Tuotannossa tämä pitäisi tallentaa Redis:iin tai tietokantaan.
_revoked_tokens: set[str] = set()


def revoke_token(jti: str) -> None:
    """Lisää tokenin blacklistiin uloskirjautumisen yhteydessä."""
    _revoked_tokens.add(jti)
    logger.info(f"Token revoked: jti={jti[:8]}...")


def is_token_revoked(jti: str) -> bool:
    """Tarkistaa onko token revoked."""
    return jti in _revoked_tokens


def get_revoked_count() -> int:
    """Palauttaa revoked tokenien määrän (diagnostiikka)."""
    return len(_revoked_tokens)


# ---------------------------------------------------------------------------
# Security event logging — turvallisuustapahtumien lokitus
# ---------------------------------------------------------------------------

# Strukturoitu lokitus turvallisuustapahtumille
_security_log: list[dict[str, Any]] = []
_MAX_SECURITY_LOG = 1000  # Muistissa pidetään viimeiset 1000 tapahtumaa


def log_security_event(
    event_type: str,
    details: dict[str, Any],
    severity: str = "info",
    ip_address: str = "",
    user_id: str = "",
) -> None:
    """Kirjaa turvallisuustapahtuman.

    Args:
        event_type: Tapahtuman tyyppi (esim. 'login_failed', 'token_revoked').
        details: Lisätiedot tapahtumasta.
        severity: Vakavuus: 'info', 'warning', 'critical'.
        ip_address: Pyyntöä lähettävän IP-osoite.
        user_id: Käyttäjän tunniste (jos tiedossa).
    """
    event: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_type": event_type,
        "severity": severity,
        "ip_address": ip_address,
        "user_id": user_id,
        **details,
    }
    _security_log.append(event)
    # Pidä lokikoko hallinnassa
    if len(_security_log) > _MAX_SECURITY_LOG:
        _security_log.pop(0)

    # Kirjaa myös Pythonin lokijärjestelmään
    if severity == "critical":
        logger.critical(f"SECURITY [{event_type}] ip={ip_address} user={user_id} {details}")
    elif severity == "warning":
        logger.warning(f"SECURITY [{event_type}] ip={ip_address} user={user_id} {details}")
    else:
        logger.info(f"SECURITY [{event_type}] ip={ip_address} user={user_id} {details}")


def get_security_events(limit: int = 100) -> list[dict[str, Any]]:
    """Palauttaa viimeisimmät turvallisuustapahtumat."""
    return list(reversed(_security_log[-limit:]))


# ---------------------------------------------------------------------------
# HTTP-tietoturvaotsikoiden middleware
# ---------------------------------------------------------------------------


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Lisää HTTP-tietoturvaotsikoita jokaiseen vastaukseen.

    Kehitystilassa (reload=True) HSTS ja CSP eivät ole käytössä.
    Tuotannossa kaikki otsikot ovat käytössä.
    """

    def __init__(self, app: ASGIApp, is_production: bool = True, csp_nonce: bool = False) -> None:
        super().__init__(app)
        self.is_production = is_production
        self.csp_nonce = csp_nonce

    async def dispatch(self, request: Request, call_next: Any) -> Any:
        response = await call_next(request)

        # Perusotsikot — aina käytössä
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"

        # Request-ID jäljitettävyyttä varten (jos asetettu request statessa)
        request_id = getattr(request.state, "request_id", "")
        if request_id:
            response.headers["X-Request-ID"] = request_id

        # Tuotantospesifiset otsikot
        if self.is_production:
            # HSTS — pakottaa HTTPS:n käytön 1 vuodeksi
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains; preload"
            )
            # CSP — rajoittaa resurssien lähteet
            # HUOM: 'unsafe-inline' styles on React-yhteensopivuuden vuoksi
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; "
                "script-src 'self'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: blob:; "
                "font-src 'self'; "
                "connect-src 'self'; "
                "frame-ancestors 'none'; "
                "base-uri 'self'; "
                "form-action 'self'"
            )
        else:
            # Kehitystilassa CSP on löyhempi (Vite HMR ym.)
            response.headers["Content-Security-Policy"] = (
                "default-src 'self' 'unsafe-inline' 'unsafe-eval' ws: wss:; "
                "frame-ancestors 'none'"
            )

        # Poista tietovuotoalttiit otsikot (MutableHeaders ei tue pop:ia)
        if "server" in response.headers:
            del response.headers["server"]
        if "x-powered-by" in response.headers:
            del response.headers["x-powered-by"]

        return response


# ---------------------------------------------------------------------------
# Request ID middleware — jokaiseen pyyntöön yksilöivä tunniste
# ---------------------------------------------------------------------------


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Lisää X-Request-ID jokaiseen pyyntöön jäljitettävyyttä varten."""

    async def dispatch(self, request: Request, call_next: Any) -> Any:
        # Käytä asiakkaan antamaa ID:tä tai generoi uusi
        request_id = request.headers.get("X-Request-ID") or secrets.token_hex(8)
        request.state.request_id = request_id

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response


# ---------------------------------------------------------------------------
# Request body size limiter
# ---------------------------------------------------------------------------


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Rajoittaa pyyntöjen body-kokoa DoS-hyökkäysten torjumiseksi.

    Oletusraja: 10 Mt. Liitetiedostojen endpoint saa 12 Mt.
    """

    def __init__(self, app: ASGIApp, max_size: int = 10 * 1024 * 1024) -> None:
        super().__init__(app)
        self.max_size = max_size  # Oletuksena 10 Mt

    async def dispatch(self, request: Request, call_next: Any) -> Any:
        # Tarkista Content-Length header ensin (nopea polku)
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > self.max_size:
            return JSONResponse(
                status_code=413,
                content={"detail": f"Pyyntö on liian suuri (max {self.max_size // 1024 // 1024} Mt)"},
            )
        return await call_next(request)


# ---------------------------------------------------------------------------
# Tiedosto magic bytes -validointi
# ---------------------------------------------------------------------------

# Tunnetut tiedostotyyppien magic bytes -sormenjäljet
_MAGIC_BYTES: dict[str, list[bytes]] = {
    "application/pdf": [b"%PDF"],
    "image/png": [b"\x89PNG\r\n\x1a\n"],
    "image/jpeg": [b"\xff\xd8\xff"],
    # DOCX ja XLSX ovat ZIP-tiedostoja
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [b"PK\x03\x04"],
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": [b"PK\x03\x04"],
}


def validate_file_magic(content: bytes, claimed_mime: str) -> bool:
    """Validoi tiedoston magic bytes -allekirjoitus ilmoitettua MIME-tyyppiä vasten.

    Content-Type-header voidaan väärentää, joten tarkistetaan itse tavut.

    Args:
        content: Tiedoston sisältö (tavut).
        claimed_mime: Ilmoitettu MIME-tyyppi.

    Returns:
        True jos magic bytes täsmää, False muuten.
    """
    if not content:
        return False

    magic_signatures = _MAGIC_BYTES.get(claimed_mime)
    if not magic_signatures:
        # Tuntematon tyyppi — ei voi validoida, hylätään
        return False

    for signature in magic_signatures:
        if content[: len(signature)] == signature:
            return True

    return False


def check_path_traversal(filename: str) -> bool:
    """Tarkistaa onko tiedostonimessä polunläpäisyhyökkäys.

    Args:
        filename: Tarkistettava tiedostonimi.

    Returns:
        True jos turvallinen, False jos epäilyttävä.
    """
    dangerous_patterns = [
        "..",
        "/",
        "\\",
        "\x00",  # Null byte
        "%2e",  # URL-koodattu .
        "%2f",  # URL-koodattu /
        "%5c",  # URL-koodattu \
        "%00",  # URL-koodattu null
    ]
    filename_lower = filename.lower()
    return not any(pattern in filename_lower for pattern in dangerous_patterns)


# ---------------------------------------------------------------------------
# Session management — rinnakkaisten istuntojen rajoitus
# ---------------------------------------------------------------------------

# user_id -> list of (jti, issued_at)
_active_sessions: dict[str, list[tuple[str, float]]] = defaultdict(list)
_MAX_SESSIONS_PER_USER = 5  # Maksimi rinnakkaisia istuntoja per käyttäjä


def register_session(user_id: str, jti: str, issued_at: float) -> None:
    """Rekisteröi uusi istunto käyttäjälle.

    Jos käyttäjällä on liikaa istuntoja, vanhin poistetaan.
    """
    sessions = _active_sessions[user_id]
    sessions.append((jti, issued_at))
    # Rajoita istuntojen määrää — poista vanhin jos ylittyy
    if len(sessions) > _MAX_SESSIONS_PER_USER:
        oldest_jti, _ = sessions.pop(0)
        revoke_token(oldest_jti)
        log_security_event(
            "session_limit_exceeded",
            {"user_id": user_id, "revoked_jti": oldest_jti[:8]},
            severity="warning",
        )


def remove_session(user_id: str, jti: str) -> None:
    """Poistaa istunnon uloskirjautumisen yhteydessä."""
    sessions = _active_sessions.get(user_id, [])
    _active_sessions[user_id] = [(j, t) for j, t in sessions if j != jti]


def get_active_session_count(user_id: str) -> int:
    """Palauttaa käyttäjän aktiivisten istuntojen määrän."""
    return len(_active_sessions.get(user_id, []))


# ---------------------------------------------------------------------------
# GDPR-apufunktiot
# ---------------------------------------------------------------------------


def hash_email_for_log(email: str) -> str:
    """Hashaa sähköpostiosoitteen lokitusta varten (GDPR: pseudonymisointi).

    Palauttaa SHA-256-hash ensimmäiset 12 merkkiä tunnistettavuuden mahdollistamiseksi
    ilman koko osoitteen tallentamista.
    """
    if not email:
        return "[no-email]"
    h = hashlib.sha256(email.encode("utf-8")).hexdigest()
    return f"[hash:{h[:12]}]"


def sanitize_audit_changes(changes: dict[str, Any]) -> dict[str, Any]:
    """Poistaa arkaluonteiset kentät audit-logista (GDPR).

    Sähköpostiosoitteet pseudonymisoidaan, salasanoja ei kirjata koskaan.
    """
    sensitive_keys = {"password", "hashed_password", "contact_email", "email", "smtp_password"}
    sanitized: dict[str, Any] = {}
    for k, v in changes.items():
        if k in sensitive_keys:
            if isinstance(v, str) and "@" in v:
                sanitized[k] = hash_email_for_log(v)
            else:
                sanitized[k] = "[REDACTED]"
        else:
            sanitized[k] = v
    return sanitized
