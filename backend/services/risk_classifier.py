from __future__ import annotations

"""Riskiluokittelija — EU AI Act Annex III ja Art. 5 (kielletyt käytännöt).

Avainsanapohjainen luokittelu suomenkielisille kuvauksille.
"""

from typing import Any

# ---------------------------------------------------------------------------
# Kielletyt käytännöt (Art. 5)
# ---------------------------------------------------------------------------

PROHIBITED_KEYWORDS: list[str] = [
    "sosiaalinen pisteytys",
    "social scoring",
    "biometrinen tunnistus reaaliajassa",
    "real-time biometric identification",
    "real-time biometric",
    "manipulointi alitajuisesti",
    "subliminal manipulation",
    "hyödyntää haavoittuvuuksia",
    "exploit vulnerabilities",
    "käyttäytymisen manipulointi",
    "mass surveillance",
    "joukkorekisteri",
    "poliittinen profilointi",
    "uskonnollinen profilointi",
]

# ---------------------------------------------------------------------------
# Korkean riskin käyttöalueet (Annex III)
# ---------------------------------------------------------------------------

HIGH_RISK_CATEGORIES: dict[str, list[str]] = {
    "education": [
        "oppilaan arviointi",
        "koulutusarviointi",
        "pääsy koulutukseen",
        "opiskelijavalinta",
        "tenttiarviointi automaat",
        # English
        "student assessment",
        "exam scoring",
        "educational evaluation",
        "admission",
    ],
    "employment": [
        "rekrytointi",
        "työnhakija",
        "palkkaaminen",
        "irtisanominen",
        "palkkaus päätös",
        "suorituksen arviointi",
        "hr-päätös",
        "työsuhteen hallinta",
        "automaattinen paatoksenteko",
        "automaattinen päätöksenteko",
        # English
        "recruitment",
        "hiring",
        "cv screening",
        "candidate scoring",
        "hr decision",
        "job application",
        "performance evaluation",
    ],
    "essential_services": [
        "luottoluokitus",
        "luottopäätös",
        "lainan myöntäminen",
        "vakuutusmaksu",
        "sosiaalietuudet",
        "sosiaaliturva",
        "sairaanhoito päätös",
        "terveydenhuolto päätös",
        "hätäpalvelu priorisointi",
        # English
        "credit scoring",
        "social benefits",
        "welfare",
        "healthcare decision",
        "emergency prioritization",
    ],
    "law_enforcement": [
        "lainvalvonta",
        "rikoksen ennustaminen",
        "predictive policing",
        "profilointi rikostutkinta",
        "sakko",
        "poliisi",
        "rikosanalyysi",
        "uhka-arvio henkilöstä",
        # English
        "law enforcement",
        "crime prediction",
        "police",
        "criminal profiling",
    ],
    "migration": [
        "turvapaikka",
        "maahanmuutto",
        "viisumi päätös",
        "oleskelulupa",
        "rajaturvallisuus",
        "viisumihakemus automaat",
        # English
        "asylum",
        "immigration",
        "visa",
        "border control",
    ],
    "justice": [
        "oikeuden päätös",
        "tuomio",
        "rangaistus",
        "riskiarvio rikollinen",
        "oikeudellinen ratkaisu",
    ],
    "infrastructure": [
        "kriittinen infrastruktuuri",
        "sähköverkko",
        "vesihuolto",
        "liikenteen hallinta",
        "tietoverkkoturvallisuus",
        # English
        "critical infrastructure",
        "power grid",
        "water supply",
        "traffic management",
    ],
    "biometric": [
        "kasvontunnistus",
        "biometrinen tunnistus",
        "sormenjälki tunnistus",
        "äänentunnistus",
        "iirisskannaus",
        "kävelytavan tunnistus",
        # English
        "facial recognition",
        "face recognition",
        "fingerprint",
        "iris scan",
        "voice recognition",
        "biometric identification",
    ],
    "medical_devices": [
        "lääkinnällinen laite",
        "diagnoosi automaat",
        "hoitosuositus automaat",
        "lääketieteellinen päätös",
    ],
}

# ---------------------------------------------------------------------------
# Rajallinen riski (Art. 52 — läpinäkyvyysvelvoitteet)
# ---------------------------------------------------------------------------

LIMITED_RISK_KEYWORDS: list[str] = [
    "chatbot",
    "chat bot",
    "virtuaalinen assistentti",
    "virtual assistant",
    "deepfake",
    "syväväärennös",
    "suosittelu",
    "recommendation",
    "ennustava analytiikka",
    "predictive analytics",
    "tunnistaa käyttäjä",
    "personalisointi",
    "personalization",
    "automatisoitu sisältö",
    "generoitu teksti",
    "tekstigeneraat",
    "kuvanmuokkaus ai",
    # English
    "generated text",
    "content generation",
]

# ---------------------------------------------------------------------------
# Luokittelufunktio
# ---------------------------------------------------------------------------


