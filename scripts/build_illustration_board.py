#!/usr/bin/env python3
"""Build one high-resolution board with every card face and visual asset.

Run from the repository root after building the card PDFs:
  python scripts/build_illustration_board.py

The board preserves the card artwork as rendered from the print PDFs and fits
all standalone images without cropping. It is intentionally tall so the 112
card faces remain large enough to inspect when zoomed.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import pypdfium2 as pdfium
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import build_card_decks as decks  # noqa: E402

ASSET_DIR = ROOT / "assets"
CARD_DIR = ASSET_DIR / "cartas"
OUTPUT_PATH = CARD_DIR / "prancha-visual-completa.png"
BOTANICAL_ART = ASSET_DIR / "cartao-brinde-lionutri-base.jpg"
INFO_CARD = ASSET_DIR / "cartao-educativo-lionutri.png"
MAP_PREVIEW = CARD_DIR / "mapa-da-expedicao-preview.png"

WIDTH = 4600
PAD_X = 140
HEADER_H = 250
SECTION_BAR_H = 70
SECTION_BAR_GAP = 18
DECK_HEADER_H = 68
DECK_HEADER_GAP = 16
DECK_GAP = 28
COLUMNS = 5
FACE_W = 380
FACE_H = 570
FACE_GAP = 12
PAIR_GAP = 28
FACE_LABEL_H = 24
CAPTION_H = 30
ROW_GAP = 22
ROW_STEP = FACE_LABEL_H + FACE_H + CAPTION_H + ROW_GAP
RENDER_SCALE = 2.5
ASSET_PANEL_H = 1100
FOOTER_H = 155
BOTTOM_PAD = 70

BACKGROUND = (248, 246, 239)
WHITE = (255, 255, 255)
INK = (48, 56, 49)
BODY = (65, 72, 65)
MUTED = (105, 113, 103)
BORDER = (219, 215, 204)
PANEL = (255, 254, 250)
DECK_ACCENTS = {
    "PD": "#5C963F",
    "PO": "#5C963F",
    "ADP": "#197AA7",
    "CI": "#B47C35",
    "EC": "#5C7B91",
}

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
SUIT_LABELS = [
    ("Folha", "#5C963F"),
    ("Grão", "#B47C35"),
    ("Gota", "#197AA7"),
    ("Semente", "#B52C66"),
]


def font(filename: str, size: int) -> ImageFont.FreeTypeFont:
    path = FONT_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Required DejaVu font not found: {path}")
    return ImageFont.truetype(str(path), size=size)


def text_at(draw: ImageDraw.ImageDraw, xy: Tuple[float, float], text: str,
            typeface: ImageFont.FreeTypeFont, fill: Tuple[int, int, int]) -> None:
    x, y = xy
    box = draw.textbbox((0, 0), text, font=typeface)
    draw.text((x, y - box[1]), text, font=typeface, fill=fill)


def centered_text(draw: ImageDraw.ImageDraw, center: Tuple[float, float], text: str,
                  typeface: ImageFont.FreeTypeFont,
                  fill: Tuple[int, int, int]) -> None:
    cx, cy = center
    box = draw.textbbox((0, 0), text, font=typeface)
    width, height = box[2] - box[0], box[3] - box[1]
    draw.text((cx - width / 2 - box[0], cy - height / 2 - box[1]),
              text, font=typeface, fill=fill)


def rgb(hex_value: str) -> Tuple[int, int, int]:
    value = hex_value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def pale(hex_value: str, white_mix: float = 0.9) -> Tuple[int, int, int]:
    color = rgb(hex_value)
    return tuple(round(channel * (1 - white_mix) + 255 * white_mix) for channel in color)


def fit_image(image: Image.Image, size: Tuple[int, int]) -> Image.Image:
    return ImageOps.contain(image.convert("RGBA"), size, method=Image.Resampling.LANCZOS)


def paste_contained(board: Image.Image, image: Image.Image, box: Tuple[int, int, int, int]) -> None:
    left, top, width, height = box
    fitted = fit_image(image, (width, height))
    x = left + (width - fitted.width) // 2
    y = top + (height - fitted.height) // 2
    board.paste(fitted, (x, y), fitted.getchannel("A"))


def catalog_height(grouped: Dict[str, Sequence[dict]]) -> int:
    y = HEADER_H + SECTION_BAR_H + SECTION_BAR_GAP
    for index, deck_id in enumerate(decks.DECK_ORDER):
        y += DECK_HEADER_H + DECK_HEADER_GAP
        y += math.ceil(len(grouped[deck_id]) / COLUMNS) * ROW_STEP
        if index < len(decks.DECK_ORDER) - 1:
            y += DECK_GAP
    y += SECTION_BAR_H + SECTION_BAR_GAP + ASSET_PANEL_H + 35 + FOOTER_H + BOTTOM_PAD
    return y


def draw_logo_header(board: Image.Image, draw: ImageDraw.ImageDraw) -> None:
    title_font = font("DejaVuSerif-Bold.ttf", 55)
    subtitle_font = font("DejaVuSans.ttf", 26)
    label_font = font("DejaVuSans-Bold.ttf", 16)

    draw.rounded_rectangle((90, 44, WIDTH - 90, 220), radius=24,
                           fill=WHITE, outline=BORDER, width=2)
    text_at(draw, (145, 75), "PRANCHA VISUAL · BIBLIOTECA DE DESCOBERTAS",
            title_font, INK)
    text_at(draw, (148, 151),
            "56 cartas · 112 faces · 5 conjuntos · todas as imagens reunidas em uma prancha",
            subtitle_font, MUTED)

    logos = [
        (ASSET_DIR / "logo-lionutri.png", "Lio Nutri"),
        (ASSET_DIR / "logo-mountain-food.jpg", "Mountain Food"),
        (ASSET_DIR / "logo-sublimar.png", "Sublimar"),
    ]
    panel_w, panel_h, gap = 330, 132, 22
    total_w = len(logos) * panel_w + (len(logos) - 1) * gap
    x0 = WIDTH - 145 - total_w
    y0 = 66
    for index, (path, label) in enumerate(logos):
        x = x0 + index * (panel_w + gap)
        draw.rounded_rectangle((x, y0, x + panel_w, y0 + panel_h), radius=16,
                               fill=(250, 249, 244), outline=BORDER, width=2)
        with Image.open(path) as source:
            logo = source.convert("RGBA")
        paste_contained(board, logo, (x + 20, y0 + 8, panel_w - 40, 88))
        centered_text(draw, (x + panel_w / 2, y0 + 111), label, label_font, MUTED)


def draw_section_bar(draw: ImageDraw.ImageDraw, y: int, label: str,
                     accent: str = "#5C963F", detail: str = "") -> None:
    x, width = PAD_X, WIDTH - 2 * PAD_X
    draw.rounded_rectangle((x, y, x + width, y + SECTION_BAR_H), radius=18,
                           fill=pale(accent, 0.91), outline=BORDER, width=1)
    draw.rounded_rectangle((x + 18, y + 13, x + 29, y + SECTION_BAR_H - 13),
                           radius=6, fill=rgb(accent))
    text_at(draw, (x + 50, y + 16), label,
            font("DejaVuSans-Bold.ttf", 28), INK)
    if detail:
        draw.text((x + width - 26, y + SECTION_BAR_H / 2), detail,
                  font=font("DejaVuSans.ttf", 19), fill=MUTED, anchor="rm")


def draw_deck_header(draw: ImageDraw.ImageDraw, y: int,
                     deck_id: str, title: str, count: int) -> None:
    accent = DECK_ACCENTS[deck_id]
    x, width = PAD_X, WIDTH - 2 * PAD_X
    draw.rounded_rectangle((x, y, x + width, y + DECK_HEADER_H), radius=18,
                           fill=pale(accent, 0.91), outline=BORDER, width=1)
    draw.rounded_rectangle((x + 18, y + 13, x + 31, y + DECK_HEADER_H - 13),
                           radius=7, fill=rgb(accent))
    text_at(draw, (x + 54, y + 16), title,
            font("DejaVuSerif-Bold.ttf", 31), INK)
    draw.text((x + width - 34, y + DECK_HEADER_H / 2), f"{count} cartas",
              font=font("DejaVuSans-Bold.ttf", 23), fill=INK, anchor="rm")

    if deck_id in {"PD", "EC"}:
        chip_font = font("DejaVuSans.ttf", 16)
        total_palette_width = 790
        start_x = x + width - total_palette_width - 205
        for i, (label, hex_color) in enumerate(SUIT_LABELS):
            item_x = start_x + i * 190
            draw.ellipse((item_x, y + 25, item_x + 18, y + 43), fill=rgb(hex_color))
            text_at(draw, (item_x + 27, y + 23), label, chip_font, BODY)


def crop_card(page_image: Image.Image, page_height_pt: float, slot: int) -> Image.Image:
    x, y = decks.card_positions()[slot]
    left = round(x * RENDER_SCALE)
    top = round((page_height_pt - (y + decks.CARD_H)) * RENDER_SCALE)
    right = round((x + decks.CARD_W) * RENDER_SCALE)
    bottom = round((page_height_pt - y) * RENDER_SCALE)
    bleed = max(2, round(RENDER_SCALE))
    bounds = (
        max(0, left - bleed),
        max(0, top - bleed),
        min(page_image.width, right + bleed),
        min(page_image.height, bottom + bleed),
    )
    crop = page_image.crop(bounds)
    fitted = ImageOps.contain(crop, (FACE_W, FACE_H), method=Image.Resampling.LANCZOS)
    result = Image.new("RGB", (FACE_W, FACE_H), WHITE)
    result.paste(fitted.convert("RGB"),
                 ((FACE_W - fitted.width) // 2, (FACE_H - fitted.height) // 2))
    return result


def draw_pair(board: Image.Image, draw: ImageDraw.ImageDraw,
              front: Image.Image, back: Image.Image, card: dict,
              column: int, row_y: int, grid_left: int, count_in_row: int) -> None:
    pair_w = 2 * FACE_W + FACE_GAP
    grid_step = pair_w + PAIR_GAP
    row_offset = (COLUMNS - count_in_row) * grid_step // 2
    x = grid_left + row_offset + column * grid_step

    label_font = font("DejaVuSans-Bold.ttf", 14)
    caption_font = font("DejaVuSans-Bold.ttf", 17)
    centered_text(draw, (x + FACE_W / 2, row_y + FACE_LABEL_H / 2), "FRENTE", label_font, MUTED)
    centered_text(draw, (x + FACE_W + FACE_GAP + FACE_W / 2,
                         row_y + FACE_LABEL_H / 2), "VERSO", label_font, MUTED)

    image_y = row_y + FACE_LABEL_H
    for image, image_x in ((front, x), (back, x + FACE_W + FACE_GAP)):
        draw.rounded_rectangle((image_x - 4, image_y - 4,
                                image_x + FACE_W + 4, image_y + FACE_H + 4),
                               radius=13, fill=WHITE, outline=BORDER, width=2)
        board.paste(image, (image_x, image_y))

    caption = f"{card['codigo']}  ·  {card['titulo']}"
    centered_text(draw, (x + pair_w / 2, image_y + FACE_H + 15), caption,
                  caption_font, BODY)


def draw_asset_panels(board: Image.Image, draw: ImageDraw.ImageDraw, y: int) -> int:
    draw_section_bar(draw, y, "IMAGENS ORIGINAIS, CARTÃO EDUCATIVO E MATERIAL DE APOIO",
                     "#9B6D55", "3 peças · sem cortes")
    panel_y = y + SECTION_BAR_H + SECTION_BAR_GAP
    panel_gap = 42
    panel_width = (WIDTH - 2 * PAD_X - 2 * panel_gap) // 3
    panel_height = ASSET_PANEL_H
    labels = [
        (BOTANICAL_ART, "Ilustração botânica original", "Arte de base · aquarela"),
        (INFO_CARD, "Cartão educativo final", "Aplicação da arte · 80 × 120 mm"),
        (MAP_PREVIEW, "Mapa da Expedição", "Material de apoio · A4"),
    ]
    label_font = font("DejaVuSerif-Bold.ttf", 27)
    detail_font = font("DejaVuSans.ttf", 19)

    for index, (path, title, detail) in enumerate(labels):
        x = PAD_X + index * (panel_width + panel_gap)
        draw.rounded_rectangle((x, panel_y, x + panel_width, panel_y + panel_height),
                               radius=22, fill=WHITE, outline=BORDER, width=2)
        centered_text(draw, (x + panel_width / 2, panel_y + 42), title,
                      label_font, INK)
        with Image.open(path) as source:
            image = source.convert("RGBA")
        box = (x + 65, panel_y + 90, panel_width - 130, 885)
        paste_contained(board, image, box)
        centered_text(draw, (x + panel_width / 2, panel_y + panel_height - 35),
                      detail, detail_font, MUTED)
    return panel_y + panel_height


def build_board() -> Path:
    required = [
        ASSET_DIR / "logo-lionutri.png",
        ASSET_DIR / "logo-mountain-food.jpg",
        ASSET_DIR / "logo-sublimar.png",
        BOTANICAL_ART,
        INFO_CARD,
        CARD_DIR / "mapa-da-expedicao.pdf",
        decks.DATA_PATH,
    ] + [CARD_DIR / decks.DECK_FILENAMES[deck_id] for deck_id in decks.DECK_ORDER]
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise FileNotFoundError("Missing image or card input(s): " + ", ".join(missing))

    if not MAP_PREVIEW.is_file():
        decks.render_map_preview()

    cards = decks.read_cards()
    grouped = decks.group_cards(cards)
    expected_counts = {"PD": 24, "PO": 8, "ADP": 8, "CI": 8, "EC": 8}
    actual_counts = {deck_id: len(grouped.get(deck_id, [])) for deck_id in decks.DECK_ORDER}
    if actual_counts != expected_counts:
        raise ValueError(f"Expected all 56 cards across five models; found {actual_counts}")

    board = Image.new("RGB", (WIDTH, catalog_height(grouped)), BACKGROUND)
    draw = ImageDraw.Draw(board)
    draw_logo_header(board, draw)

    y = HEADER_H
    draw_section_bar(draw, y, "CARTAS · FRENTE À ESQUERDA, VERSO À DIREITA",
                     "#5C963F", "56 pares · 112 faces")
    y += SECTION_BAR_H + SECTION_BAR_GAP

    pair_w = 2 * FACE_W + FACE_GAP
    grid_width = COLUMNS * pair_w + (COLUMNS - 1) * PAIR_GAP
    grid_left = (WIDTH - grid_width) // 2

    for deck_index, deck_id in enumerate(decks.DECK_ORDER):
        deck_cards = grouped[deck_id]
        deck_name = deck_cards[0]["baralho"]
        draw_deck_header(draw, y, deck_id, deck_name, len(deck_cards))
        y += DECK_HEADER_H + DECK_HEADER_GAP

        pdf_path = CARD_DIR / decks.DECK_FILENAMES[deck_id]
        document = pdfium.PdfDocument(str(pdf_path))
        expected_pages = (len(deck_cards) // 4) * 2
        if len(document) != expected_pages:
            raise ValueError(f"Unexpected page count in {pdf_path.name}: {len(document)}")
        try:
            for batch_start in range(0, len(deck_cards), 4):
                page_number = (batch_start // 4) * 2
                front_page = document[page_number]
                back_page = document[page_number + 1]
                front_image = front_page.render(scale=RENDER_SCALE).to_pil().convert("RGB")
                back_image = back_page.render(scale=RENDER_SCALE).to_pil().convert("RGB")
                page_height_pt = front_page.get_size()[1]
                batch = deck_cards[batch_start:batch_start + 4]
                for index, card in enumerate(batch):
                    global_index = batch_start + index
                    row_number, column = divmod(global_index, COLUMNS)
                    row_y = y + row_number * ROW_STEP
                    row_cards_count = min(COLUMNS, len(deck_cards) - row_number * COLUMNS)
                    back_slot = (index // 2) * 2 + (1 - index % 2)
                    front_thumb = crop_card(front_image, page_height_pt, index)
                    back_thumb = crop_card(back_image, page_height_pt, back_slot)
                    draw_pair(board, draw, front_thumb, back_thumb, card,
                              column, row_y, grid_left, row_cards_count)
                del front_image, back_image
        finally:
            document.close()

        y += math.ceil(len(deck_cards) / COLUMNS) * ROW_STEP
        if deck_index < len(decks.DECK_ORDER) - 1:
            y += DECK_GAP

    y += SECTION_BAR_GAP
    y = draw_asset_panels(board, draw, y)
    y += 34

    note_box = (PAD_X, y, WIDTH - PAD_X, y + FOOTER_H)
    draw.rounded_rectangle(note_box, radius=20, fill=(242, 240, 232), outline=BORDER, width=2)
    text_at(draw, (PAD_X + 34, y + 20),
            "COMPLETUDE · 5/5 modelos · 56/56 cartas · 112/112 faces · 6/6 imagens independentes",
            font("DejaVuSans-Bold.ttf", 23), INK)
    text_at(draw, (PAD_X + 34, y + 68),
            "As cartas do jogo não têm arte individual: usam tipografia, logotipos e formas gráficas.",
            font("DejaVuSans.ttf", 20), BODY)
    text_at(draw, (PAD_X + 34, y + 108),
            "A aquarela pertence ao cartão educativo; o mapa é apoio tipográfico. Nenhum item visual está faltando.",
            font("DejaVuSans.ttf", 20), BODY)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    board.save(OUTPUT_PATH, format="PNG", optimize=True, compress_level=8)
    return OUTPUT_PATH


def main() -> None:
    output = build_board()
    with Image.open(output) as result:
        print(f"Prancha visual: {output.relative_to(ROOT)} · {result.width} × {result.height}px")
        print(f"Arquivo: {output.stat().st_size / (1024 * 1024):.1f} MiB")


if __name__ == "__main__":
    main()
