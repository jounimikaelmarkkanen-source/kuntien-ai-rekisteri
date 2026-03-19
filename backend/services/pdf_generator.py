from __future__ import annotations

"""PDF-raporttien generointi PyMuPDF (fitz) -kirjastolla.

Generoi FRIA-arvioinnin PDF-raportin suomeksi.
Tukee uuden (likelihood × severity) ja vanhan (0-3) pisteytyksen.
"""

import io
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import fitz  # PyMuPDF

    FITZ_AVAILABLE = True
except ImportError:
    FITZ_AVAILABLE = False

from ..config import settings

# Värit (RGB 0-1)
COLOR_PRIMARY = (0.11, 0.37, 0.63)    # Sininen
COLOR_DARK = (0.15, 0.15, 0.15)       # Tummanharmaa teksti
COLOR_LIGHT_BG = (0.95, 0.97, 1.0)    # Vaalea tausta
COLOR_SUCCESS = (0.13, 0.55, 0.13)    # Vihreä — acceptable
COLOR_WARNING = (0.80, 0.55, 0.0)     # Keltainen — attention_needed
COLOR_DANGER = (0.85, 0.33, 0.10)     # Oranssi — concerning
COLOR_CRITICAL = (0.75, 0.05, 0.05)   # Punainen — critical
COLOR_BORDER = (0.80, 0.80, 0.80)     # Reunaviiva
COLOR_DPIA = (0.05, 0.45, 0.65)       # DPIA-indikaattori sininen


def _risk_color(risk_level: str) -> tuple[float, float, float]:
    mapping = {
        "acceptable": COLOR_SUCCESS,
        "attention_needed": COLOR_WARNING,
        "concerning": COLOR_DANGER,
        "critical": COLOR_CRITICAL,
    }
    return mapping.get(risk_level, COLOR_DARK)


def _risk_fi(risk_level: str) -> str:
    mapping = {
        "acceptable": "Hyväksyttävä",
        "attention_needed": "Vaatii huomiota",
        "concerning": "Huolestuttava",
        "critical": "Kriittinen",
        "prohibited": "Kielletty",
        "high": "Korkea riski",
        "limited": "Rajallinen riski",
        "minimal": "Minimaalinen riski",
    }
    return mapping.get(risk_level, risk_level)


def generate_fria_pdf(assessment: dict[str, Any]) -> bytes:
    """Generoi FRIA-arvioinnin PDF-raportti.

    Args:
        assessment: FRIA-arviointitietue kannasta.

    Returns:
        PDF-tiedoston tavut.

    Raises:
        RuntimeError: Jos PyMuPDF ei ole asennettu.
    """
    if not FITZ_AVAILABLE:
        raise RuntimeError("PyMuPDF (fitz) ei ole asennettu. Aja: pip install PyMuPDF")

    doc = fitz.open()
    page = doc.new_page(width=595, height=842)  # A4

    use_new_format = assessment.get("scoring_format") == "likelihood_severity"

    y = _draw_header(page, assessment)
    y = _draw_summary(page, doc, y, assessment, use_new_format)
    y = _draw_dpia_section(page, doc, y, assessment)
    y = _draw_categories(page, doc, y, assessment, use_new_format)
    y = _draw_mitigations(page, doc, y, assessment)
    y = _draw_recommendations(page, doc, y, assessment)
    # Hae viimeisin sivu (edeltävät funktiot ovat voineet luoda uusia)
    last_page = doc[-1]
    _draw_art27_checklist(last_page, doc, y, assessment)
    _draw_footer(doc[-1], assessment)

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def save_fria_pdf(assessment: dict[str, Any]) -> str:
    """Tallentaa FRIA PDF-tiedostoon ja palauttaa polun.

    Returns:
        Tiedostopolku merkkijonona.
    """
    pdf_bytes = generate_fria_pdf(assessment)
    pdf_dir = settings.pdf_path
    pdf_dir.mkdir(parents=True, exist_ok=True)
    filename = f"fria_{assessment['id']}.pdf"
    path = pdf_dir / filename
    path.write_bytes(pdf_bytes)
    return str(path)


