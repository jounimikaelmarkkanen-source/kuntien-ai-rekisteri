from __future__ import annotations

"""Kuntien AI-rekisteri — FastAPI-sovellus.

EU AI Act -vaatimustenmukaisuustyökalu Suomen kunnille.
Tukee FRIA-arviointia (Art. 27), algoritmirekisteriä (Art. 49)
ja riskiluokittelua (AIRA).
"""

import logging
import traceback
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator

import uvicorn
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import init_db
from .routers import (
    attachments_router,
    auth_router,
    calendar_router,
    dashboard_router,
    export_router,
    fria_router,
    notifications_router,
    public_router,
    reports_router,
    risk_router,
    settings_router,
    systems_router,
)
from .seed import run_seed
from .security import (
    RequestIDMiddleware,
    RequestSizeLimitMiddleware,
    SecurityHeadersMiddleware,
)

# Strukturoitu lokitus
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("kuntien-ai-rekisteri")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Sovelluksen elinkaari — init tietokanta ja seed käynnistyksessä."""
    logger.info("Kuntien AI-rekisteri käynnistyy...")

    # Varmista hakemistot
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)
    settings.pdf_path.mkdir(parents=True, exist_ok=True)
    settings.attachments_path.mkdir(parents=True, exist_ok=True)

    # Alusta tietokanta ja seed
    await init_db()
    await run_seed()

    # GDPR-säilytysajan valvonta: poista vanhat audit-logirivit käynnistyksessä
    if settings.audit_log_retention_days > 0:
        from .database import audit_log_purge_old, get_db as _get_db_lifecycle
        async with _get_db_lifecycle() as db:
            purged = await audit_log_purge_old(db, settings.audit_log_retention_days)
            if purged > 0:
                logger.info(
                    f"GDPR-siivous: poistettu {purged} audit-logiriviä "
                    f"(vanhempia kuin {settings.audit_log_retention_days} pv)"
                )

    # JWT-salaisuuden tarkistus
    if settings.is_default_jwt_secret:
        if not settings.reload:
            # Tuotannossa oletussalaisuus on kriittinen tietoturvaongelma
            logger.critical(
                "KRIITTINEN: JWT-salaisuus on oletusarvo! "
                "Aseta AIR_JWT_SECRET ympäristömuuttuja."
            )
            raise RuntimeError(
                "JWT secret must be changed in production. "
                "Set AIR_JWT_SECRET environment variable."
            )
        else:
            logger.warning(
                "JWT-salaisuus on oletusarvo — OK kehitysympäristössä, EI tuotannossa!"
            )

    # Admin-salasanan tarkistus tuotannossa
    if settings.admin_password == "admin" and not settings.reload:
        logger.critical(
            "KRIITTINEN: Admin-salasana on oletusarvo 'admin'! "
            "Aseta AIR_ADMIN_PASSWORD ympäristömuuttuja."
        )
        raise RuntimeError(
            "Admin password must be changed in production. "
            "Set AIR_ADMIN_PASSWORD environment variable."
        )

    mode = "kehitys" if settings.reload else "tuotanto"
    logger.info(f"Tietokanta alustettu: {settings.db_path}")
    logger.info(f"Tila: {mode}")
    if settings.reload:
        logger.info("Swagger UI: http://localhost:8000/docs")
    yield
    logger.info("Kuntien AI-rekisteri sammuu.")


# Swagger UI poistetaan tuotannossa tietovuotoriskin vuoksi
_docs_url = "/docs" if (settings.docs_enabled and settings.reload) else None
_redoc_url = "/redoc" if (settings.docs_enabled and settings.reload) else None
_openapi_url = "/openapi.json" if (settings.docs_enabled and settings.reload) else None

app = FastAPI(
    title="Kuntien AI-rekisteri",
    description=(
        "EU AI Act -vaatimustenmukaisuustyökalu Suomen kunnille. "
        "Tukee FRIA-arviointia (Art. 27), algoritmirekisteriä (Art. 49) "
        "ja riskiluokittelua (AIRA). "
        "Kehitetty avoimena lähdekoodina suomalaisten kuntien tarpeisiin."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url=_docs_url,
    redoc_url=_redoc_url,
    openapi_url=_openapi_url,
)

# ---------------------------------------------------------------------------
# Middleware-kerros — järjestys on tärkeä (LIFO: viimeksi lisätty suoritetaan ensin)
# ---------------------------------------------------------------------------

# 1. Request ID — lisätään ensin jotta on saatavilla kaikissa muissa
app.add_middleware(RequestIDMiddleware)

# 2. Pyyntöjen kokorajoitus (10 Mt oletuksena)
app.add_middleware(
    RequestSizeLimitMiddleware,
    max_size=settings.max_request_size_bytes,
)

# 3. HTTP-tietoturvaotsikoita
app.add_middleware(
    SecurityHeadersMiddleware,
    is_production=not settings.reload,
)

# 4. CORS — lue originit konfiguraatiosta
_cors_origins = settings.get_cors_origins()
if not _cors_origins and not settings.reload:
    logger.warning(
        "CORS-originit ei määritetty tuotannossa! Aseta AIR_CORS_ORIGINS."
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-API-Key", "X-Request-ID"],
)

# ---------------------------------------------------------------------------
# Reitittimet
# ---------------------------------------------------------------------------

app.include_router(auth_router.router)
app.include_router(settings_router.router)

# Alias: /api/audit -> /api/settings/audit (käytettävyyden vuoksi)
from .auth import get_current_user as _get_user, require_admin as _req_admin
from .database import get_db as _get_db
from .services.audit import audit_list as _audit_list


@app.get("/api/audit")
async def audit_shortcut(
    entity_type: str | None = None,
    entity_id: str | None = None,
    limit: int = 50,
    current_user: dict = Depends(_req_admin),
) -> list:
    limit = max(1, min(limit, 500))
    async with _get_db() as db:
        return await _audit_list(
            db,
            org_id=current_user["org_id"],
            entity_type=entity_type,
            entity_id=entity_id,
            limit=limit,
        )


app.include_router(dashboard_router.router)
app.include_router(systems_router.router)
app.include_router(fria_router.router)
app.include_router(risk_router.router)
app.include_router(calendar_router.router)
app.include_router(public_router.router)
app.include_router(export_router.router)
app.include_router(notifications_router.router)
app.include_router(attachments_router.router)
app.include_router(reports_router.router)


# ---------------------------------------------------------------------------
# Tietosuoja- ja GDPR-endpointit
# ---------------------------------------------------------------------------


@app.get("/api/privacy-policy")
async def privacy_policy() -> JSONResponse:
    """Tietosuojaseloste — GDPR Art. 13/14.

    Palauttaa konfiguroitavan tietosuojatekstin.
    """
    content: dict = {
        "privacy_policy": settings.privacy_policy_text,
        "last_updated": "2026-01-01",
        "contact": "tietosuoja@kunta.fi",
        "legal_basis": "GDPR Art. 6(1)(e) — julkinen tehtävä",
        "data_retention_days": settings.audit_log_retention_days,
    }
    if settings.privacy_policy_url:
        content["policy_url"] = settings.privacy_policy_url
    return JSONResponse(content)


@app.get("/api/export/personal-data")
async def export_personal_data(
    current_user: dict = Depends(_get_user),
) -> JSONResponse:
    """GDPR Art. 15 — rekisteröidyn oikeus saada tietonsa.

    Palauttaa kirjautuneen käyttäjän kaikki tallennetut henkilötiedot.
    """
    from .database import user_get_by_id as _user_get

    async with _get_db() as db:
        user = await _user_get(db, current_user["sub"])

    if not user:
        return JSONResponse({"error": "Käyttäjää ei löydy"}, status_code=404)

    # Palautetaan vain henkilökohtaiset tiedot — ei salasanaa
    personal_data = {
        "exported_at": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ).isoformat(),
        "gdpr_article": "Art. 15 — Oikeus saada pääsy tietoihin",
        "user": {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "role": user["role"],
            "created_at": user["created_at"],
        },
        "note": (
            "Tämä sisältää kaikki teistä tallennetut henkilötiedot. "
            "Muiden tietojen poistamiseksi ottakaa yhteyttä tietosuojavastaavaan."
        ),
    }
    return JSONResponse(personal_data)


# ---------------------------------------------------------------------------
# Terveyspiste ja juurireitti
# ---------------------------------------------------------------------------


@app.get("/health")
async def health() -> JSONResponse:
    """Tarkista sovelluksen toimivuus."""
    db_ok = settings.db_path.exists()
    # HUOM: Ei paljasteta tietokannan polkua — tietovuotoriski
    return JSONResponse(
        {
            "status": "ok" if db_ok else "degraded",
            "version": "1.0.0",
        }
    )


@app.get("/api")
async def api_info() -> JSONResponse:
    """API-info."""
    return JSONResponse(
        {
            "name": "Kuntien AI-rekisteri",
            "version": "1.0.0",
        }
    )


# ---------------------------------------------------------------------------
# Globaali virheenkäsittely — ei vuoda stack traceja asiakkaalle
# ---------------------------------------------------------------------------


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.exception_handler(FileNotFoundError)
async def not_found_handler(request: Request, exc: FileNotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": "Tiedostoa ei löydy"})


@app.exception_handler(PermissionError)
async def permission_error_handler(request: Request, exc: PermissionError) -> JSONResponse:
    return JSONResponse(status_code=403, content={"detail": "Ei käyttöoikeutta"})


@app.exception_handler(Exception)
async def generic_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Yleisin virheenkäsittelijä — estää stack tracen vuotamisen asiakkaalle."""
    request_id = getattr(request.state, "request_id", "unknown")
    # Kirjataan koko virhe lokiin palvelimella
    logger.error(
        f"Käsittelemätön virhe [request_id={request_id}]: {type(exc).__name__}: {exc}\n"
        + traceback.format_exc()
    )
    # Asiakkaalle palautetaan yleinen virheviesti ilman teknisiä yksityiskohtia
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Palvelimella tapahtui odottamaton virhe",
            "request_id": request_id,
        },
    )


# ---------------------------------------------------------------------------
# Frontend static files
# ---------------------------------------------------------------------------

frontend_dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")


# ---------------------------------------------------------------------------
# Käynnistys
# ---------------------------------------------------------------------------


def main() -> None:
    """Käynnistä uvicorn-palvelin."""
    uvicorn.run(
        "backend.app:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        log_level="info",
    )


if __name__ == "__main__":
    main()
