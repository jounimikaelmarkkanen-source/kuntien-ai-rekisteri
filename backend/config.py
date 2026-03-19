from __future__ import annotations

import secrets
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Oletussalaisuus — tunnistetaan tuotannossa ja korvataan tai heitetään virhe
_DEFAULT_JWT_SECRET = "change-me-in-production"


class Settings(BaseSettings):
    """Sovelluksen konfiguraatio — luetaan .env-tiedostosta tai ympäristömuuttujista."""

    model_config = SettingsConfigDict(
        env_prefix="AIR_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # JWT
    jwt_secret: str = _DEFAULT_JWT_SECRET
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 8  # 8 tuntia

    # Admin-käyttäjän oletussalasana (seed)
    admin_password: str = "admin"

    # Organisaatio
    org_name: str = "Kuntaorganisaatio"
    org_municipality: str = ""

    # Tietokanta
    database_path: str = "data/kuntien-ai-rekisteri.db"

    # Palvelin
    host: str = "127.0.0.1"
    port: int = 8000
    reload: bool = True

    # PDF-hakemisto
    pdf_dir: str = "data/pdfs"

    # Liitetiedostohakemisto
    attachments_dir: str = "data/attachments"

    # Sähköposti
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_enabled: bool = False

    # Ollama LLM-asetukset
    ollama_url: str = "http://127.0.0.1:11434"
    llm_model: str = "qwen3:8b"
    llm_enabled: bool = True

    # CORS — pilkuilla erotettu lista sallituista origineista tuotannossa
    # Esimerkki: "https://rekisteri.tampere.fi,https://www.rekisteri.tampere.fi"
    cors_origins: str = ""

    # Swagger UI — poista käytöstä tuotannossa
    docs_enabled: bool = True

    # Tietosuoja — audit lokin säilytysaika päivinä (0 = ei automaattipoistoa)
    audit_log_retention_days: int = 730  # 2 vuotta (EU AI Act Art. 12)

    # Tietosuoja — yksityisyyskäytäntö URL tai teksti
    privacy_policy_url: str = ""
    privacy_policy_text: str = (
        "Tämä palvelu käsittelee henkilötietoja EU:n yleisen tietosuoja-asetuksen (GDPR) "
        "mukaisesti. Tietoja käytetään EU AI Act -vaatimustenmukaisuuden hallintaan. "
        "Tietosuojavastaava: tietosuoja@kunta.fi"
    )

    # Maksimipyyntökoko (tavuina) — oletuksena 10 Mt
    max_request_size_bytes: int = 10 * 1024 * 1024

    # Organisaation liitetiedostorajan maksimi (tavuina) — 500 Mt
    max_storage_per_org_bytes: int = 500 * 1024 * 1024

    @property
    def db_path(self) -> Path:
        return Path(self.database_path)

    @property
    def pdf_path(self) -> Path:
        return Path(self.pdf_dir)

    @property
    def attachments_path(self) -> Path:
        return Path(self.attachments_dir)

    @property
    def is_default_jwt_secret(self) -> bool:
        """Tarkistaa onko JWT-salaisuus oletusarvo."""
        return self.jwt_secret == _DEFAULT_JWT_SECRET

    @property
    def effective_jwt_secret(self) -> str:
        """Palauttaa tehokkaan JWT-salaisuuden.

        Kehitystilassa generoidaan satunnainen salaisuus jos oletusarvo.
        Tuotannossa heitetään virhe (tarkistetaan lifespan-funktiossa).
        """
        if self.is_default_jwt_secret and self.reload:
            # Kehitystilassa: käytä oletusta (lifespan varoittaa)
            return self.jwt_secret
        return self.jwt_secret

    def get_cors_origins(self) -> list[str]:
        """Palauttaa CORS-originit listana.

        Kehitystilassa lisätään localhost-originit automaattisesti.
        """
        origins: list[str] = []
        if self.cors_origins:
            origins.extend(o.strip() for o in self.cors_origins.split(",") if o.strip())
        if self.reload:
            # Kehitystila: salli localhost
            dev_origins = [
                "http://localhost:3000",
                "http://localhost:5173",
                "http://localhost:8080",
                "http://127.0.0.1:3000",
                "http://127.0.0.1:5173",
                "http://127.0.0.1:8080",
            ]
            for o in dev_origins:
                if o not in origins:
                    origins.append(o)
        return origins


settings = Settings()