def _draw_header(page: Any, assessment: dict[str, Any]) -> float:
    """Piirtää otsikkoalueen, palauttaa seuraavan y-koordinaatin."""
    w = page.rect.width

    # Sininen otsikkoalue
    page.draw_rect(fitz.Rect(0, 0, w, 100), color=None, fill=COLOR_PRIMARY)

    # Pääotsikko
    page.insert_text(
        (30, 35),
        "FRIA — Perusoikeusvaikutusten arviointi",
        fontsize=16,
        color=(1, 1, 1),
        fontname="helv",
    )

    # Alaotsikko
    page.insert_text(
        (30, 58),
        f"EU AI Act Art. 27 | {assessment.get('system_name', '')}",
        fontsize=11,
        color=(0.85, 0.93, 1.0),
        fontname="helv",
    )

    # Päivämäärä oikealla
    date_str = assessment.get("assessment_date", "")[:10]
    page.insert_text(
        (w - 120, 58),
        date_str,
        fontsize=10,
        color=(0.85, 0.93, 1.0),
        fontname="helv",
    )

    # Versio oikealla yläkulmassa
    version = assessment.get("version", 1)
    page.insert_text(
        (w - 120, 38),
        f"v{version}",
        fontsize=9,
        color=(0.75, 0.88, 1.0),
        fontname="helv",
    )

    return 115.0


def _draw_summary(
    page: Any, doc: Any, y: float, assessment: dict[str, Any], use_new_format: bool
) -> float:
    """Piirtää yhteenveto-osion."""
    w = page.rect.width

    page.insert_text((30, y), "Yhteenveto", fontsize=13, color=COLOR_PRIMARY, fontname="helv")
    y += 20

    page.draw_rect(fitz.Rect(30, y, w - 30, y + 110), color=COLOR_BORDER, fill=COLOR_LIGHT_BG, width=0.5)

    score = assessment.get("overall_score", 0.0)
    risk = assessment.get("overall_risk_level", "acceptable")
    risk_fi = _risk_fi(risk)
    risk_color = _risk_color(risk)
    max_score_str = "9.00" if use_new_format else "3.00"

    page.insert_text((45, y + 20), "Kokonaispisteet:", fontsize=10, color=COLOR_DARK, fontname="helv")
    page.insert_text(
        (160, y + 20),
        f"{score:.2f} / {max_score_str}",
        fontsize=13,
        color=COLOR_PRIMARY,
        fontname="helv",
    )

    page.insert_text((45, y + 42), "Riskitaso:", fontsize=10, color=COLOR_DARK, fontname="helv")
    page.insert_text((160, y + 42), risk_fi, fontsize=13, color=risk_color, fontname="helv")

    page.insert_text((45, y + 64), "Arvioija:", fontsize=10, color=COLOR_DARK, fontname="helv")
    page.insert_text(
        (160, y + 64),
        assessment.get("assessor", "Ei määritetty"),
        fontsize=10,
        color=COLOR_DARK,
        fontname="helv",
    )

    scoring_label = "todennäköisyys × vakavuus (1-9)" if use_new_format else "vanha asteikko (0-3)"
    page.insert_text((45, y + 82), "Pisteytys:", fontsize=9, color=(0.5, 0.5, 0.5), fontname="helv")
    page.insert_text((160, y + 82), scoring_label, fontsize=9, color=(0.5, 0.5, 0.5), fontname="helv")

    # Tila oikealla
    status = assessment.get("status", "draft")
    status_map = {"draft": "Luonnos", "completed": "Valmis", "approved": "Hyväksytty"}
    status_fi = status_map.get(status, status)
    status_color = COLOR_SUCCESS if status == "approved" else (COLOR_WARNING if status == "completed" else COLOR_DANGER)
    page.insert_text((w - 160, y + 42), status_fi, fontsize=12, color=status_color, fontname="helv")

    y += 125

    # Kuvaus
    desc = assessment.get("system_description", "")
    if desc:
        page.insert_text((30, y), "Kuvaus:", fontsize=10, color=COLOR_DARK, fontname="helv")
        y += 15
        y = _insert_wrapped_text(page, desc[:400], 30, y, w - 60, fontsize=9, color=COLOR_DARK)
        y += 10

    return y


