from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from ..auth import get_current_user
from ..models import (
    PrescreenRequest,
    PrescreenResult,
    RiskClassifyRequest,
    RiskClassifyResponse,
)
from ..services.risk_classifier import classify_risk, get_annex_iii_categories

router = APIRouter(prefix="/api/risk", tags=["risk"])

# Annex III -toimialueet esitarkistukseen
_ANNEX_III_DOMAINS = {
    "biometric": "Biometrinen tunnistus (Annex III §1)",
    "infrastructure": "Kriittinen infrastruktuuri (Annex III §2)",
    "education": "Koulutus (Annex III §3)",
    "employment": "Työllisyys ja HR (Annex III §4)",
    "essential_services": "Olennaiset palvelut / sosiaaliturva (Annex III §5)",
    "law_enforcement": "Lainvalvonta (Annex III §6)",
    "migration": "Maahanmuutto ja rajaturvallisuus (Annex III §7)",
    "justice": "Oikeuslaitos ja demokratia (Annex III §8)",
}

_RISK_LEVEL_FI = {
    "prohibited": "Kielletty käytäntö",
    "high": "Korkea riski",
    "limited": "Rajallinen riski",
    "minimal": "Minimaalinen riski",
    "unknown": "Ei tiedossa",
}


@router.post("/classify", response_model=RiskClassifyResponse)
async def classify_system_risk(
    data: RiskClassifyRequest,
    _: dict[str, Any] = Depends(get_current_user),
) -> RiskClassifyResponse:
    """Luokittele AI-järjestelmän riskitaso kuvauksen perusteella.

    Palauttaa EU AI Act -mukaisen riskiluokituksen (prohibited/high/limited/minimal)
    sekä Annex III -kategorian ja perustelun.
    """
    result = classify_risk(
        description=data.description,
        name=data.name,
        department=data.department,
    )
    return RiskClassifyResponse(
        risk_level=result["risk_level"],
        confidence=result["confidence"],
        annex_iii_category=result["annex_iii_category"],
        reasoning=result["reasoning"],
        matched_keywords=result["matched_keywords"],
    )


@router.get("/categories")
async def list_categories(
    _: dict[str, Any] = Depends(get_current_user),
) -> list[dict[str, Any]]:
    """Hae Annex III -kategoriat kuvauksineen."""
    return get_annex_iii_categories()


@router.get("/annex-iii-domains")
async def list_annex_iii_domains(
    _: dict[str, Any] = Depends(get_current_user),
) -> list[dict[str, str]]:
    """Hae Annex III -toimialueet esitarkistuksen valintalistaa varten."""
    return [{"id": k, "label": v} for k, v in _ANNEX_III_DOMAINS.items()]


