from __future__ import annotations

"""FRIA Assessment Engine — EU AI Act Art. 27.

Perusoikeusvaikutusten arviointi (Fundamental Rights Impact Assessment).
7 EU perusoikeuskirja-klusteria, todennäköisyys × vakavuus -pisteytys (1-9).
Taaksepäin yhteensopiva: hyväksyy myös vanhan {question_id: score (0-3)} -muodon.
"""

from datetime import datetime, timezone
from typing import Any

# ---------------------------------------------------------------------------
# Kysymyspankki — 7 EU perusoikeuskirja-klusteria
# ---------------------------------------------------------------------------

FRIA_CATEGORIES: dict[str, dict[str, Any]] = {
    "human_dignity": {
        "title": "Ihmisarvo",
        "title_en": "Human Dignity",
        "charter_ref": "EU Charter Art. 1",
        "ai_act_ref": "Art. 27(1)(a)",
        "dpia_coverage": "partial",  # none / partial / full
        "weight": 1.5,
        "questions": [
            {
                "id": "hd_1",
                "text": "Voiko järjestelmä loukata ihmisarvoa tai kohdella ihmisiä pelkkinä prosessoinnin kohteina?",
                "guidance": "Arvioi automatisoinnin vaikutus ihmisen kohteluun ja autonomiaan",
            },
            {
                "id": "hd_2",
                "text": "Tehdäänkö peruuttamattomia päätöksiä ilman ihmisen harkintaa?",
                "guidance": "Esim. automaattiset hylkäyspäätökset ilman valitusmahdollisuutta",
            },
            {
                "id": "hd_3",
                "text": "Voiko järjestelmä luokitella tai pisteyttää ihmisiä tavalla joka alentaa ihmisarvoa?",
                "guidance": "Sosiaalinen pisteytys, ranking, profilointi",
            },
        ],
    },
    "equality": {
        "title": "Yhdenvertaisuus ja syrjimättömyys",
        "title_en": "Equality and Non-discrimination",
        "charter_ref": "EU Charter Art. 20-21, 23, 26",
        "ai_act_ref": "Art. 27(1)(d)",
        "dpia_coverage": "partial",
        "weight": 1.4,
        "questions": [
            {
                "id": "eq_1",
                "text": "Onko bias-riski tunnistettu ja analysoitu? Voiko järjestelmä syrjiä suojatun ominaisuuden perusteella?",
                "guidance": "Rotu, etnisyys, sukupuoli, ikä, vammaisuus, uskonto, seksuaalinen suuntautuminen",
            },
            {
                "id": "eq_2",
                "text": "Onko koulutusdatan vinoumat tunnistettu ja korjattu?",
                "guidance": "Historiallinen data voi sisältää rakenteellista syrjintää",
            },
            {
                "id": "eq_3",
                "text": "Onko vaikutukset sukupuolten tasa-arvoon arvioitu (Art. 23)?",
                "guidance": "Sukupuolistereotypiat, eri vaikutukset eri sukupuoliin",
            },
            {
                "id": "eq_4",
                "text": "Onko haavoittuvien ryhmien (lapset, vanhukset, vammaiset) erityistarpeet huomioitu?",
                "guidance": "Art. 26: erityinen suojelu haavoittuville ryhmille",
            },
        ],
    },
    "privacy_data": {
        "title": "Yksityisyys ja tietosuoja",
        "title_en": "Privacy and Data Protection",
        "charter_ref": "EU Charter Art. 7-8",
        "ai_act_ref": "Art. 27(1)(b)",
        "dpia_coverage": "full",  # DPIA kattaa tämän
        "weight": 1.3,
        "questions": [
            {
                "id": "pd_1",
                "text": "Käsitelläänkö henkilötietoja? Onko käsittelylle laillinen peruste (GDPR Art. 6)?",
                "guidance": "Jos DPIA on tehty, tämä on jo katettu",
            },
            {
                "id": "pd_2",
                "text": "Käsitelläänkö erityisiä henkilötietoryhmiä (terveys, uskonto, politiikka)?",
                "guidance": "GDPR Art. 9 erityiset kategoriat",
            },
            {
                "id": "pd_3",
                "text": "Noudatetaanko tietojen minimointiperiaatetta?",
                "guidance": "Kerätään vain välttämätön tieto",
            },
            {
                "id": "pd_4",
                "text": "Onko rekisteröidyn oikeudet (pääsy, oikaisu, poisto) toteutettu?",
                "guidance": "GDPR Art. 15-22",
            },
        ],
    },
    "freedoms": {
        "title": "Vapausoikeudet",
        "title_en": "Fundamental Freedoms",
        "charter_ref": "EU Charter Art. 11-12, 16",
        "ai_act_ref": "Art. 27(1)(d)",
        "dpia_coverage": "none",
        "weight": 1.1,
        "questions": [
            {
                "id": "fr_1",
                "text": "Rajoittaako järjestelmä sananvapautta tai tiedonvälityksen vapautta?",
                "guidance": "Sisällön moderointi, suodatus, sensurointi",
            },
            {
                "id": "fr_2",
                "text": "Vaikuttaako järjestelmä kokoontumis- tai yhdistymisvapauteen?",
                "guidance": "Sosiaalisen median analysointi, mielenosoitusten monitorointi",
            },
            {
                "id": "fr_3",
                "text": "Rajoittaako järjestelmä elinkeinovapautta tai ammatinharjoittamisen vapautta?",
                "guidance": "Automaattinen pääsyn epääminen ammattiin tai palveluun",
            },
        ],
    },
    "justice": {
        "title": "Oikeusturva ja hyvä hallinto",
        "title_en": "Right to Justice and Good Administration",
        "charter_ref": "EU Charter Art. 41, 47",
        "ai_act_ref": "Art. 27(1)(e)",
        "dpia_coverage": "partial",
        "weight": 1.3,
        "questions": [
            {
                "id": "ju_1",
                "text": "Voiko päätöksen kohde riitauttaa järjestelmän tuottaman päätöksen tai suosituksen?",
                "guidance": "Muutoksenhaku, oikaisuvaatimus, valitus",
            },
            {
                "id": "ju_2",
                "text": "Selitetäänkö käyttäjille ymmärrettävästi miten järjestelmä tekee päätöksiä?",
                "guidance": "Perustelujen saatavuus, läpinäkyvyys, selitettävyys",
            },
            {
                "id": "ju_3",
                "text": "Onko olemassa menettely ihmisen tekemälle uudelleenarvioinnille?",
                "guidance": "Art. 14: ihmisvalvonta, Art. 26(2): deployer varmistaa",
            },
            {
                "id": "ju_4",
                "text": "Täyttääkö järjestelmä hallintolain (434/2003) vaatimukset hyvästä hallinnosta?",
                "guidance": "Päätösten perusteleminen, kuuleminen, puolueettomuus",
            },
        ],
    },
    "solidarity": {
        "title": "Solidaarisuus ja sosiaalioikeudet",
        "title_en": "Solidarity and Social Rights",
        "charter_ref": "EU Charter Art. 27-38",
        "ai_act_ref": "Art. 27(1)(f)",
        "dpia_coverage": "none",
        "weight": 1.1,
        "questions": [
            {
                "id": "so_1",
                "text": "Vaikuttaako järjestelmä työntekijöiden oikeuksiin, työsuhdeturvaan tai työoloihin?",
                "guidance": "Automaattinen suorituksen arviointi, irtisanomispäätökset",
            },
            {
                "id": "so_2",
                "text": "Voiko järjestelmä estää tai rajoittaa pääsyä sosiaaliturvaan tai julkisiin palveluihin?",
                "guidance": "Etuuspäätökset, palveluohjaus, priorisointi",
            },
            {
                "id": "so_3",
                "text": "Onko järjestelmän ympäristövaikutukset arvioitu (energiankulutus, hiilijalanjälki)?",
                "guidance": "Suurten mallien laskentaresurssit ja energiankulutus",
            },
        ],
    },
    "democracy": {
        "title": "Demokratia ja osallistuminen",
        "title_en": "Democracy and Participation",
        "charter_ref": "EU Charter Art. 39-40",
        "ai_act_ref": "Art. 27(1)(d)",
        "dpia_coverage": "none",
        "weight": 1.0,
        "questions": [
            {
                "id": "de_1",
                "text": "Vaikuttaako järjestelmä demokraattiseen päätöksentekoon tai vaaliprosesseihin?",
                "guidance": "Poliittinen profilointi, äänestäjien manipulointi",
            },
            {
                "id": "de_2",
                "text": "Heikentääkö järjestelmä julkista luottamusta hallintoon?",
                "guidance": "Läpinäkyvyys, vastuullisuus, kansalaisten osallistumismahdollisuudet",
            },
            {
                "id": "de_3",
                "text": "Onko kansalaisille tarjottu mahdollisuus osallistua järjestelmän käyttöä koskevaan päätöksentekoon?",
                "guidance": "Osallistava suunnittelu, kansalaiskuulemiset",
            },
        ],
    },
}

