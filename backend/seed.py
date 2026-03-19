from __future__ import annotations

"""Seeding — luo esimerkkidata Tampereen AI-järjestelmillä.

Esimerkit perustuvat todellisiin Tampereen kaupungin AI-pilotteihin.
"""

import asyncio
from typing import Any

from .auth import hash_password
from .config import settings
from .database import (
    get_db,
    init_db,
    org_get_or_create,
    system_create,
    system_list,
    user_create,
    user_exists,
    user_get_by_username,
)
from .services.transparency import calculate_transparency_score

# ---------------------------------------------------------------------------
# Esimerkkijärjestelmät — Tampereen kaupunki
# ---------------------------------------------------------------------------

EXAMPLE_SYSTEMS: list[dict[str, Any]] = [
    {
        "name": "Tampereen kaupungin asiakaspalveluchatbot",
        "description": (
            "Tekoälypohjainen chatbot, joka vastaa kaupunkilaisten yleisimpiin kysymyksiin "
            "kaupungin palveluista, aukioloajoista ja neuvoo oikean palvelupisteen löytämisessä. "
            "Järjestelmä hyödyntää suurta kielimallia (LLM) luonnollisen kielen ymmärtämiseen. "
            "Chatbot ei tee sitovia päätöksiä vaan ohjaa käyttäjän oikean viranomaisen luo."
        ),
        "purpose": "Kaupunkilaisten neuvonta ja ohjaus kaupungin palveluihin",
        "department": "Asiakaspalvelu ja viestintä",
        "risk_level": "limited",
        "status": "active",
        "data_sources": ["FAQ-tietokanta", "Kaupungin verkkosivut", "Palveluhakemisto"],
        "transparency_info": (
            "Käyttäjille ilmoitetaan aina, että he ovat tekemisissä tekoälyjärjestelmän kanssa. "
            "Chatbot ohjaa tarvittaessa ihmispalveluun. Art. 52 läpinäkyvyysvelvoite täytetty."
        ),
        "responsible_person": "Digikehitysjohtaja, Tampereen kaupunki",
        "vendor": "Kotimainen ohjelmistotoimittaja",
        "human_oversight": "Asiakaspalvelutiimi valvoo chatbotin toimintaa ja päivittää tietokannan kuukausittain.",
        "deployment_date": "2024-03-01",
        "last_reviewed": "2025-09-01",
        "legal_basis": "Kuntalaki 410/2015, Laki digitaalisten palvelujen tarjoamisesta 306/2019",
        "impact_assessment": (
            "Toteutettu tietosuoja-arviointi (DPIA) 2023. FRIA-arviointi suunniteltu 2026. "
            "Ei korkean riskin käyttötarkoitusta (ei tee sitovia päätöksiä)."
        ),
        "annex_iii_category": "",
        "plain_summary": (
            "Tämä tekoäly auttaa sinua löytämään oikean kaupungin palvelun. Se vastaa yleisimpiin "
            "kysymyksiin ja ohjaa sinut tarvittaessa oikean henkilön puheille. Chatbot ei tee päätöksiä puolestasi."
        ),
        "contact_email": "asiakaspalvelu@tampere.fi",
    },
    {
        "name": "Kaavoituksen analytiikkatyökalu",
        "description": (
            "Tekoälypohjainen työkalu, joka analysoi kaavamuutosehdotuksia ja ennustaa niiden "
            "vaikutuksia liikenteeseen, väestönkasvuun ja palvelutarpeisiin. Hyödyntää paikkatietoja, "
            "väestödataa ja historiallisia kaavapäätöksiä. Järjestelmä tuottaa analyysiraportteja "
            "päätöksenteon tueksi — lopullinen päätös tehdään aina virkamiehen ja luottamushenkilöiden toimesta."
        ),
        "purpose": "Kaavasuunnittelun tukeminen ja vaikutustenarviointi",
        "department": "Kaupunkiympäristö ja maankäyttö",
        "risk_level": "limited",
        "status": "active",
        "data_sources": [
            "Tilastokeskus väestödata",
            "Tampereen paikkatietopalvelu",
            "Liikennevirta-data",
            "Rakennetun ympäristön rekisteri",
        ],
        "transparency_info": (
            "Analyysiraporteissa ilmoitetaan tekoälyn käyttö. Metodologia on dokumentoitu "
            "ja saatavilla. Päätöksenteon tuki — ei automaattisia päätöksiä."
        ),
        "responsible_person": "Kaupunkisuunnittelupäällikkö",
        "vendor": "Tampereen ammattikorkeakoulu (yhteishanke)",
        "human_oversight": (
            "Kaavapäätökset tehdään aina virkamiehen suosituksesta ja luottamuselimen päätöksellä. "
            "Tekoäly tuottaa vain taustamateriaalin."
        ),
        "deployment_date": "2023-09-15",
        "last_reviewed": "2025-06-01",
        "legal_basis": "Maankäyttö- ja rakennuslaki 132/1999, Kuntien yleinen toimiala",
        "impact_assessment": (
            "DPIA tehty 2023. Järjestelmä ei käsittele henkilötietoja suoraan. "
            "Aggregoitu data, yksilöt eivät tunnistettavissa."
        ),
        "annex_iii_category": "",
        "plain_summary": (
            "Tämä työkalu auttaa kaupungin kaavoittajia ennustamaan miten asuinalueet kehittyvät. "
            "Se ei vaikuta suoraan sinuun — päätökset tekevät aina ihmiset."
        ),
        "contact_email": "kaupunkiymparisto@tampere.fi",
    },
    {
        "name": "Rakennuslupien käsittelyn automaatio",
        "description": (
            "Tekoälyjärjestelmä, joka esikäsittelee rakennuslupahakemuksia tarkistamalla "
            "automaattisesti asiakirjojen täydellisyyden, hakemuksen vaatimustenmukaisuuden "
            "suhteessa asemakaavaan sekä luokittelemalla hakemukset kiireellisyysluokkiin. "
            "Järjestelmä käsittelee kansalaisten henkilötietoja ja osallistuu lupaprosessin "
            "alkuvaiheen päätöksentekoon."
        ),
        "purpose": "Rakennuslupaprosessin tehostaminen ja käsittelyajan lyhentäminen",
        "department": "Rakennusvalvonta",
        "risk_level": "high",
        "status": "planned",
        "data_sources": [
            "Rakennuslupajärjestelmä Lupapiste",
            "Asemakaava-aineisto",
            "Väestötietojärjestelmä (rajoitettu)",
            "Kiinteistörekisteri",
        ],
        "transparency_info": (
            "Hakijoille ilmoitetaan automaattisen esikäsittelyn käytöstä. "
            "Kaikista esikäsittelypäätöksistä voi pyytää ihmistarkistuksen. "
            "Valitusmahdollisuus kuntalain mukaisesti."
        ),
        "responsible_person": "Rakennusvalvontapäällikkö",
        "vendor": "Lupapiste Oy (integraatio) + sisäinen kehitys",
        "human_oversight": (
            "Rakennustarkastaja hyväksyy tai hylkää kaikki tekoälyn antamat suositukset ennen "
            "virallisen päätöksen tekemistä. Automaatio koskee vain esikäsittelyä, ei lopullista päätöstä."
        ),
        "deployment_date": "",
        "last_reviewed": "2026-01-15",
        "legal_basis": (
            "Rakentamislaki 751/2023, Hallintolaki 434/2003, "
            "Laki viranomaisten toiminnan julkisuudesta 621/1999"
        ),
        "impact_assessment": (
            "DPIA käynnistetty 2025. FRIA-arviointi pakollinen (korkean riskin järjestelmä, "
            "Art. 27). Vaatimustenmukaisuusarviointi (Art. 43) ennen käyttöönottoa. "
            "EU-tietokantaan rekisteröinti (Art. 49) ennen julkaisua."
        ),
        "annex_iii_category": "essential_services",
        "plain_summary": (
            "Tämä järjestelmä tarkistaa automaattisesti rakennuslupahakemuksesi asiakirjat. "
            "Lopullisen päätöksen tekee aina rakennustarkastaja. Voit aina pyytää ihmisen tekemää uudelleenarviointia."
        ),
        "contact_email": "rakennusvalvonta@tampere.fi",
    },
]


