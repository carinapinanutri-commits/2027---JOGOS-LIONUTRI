#!/usr/bin/env python3
"""Build duplex A4 print sheets and a visual catalog for Biblioteca de Descobertas.

Usage from the repository root:
  python scripts/build_card_decks.py

Requires ReportLab, Pillow, pypdfium2, and DejaVu fonts available on common
Linux systems. Each physical card is 80 x 120 mm. Print sheets are laid out
four-up; back faces are mirrored horizontally for long-edge duplex printing.
The visual catalog includes all faces, the Expedition map, and the separate
botanical information card.
"""
from __future__ import annotations

import csv
import math
from collections import OrderedDict
from pathlib import Path
from typing import List, Sequence, Tuple

from reportlab.lib.colors import HexColor, Color
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data/cards/biblioteca-de-descobertas.csv"
OUTPUT_DIR = ROOT / "assets/cartas"
LOGO_LIO = ROOT / "assets/logo-lionutri.png"
LOGO_MOUNTAIN = ROOT / "assets/logo-mountain-food.jpg"
LOGO_SUBLIMAR = ROOT / "assets/logo-sublimar.png"
INFO_CARD_PREVIEW = ROOT / "assets/cartao-educativo-lionutri.png"
BOTANICAL_ART = ROOT / "assets/cartao-brinde-lionutri-base.jpg"
MAP_PDF = ROOT / "assets/cartas/mapa-da-expedicao.pdf"
MAP_PREVIEW = ROOT / "assets/cartas/mapa-da-expedicao-preview.png"
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")

CARD_W = 80 * mm
CARD_H = 120 * mm
GUTTER = 4 * mm
PAGE_W, PAGE_H = A4
CAT_W, CAT_H = landscape(A4)
PT_PER_MM = 72 / 25.4

INK = "#303832"
BODY = "#3F4740"
MUTED = "#6C756A"
PAPER = "#FCFAF3"
BORDER = "#CFCABD"

SUIT_COLORS = {
    "Folha — Ciência": "#5C963F",
    "Grão — Origem": "#B47C35",
    "Gota — Cotidiano": "#197AA7",
    "Semente — Transformação": "#B52C66",
}
DECK_COLORS = {
    "PD": "#5C963F",
    "PO": "#5C963F",
    "ADP": "#197AA7",
    "CI": "#B47C35",
    "EC": "#5C7B91",
}
DECK_ORDER = ["PD", "PO", "ADP", "CI", "EC"]
DECK_FILENAMES = {
    "PD": "pergunta-e-descoberta-frente-verso.pdf",
    "PO": "pistas-da-origem-frente-verso.pdf",
    "ADP": "antes-depois-e-por-que-frente-verso.pdf",
    "CI": "cesta-de-ideias-frente-verso.pdf",
    "EC": "expedicao-do-conhecimento-frente-verso.pdf",
}


def register_fonts() -> None:
    regular = FONT_DIR / "DejaVuSans.ttf"
    bold = FONT_DIR / "DejaVuSans-Bold.ttf"
    serif = FONT_DIR / "DejaVuSerif.ttf"
    serif_bold = FONT_DIR / "DejaVuSerif-Bold.ttf"
    missing = [str(p) for p in (regular, bold, serif, serif_bold) if not p.exists()]
    if missing:
        raise FileNotFoundError(
            "DejaVu fonts are required by this layout. Missing: " + ", ".join(missing)
        )
    pdfmetrics.registerFont(TTFont("CardSans", str(regular)))
    pdfmetrics.registerFont(TTFont("CardSansBold", str(bold)))
    pdfmetrics.registerFont(TTFont("CardSerif", str(serif)))
    pdfmetrics.registerFont(TTFont("CardSerifBold", str(serif_bold)))


def read_cards() -> List[dict]:
    with DATA_PATH.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source, delimiter=";"))
    required = {
        "baralho_id", "baralho", "naipe", "codigo", "titulo",
        "pergunta", "resposta", "explicacao", "fonte",
    }
    if not rows or not required.issubset(rows[0]):
        raise ValueError(f"CSV must contain these columns: {sorted(required)}")
    for row in rows:
        for key in required:
            row[key] = (row.get(key) or "").strip()
    return rows


def group_cards(cards: Sequence[dict]) -> OrderedDict:
    grouped = OrderedDict()
    for row in cards:
        grouped.setdefault(row["baralho_id"], []).append(row)
    return grouped