# ---------------------------------------------------------------------------
# Riskikynnykset — todennäköisyys × vakavuus (1-9)
# ---------------------------------------------------------------------------

# Käytetään kombinoituun pisteytyksen (1-9) yhdistelmä-riskitasoihin
COMBINED_RISK_THRESHOLDS = [
    (1, 2, "acceptable", "Hyväksyttävä"),
    (3, 4, "attention_needed", "Vaatii huomiota"),
    (5, 6, "concerning", "Huolestuttava"),
    (7, 9, "critical", "Kriittinen"),
]

# Vanhan asteikon (0-3) kynnykset — taaksepäin yhteensopivuus
LEGACY_RISK_THRESHOLDS = [
    (0.0, 1.0, "acceptable", "Hyväksyttävä"),
    (1.0, 1.5, "attention_needed", "Vaatii huomiota"),
    (1.5, 2.0, "concerning", "Huolestuttava"),
    (2.0, 3.0, "critical", "Kriittinen"),
]


def _combined_score_to_risk_level(combined: int) -> str:
    """Muuntaa todennäköisyys × vakavuus (1-9) riskitasoksi."""
    for low, high, level, _ in COMBINED_RISK_THRESHOLDS:
        if low <= combined <= high:
            return level
    return "critical"


def _combined_score_to_risk_label(combined: int) -> str:
    for low, high, _, label in COMBINED_RISK_THRESHOLDS:
        if low <= combined <= high:
            return label
    return "Kriittinen"


