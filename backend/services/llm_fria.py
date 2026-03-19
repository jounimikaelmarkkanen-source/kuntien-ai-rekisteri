from __future__ import annotations

"""LLM-avusteinen FRIA-arviointi.

Kaksikerroksinen:
1. Lokaali malli (Ollama qwen3:8b) — nopea esikäsittely
2. Premium-malli (Gemini) — valinnainen, tarkempi analyysi

Fallback: heuristinen arviointi jos LLM ei ole saatavilla.
"""

import json
import logging
import re
from typing import Any

import httpx

from ..config import settings
from .fria_engine import FRIA_CATEGORIES, assess_system, process_wizard_answers

logger = logging.getLogger(__name__)

# Kaikki 7 klusterin tunnistenavaimet
_CLUSTER_KEYS = list(FRIA_CATEGORIES.keys())


def _build_prompt(system_name: str, description: str, purpose: str) -> str:
    """Rakentaa LLM-kehotteen FRIA-arviointia varten."""
    return f"""Olet EU AI Act -asiantuntija. Arvioi seuraavan tekoälyjärjestelmän perusoikeusvaikutukset (FRIA, Art. 27).

Järjestelmä: {system_name}
Kuvaus: {description}
Käyttötarkoitus: {purpose}

Arvioi jokainen 7 EU perusoikeuskirjan klusteria:
1. human_dignity (Ihmisarvo)
2. equality (Yhdenvertaisuus)
3. privacy_data (Yksityisyys ja tietosuoja)
4. freedoms (Vapausoikeudet)
5. justice (Oikeusturva)
6. solidarity (Solidaarisuus)
7. democracy (Demokratia)

Jokaiselle klusterille anna:
- likelihood: 1 (matala), 2 (keskitaso) tai 3 (korkea)
- severity: 1 (vähäinen), 2 (merkittävä) tai 3 (vakava)
- reasoning: lyhyt perustelu (1-2 lausetta)

Vastaa VAIN JSON-muodossa:
{{
  "assessments": {{
    "human_dignity": {{"likelihood": 1, "severity": 1, "reasoning": "..."}},
    "equality": {{"likelihood": 1, "severity": 1, "reasoning": "..."}},
    "privacy_data": {{"likelihood": 1, "severity": 1, "reasoning": "..."}},
    "freedoms": {{"likelihood": 1, "severity": 1, "reasoning": "..."}},
    "justice": {{"likelihood": 1, "severity": 1, "reasoning": "..."}},
    "solidarity": {{"likelihood": 1, "severity": 1, "reasoning": "..."}},
    "democracy": {{"likelihood": 1, "severity": 1, "reasoning": "..."}}
  }},
  "overall_summary": "Lyhyt yhteenveto perusoikeusvaikutuksista",
  "key_concerns": ["Huolenaihe 1", "Huolenaihe 2"],
  "recommendations": ["Suositus 1", "Suositus 2"]
}}"""


async def _call_ollama(prompt: str, model: str | None = None) -> str:
    """Kutsuu Ollama-rajapintaa ja palauttaa tekstivastauksen.

    Args:
        prompt: LLM-kehote.
        model: Mallin nimi, oletuksena settings.llm_model.

    Returns:
        LLM:n tuottama tekstivastaus.

    Raises:
        httpx.HTTPError: Jos pyyntö epäonnistuu.
        httpx.TimeoutException: Jos vastaus kestää yli 120 sekuntia.
    """
    chosen_model = model or settings.llm_model
    url = f"{settings.ollama_url}/api/generate"
    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(
            url,
            json={
                "model": chosen_model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.3, "num_predict": 2000},
            },
        )
        resp.raise_for_status()
        data = resp.json()
        # qwen3-mallit voivat palauttaa vastauksen thinking-kentässä
        response_text = data.get("response", "")
        if not response_text and "thinking" in data:
            response_text = data["thinking"]
        return response_text