def render_map_preview() -> None:
    """Render the A4 Expedition support sheet for inclusion in the visual catalog."""
    try:
        import pypdfium2 as pdfium
    except ImportError as exc:
        raise RuntimeError(
            "pypdfium2 is required to build the visual catalog; install requirements-cards.txt"
        ) from exc

    document = pdfium.PdfDocument(str(MAP_PDF))
    if len(document) != 1:
        raise ValueError(f"Expected one page in the Expedition map PDF, found {len(document)}")
    image = document[0].render(scale=2.0).to_pil()
    MAP_PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    image.save(MAP_PREVIEW, format="PNG", optimize=True)
    document.close()


def hex_color(value: str) -> Color:
    return HexColor(value)


def tint(hex_value: str, white_mix: float = 0.91) -> Color:
    color = HexColor(hex_value)
    return Color(
        color.red * (1 - white_mix) + white_mix,
        color.green * (1 - white_mix) + white_mix,
        color.blue * (1 - white_mix) + white_mix,
    )


def card_accent(card: dict) -> str:
    return SUIT_COLORS.get(card["naipe"], DECK_COLORS.get(card["baralho_id"], "#5C963F"))


def short_label(card: dict) -> str:
    deck_id = card["baralho_id"]
    suit = card["naipe"]
    if deck_id == "PD":
        return f"PERGUNTA & DESCOBERTA  ·  {suit.upper()}"
    if deck_id == "EC":
        return f"EXPEDIÇÃO  ·  {suit.upper()}"
    return card["baralho"].upper()


def wrap_words(text: str, font_name: str, font_size: float, max_width: float) -> List[str]:
    paragraphs = [p.strip() for p in text.replace("\r", "").split("\n")]
    lines: List[str] = []
    for paragraph in paragraphs:
        if not paragraph:
            if lines and lines[-1] != "":
                lines.append("")
            continue
        words = paragraph.split()
        current = ""
        for word in words:
            candidate = word if not current else f"{current} {word}"
            if pdfmetrics.stringWidth(candidate, font_name, font_size) <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                    current = word
                else:
                    # Long unbroken token: split only as a last resort.
                    chunk = ""
                    for char in word:
                        test = chunk + char
                        if pdfmetrics.stringWidth(test, font_name, font_size) <= max_width:
                            chunk = test
                        else:
                            lines.append(chunk)
                            chunk = char
                    current = chunk
        if current:
            lines.append(current)
    return lines or [""]


def choose_wrapping(
    text: str,
    font_name: str,
    max_size: float,
    min_size: float,
    max_width: float,
    max_lines: int,
    step: float = 0.25,
) -> Tuple[List[str], float]:
    size = max_size
    while size >= min_size - 0.001:
        lines = wrap_words(text, font_name, size, max_width)
        if len(lines) <= max_lines:
            return lines, size
        size -= step
    lines = wrap_words(text, font_name, min_size, max_width)
    return lines, min_size


def top_y(card_y: float, offset_mm: float) -> float:
    return card_y + CARD_H - offset_mm * mm


def draw_fit_line(
    c: canvas.Canvas,
    text: str,
    x: float,
    y: float,
    max_width: float,
    font_name: str,
    max_size: float,
    min_size: float,
    color: str,
) -> float:
    size = max_size
    while size > min_size and pdfmetrics.stringWidth(text, font_name, size) > max_width:
        size -= 0.2
    c.setFillColor(hex_color(color))
    c.setFont(font_name, size)
    c.drawString(x, y, text)
    return size


def draw_text_lines(
    c: canvas.Canvas,
    lines: Sequence[str],
    x: float,
    y_first_baseline: float,
    font_name: str,
    font_size: float,
    leading: float,
    color: str,
) -> None:
    c.setFillColor(hex_color(color))
    c.setFont(font_name, font_size)
    y = y_first_baseline
    for line in lines:
        if line:
            c.drawString(x, y, line)
        y -= leading


def centered_baseline_top(
    panel_top_mm: float,
    panel_bottom_mm: float,
    line_count: int,
    font_size: float,
    leading: float,
) -> float:
    """Return a top-origin baseline that vertically centers a wrapped text block."""
    block_height_mm = (font_size + max(0, line_count - 1) * leading) / PT_PER_MM
    glyph_top_pad_mm = (font_size * 0.8) / PT_PER_MM
    panel_height_mm = panel_bottom_mm - panel_top_mm
    return panel_top_mm + (panel_height_mm - block_height_mm) / 2 + glyph_top_pad_mm


def draw_footer(c: canvas.Canvas, x: float, y: float) -> None:
    # The small Sublimar symbol is paired with a clean text signature for legibility.
    icon_w = 5.2 * mm
    icon_h = icon_w * 422 / 463
    c.drawImage(
        str(LOGO_SUBLIMAR),
        x + 5 * mm,
        y + 2.2 * mm,
        width=icon_w,
        height=icon_h,
        mask="auto",
    )
    c.setFillColor(hex_color("#67715F"))
    c.setFont("CardSansBold", 6.2)
    c.drawString(x + 12 * mm, y + 4.4 * mm, "SUBLIMAR")
    c.setFont("CardSans", 5.8)
    c.setFillColor(hex_color("#8B8A7F"))
    c.drawRightString(x + CARD_W - 5 * mm, y + 4.4 * mm, "BIBLIOTECA DE DESCOBERTAS")