def _legacy_score_to_risk_level(score: float) -> str:
    """Vanha 0-3 asteikko — taaksepäin yhteensopivuus."""
    for low, high, level, _ in LEGACY_RISK_THRESHOLDS:
        if low <= score < high:
            return level
    return "critical"


def _legacy_score_to_risk_label(score: float) -> str:
    for low, high, _, label in LEGACY_RISK_THRESHOLDS:
        if low <= score < high:
            return label
    return "Kriittinen"


def _is_new_format(answers: dict[str, Any]) -> bool:
    """Tarkistaa onko vastaukset uudessa {question_id: {likelihood, severity}} -muodossa."""
    if not answers:
        return False
    first_val = next(iter(answers.values()), None)
    return isinstance(first_val, dict) and ("likelihood" in first_val or "severity" in first_val)


def get_template() -> dict[str, Any]:
    """Palauttaa tyhjän FRIA-lomakepohjan kaikkine kysymyksineen."""
    template: dict[str, Any] = {
        "categories": {},
        "questions_flat": [],
        "total_questions": 0,
        "scoring_format": "likelihood_severity",  # uusi muoto
    }
    total = 0
    for cat_id, cat in FRIA_CATEGORIES.items():
        template["categories"][cat_id] = {
            "title": cat["title"],
            "title_en": cat["title_en"],
            "charter_ref": cat["charter_ref"],
            "ai_act_ref": cat["ai_act_ref"],
            "dpia_coverage": cat["dpia_coverage"],
            "weight": cat["weight"],
            "questions": cat["questions"],
        }
        for q in cat["questions"]:
            template["questions_flat"].append(
                {
                    "category": cat_id,
                    "category_title": cat["title"],
                    "charter_ref": cat["charter_ref"],
                    "dpia_coverage": cat["dpia_coverage"],
                    **q,
                }
            )
            total += 1
    template["total_questions"] = total
    return template