def _draw_dpia_section(page: Any, doc: Any, y: float, assessment: dict[str, Any]) -> float:
    """Piirtää DPIA-integraatioosion jos DPIA-viite on annettu."""
    dpia_ref = assessment.get("dpia_reference", "")
    if not dpia_ref:
        return y

    w = page.rect.width

    if y > 700:
        page = doc.new_page(width=595, height=842)
        _draw_page_header(page, assessment.get("system_name", ""))
        y = 50.0

    page.insert_text((30, y), "DPIA-integraatio", fontsize=13, color=COLOR_DPIA, fontname="helv")
    y += 18

    page.draw_rect(fitz.Rect(30, y, w - 30, y + 55), color=COLOR_DPIA, fill=(0.93, 0.97, 1.0), width=0.5)

    page.insert_text((45, y + 14), "DPIA-viite:", fontsize=9, color=COLOR_DARK, fontname="helv")
    page.insert_text((130, y + 14), dpia_ref[:60], fontsize=9, color=COLOR_DPIA, fontname="helv")

    dpia_date = assessment.get("dpia_date", "")
    if dpia_date:
        page.insert_text((45, y + 28), "DPIA-päivämäärä:", fontsize=9, color=COLOR_DARK, fontname="helv")
        page.insert_text((160, y + 28), dpia_date[:20], fontsize=9, color=COLOR_DPIA, fontname="helv")

    dpia_covers: list[str] = assessment.get("dpia_covers", [])
    if dpia_covers:
        covers_str = ", ".join(dpia_covers[:4])
        page.insert_text((45, y + 42), "Katetut kategoriat:", fontsize=9, color=COLOR_DARK, fontname="helv")
        page.insert_text((160, y + 42), covers_str[:60], fontsize=9, color=COLOR_DPIA, fontname="helv")

    y += 70

    return y


def _draw_categories(
    page: Any, doc: Any, y: float, assessment: dict[str, Any], use_new_format: bool
) -> float:
    """Piirtää kategoriapisteet EU perusoikeuskirja-klustereittain."""
    w = page.rect.width
    categories = assessment.get("categories", {})
    if not categories:
        return y

    if y > 650:
        page = doc.new_page(width=595, height=842)
        y = 40.0

    page.insert_text(
        (30, y),
        "Perusoikeusklusterit (EU Charter)",
        fontsize=13,
        color=COLOR_PRIMARY,
        fontname="helv",
    )
    y += 18

    max_score = 9.0 if use_new_format else 3.0
    bar_h = 8
    row_h = 58
    col_w = (w - 60) / 2

    items = list(categories.items())
    col_tracker = 0

    for i, (cat_id, cat_data) in enumerate(items):
        if y + row_h > 810:
            page = doc.new_page(width=595, height=842)
            _draw_page_header(page, assessment.get("system_name", ""))
            y = 50.0
            col_tracker = 0

        col = i % 2
        x0 = 30 + col * col_w

        if col == 0 and i > 0:
            y += row_h

        title = cat_data.get("title", cat_id)[:40]
        score = cat_data.get("score", 0.0)
        risk = cat_data.get("risk_level", "acceptable")
        answered = cat_data.get("questions_answered", 0)
        total_q = cat_data.get("questions_total", 0)
        charter_ref = cat_data.get("charter_ref", "")
        dpia_cov = cat_data.get("dpia_coverage", "none")

        draw_y = y

        # Tausta
        page.draw_rect(
            fitz.Rect(x0, draw_y, x0 + col_w - 5, draw_y + row_h - 4),
            color=COLOR_BORDER,
            fill=(0.98, 0.98, 0.98),
            width=0.3,
        )

        # DPIA-indikaattori vasemmassa reunassa
        if dpia_cov == "full":
            page.draw_rect(
                fitz.Rect(x0, draw_y, x0 + 4, draw_y + row_h - 4),
                color=None,
                fill=COLOR_DPIA,
                width=0,
            )
        elif dpia_cov == "partial":
            page.draw_rect(
                fitz.Rect(x0, draw_y, x0 + 4, draw_y + (row_h - 4) / 2),
                color=None,
                fill=COLOR_DPIA,
                width=0,
            )

        # Otsikko
        page.insert_text((x0 + 8, draw_y + 12), title, fontsize=8, color=COLOR_DARK, fontname="helv")

        # Charter-ref pienellä
        if charter_ref:
            page.insert_text(
                (x0 + 8, draw_y + 22),
                charter_ref[:40],
                fontsize=6,
                color=(0.5, 0.5, 0.5),
                fontname="helv",
            )

        # Palkki
        bar_y = draw_y + 30
        bar_w = col_w - 85
        page.draw_rect(
            fitz.Rect(x0 + 8, bar_y, x0 + 8 + bar_w, bar_y + bar_h),
            color=COLOR_BORDER,
            fill=(0.88, 0.88, 0.88),
            width=0,
        )
        fill_w = (score / max_score) * bar_w if max_score > 0 else 0
        if fill_w > 0:
            page.draw_rect(
                fitz.Rect(x0 + 8, bar_y, x0 + 8 + fill_w, bar_y + bar_h),
                color=None,
                fill=_risk_color(risk),
                width=0,
            )

        # Pisteet
        page.insert_text(
            (x0 + 8 + bar_w + 5, bar_y + 7),
            f"{score:.1f}",
            fontsize=8,
            color=_risk_color(risk),
            fontname="helv",
        )

        # Vastattu ja riskitaso
        page.insert_text(
            (x0 + 8, draw_y + 44),
            f"{answered}/{total_q} kys. | {_risk_fi(risk)}",
            fontsize=7,
            color=(0.5, 0.5, 0.5),
            fontname="helv",
        )

    # Varmista y-eteneminen
    y += row_h

    return y + 15