def draw_logos(c: canvas.Canvas, x: float, y: float) -> None:
    lio_w = 16 * mm
    lio_h = lio_w * 276 / 264
    c.drawImage(
        str(LOGO_LIO),
        x + 5 * mm,
        y + CARD_H - 3.2 * mm - lio_h,
        width=lio_w,
        height=lio_h,
        mask="auto",
    )
    mountain_w = 27 * mm
    mountain_h = mountain_w * 475 / 859
    c.drawImage(
        str(LOGO_MOUNTAIN),
        x + CARD_W - 5 * mm - mountain_w,
        y + CARD_H - 4 * mm - mountain_h,
        width=mountain_w,
        height=mountain_h,
    )


def draw_code_pill(c: canvas.Canvas, x: float, y: float, code: str, accent: str) -> None:
    pill_w, pill_h = 13.5 * mm, 5.5 * mm
    left = x + CARD_W - 5 * mm - pill_w
    bottom = top_y(y, 32)  # y of pill bottom, because top_y returns a baseline coordinate
    c.setFillColor(hex_color(accent))
    c.roundRect(left, bottom, pill_w, pill_h, 2.4 * mm, fill=1, stroke=0)
    c.setFillColor(HexColor("#FFFFFF"))
    c.setFont("CardSansBold", 7.1)
    c.drawCentredString(left + pill_w / 2, bottom + 1.65 * mm, code)


def draw_card_base(c: canvas.Canvas, x: float, y: float, accent: str) -> None:
    c.saveState()
    c.setFillColor(hex_color(PAPER))
    c.setStrokeColor(hex_color(BORDER))
    c.setLineWidth(0.6)
    c.roundRect(x, y, CARD_W, CARD_H, 3.2 * mm, fill=1, stroke=1)
    # Flat category stripe, inset so it survives cutting and does not look 3D.
    c.setFillColor(hex_color(accent))
    c.roundRect(x + 1.8 * mm, y + 4 * mm, 1.6 * mm, CARD_H - 8 * mm, 0.8 * mm, fill=1, stroke=0)
    draw_logos(c, x, y)
    c.setStrokeColor(hex_color("#DCD8CD"))
    c.setLineWidth(0.55)
    c.line(x + 5 * mm, top_y(y, 24.5), x + CARD_W - 5 * mm, top_y(y, 24.5))
    draw_footer(c, x, y)
    c.restoreState()