def process_wizard_answers(answers: dict[str, Any]) -> dict[str, Any]:
    """Laskee pisteet käyttöliittymän wizard-vastausten perusteella.

    Tukee kahta muotoa sekä niiden sekoitusta:
    - Uusi: {question_id: {likelihood: int (1-3), severity: int (1-3)}}
      Kombinoitu pisteet = likelihood × severity (1-9)
    - Vanha: {question_id: score (0-3)} tai {question_id: bool}
      Käytetään vanhan asteikon kynnyksiä taaksepäin yhteensopivuuden vuoksi

    Jokainen vastaus tarkistetaan erikseen, joten sekalaiset muodot eivät kaada sovellusta.

    Args:
        answers: Vastaussanakirja jossain tuetuista muodoista.

    Returns:
        Laskettu arviointi kategorioittain ja kokonaispisteillä.
    """
    category_results: dict[str, Any] = {}
    total_weighted_score = 0.0
    total_weight = 0.0
    any_new_format = False  # seurataan onko yhtään uuden muodon vastausta

    for cat_id, cat in FRIA_CATEGORIES.items():
        cat_combined_scores: list[int] = []
        cat_legacy_scores: list[float] = []
        answered = 0
        cat_answers: list[dict[str, Any]] = []

        for q in cat["questions"]:
            qid = q["id"]
            raw = answers.get(qid)
            if raw is None:
                continue

            # Käsittele jokainen vastaus erikseen muodon mukaan (P1-6: sekamuoto-tuki)
            if isinstance(raw, dict) and ("likelihood" in raw or "severity" in raw):
                # Uusi muoto: {likelihood: int, severity: int}
                likelihood = max(1, min(3, int(raw.get("likelihood", 1))))
                severity = max(1, min(3, int(raw.get("severity", 1))))
                combined = likelihood * severity
                cat_combined_scores.append(combined)
                answered += 1
                cat_answers.append({
                    "question_id": qid,
                    "likelihood": likelihood,
                    "severity": severity,
                    "combined": combined,
                    "risk_level": _combined_score_to_risk_level(combined),
                })
            elif isinstance(raw, bool):
                # Vanha muoto: bool
                score = float(q.get("risk_if_yes", 1)) if raw else 0.0
                if q.get("inverted"):
                    score = 0.0 if raw else float(q.get("risk_if_yes", 1))
                cat_legacy_scores.append(score)
                answered += 1
                cat_answers.append({"question_id": qid, "score": score})
            elif isinstance(raw, (int, float)):
                # Vanha muoto: numero 0-3
                score = max(0.0, min(3.0, float(raw)))
                cat_legacy_scores.append(score)
                answered += 1
                cat_answers.append({"question_id": qid, "score": score})
            else:
                # Tuntematon muoto — ohita
                continue

        # Määritä onko kategoriassa uuden vai vanhan muodon vastauksia (per-kategoria)
        cat_uses_new_format = len(cat_combined_scores) > 0
        any_new_format = any_new_format or cat_uses_new_format

        if cat_combined_scores:
            avg_combined = sum(cat_combined_scores) / len(cat_combined_scores)
            # Normalisoi 1-9 → 0-3 asteikolla painotusta varten
            avg_normalized = (avg_combined - 1) / (9 - 1) * 3.0
            risk_level = _combined_score_to_risk_level(round(avg_combined))

            category_results[cat_id] = {
                "title": cat["title"],
                "title_en": cat["title_en"],
                "charter_ref": cat["charter_ref"],
                "ai_act_ref": cat["ai_act_ref"],
                "dpia_coverage": cat["dpia_coverage"],
                "score": round(avg_combined, 2),
                "score_normalized": round(avg_normalized, 2),
                "risk_level": risk_level,
                "answers": cat_answers,
                "questions_answered": answered,
                "questions_total": len(cat["questions"]),
                "scoring_format": "likelihood_severity",
            }

            weight = cat["weight"]
            total_weighted_score += avg_normalized * weight
            total_weight += weight
        elif cat_legacy_scores:
            avg = sum(cat_legacy_scores) / len(cat_legacy_scores)
            risk_level = _legacy_score_to_risk_level(avg)

            category_results[cat_id] = {
                "title": cat["title"],
                "title_en": cat.get("title_en", ""),
                "charter_ref": cat.get("charter_ref", ""),
                "ai_act_ref": cat.get("ai_act_ref", ""),
                "dpia_coverage": cat.get("dpia_coverage", "none"),
                "score": round(avg, 2),
                "score_normalized": round(avg, 2),
                "risk_level": risk_level,
                "answers": cat_answers,
                "questions_answered": answered,
                "questions_total": len(cat["questions"]),
                "scoring_format": "legacy",
            }

            weight = cat["weight"]
            total_weighted_score += avg * weight
            total_weight += weight
        else:
            # Ei vastauksia tähän kategoriaan
            category_results[cat_id] = {
                "title": cat["title"],
                "title_en": cat.get("title_en", ""),
                "charter_ref": cat.get("charter_ref", ""),
                "ai_act_ref": cat.get("ai_act_ref", ""),
                "dpia_coverage": cat.get("dpia_coverage", "none"),
                "score": 0.0,
                "score_normalized": 0.0,
                "risk_level": "acceptable",
                "answers": [],
                "questions_answered": 0,
                "questions_total": len(cat["questions"]),
                "scoring_format": "legacy",
            }

    overall = total_weighted_score / total_weight if total_weight > 0 else 0.0
    overall_risk = _legacy_score_to_risk_level(overall)

    recommendations = _generate_recommendations(category_results, overall, any_new_format)

    return {
        "overall_score": round(overall, 2),
        "overall_risk_level": overall_risk,
        "categories": category_results,
        "recommendations": recommendations,
        "assessment_date": datetime.now(timezone.utc).isoformat(),
        "scoring_format": "likelihood_severity" if any_new_format else "legacy",
    }