@router.post("/prescreen", response_model=PrescreenResult)
async def prescreen(
    data: PrescreenRequest,
    _: dict[str, Any] = Depends(get_current_user),
) -> PrescreenResult:
    """Esitarkistus: onko tekoäly, mikä riskitaso, tarvitaanko FRIA?

    Käy läpi EU AI Act -velvoitteiden soveltuvuuden neljässä kysymyksessä:
    1. Onko järjestelmä AI Actin mukainen tekoälyjärjestelmä? (Art. 3(1))
    2. Onko deployer julkisoikeudellinen toimija?
    3. Mihin Annex III -toimialueisiin järjestelmä kuuluu?
    4. Mikä on luokiteltu riskitaso?
    """
    # 1. Onko tekoälyjärjestelmä?
    is_ai = data.is_ai_system == "yes"
    is_ai_note: str
    if data.is_ai_system == "no":
        is_ai_note = (
            "Järjestelmä ei ole EU AI Actin mukainen tekoälyjärjestelmä. "
            "Sisäinen dokumentointi riittää. Tarkista määritelmä Art. 3(1)."
        )
    elif data.is_ai_system == "unsure":
        is_ai_note = (
            "Epävarma tekoälymääritelmästä (Art. 3(1)). Suositellaan lainopillista arviointia. "
            "Järjestelmä on tekoäly jos se käyttää koneoppimista tai päättelypohjaisia algoritmeja."
        )
    else:
        is_ai_note = "Järjestelmä on EU AI Actin mukainen tekoälyjärjestelmä (Art. 3(1))."

    # 2. Riskiluokittelu kuvauksen perusteella
    risk_result: dict[str, Any] = {"risk_level": "minimal", "confidence": 0.5}
    if data.system_description or data.system_name:
        risk_result = classify_risk(
            description=data.system_description,
            name=data.system_name,
            department=data.system_department,
        )

    # Annex III -valinnat nostavat riskitason korkean riskin tasolle
    matched_domains = [d for d in data.annex_iii_domains if d in _ANNEX_III_DOMAINS]
    if matched_domains and risk_result["risk_level"] not in ("prohibited", "high"):
        risk_result["risk_level"] = "high"

    risk_level = risk_result["risk_level"]
    risk_level_fi = _RISK_LEVEL_FI.get(risk_level, risk_level)

    # 3. Tarvitaanko FRIA?
    # Art. 27: pakollinen korkean riskin järjestelmille ENNEN käyttöönottoa julkisessa käytössä
    fria_required = False
    fria_required_reason = ""

    if risk_level == "prohibited":
        fria_required = False
        fria_required_reason = (
            "Kielletty käytäntö (Art. 5) — järjestelmää ei saa ottaa käyttöön. "
            "FRIA ei ole relevantti, koska käyttöönotto on kielletty."
        )
    elif risk_level == "high" and data.is_public_authority:
        fria_required = True
        fria_required_reason = (
            "FRIA pakollinen (Art. 27): korkean riskin tekoälyjärjestelmä + julkisoikeudellinen toimija. "
            "Arviointi on tehtävä ennen käyttöönottoa ja päivitettävä merkittävien muutosten yhteydessä."
        )
    elif risk_level == "high" and not data.is_public_authority:
        fria_required = False
        fria_required_reason = (
            "Korkean riskin järjestelmä, mutta deployer ei ole julkisoikeudellinen toimija. "
            "Art. 27 ei suoraan velvoita, mutta FRIA on vahvasti suositeltava. "
            "Tarkista kansalliset lisävelvoitteet."
        )
    elif risk_level in ("limited", "minimal"):
        fria_required = False
        fria_required_reason = (
            f"Riskitaso {risk_level_fi.lower()} — Art. 27 mukainen pakollinen FRIA ei koske. "
            "Vapaaehtoinen FRIA on suositeltava avoimuuden lisäämiseksi."
        )

    # 4. Onko ilmoitusvelvollisuus?
    reporting_required = risk_level == "high"
    reporting_note: str
    if reporting_required:
        reporting_note = (
            "Korkean riskin järjestelmä on rekisteröitävä EU-tietokantaan (Art. 49). "
            "Suomessa markkinavalvontaviranomainen on Traficom."
        )
    else:
        reporting_note = "Pakollista ilmoitusvelvollisuutta ei ole tällä riskitasolla."

    # 5. Seuraavat askeleet
    next_steps: list[str] = []
    applicable_articles: list[str] = []

    if data.is_ai_system == "no":
        next_steps = [
            "Dokumentoi arvioinnin tulos sisäisesti",
            "Tarkista uudelleen jos järjestelmä muuttuu merkittävästi",
        ]
    elif data.is_ai_system == "unsure":
        next_steps = [
            "Pyydä lainopillinen arvio Art. 3(1) soveltuvuudesta",
            "Tunnista käytettävät algoritmit ja oppimismenetelmät",
            "Ota yhteyttä Traficomiin epäselvissä tilanteissa",
        ]
        applicable_articles = ["Art. 3(1)"]
    elif risk_level == "prohibited":
        next_steps = [
            "Keskeytä järjestelmän käyttöönotto välittömästi",
            "Pyydä oikeudellinen arvio kielletyn käytännön soveltuvuudesta",
            "Dokumentoi arviointi ja päätös",
        ]
        applicable_articles = ["Art. 5"]
    elif risk_level == "high":
        applicable_articles = ["Art. 9", "Art. 10", "Art. 11", "Art. 13", "Art. 14", "Art. 27", "Art. 43", "Art. 49"]
        if fria_required:
            next_steps.append("Käynnistä FRIA-arviointi (Art. 27) — pakollinen ennen käyttöönottoa")
        else:
            next_steps.append("Harkitse vapaaehtoista FRIA-arviointia (Art. 27)")
        next_steps.extend([
            "Laadi riskienhallintajärjestelmä (Art. 9)",
            "Varmista datan laatu ja edustavuus (Art. 10)",
            "Laadi tekninen dokumentaatio (Art. 11)",
            "Varmista läpinäkyvyys ja selitettävyys (Art. 13)",
            "Varmista ihmisvalvonta (Art. 14)",
            "Tee vaatimustenmukaisuusarviointi (Art. 43)",
            f"Rekisteröi järjestelmä EU-tietokantaan (Art. 49) — Traficom, Suomi",
        ])
        if data.is_public_authority:
            next_steps.append("Tarkista hallintolain (434/2003) vaatimukset")
    elif risk_level == "limited":
        applicable_articles = ["Art. 50"]
        next_steps = [
            "Varmista käyttäjien tiedottaminen tekoälystä (Art. 50)",
            "Harkitse vapaaehtoista FRIA:ta avoimuuden lisäämiseksi",
            "Pidä sisäinen dokumentaatio ajan tasalla",
        ]
    else:  # minimal
        next_steps = [
            "Sisäinen dokumentaatio riittää",
            "Seuraa EU AI Act -kehitystä — velvoitteet voimaan 2.8.2026",
            "Harkitse vapaaehtoisia hyvän käytännön toimenpiteitä",
        ]
        applicable_articles = []

    return PrescreenResult(
        is_ai=is_ai,
        is_ai_note=is_ai_note,
        risk_level=risk_level,
        risk_level_fi=risk_level_fi,
        fria_required=fria_required,
        fria_required_reason=fria_required_reason,
        reporting_required=reporting_required,
        reporting_note=reporting_note,
        next_steps=next_steps,
        applicable_articles=applicable_articles,
        matched_domains=matched_domains,
        confidence=round(risk_result.get("confidence", 0.5), 2),
    )