def draw_card_face(c: canvas.Canvas, card: dict, x: float, y: float, side: str) -> Tuple[float, str]:
    accent = card_accent(card)
    draw_card_base(c, x, y, accent)

    c.saveState()
    left = x + 5 * mm
    max_text_width = CARD_W - 10 * mm
    c.setFillColor(hex_color("#778073"))
    c.setFont("CardSansBold", 5.9)
    c.drawString(left, top_y(y, 28), "BIBLIOTECA DE DESCOBERTAS")

    draw_code_pill(c, x, y, card["codigo"], accent)
    label = short_label(card)
    draw_fit_line(
        c, label, left, top_y(y, 35), CARD_W - 12 * mm,
        "CardSansBold", 7.3, 5.5, accent,
    )

    title_lines, title_size = choose_wrapping(
        card["titulo"], "CardSerifBold", 15.8, 12.2,
        max_text_width, 2, step=0.25,
    )
    if len(title_lines) > 2:
        raise ValueError(f"Title overflows on {card['baralho_id']} / {card['codigo']}: {card['titulo']}")
    title_leading = title_size * 1.16
    draw_text_lines(
        c, title_lines, left, top_y(y, 45),
        "CardSerifBold", title_size, title_leading, INK,
    )

    if side == "question":
        c.setFillColor(hex_color(accent))
        c.setFont("CardSansBold", 7)
        c.drawString(left, top_y(y, 57), "PERGUNTA")
        panel_bottom = top_y(y, 106)
        panel_top = top_y(y, 61)
        c.setFillColor(tint(accent, 0.93))
        c.roundRect(x + 4 * mm, panel_bottom, CARD_W - 8 * mm, panel_top - panel_bottom, 2.5 * mm, fill=1, stroke=0)
        lines, size = choose_wrapping(
            card["pergunta"], "CardSans", 10.4, 8.0,
            CARD_W - 17 * mm, 8, step=0.2,
        )
        if len(lines) > 8:
            raise ValueError(f"Question overflows on {card['baralho_id']} / {card['codigo']}")
        leading = size * 1.2
        body_top = centered_baseline_top(61, 106, len(lines), size, leading)
        draw_text_lines(
            c, lines, x + 8 * mm, top_y(y, body_top),
            "CardSans", size, leading, BODY,
        )
        c.restoreState()
        return size, "question"

    if side == "answer":
        c.setFillColor(hex_color(accent))
        c.setFont("CardSansBold", 7)
        c.drawString(left, top_y(y, 57), "RESPOSTA")
        answer_panel_bottom = top_y(y, 82)
        answer_panel_top = top_y(y, 60.5)
        c.setFillColor(tint(accent, 0.92))
        c.roundRect(x + 4 * mm, answer_panel_bottom, CARD_W - 8 * mm,
                    answer_panel_top - answer_panel_bottom, 2.5 * mm, fill=1, stroke=0)
        answer_lines, answer_size = choose_wrapping(
            card["resposta"], "CardSansBold", 12.5, 9.2,
            CARD_W - 17 * mm, 3, step=0.2,
        )
        if len(answer_lines) > 3:
            raise ValueError(f"Answer overflows on {card['baralho_id']} / {card['codigo']}")
        answer_leading = answer_size * 1.18
        answer_top = centered_baseline_top(60.5, 82, len(answer_lines), answer_size, answer_leading)
        draw_text_lines(
            c, answer_lines, x + 8 * mm, top_y(y, answer_top),
            "CardSansBold", answer_size, answer_leading, INK,
        )

        c.setFillColor(hex_color(accent))
        c.setFont("CardSansBold", 7)
        c.drawString(left, top_y(y, 87), "EXPLICAÇÃO")
        explanation_panel_bottom = top_y(y, 108)
        explanation_panel_top = top_y(y, 90)
        c.setFillColor(tint(accent, 0.965))
        c.roundRect(x + 4 * mm, explanation_panel_bottom, CARD_W - 8 * mm,
                    explanation_panel_top - explanation_panel_bottom, 2.5 * mm, fill=1, stroke=0)
        explanation = card["explicacao"]
        if explanation:
            expl_lines, expl_size = choose_wrapping(
                explanation, "CardSans", 8.9, 7.2,
                CARD_W - 17 * mm, 4, step=0.2,
            )
            if len(expl_lines) > 4:
                raise ValueError(f"Explanation overflows on {card['baralho_id']} / {card['codigo']}")
            expl_leading = expl_size * 1.18
            expl_top = centered_baseline_top(90, 108, len(expl_lines), expl_size, expl_leading)
            draw_text_lines(
                c, expl_lines, x + 8 * mm, top_y(y, expl_top),
                "CardSans", expl_size, expl_leading, BODY,
            )
        if card["fonte"]:
            c.setFillColor(hex_color("#7E8076"))
            c.setFont("CardSans", 5.8)
            c.drawRightString(x + CARD_W - 5 * mm, top_y(y, 111), f"FONTE: {card['fonte']}")
        c.restoreState()
        return answer_size, "answer"

    raise ValueError(f"Unknown side: {side}")


def card_positions() -> List[Tuple[float, float]]:
    margin_x = (PAGE_W - 2 * CARD_W - GUTTER) / 2
    margin_y = (PAGE_H - 2 * CARD_H - GUTTER) / 2
    xs = [margin_x, margin_x + CARD_W + GUTTER]
    ys = [PAGE_H - margin_y - CARD_H, margin_y]
    # Row-major in the view: top-left, top-right, bottom-left, bottom-right.
    return [(xs[0], ys[0]), (xs[1], ys[0]), (xs[0], ys[1]), (xs[1], ys[1])]