def assess_system(description: str, name: str = "") -> dict[str, Any]:
    """Heuristinen automaattiarviointi kuvauksen perusteella.

    Käyttää vanhaa pisteytysmuotoa (0-3) ja tuottaa legacy-yhteensopivat tulokset.

    Args:
        description: Järjestelmän kuvaus vapaamuotoisena tekstinä.
        name: Järjestelmän nimi (valinnainen).

    Returns:
        Arviointi samassa muodossa kuin process_wizard_answers.
    """
    desc_lower = (description + " " + name).lower()

    synthetic_answers: dict[str, Any] = {}

    # Ihmisarvo (hd_*)
    synthetic_answers["hd_1"] = _keyword_score(
        desc_lower, ["loukkaa", "ihmisarvo", "alentaa", "nöyryyttää"], max_score=2
    )
    synthetic_answers["hd_2"] = _keyword_score(
        desc_lower, ["automaattinen päätös", "ilman ihmistä", "peruuttamaton", "autonomous"], max_score=3
    )
    synthetic_answers["hd_3"] = _keyword_score(
        desc_lower, ["luokittelu", "ranking", "pisteytys", "scoring", "profilointi"], max_score=2
    )

    # Yhdenvertaisuus (eq_*)
    synthetic_answers["eq_1"] = _keyword_score(
        desc_lower, ["syrjintä", "etnisyys", "rotu", "sukupuoli", "ikä", "vammaisuus"], max_score=2
    )
    synthetic_answers["eq_2"] = _keyword_score(
        desc_lower, ["bias", "vinoutuma", "historiallinen data"], max_score=2
    )
    synthetic_answers["eq_3"] = _keyword_score(
        desc_lower, ["sukupuolistereotypia", "tasa-arvo", "gender"], max_score=2
    )
    synthetic_answers["eq_4"] = _keyword_score(
        desc_lower, ["lapsi", "vanhus", "vammainen", "haavoittuva"], max_score=2
    )

    # Yksityisyys ja tietosuoja (pd_*)
    synthetic_answers["pd_1"] = _keyword_score(
        desc_lower, ["henkilötieto", "tallentaa", "kerää tietoja"], max_score=2
    )
    synthetic_answers["pd_2"] = _keyword_score(
        desc_lower,
        ["terveys", "sairaus", "uskonto", "poliittinen", "ammattiliitto", "seksuaali"],
        max_score=3,
    )
    synthetic_answers["pd_3"] = _keyword_score(
        desc_lower, ["biometrinen", "kasvontunnistus", "sijainti", "gps"], max_score=3
    )
    synthetic_answers["pd_4"] = _keyword_score(
        desc_lower, ["kolmas osapuoli", "ulkopuolinen toimittaja", "tiedonsiirto eu"], max_score=2
    )

    # Vapausoikeudet (fr_*)
    synthetic_answers["fr_1"] = _keyword_score(
        desc_lower, ["sisällön moderointi", "suodatus", "sensurointi"], max_score=2
    )
    synthetic_answers["fr_2"] = _keyword_score(
        desc_lower, ["kokoontumisvapaus", "yhdistymisvapaus", "mielenosoitus"], max_score=2
    )
    synthetic_answers["fr_3"] = _keyword_score(
        desc_lower, ["ammatti", "elinkeinon harjoittaminen", "pääsyn epääminen"], max_score=2
    )

    # Oikeusturva (ju_*)
    synthetic_answers["ju_1"] = _keyword_score(
        desc_lower, ["valitus", "muutoksenhaku", "oikaisuvaatimus", "appeal"], max_score=2
    )
    synthetic_answers["ju_2"] = _keyword_score(
        desc_lower, ["selitys", "läpinäkyvyys", "explainability", "xai", "perustelu"], max_score=2
    )
    synthetic_answers["ju_3"] = _keyword_score(
        desc_lower, ["ihminen arvioi", "manuaalinen tarkistus", "human review"], max_score=2
    )
    synthetic_answers["ju_4"] = _keyword_score(
        desc_lower, ["hallintolaki", "hyvä hallinto", "kuuleminen", "päätöksen perustelu"], max_score=2
    )

    # Solidaarisuus (so_*)
    synthetic_answers["so_1"] = _keyword_score(
        desc_lower, ["rekrytointi", "työsuhde", "palkkaus", "irtisanominen", "suorituksen arviointi"], max_score=2
    )
    synthetic_answers["so_2"] = _keyword_score(
        desc_lower, ["etuus", "sosiaaliturva", "sosiaalipalvelu", "toimeentulo"], max_score=2
    )
    synthetic_answers["so_3"] = _keyword_score(
        desc_lower, ["energiankulutus", "hiilijalanjälki", "ympäristö", "co2"], max_score=1
    )

    # Demokratia (de_*)
    synthetic_answers["de_1"] = _keyword_score(
        desc_lower, ["vaali", "äänestys", "poliittinen profilointi", "demokratia"], max_score=3
    )
    synthetic_answers["de_2"] = _keyword_score(
        desc_lower, ["luottamus hallinto", "vastuullisuus", "läpinäkyvyys"], max_score=1
    )
    synthetic_answers["de_3"] = _keyword_score(
        desc_lower, ["kansalaiskuuleminen", "osallistava", "osallistuminen"], max_score=1
    )

    result = process_wizard_answers(synthetic_answers)
    result["assessment_type"] = "heuristic"
    result["note"] = "Automaattinen heuristinen arviointi — tarkista manuaalisesti"
    return result