def _extract_json(text: str) -> dict[str, Any] | None:
    """Parsii JSON-lohkon LLM-vastauksesta.

    Käsittelee sekä puhtaan JSON:n että markdown-koodilohkoihin käärityn JSON:n.

    Args:
        text: LLM:n tuottama teksti.

    Returns:
        Parsittu sanakirja tai None jos JSON:ia ei löydy.
    """
    # Poista mahdolliset <think>...</think> -lohkot
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()

    # Yritä ensin suoraa JSON-parsintaa
    stripped = text.strip()
    if stripped.startswith("{"):
        try:
            return json.loads(stripped)
        except json.JSONDecodeError:
            pass

    # Etsi markdown-koodilohko: ```json ... ``` tai ``` ... ```
    md_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if md_match:
        try:
            return json.loads(md_match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # Etsi JSON-lohko tekstistä (ensimmäinen { ... })
    brace_match = re.search(r"\{[\s\S]*\}", text)
    if brace_match:
        try:
            return json.loads(brace_match.group(0))
        except json.JSONDecodeError:
            pass

    return None


def _llm_result_to_answers(assessments: dict[str, Any]) -> dict[str, Any]:
    """Muuntaa LLM:n klusteriarvioinnit wizard-vastausmuotoon.

    LLM antaa arvioinnin klustereittain, mutta fria_engine odottaa
    kysymyskohtaisia vastauksia {question_id: {likelihood, severity}}.
    Käytetään klusterin arvoa kaikkiin sen kysymyksiin.

    Args:
        assessments: LLM:n tuottama {cluster_key: {likelihood, severity, reasoning}}.

    Returns:
        Flat {question_id: {likelihood, severity}} -sanakirja.
    """
    answers: dict[str, Any] = {}
    for cluster_key, cluster_data in assessments.items():
        if cluster_key not in FRIA_CATEGORIES:
            continue
        likelihood = max(1, min(3, int(cluster_data.get("likelihood", 1))))
        severity = max(1, min(3, int(cluster_data.get("severity", 1))))
        for question in FRIA_CATEGORIES[cluster_key]["questions"]:
            answers[question["id"]] = {"likelihood": likelihood, "severity": severity}
    return answers


async def llm_assess_fria(
    system_name: str,
    description: str,
    purpose: str = "",
) -> dict[str, Any]:
    """LLM-avusteinen FRIA-arviointi Ollama-mallilla.

    Lähettää järjestelmän kuvauksen Ollamalle (qwen3:8b), parsii JSON-vastauksen
    ja muuntaa sen process_wizard_answers()-yhteensopivaan muotoon.
    Fallback heuristiseen assess_system()-funktioon jos Ollama ei ole saatavilla.

    Args:
        system_name: Tekoälyjärjestelmän nimi.
        description: Järjestelmän kuvaus.
        purpose: Järjestelmän käyttötarkoitus (valinnainen).

    Returns:
        FRIA-arviointi samassa muodossa kuin process_wizard_answers(), lisäksi:
        - assessment_type: "llm"
        - llm_summary: LLM:n yhteenveto
        - llm_key_concerns: LLM:n tunnistamat huolenaiheet
        - llm_recommendations: LLM:n suositukset
        - llm_reasoning: {cluster_key: reasoning_text}
    """
    if not settings.llm_enabled:
        logger.info("LLM-arviointi poistettu käytöstä (llm_enabled=False), käytetään heuristiikkaa")
        result = assess_system(description, system_name)
        result["assessment_type"] = "heuristic"
        return result

    prompt = _build_prompt(system_name, description, purpose)

    try:
        logger.info(f"LLM-FRIA-arviointi: malli={settings.llm_model}, järjestelmä='{system_name}'")
        raw_response = await _call_ollama(prompt)

        parsed = _extract_json(raw_response)
        if not parsed:
            raise ValueError(f"LLM ei palauttanut kelvollista JSON:ia. Vastaus: {raw_response[:200]}")

        assessments: dict[str, Any] = parsed.get("assessments", {})
        if not assessments:
            raise ValueError("LLM-vastaus ei sisällä 'assessments'-kenttää")

        # Muunna klusteriarvioinnit kysymysvastauksiksi
        answers = _llm_result_to_answers(assessments)

        # Laske pisteet normaalin moottorilla
        result = process_wizard_answers(answers)

        # Merkitse tyyppi ja lisää LLM-metadata
        result["assessment_type"] = "llm"
        result["llm_summary"] = parsed.get("overall_summary", "")
        result["llm_key_concerns"] = parsed.get("key_concerns", [])
        result["llm_recommendations"] = parsed.get("recommendations", [])
        result["llm_reasoning"] = {
            k: v.get("reasoning", "") for k, v in assessments.items()
        }

        # Liitä LLM-suositukset olemassa oleviin suosituksiin
        llm_recs = parsed.get("recommendations", [])
        existing_recs: list[str] = result.get("recommendations", [])
        for rec in llm_recs:
            if rec and rec not in existing_recs:
                existing_recs.append(f"AI-suositus: {rec}")
        result["recommendations"] = existing_recs

        logger.info(
            f"LLM-FRIA valmis: kokonaisriski={result.get('overall_risk_level')}, "
            f"pisteet={result.get('overall_score')}"
        )
        return result

    except httpx.TimeoutException:
        logger.warning(f"Ollama aikakatkaisu ({settings.llm_model}), fallback heuristiikkaan")
        result = assess_system(description, system_name)
        result["assessment_type"] = "heuristic"
        result["llm_error"] = "Ollama-aikakatkaisu — käytetty heuristista arviointia"
        return result

    except httpx.ConnectError:
        logger.warning(f"Ollama ei saatavilla ({settings.ollama_url}), fallback heuristiikkaan")
        result = assess_system(description, system_name)
        result["assessment_type"] = "heuristic"
        result["llm_error"] = "Ollama ei käynnissä — käytetty heuristista arviointia"
        return result

    except (ValueError, KeyError) as exc:
        logger.warning(f"LLM-vastauksen parsinta epäonnistui: {exc}, fallback heuristiikkaan")
        result = assess_system(description, system_name)
        result["assessment_type"] = "heuristic"
        result["llm_error"] = f"LLM-vastauksen parsinta epäonnistui: {exc}"
        return result