def build_pdf(cards: Sequence[dict], destination: Path, title: str) -> int:
    if len(cards) % 4:
        raise ValueError(f"Deck {title!r} has {len(cards)} cards; the 4-up sheet needs a multiple of four.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(destination), pagesize=A4, pageCompression=1, invariant=1)
    c.setTitle(title)
    c.setAuthor("Sublimar · Lio Nutri — Mountain Food")
    c.setSubject("Cartas 80 × 120 mm; impressão A4 frente e verso")
    positions = card_positions()
    pages = 0
    for offset in range(0, len(cards), 4):
        batch = cards[offset:offset + 4]
        for card, (x, y) in zip(batch, positions):
            draw_card_face(c, card, x, y, "question")
        c.showPage()
        pages += 1
        # Long-edge duplex reverses the physical left/right coordinates on the back.
        for i, card in enumerate(batch):
            row, col = divmod(i, 2)
            mirrored_slot = row * 2 + (1 - col)
            x, y = positions[mirrored_slot]
            draw_card_face(c, card, x, y, "answer")
        c.showPage()
        pages += 1
    c.save()
    return pages


def draw_catalog_overview(c: canvas.Canvas, grouped: OrderedDict, catalog_pages: int) -> None:
    c.setFillColor(hex_color(PAPER))
    c.rect(0, 0, CAT_W, CAT_H, fill=1, stroke=0)

    lio_w = 17 * mm
    lio_h = lio_w * 276 / 264
    c.drawImage(str(LOGO_LIO), 14 * mm, CAT_H - 9 * mm - lio_h,
                width=lio_w, height=lio_h, mask="auto")
    mountain_w = 31 * mm
    mountain_h = mountain_w * 475 / 859
    c.drawImage(str(LOGO_MOUNTAIN), CAT_W - 14 * mm - mountain_w,
                CAT_H - 9 * mm - mountain_h, width=mountain_w, height=mountain_h)

    c.setFillColor(hex_color(INK))
    c.setFont("CardSerifBold", 21)
    c.drawString(38 * mm, CAT_H - 17 * mm, "Catálogo visual completo")
    c.setFillColor(hex_color(MUTED))
    c.setFont("CardSans", 9)
    c.drawString(38 * mm, CAT_H - 26 * mm,
                 "Biblioteca de Descobertas · 56 cartas · 112 faces · 5 conjuntos")
    c.setStrokeColor(hex_color(BORDER))
    c.setLineWidth(0.8)
    c.line(14 * mm, CAT_H - 35 * mm, CAT_W - 14 * mm, CAT_H - 35 * mm)

    c.setFillColor(hex_color(INK))
    c.setFont("CardSansBold", 10)
    c.drawString(14 * mm, CAT_H - 47 * mm, "MODELOS / CONJUNTOS")
    counts = {deck_id: len(grouped[deck_id]) for deck_id in DECK_ORDER}
    for i, deck_id in enumerate(DECK_ORDER):
        sample = grouped[deck_id][0]
        color = card_accent(sample)
        row_top = CAT_H - (53 + i * 18) * mm
        c.setFillColor(tint(color, 0.9))
        c.roundRect(14 * mm, row_top - 12 * mm, 127 * mm, 13.5 * mm,
                    2.2 * mm, fill=1, stroke=0)
        c.setFillColor(hex_color(color))
        c.roundRect(17 * mm, row_top - 9.5 * mm, 2.2 * mm, 8 * mm,
                    1 * mm, fill=1, stroke=0)
        c.setFillColor(hex_color(INK))
        c.setFont("CardSansBold", 8.6)
        c.drawString(23 * mm, row_top - 7.2 * mm, sample["baralho"])
        c.setFillColor(hex_color(MUTED))
        c.setFont("CardSans", 7.6)
        c.drawRightString(137 * mm, row_top - 7.2 * mm, f"{counts[deck_id]} cartas")

    note_x, note_y, note_w, note_h = 153 * mm, 42 * mm, 130 * mm, 116 * mm
    c.setFillColor(hex_color("#F3F1E9"))
    c.roundRect(note_x, note_y, note_w, note_h, 3 * mm, fill=1, stroke=0)
    tx = note_x + 8 * mm
    ty = note_y + note_h - 11 * mm
    c.setFillColor(hex_color(INK))
    c.setFont("CardSansBold", 9)
    c.drawString(tx, ty, "COMO LER O CATÁLOGO")
    c.setFont("CardSans", 8)
    c.setFillColor(hex_color(BODY))
    c.drawString(tx, ty - 7 * mm, "Cada par: frente/pergunta à esquerda; verso/resposta à direita.")
    c.drawString(tx, ty - 12 * mm, "A frente traz título + pergunta; o verso, resposta + explicação")
    c.drawString(tx, ty - 17 * mm, "e fonte quando indicada. Códigos podem se repetir entre conjuntos.")

    c.setFillColor(hex_color(INK))
    c.setFont("CardSansBold", 9)
    c.drawString(tx, ty - 28 * mm, "VARIAÇÕES VISUAIS")
    c.setFont("CardSans", 8)
    c.setFillColor(hex_color(BODY))
    c.drawString(tx, ty - 35 * mm, "Formato comum 80 × 120 mm, com logotipos e estrutura de faces.")
    c.drawString(tx, ty - 40 * mm, "Pergunta & Descoberta e Expedição: Folha verde, Grão ocre,")
    c.drawString(tx, ty - 45 * mm, "Gota azul e Semente magenta; Pistas da Origem: verde;")
    c.drawString(tx, ty - 50 * mm, "Antes, Depois e Por Quê: azul; Cesta de Ideias: ocre.")

    c.setFillColor(hex_color(INK))
    c.setFont("CardSansBold", 9)
    c.drawString(tx, ty - 61 * mm, "COMPLETUDE & ILUSTRAÇÕES")
    c.setFont("CardSans", 8)
    c.setFillColor(hex_color(BODY))
    c.drawString(tx, ty - 68 * mm, "Completo: 5/5 modelos, 56/56 cartas e 112/112 faces; nada falta.")
    c.drawString(tx, ty - 73 * mm, "As cartas de jogo não têm arte individual: usam texto, logotipos")
    c.drawString(tx, ty - 78 * mm, "e formas gráficas. O mapa de apoio e uma aquarela botânica")
    c.drawString(tx, ty - 83 * mm, "estão incluídos, em páginas próprias e separadas das cartas.")

    c.setFillColor(hex_color(MUTED))
    c.setFont("CardSans", 7.4)
    c.drawString(tx, note_y + 8 * mm, "PDFs de impressão e dados completos seguem no repositório.")
    c.setFillColor(hex_color("#68715F"))
    c.setFont("CardSansBold", 6.8)
    c.drawString(14 * mm, 14 * mm, "Sublimar · Lio Nutri — Mountain Food")
    c.setFillColor(hex_color(MUTED))
    c.setFont("CardSans", 6.8)
    c.drawRightString(CAT_W - 14 * mm, 14 * mm, f"VISÃO GERAL · {catalog_pages} páginas")


def draw_catalog_thumbnail(
    c: canvas.Canvas,
    card: dict,
    x: float,
    y: float,
    side: str,
    thumb_w: float = 57 * mm,
) -> None:
    scale = thumb_w / CARD_W
    c.saveState()
    c.translate(x, y)
    c.scale(scale, scale)
    draw_card_face(c, card, 0, 0, side)
    c.restoreState()


def catalog_sections(grouped: OrderedDict) -> List[dict]:
    """Split visual previews by game model and by suit where the source has suits."""
    sections: List[dict] = []
    suits = list(SUIT_COLORS)

    for suit_index, suit in enumerate(suits, start=1):
        subset = [card for card in grouped["PD"] if card["naipe"] == suit]
        sections.append({
            "title": f"Pergunta & Descoberta · {suit}",
            "meta": f"Naipe {suit_index}/4 do conjunto principal",
            "cards": subset,
        })

    for deck_id in ("PO", "ADP", "CI"):
        subset = grouped[deck_id]
        sections.append({
            "title": subset[0]["baralho"],
            "meta": "Modelo de jogo separado",
            "cards": subset,
        })

    for suit_index, suit in enumerate(suits, start=1):
        subset = [card for card in grouped["EC"] if card["naipe"] == suit]
        sections.append({
            "title": f"Expedição do Conhecimento · {suit}",
            "meta": f"Área {suit_index}/4 do mapa da Expedição",
            "cards": subset,
        })
    return sections


def draw_catalog_cards_page(
    c: canvas.Canvas,
    section: dict,
    section_index: int,
    section_count: int,
    page_in_section: int,
    global_page: int,
    total_pages: int,
) -> None:
    cards = section["cards"]
    sample = cards[0]
    accent = card_accent(sample)
    offset_start = (page_in_section - 1) * 4
    batch = cards[offset_start:offset_start + 4]
    first_num = offset_start + 1
    last_num = offset_start + len(batch)

    c.setFillColor(HexColor("#FFFFFF"))
    c.rect(0, 0, CAT_W, CAT_H, fill=1, stroke=0)
    c.setFillColor(hex_color(accent))
    c.roundRect(12 * mm, CAT_H - 16 * mm, 2.2 * mm, 8 * mm,
                1 * mm, fill=1, stroke=0)
    c.setFillColor(hex_color(INK))
    c.setFont("CardSerifBold", 13.5)
    c.drawString(17 * mm, CAT_H - 11 * mm, section["title"])
    c.setFillColor(hex_color(MUTED))
    c.setFont("CardSans", 7.8)
    c.drawString(17 * mm, CAT_H - 18 * mm,
                 f"Seção {section_index}/{section_count} · {section['meta']} · Cartas {first_num}–{last_num} de {len(cards)}")
    c.setFont("CardSansBold", 7.3)
    c.drawRightString(CAT_W - 12 * mm, CAT_H - 11 * mm,
                      f"PÁGINA {global_page}/{total_pages}")
    c.setStrokeColor(tint(accent, 0.45))
    c.setLineWidth(1)
    c.line(12 * mm, CAT_H - 22 * mm, CAT_W - 12 * mm, CAT_H - 22 * mm)

    pair_gap, column_gap = 2 * mm, 8 * mm
    if len(batch) <= 2:
        # Center and enlarge short sections (e.g. the two Expedition cards per area).
        thumb_w, thumb_h = 63 * mm, 94.5 * mm
        cell_w = 2 * thumb_w + pair_gap
        left = (CAT_W - 2 * cell_w - column_gap) / 2
        cell_y = 8 * mm + (CAT_H - 34 * mm - thumb_h) / 2
        positions = [(left, cell_y), (left + cell_w + column_gap, cell_y)]
    else:
        thumb_w, thumb_h = 57 * mm, 85.5 * mm
        cell_w = 2 * thumb_w + pair_gap
        left = (CAT_W - 2 * cell_w - column_gap) / 2
        bottom = 8 * mm
        top_row_y = bottom + thumb_h + 5 * mm
        positions = [
            (left, top_row_y),
            (left + cell_w + column_gap, top_row_y),
            (left, bottom),
            (left + cell_w + column_gap, bottom),
        ]
    for card, (cell_x, cell_y) in zip(batch, positions):
        draw_catalog_thumbnail(c, card, cell_x, cell_y, "question", thumb_w)
        draw_catalog_thumbnail(
            c, card, cell_x + thumb_w + pair_gap, cell_y, "answer", thumb_w
        )

    c.setFillColor(hex_color(MUTED))
    c.setFont("CardSans", 6.7)
    c.drawRightString(CAT_W - 12 * mm, 3.5 * mm, f"CATÁLOGO VISUAL · {global_page}/{total_pages}")


def draw_map_catalog_page(c: canvas.Canvas, global_page: int, total_pages: int) -> None:
    c.setFillColor(hex_color(PAPER))
    c.rect(0, 0, CAT_W, CAT_H, fill=1, stroke=0)
    c.setFillColor(hex_color(INK))
    c.setFont("CardSerifBold", 17)
    c.drawString(14 * mm, CAT_H - 14 * mm, "Mapa da Expedição · material de apoio")
    c.setFillColor(hex_color(MUTED))
    c.setFont("CardSans", 8)
    c.drawString(14 * mm, CAT_H - 21 * mm, "Prévia reduzida do arquivo A4 original; não é uma das 56 cartas.")
    c.setStrokeColor(hex_color(BORDER))
    c.line(14 * mm, CAT_H - 25 * mm, CAT_W - 14 * mm, CAT_H - 25 * mm)

    map_w = 96 * mm
    map_h = map_w * PAGE_H / PAGE_W
    c.drawImage(ImageReader(str(MAP_PREVIEW)), 18 * mm, 28 * mm,
                width=map_w, height=map_h)
    tx = 126 * mm
    ty = CAT_H - 43 * mm
    c.setFillColor(hex_color("#5C7B4F"))
    c.setFont("CardSansBold", 9)
    c.drawString(tx, ty, "MATERIAL DISPONÍVEL · 1 PÁGINA")
    c.setFillColor(hex_color(BODY))
    c.setFont("CardSans", 9)
    lines = [
        "Folha de acompanhamento das quatro áreas da Expedição.",
        "Duas equipes podem marcar cada missão concluída e",
        "registrar o resultado final.",
        "",
        "Áreas: Folha — Ciência, Grão — Origem,",
        "Gota — Cotidiano e Semente — Transformação.",
        "",
        "É uma folha tipográfica de apoio, sem arte figurativa",
        "prevista para esta peça; não há ilustração faltante.",
        "O PDF A4 original está em assets/cartas/mapa-da-expedicao.pdf.",
    ]
    y = ty - 10 * mm
    for line in lines:
        if line:
            c.drawString(tx, y, line)
        y -= 6.5 * mm
    c.setFillColor(hex_color(MUTED))
    c.setFont("CardSans", 7)
    c.drawRightString(CAT_W - 14 * mm, 12 * mm, f"MAPA DE APOIO · {global_page}/{total_pages}")


def draw_info_card_catalog_page(c: canvas.Canvas, global_page: int, total_pages: int) -> None:
    c.setFillColor(hex_color(PAPER))
    c.rect(0, 0, CAT_W, CAT_H, fill=1, stroke=0)
    c.setFillColor(hex_color(INK))
    c.setFont("CardSerifBold", 17)
    c.drawString(14 * mm, CAT_H - 14 * mm, "Ilustração botânica · arte de base e cartão educativo")
    c.setFillColor(hex_color(MUTED))
    c.setFont("CardSans", 8)
    c.drawString(14 * mm, CAT_H - 21 * mm, "Duas peças independentes de 80 × 120 mm · arte original e aplicação final")
    c.setStrokeColor(hex_color(BORDER))
    c.line(14 * mm, CAT_H - 25 * mm, CAT_W - 14 * mm, CAT_H - 25 * mm)

    image_y = 39 * mm
    c.drawImage(ImageReader(str(BOTANICAL_ART)), 14 * mm, image_y,
                width=80 * mm, height=120 * mm)
    c.drawImage(ImageReader(str(INFO_CARD_PREVIEW)), 102 * mm, image_y,
                width=80 * mm, height=120 * mm)
    c.setFillColor(hex_color(MUTED))
    c.setFont("CardSansBold", 6.5)
    c.drawCentredString(54 * mm, 32 * mm, "ARTE BOTÂNICA ORIGINAL")
    c.drawCentredString(142 * mm, 32 * mm, "CARTÃO EDUCATIVO FINAL")

    tx = 190 * mm
    ty = CAT_H - 42 * mm
    c.setFillColor(hex_color("#9B6D55"))
    c.setFont("CardSansBold", 8.8)
    c.drawString(tx, ty, "ILUSTRAÇÃO BOTÂNICA DISPONÍVEL")
    c.setFillColor(hex_color(BODY))
    c.setFont("CardSans", 9)
    lines = [
        "Arte original em aquarela: folhas, fruto",
        "e cápsula de sementes; pigmentos",
        "translúcidos, grafite e textura de papel.",
        "",
        "À esquerda: arte sem texto. Ao centro:",
        "aplicação no cartão informativo Sublimar.",
        "",
        "Esta é a ilustração botânica disponível.",
        "As 56 cartas do jogo não têm arte individual;",
        "usam tipografia, logotipos e formas gráficas.",
    ]
    y = ty - 10 * mm
    for line in lines:
        if line:
            c.drawString(tx, y, line)
        y -= 6.5 * mm
    c.setFillColor(hex_color(MUTED))
    c.setFont("CardSans", 7)
    c.drawRightString(CAT_W - 14 * mm, 12 * mm, f"ILUSTRAÇÃO + CARTÃO · {global_page}/{total_pages}")


def build_visual_catalog(cards: Sequence[dict], grouped: OrderedDict, destination: Path) -> int:
    sections = catalog_sections(grouped)
    cards_pages = sum(math.ceil(len(section["cards"]) / 4) for section in sections)
    total_pages = 1 + cards_pages + 2
    destination.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(destination), pagesize=landscape(A4), pageCompression=1, invariant=1)
    c.setTitle("Catálogo visual completo — Biblioteca de Descobertas")
    c.setAuthor("Sublimar · Lio Nutri — Mountain Food")
    c.setSubject("Cartas, frentes, versos, mapa da Expedição e ilustração botânica do cartão")

    draw_catalog_overview(c, grouped, total_pages)
    c.showPage()
    global_page = 2
    for section_index, section in enumerate(sections, start=1):
        section_cards = section["cards"]
        page_count = math.ceil(len(section_cards) / 4)
        for page_in_section in range(1, page_count + 1):
            draw_catalog_cards_page(
                c, section, section_index, len(sections), page_in_section,
                global_page, total_pages,
            )
            c.showPage()
            global_page += 1
    draw_map_catalog_page(c, global_page, total_pages)
    c.showPage()
    global_page += 1
    draw_info_card_catalog_page(c, global_page, total_pages)
    c.showPage()
    c.save()
    return total_pages