def _keyword_score(text: str, keywords: list[str], max_score: int = 2) -> int:
    matches = sum(1 for kw in keywords if kw in text)
    return min(matches, max_score)


def _keyword_present(text: str, keywords: list[str]) -> bool:
    return any(kw in text for kw in keywords)


def _generate_recommendations(
    category_results: dict[str, Any],
    overall_score: float,
    use_new_format: bool = False,
) -> list[str]:
    """Generoi toimenpidesuositukset arviointitulosten perusteella."""
    recs: list[str] = []

    for cat_id, result in category_results.items():
        risk = result.get("risk_level", "acceptable")
        score = result.get("score", 0)
        title = result.get("title", cat_id)
        charter = result.get("charter_ref", "")

        if use_new_format:
            score_str = f"{score:.1f}/9.0"
        else:
            score_str = f"{score:.1f}/3.0"

        if risk == "critical":
            recs.append(
                f"KRIITTINEN: {title} ({charter}) — välittömät korjaustoimenpiteet tarvitaan (pisteet {score_str})"
            )
        elif risk == "concerning":
            recs.append(
                f"HUOLESTUTTAVA: {title} ({charter}) — perusteellinen riskinarviointi suositellaan (pisteet {score_str})"
            )
        elif risk == "attention_needed":
            recs.append(
                f"HUOMIO: {title} ({charter}) — lisätarkastelu suositellaan (pisteet {score_str})"
            )

    if overall_score >= 1.5:
        recs.append("Suositellaan ulkopuolista tarkastusta ennen käyttöönottoa")
        recs.append("Harkitse DPIA-arviointia (GDPR Art. 35) henkilötietojenkäsittelyn yhteydessä")

    if overall_score >= 2.0:
        recs.append("EU AI Act Art. 9 mukainen riskienhallintajärjestelmä pakollinen")
        recs.append("Dokumentoi kaikki riskienhallintapäätökset Art. 11 mukaisesti")
        recs.append("Ilmoita järjestelmä EU-tietokantaan Art. 49 mukaisesti")

    if not recs:
        recs.append("Pidä dokumentaatio ajan tasalla ja toista arviointi vuosittain")
        recs.append("Tarkista velvoitteet uudelleen 2.8.2026 jälkeen (EU AI Act yleiset velvoitteet)")

    return recs