def classify_risk(
    description: str, name: str = "", department: str = ""
) -> dict[str, Any]:
    """Luokittelee tekoälyjärjestelmän riskitason avainsanojen perusteella.

    Args:
        description: Järjestelmän kuvaus.
        name: Järjestelmän nimi.
        department: Osasto jolla järjestelmä on käytössä.

    Returns:
        Sanakirja: risk_level, confidence, annex_iii_category, reasoning, matched_keywords.
    """
    text = f"{name} {description} {department}".lower()
    # Normalisoi suomalaiset erikoismerkit varmuuden vuoksi
    text_ascii = text.replace("ä", "a").replace("ö", "o").replace("å", "a").replace("ü", "u")
    text = f"{text} {text_ascii}"  # Hae molemmista

    # 1. Kielletyt käytännöt
    prohibited_matches = [kw for kw in PROHIBITED_KEYWORDS if kw in text]
    if prohibited_matches:
        return {
            "risk_level": "prohibited",
            "confidence": 0.95,
            "annex_iii_category": "prohibited_practice",
            "reasoning": "Järjestelmä sisältää EU AI Act Art. 5 mukaisia kiellettyjä käytäntöjä.",
            "matched_keywords": prohibited_matches,
        }

    # 2. Korkea riski — Annex III
    best_category = ""
    best_matches: list[str] = []
    for cat, keywords in HIGH_RISK_CATEGORIES.items():
        matches = [kw for kw in keywords if kw in text]
        if len(matches) > len(best_matches):
            best_matches = matches
            best_category = cat

    if best_matches:
        confidence = min(0.5 + len(best_matches) * 0.15, 0.92)
        return {
            "risk_level": "high",
            "confidence": round(confidence, 2),
            "annex_iii_category": best_category,
            "reasoning": (
                f"Järjestelmä sisältää Annex III -kategoriaan '{best_category}' viittaavia piirteitä. "
                "Korkean riskin järjestelmä vaatii vaatimustenmukaisuusarvioinnin (Art. 43) ja FRIA:n (Art. 27)."
            ),
            "matched_keywords": best_matches,
        }

    # 3. Rajallinen riski
    limited_matches = [kw for kw in LIMITED_RISK_KEYWORDS if kw in text]
    if limited_matches:
        confidence = min(0.5 + len(limited_matches) * 0.1, 0.85)
        return {
            "risk_level": "limited",
            "confidence": round(confidence, 2),
            "annex_iii_category": "",
            "reasoning": (
                "Järjestelmään sovelletaan EU AI Act Art. 52 mukaisia läpinäkyvyysvelvoitteita. "
                "Käyttäjille on ilmoitettava tekoälyn käytöstä."
            ),
            "matched_keywords": limited_matches,
        }

    # 4. Minimaalinen riski (oletus)
    return {
        "risk_level": "minimal",
        "confidence": 0.70,
        "annex_iii_category": "",
        "reasoning": (
            "Järjestelmä ei vaikuta kuuluvan korkean tai rajallisen riskin luokkaan. "
            "Minimaalisen riskin järjestelmiin ei sovelleta erityisiä EU AI Act -vaatimuksia, "
            "mutta hyvät käytännöt suositellaan."
        ),
        "matched_keywords": [],
    }


def get_annex_iii_categories() -> list[dict[str, Any]]:
    """Palauttaa Annex III -kategoriat kuvauksineen."""
    return [
        {
            "id": "education",
            "name": "Koulutus (Annex III §3)",
            "description": "Pääsy koulutukseen tai oppilaitosten käytön valvonta",
        },
        {
            "id": "employment",
            "name": "Työllisyys ja henkilöstöhallinto (Annex III §4)",
            "description": "Rekrytointi, irtisanominen, suorituksen arviointi, tehtävien seuranta",
        },
        {
            "id": "essential_services",
            "name": "Olennaiset yksityiset ja julkiset palvelut (Annex III §5)",
            "description": "Luottoluokitus, sosiaalietuudet, terveydenhuolto, hätäpalvelut",
        },
        {
            "id": "law_enforcement",
            "name": "Lainvalvonta (Annex III §6)",
            "description": "Yksilöiden riskiarviointi, polygrafin käyttö, profilointi",
        },
        {
            "id": "migration",
            "name": "Maahanmuutto, turvapaikka ja raja (Annex III §7)",
            "description": "Viisumit, oleskeluluvat, turvapaikka, rajaturvallisuus",
        },
        {
            "id": "justice",
            "name": "Oikeuslaitos ja demokratia (Annex III §8)",
            "description": "Oikeudellisten päätösten tukeminen",
        },
        {
            "id": "infrastructure",
            "name": "Kriittinen infrastruktuuri (Annex III §2)",
            "description": "Sähkö, vesi, lämpö, liikenne, internet",
        },
        {
            "id": "biometric",
            "name": "Biometrinen tunnistus (Annex III §1)",
            "description": "Kasvontunnistus, sormenjälki, iiris, kävelytapa",
        },
        {
            "id": "medical_devices",
            "name": "Lääkinnälliset laitteet (Annex III, liittyy MDR)",
            "description": "Diagnoosin tai hoidon tukeminen",
        },
        {
            "id": "prohibited_practice",
            "name": "Kielletty käytäntö (Art. 5)",
            "description": "Sosiaalinen pisteytys, reaaliaikainen biometriikka, manipulointi",
        },
    ]