async def run_seed() -> None:
    """Ajaa seedauksen — luo organisaatio, admin-käyttäjä ja esimerkkijärjestelmät."""
    async with get_db() as db:
        # Luo organisaatio
        org_name = settings.org_name or "Tampereen kaupunki"
        org_municipality = settings.org_municipality or "Tampere"
        org_id = await org_get_or_create(db, org_name, org_municipality)
        print(f"Organisaatio: {org_name} ({org_id[:8]}...)")

        # Luo admin-käyttäjä jos ei ole
        # Jos salasana on oletusarvo "admin", pakota salasanan vaihto ensimmäisellä kirjautumisella
        is_default_password = settings.admin_password == "admin"
        if not await user_exists(db):
            admin = await user_create(
                db,
                org_id=org_id,
                username="admin",
                email="admin@example.com",
                hashed_password=hash_password(settings.admin_password),
                role="admin",
                must_change_password=is_default_password,
            )
            if is_default_password:
                print("Admin-käyttäjä luotu: admin / admin")
                print("VAROITUS: Oletussalasana 'admin' — salasanavaihto pakollinen kirjautumisessa!")
            else:
                print("Admin-käyttäjä luotu: admin")
        else:
            admin = await user_get_by_username(db, "admin")
            if admin:
                print("Admin-käyttäjä on jo olemassa: admin")

        # Luo esimerkkijärjestelmät jos ei ole
        existing = await system_list(db, org_id=org_id)
        if not existing:
            print("Luodaan esimerkkijärjestelmät...")
            for system_data in EXAMPLE_SYSTEMS:
                system_data["transparency_score"] = calculate_transparency_score(system_data)
                system = await system_create(db, org_id=org_id, data=system_data)
                print(f"  + {system['name'][:50]} [{system['risk_level']}]")
            print(f"Luotu {len(EXAMPLE_SYSTEMS)} esimerkkijärjestelmää.")
        else:
            print(f"Järjestelmiä on jo {len(existing)} kpl — ohitetaan esimerkit.")

    print("Seedaus valmis.")


if __name__ == "__main__":
    asyncio.run(run_seed())