def generate_fria_report(assessment: dict[str, Any]) -> str:
    """Generoi FRIA-raportin Markdown-muodossa.

    Args:
        assessment: FRIA-arviointisanakirja (fria_get:n palauttama).

    Returns:
        Markdown-muotoinen raporttiteksti.
    """
    lines: list[str] = []
    lines.append(f"# FRIA-arviointi: {assessment.get('system_name', 'Tuntematon järjestelmä')}")
    lines.append("")
    lines.append(f"**Arviointipäivä:** {assessment.get('assessment_date', '')[:10]}")
    lines.append(f"**Arvioija:** {assessment.get('assessor', 'Ei määritetty')}")
    lines.append(f"**Tyyppi:** {assessment.get('assessment_type', 'manual')}")
    lines.append(f"**Tila:** {assessment.get('status', 'draft')}")

    dpia_ref = assessment.get("dpia_reference", "")
    if dpia_ref:
        lines.append(f"**DPIA-viite:** {dpia_ref}")
        lines.append(f"**DPIA-päivämäärä:** {assessment.get('dpia_date', '')}")

    lines.append("")
    lines.append("## Kuvaus")
    lines.append(assessment.get("system_description", ""))
    lines.append("")
    lines.append("## Yhteenveto")

    use_new = assessment.get("scoring_format") == "likelihood_severity"
    max_score = "9.00" if use_new else "3.00"
    lines.append(f"**Kokonaispisteet:** {assessment.get('overall_score', 0):.2f} / {max_score}")
    lines.append(f"**Riskitaso:** {assessment.get('overall_risk_level', '')}")
    lines.append("")

    dpia_covers: list[str] = assessment.get("dpia_covers", [])
    if dpia_covers:
        lines.append("## DPIA-kattavuus")
        lines.append(f"DPIA kattaa seuraavat kategoriat: {', '.join(dpia_covers)}")
        lines.append("")

    lines.append("## Kategoriakohtaiset tulokset")
    lines.append("")

    categories = assessment.get("categories", {})
    for cat_id, cat_data in categories.items():
        title = cat_data.get("title", cat_id)
        score = cat_data.get("score", 0)
        risk = cat_data.get("risk_level", "")
        answered = cat_data.get("questions_answered", 0)
        total = cat_data.get("questions_total", 0)
        charter = cat_data.get("charter_ref", "")
        ai_act = cat_data.get("ai_act_ref", "")
        dpia_cov = cat_data.get("dpia_coverage", "none")

        lines.append(f"### {title}")
        if charter:
            lines.append(f"*{charter} | {ai_act}*")
        if dpia_cov == "full":
            lines.append("*Katettu DPIA:ssa (full coverage)*")
        elif dpia_cov == "partial":
            lines.append("*Osittain katettu DPIA:ssa*")
        lines.append(f"- Pisteet: **{score:.2f}** / {'9.00' if use_new else '3.00'}")
        lines.append(f"- Riskitaso: **{risk}**")
        lines.append(f"- Vastattu: {answered}/{total} kysymystä")
        lines.append("")

    mitigations: list[dict[str, Any]] = assessment.get("mitigations", [])
    if mitigations:
        lines.append("## Lieventämistoimenpiteet")
        for m in mitigations:
            risk_ref = m.get("risk_ref", "")
            lines.append(f"### {risk_ref}")
            if m.get("technical"):
                lines.append(f"- Tekniset: {m['technical']}")
            if m.get("organizational"):
                lines.append(f"- Organisatoriset: {m['organizational']}")
            if m.get("procedural"):
                lines.append(f"- Menettelylliset: {m['procedural']}")
            if m.get("monitoring"):
                lines.append(f"- Seuranta: {m['monitoring']}")
            lines.append("")

    recs = assessment.get("recommendations", [])
    if recs:
        lines.append("## Suositukset")
        for rec in recs:
            lines.append(f"- {rec}")
        lines.append("")

    lines.append("## EU AI Act Art. 27 -tarkistuslista")
    lines.append("")
    lines.append("- [ ] Perusoikeusvaikutukset arvioitu kaikissa 7 klusterissa")
    lines.append("- [ ] DPIA-yhteys dokumentoitu (jos soveltuu)")
    lines.append("- [ ] Lieventämistoimenpiteet kirjattu kriittisille riskeille")
    lines.append("- [ ] Ihmisvalvonta (Art. 14) varmistettu")
    lines.append("- [ ] Muutoksenhakumahdollisuus (Art. 47) varmistettu")
    lines.append("- [ ] Arviointi hyväksytty vastuullisella henkilöllä")
    lines.append("- [ ] Uudelleenarviointi aikataulutettu")
    lines.append("")

    lines.append("---")
    lines.append(
        "_Tämä arviointi on laadittu EU AI Act Art. 27 mukaisesti. "
        "Perusoikeusvaikutusten arviointi (FRIA) on pakollinen korkean riskin "
        "tekoälyjärjestelmille julkishallinnossa. Velvoitteet voimassa 2.8.2026 alkaen._"
    )

    return "\n".join(lines)