def _draw_mitigations(page: Any, doc: Any, y: float, assessment: dict[str, Any]) -> float:
    """Piirtää lieventämistoimenpiteet."""
    mitigations: list[dict[str, Any]] = assessment.get("mitigations", [])
    if not mitigations:
        return y

    w = page.rect.width

    if y > 680:
        page = doc.new_page(width=595, height=842)
        _draw_page_header(page, assessment.get("system_name", ""))
        y = 50.0

    page.insert_text((30, y), "Lieventämistoimenpiteet", fontsize=13, color=COLOR_PRIMARY, fontname="helv")
    y += 18

    for m in mitigations:
        if y > 760:
            page = doc.new_page(width=595, height=842)
            _draw_page_header(page, assessment.get("system_name", ""))
            y = 50.0

        risk_ref = m.get("risk_ref", "Riski")
        page.insert_text((30, y), risk_ref[:60], fontsize=9, color=COLOR_DANGER, fontname="helv")
        y += 13

        fields = [
            ("Tekniset:", m.get("technical", "")),
            ("Organisatoriset:", m.get("organizational", "")),
            ("Menettelylliset:", m.get("procedural", "")),
            ("Seuranta:", m.get("monitoring", "")),
        ]
        for label, val in fields:
            if val:
                page.insert_text((38, y), label, fontsize=8, color=COLOR_DARK, fontname="helv")
                y = _insert_wrapped_text(page, str(val)[:200], 140, y, w - 170, fontsize=8, color=COLOR_DARK)
                y += 2

        y += 6

    return y


def _draw_recommendations(page: Any, doc: Any, y: float, assessment: dict[str, Any]) -> float:
    """Piirtää suositukset."""
    recommendations = assessment.get("recommendations", [])
    if not recommendations:
        return y

    w = page.rect.width

    if y > 700:
        page = doc.new_page(width=595, height=842)
        _draw_page_header(page, assessment.get("system_name", ""))
        y = 50.0

    page.insert_text((30, y), "Suositukset", fontsize=13, color=COLOR_PRIMARY, fontname="helv")
    y += 18

    for rec in recommendations:
        if y > 790:
            page = doc.new_page(width=595, height=842)
            _draw_page_header(page, assessment.get("system_name", ""))
            y = 50.0

        if rec.startswith("KRIITTINEN"):
            color = COLOR_CRITICAL
        elif rec.startswith("HUOLESTUTTAVA"):
            color = COLOR_DANGER
        elif rec.startswith("HUOMIO"):
            color = COLOR_WARNING
        else:
            color = COLOR_DARK

        page.insert_text((38, y), "•", fontsize=10, color=color, fontname="helv")
        y = _insert_wrapped_text(page, rec, 50, y, w - 80, fontsize=9, color=color)
        y += 4

    return y