def main() -> None:
    for path in (LOGO_LIO, LOGO_MOUNTAIN, LOGO_SUBLIMAR, INFO_CARD_PREVIEW, BOTANICAL_ART, MAP_PDF, DATA_PATH):
        if not path.exists():
            raise FileNotFoundError(path)
    register_fonts()
    cards = read_cards()
    grouped = group_cards(cards)
    if list(grouped) != DECK_ORDER:
        raise ValueError(f"Unexpected deck order/ids: {list(grouped)}")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    render_map_preview()

    total_pages = 0
    for deck_id in DECK_ORDER:
        deck_cards = grouped[deck_id]
        deck_name = deck_cards[0]["baralho"]
        pages = build_pdf(
            deck_cards,
            OUTPUT_DIR / DECK_FILENAMES[deck_id],
            f"{deck_name} — Biblioteca de Descobertas",
        )
        total_pages += pages
        print(f"{deck_name}: {len(deck_cards)} cards · {pages} páginas A4")

    pages = build_pdf(
        cards,
        OUTPUT_DIR / "cartas-completas-frente-verso.pdf",
        "Biblioteca de Descobertas — conjunto completo",
    )
    if pages != total_pages:
        raise AssertionError(f"Combined page count {pages} != deck page total {total_pages}")
    print(f"Conjunto completo: {len(cards)} cards · {pages} páginas A4 · {pages // 2} folhas frente e verso")

    catalog_pages = build_visual_catalog(
        cards,
        grouped,
        OUTPUT_DIR / "catalogo-visual-completo.pdf",
    )
    print(f"Catálogo visual: {catalog_pages} páginas paisagem, com cartas, mapa da Expedição e cartão informativo.")


if __name__ == "__main__":
    main()
