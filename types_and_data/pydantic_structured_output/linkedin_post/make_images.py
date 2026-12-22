"""Render the two LinkedIn images for the Pydantic lax-mode post.

The rows are copied from the measured output of demo/lax_validation.py on
pydantic 2.14.4. Run with `python make_images.py` from this folder; the PNGs
are written to images/.
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


WIDTH = 1080
HEIGHT = 1350
MARGIN = 72
CARD_WIDTH = WIDTH - 2 * MARGIN

BACKGROUND = "#F6F4EE"
CARD = "#FFFFFF"
BORDER = "#DDD7C9"
DIVIDER = "#E7E2D6"
INK = "#1F2328"
MUTED = "#6B6A63"
ACCEPTED = "#1F7A3D"
REWRITTEN = "#9A6700"
REJECTED = "#B3261E"
TYPE_LAYER = "#2F5D8A"

FONT_DIR = Path("C:/Windows/Fonts")
MONO = FONT_DIR / "consola.ttf"
MONO_BOLD = FONT_DIR / "consolab.ttf"
SANS = FONT_DIR / "segoeui.ttf"
SANS_BOLD = FONT_DIR / "segoeuib.ttf"


def font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    """Load a TrueType font at the requested pixel size."""
    return ImageFont.truetype(str(path), size)


def draw_header(draw: ImageDraw.ImageDraw, title: str, subtitle: str) -> None:
    """Draw the shared eyebrow, title, and subtitle block."""
    draw.text(
        (MARGIN, 64),
        "PYDANTIC 2.14.4  ·  MEASURED OUTPUT",
        font=font(SANS_BOLD, 21),
        fill=MUTED,
        anchor="lm",
    )
    draw.text((MARGIN, 120), title, font=font(SANS_BOLD, 50), fill=INK, anchor="lm")
    draw.text((MARGIN, 178), subtitle, font=font(SANS, 27), fill=MUTED, anchor="lm")


def draw_card(draw: ImageDraw.ImageDraw, top: int, height: int) -> None:
    """Draw one white card with a rounded border and return nothing."""
    draw.rounded_rectangle(
        (MARGIN, top, MARGIN + CARD_WIDTH, top + height),
        radius=22,
        fill=CARD,
        outline=BORDER,
        width=2,
    )


def draw_evidence_card(
    draw: ImageDraw.ImageDraw,
    top: int,
    declaration: str,
    rows: list[tuple[str, str, str]],
) -> None:
    """Draw one model declaration with its measured input/output rows.

    Args:
        draw: Image canvas to draw on.
        top: Top edge of the card in pixels.
        declaration: Model field definition shown as the card heading.
        rows: Triples of input text, result text, and result color.
    """
    row_height = 52
    height = 92 + row_height * len(rows) + 18
    draw_card(draw, top, height)

    left = MARGIN + 34
    draw.text(
        (left, top + 40),
        declaration,
        font=font(MONO_BOLD, 27),
        fill=INK,
        anchor="lm",
    )
    draw.line(
        (left, top + 74, MARGIN + CARD_WIDTH - 34, top + 74),
        fill=DIVIDER,
        width=2,
    )
    for index, (raw, result, color) in enumerate(rows):
        center = top + 92 + row_height * index + row_height // 2
        draw.text((left, center), raw, font=font(MONO, 29), fill=INK, anchor="lm")
        draw.text((left + 280, center), "->", font=font(MONO, 27), fill=MUTED, anchor="lm")
        draw.text((left + 352, center), result, font=font(MONO, 28), fill=color, anchor="lm")


def render_evidence() -> Image.Image:
    """Render the single-image comparison of three model definitions."""
    image = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
    draw = ImageDraw.Draw(image)
    draw_header(
        draw,
        "What the validator accepts",
        "Same input, three field definitions. Only the last rejects both kinds of error.",
    )

    cards = [
        (
            "year: int",
            [
                ("'2016'", "2016", ACCEPTED),
                ("'007'", "7", REWRITTEN),
                ("True", "1", REWRITTEN),
            ],
        ),
        (
            "year: int = Field(ge=1000, le=2100)",
            [
                ("'2016'", "2016", ACCEPTED),
                ("'007'", "rejected (greater_than_equal)", REJECTED),
                ("True", "rejected (greater_than_equal)", REJECTED),
            ],
        ),
        (
            "year: int = Field(strict=True, ge=1000, le=2100)",
            [
                ("'2016'", "rejected (int_type)", REJECTED),
                ("999", "rejected (greater_than_equal)", REJECTED),
                ("2016", "2016", ACCEPTED),
            ],
        ),
    ]

    top = 238
    for declaration, rows in cards:
        draw_evidence_card(draw, top, declaration, rows)
        top += 92 + 52 * len(rows) + 18 + 30

    draw.text(
        (MARGIN, 1156),
        "The JSON Schema says integer. Lax mode still lets the string through.",
        font=font(SANS, 27),
        fill=MUTED,
        anchor="lm",
    )
    draw.text(
        (MARGIN, 1262),
        "Measured in demo/lax_validation.py  ·  python-ai-lab",
        font=font(SANS, 22),
        fill=MUTED,
        anchor="lm",
    )
    return image


def draw_down_arrow(draw: ImageDraw.ImageDraw, center_y: int) -> None:
    """Draw a short downward arrow centered on the canvas."""
    x = WIDTH // 2
    draw.line((x, center_y - 14, x, center_y + 10), fill=MUTED, width=3)
    draw.line((x - 9, center_y + 1, x, center_y + 12, x + 9, center_y + 1), fill=MUTED, width=3)


def draw_layer_card(
    draw: ImageDraw.ImageDraw,
    top: int,
    height: int,
    accent: str,
    label: str,
    code: str,
    question: str,
    example: str,
    result: str,
) -> None:
    """Draw one layer card with a colored side bar, question, and example."""
    draw_card(draw, top, height)
    draw.rounded_rectangle(
        (MARGIN + 18, top + 24, MARGIN + 26, top + height - 24),
        radius=4,
        fill=accent,
    )

    left = MARGIN + 54
    draw.text((left, top + 42), label, font=font(SANS_BOLD, 21), fill=accent, anchor="lm")
    draw.text((left, top + 88), code, font=font(MONO_BOLD, 30), fill=INK, anchor="lm")
    draw.text((left, top + 134), question, font=font(SANS, 26), fill=MUTED, anchor="lm")
    draw.text((left, top + 182), example, font=font(MONO, 26), fill=INK, anchor="lm")

    example_width = draw.textlength(example, font=font(MONO, 26))
    draw.text(
        (left + example_width + 28, top + 182),
        "->",
        font=font(MONO, 25),
        fill=MUTED,
        anchor="lm",
    )
    draw.text(
        (left + example_width + 88, top + 182),
        result,
        font=font(MONO, 26),
        fill=REJECTED,
        anchor="lm",
    )


def render_layers() -> Image.Image:
    """Render the two-layer diagram: type layer then semantic layer."""
    image = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
    draw = ImageDraw.Draw(image)
    draw_header(
        draw,
        "Two layers, two jobs",
        "strict=True checks the type. The range constraint checks the value.",
    )

    draw_layer_card(
        draw,
        top=236,
        height=224,
        accent=TYPE_LAYER,
        label="TYPE LAYER",
        code="Field(strict=True)",
        question="Can this value be converted to an int?",
        example="'2016'",
        result="rejected (int_type)",
    )
    draw_down_arrow(draw, 486)

    draw_layer_card(
        draw,
        top=512,
        height=224,
        accent=REWRITTEN,
        label="SEMANTIC LAYER",
        code="Field(ge=1000, le=2100)",
        question="Is this value a plausible year?",
        example="999",
        result="rejected (greater_than_equal)",
    )
    draw_down_arrow(draw, 762)

    draw_card(draw, top=788, height=188)
    left = MARGIN + 54
    draw.text(
        (left, 830),
        "BOTH LAYERS",
        font=font(SANS_BOLD, 21),
        fill=ACCEPTED,
        anchor="lm",
    )
    draw.text(
        (left, 880),
        "Field(strict=True, ge=1000, le=2100)",
        font=font(MONO_BOLD, 29),
        fill=INK,
        anchor="lm",
    )
    draw.text((left, 932), "2016", font=font(MONO, 27), fill=ACCEPTED, anchor="lm")
    draw.text((left + 110, 932), "->", font=font(MONO, 26), fill=MUTED, anchor="lm")
    draw.text(
        (left + 170, 932),
        "accepted",
        font=font(MONO, 27),
        fill=ACCEPTED,
        anchor="lm",
    )

    draw.text(
        (MARGIN, 1120),
        "Each layer owns its own errors, and together they cover both.",
        font=font(SANS, 27),
        fill=MUTED,
        anchor="lm",
    )
    draw.text(
        (MARGIN, 1262),
        "Measured in demo/lax_validation.py  ·  python-ai-lab",
        font=font(SANS, 22),
        fill=MUTED,
        anchor="lm",
    )
    return image


def main() -> None:
    """Render both images into the images/ folder next to this script."""
    output_dir = Path(__file__).resolve().parent / "images"
    output_dir.mkdir(exist_ok=True)
    render_evidence().save(output_dir / "evidence_cards.png")
    render_layers().save(output_dir / "two_layers.png")
    print(f"wrote {output_dir / 'evidence_cards.png'}")
    print(f"wrote {output_dir / 'two_layers.png'}")


if __name__ == "__main__":
    main()