def _draw_art27_checklist(page: Any, doc: Any, y: float, assessment: dict[str, Any]) -> float:
    """Piirtää EU AI Act Art. 27 -tarkistuslistan."""
    w = page.rect.width

    if y > 660:
        page = doc.new_page(width=595, height=842)
        _draw_page_header(page, assessment.get("system_name", ""))
        y = 50.0

    page.insert_text(
        (30, y),
        "EU AI Act Art. 27 -tarkistuslista",
        fontsize=13,
        color=COLOR_PRIMARY,
        fontname="helv",
    )
    y += 18

    items = [
        "Perusoikeusvaikutukset arvioitu kaikissa 7 EU perusoikeuskirja-klusterissa",
        "DPIA-yhteys dokumentoitu (jos soveltuu — GDPR Art. 35)",
        "Lieventämistoimenpiteet kirjattu kriittisille ja huolestuttaville riskeille",
        "Ihmisvalvonta varmistettu (Art. 14)",
        "Muutoksenhakumahdollisuus varmistettu (EU Charter Art. 41, 47)",
        "Arviointi hyväksytty vastuullisella henkilöllä",
        "Uudelleenarviointi aikataulutettu (vuosittain tai merkittävien muutosten yhteydessä)",
        "Rekisteröinti EU-tietokantaan tehty tarvittaessa (Art. 49)",
    ]

    for item in items:
        if y > 800:
            page = doc.new_page(width=595, height=842)
            _draw_page_header(page, assessment.get("system_name", ""))
            y = 50.0
        # Tyhjä valintaruutu
        page.draw_rect(fitz.Rect(32, y - 8, 42, y + 2), color=COLOR_BORDER, fill=(1, 1, 1), width=0.5)
        y = _insert_wrapped_text(page, item, 48, y, w - 78, fontsize=9, color=COLOR_DARK)
        y += 2

    return y + 10


def _draw_footer(page: Any, assessment: dict[str, Any]) -> None:
    """Piirtää alatunnisteen."""
    w = page.rect.width
    page.draw_line((30, 810), (w - 30, 810), color=COLOR_BORDER, width=0.5)
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    page.insert_text(
        (30, 825),
        f"Generoitu: {generated} | EU AI Act Art. 27 FRIA | Velvoitteet voimassa 2.8.2026",
        fontsize=7,
        color=(0.6, 0.6, 0.6),
        fontname="helv",
    )
    page.insert_text(
        (w - 150, 825),
        f"ID: {assessment.get('id', '')[:16]}",
        fontsize=7,
        color=(0.6, 0.6, 0.6),
        fontname="helv",
    )


def _draw_page_header(page: Any, system_name: str) -> None:
    """Piirtää jatkosivujen otsikkoviiva."""
    w = page.rect.width
    page.draw_rect(fitz.Rect(0, 0, w, 35), color=None, fill=COLOR_PRIMARY)
    page.insert_text(
        (30, 22),
        f"FRIA — {system_name} (jatkuu)",
        fontsize=10,
        color=(1, 1, 1),
        fontname="helv",
    )


def _insert_wrapped_text(
    page: Any,
    text: str,
    x: float,
    y: float,
    max_width: float,
    fontsize: float = 10,
    color: tuple[float, float, float] = (0.15, 0.15, 0.15),
    line_height: float | None = None,
) -> float:
    """Lisää tekstiä automaattisella rivinvaihdolla, palauttaa y-koordinaatin."""
    if line_height is None:
        line_height = fontsize * 1.4

    words = text.split()
    lines: list[str] = []
    current = ""
    chars_per_line = int(max_width / (fontsize * 0.55))

    for word in words:
        if len(current) + len(word) + 1 <= chars_per_line:
            current = f"{current} {word}".strip()
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)

    for line in lines:
        page.insert_text((x, y), line, fontsize=fontsize, color=color, fontname="helv")
        y += line_height

    return y
