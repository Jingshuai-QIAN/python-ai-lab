"""Render the sequence diagram that shows control handing off in the async notes."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUTPUT = Path(__file__).resolve().parent / "images"
SCALE = 3

INK = "#000000"
MUTED = "#263F61"
HEADER = "#004FC4"
ACCENT = "#0062F5"
PAPER = "#FFFFFF"
BAND = "#F2F8FF"
FILL = "#E6F2FF"
RULE = "#D8E9FF"
LIFELINE = "#BBD4F5"

WIDTH = 820
FONTS = Path("C:/Windows/Fonts")
FONT_FILES = {
    "text": "msyh.ttc",
    "bold": "msyhbd.ttc",
    "code": "consola.ttf",
    "code_bold": "consolab.ttf",
}

# Participant names are written in Markdown style: text in backticks uses the code font.
PARTICIPANTS = ["`asyncio.run`", "事件循环", "`main`", "`add_async`"]
CENTERS = {"asyncio.run": 92, "事件循环": 262, "main": 452, "add_async": 690}

# Each step is a tuple whose first entry selects the row type:
#   ("call", sender, receiver, label, highlight)  control moves on, drawn as a solid arrow
#   ("ret", sender, receiver, label, highlight)   control or a value returns, dashed arrow
#   ("note", lines)                               statements the same actor runs without pausing
#   ("band", "begins" | "ends", label)            shaded region where main is suspended
STEPS = [
    ("call", "asyncio.run", "事件循环", "创建事件循环，把协程对象 `main()` 交给它运行", False),
    ("call", "事件循环", "main", "驱动 `main` 从第一行开始执行", False),
    (
        "note",
        [
            "打印 `Calling add_async`",
            "`pending_sum = add_async(2, 3)`",
            "`add_async` 的函数体还没执行",
            "打印 `Got: coroutine`",
            "打印 `About to await`",
        ],
    ),
    ("call", "main", "事件循环", "`await pending_sum`：`main` 挂起，把控制权交还事件循环", True),
    ("band", "begins", "`main` 挂起期间"),
    ("call", "事件循环", "add_async", "驱动 `add_async` 执行，打印 `Inside add_async`", False),
    ("ret", "add_async", "main", "`return 5`，`5` 就是 `await pending_sum` 的值", True),
    ("band", "ends", ""),
    ("call", "事件循环", "main", "把控制权交给 `main`，从 `await` 后面继续", True),
    ("note", ["`result` 得到 `5`，打印 `Got: 5`", "`main` 走到末尾，正常返回"]),
    ("ret", "main", "事件循环", "`main` 结束，控制权回到事件循环", False),
    ("ret", "事件循环", "asyncio.run", "没有待运行的协程，`asyncio.run` 关闭事件循环并返回", False),
]


def font(style: str, size: float) -> ImageFont.FreeTypeFont:
    """Load one of the Windows fonts used by the diagram at the requested logical size."""
    return ImageFont.truetype(str(FONTS / FONT_FILES[style]), round(size * SCALE))


def segments(markup: str, size: float, bold: bool = False) -> list[tuple[str, ImageFont.FreeTypeFont]]:
    """Split backtick markup into prose and code runs so both fonts can be drawn together."""
    pieces = []
    for index, chunk in enumerate(markup.split("`")):
        if not chunk:
            continue
        if index % 2:
            pieces.append((chunk, font("code_bold" if bold else "code", size)))
        else:
            pieces.append((chunk, font("bold" if bold else "text", size)))
    return pieces


def measure(pieces) -> float:
    """Return the rendered width of one line in scaled pixels."""
    return sum(piece_font.getlength(chunk) for chunk, piece_font in pieces)


def draw_line(draw, left, center_y, pieces, color, backing=None, padding=0.0):
    """Draw mixed-font runs on a shared baseline, optionally over an opaque backing box."""
    ascent, descent = pieces[0][1].getmetrics()
    baseline = center_y * SCALE + (ascent - descent) / 2
    width = measure(pieces)
    if backing is not None:
        draw.rectangle(
            (
                left * SCALE - padding * SCALE,
                baseline - ascent - padding * SCALE,
                left * SCALE + width + padding * SCALE,
                baseline + descent + padding * SCALE,
            ),
            fill=backing,
        )
    cursor = left * SCALE
    for chunk, piece_font in pieces:
        draw.text((cursor, baseline), chunk, font=piece_font, fill=color, anchor="ls")
        cursor += piece_font.getlength(chunk)


def draw_centered(draw, center_x, center_y, pieces, color):
    """Center one line of mixed-font runs on a vertical axis."""
    draw_line(draw, center_x - measure(pieces) / SCALE / 2, center_y, pieces, color)


def draw_dashed_line(draw, start, end, color, width, dash=6, gap=4):
    """Draw a horizontal or vertical dashed segment; coordinates use logical units."""
    (x1, y1), (x2, y2) = start, end
    horizontal = y1 == y2
    length = abs(x2 - x1) if horizontal else abs(y2 - y1)
    direction = 1 if (x2 - x1 if horizontal else y2 - y1) >= 0 else -1
    offset = 0.0
    while offset < length:
        step = min(dash, length - offset)
        begin = (offset * direction + (x1 if horizontal else y1)) * SCALE
        finish = ((offset + step) * direction + (x1 if horizontal else y1)) * SCALE
        if horizontal:
            draw.line((begin, y1 * SCALE, finish, y1 * SCALE), color, width)
        else:
            draw.line((x1 * SCALE, begin, x1 * SCALE, finish), color, width)
        offset += dash + gap


def arrowhead(draw, tip_x, y, direction, color):
    """Fill a triangle pointing left or right at the end of a horizontal arrow."""
    length = 9 * SCALE
    half = 4.5 * SCALE
    draw.polygon(
        [
            (tip_x, y * SCALE),
            (tip_x - direction * length, y * SCALE - half),
            (tip_x - direction * length, y * SCALE + half),
        ],
        fill=color,
    )


def layout():
    """Compute the vertical position and height of every row before drawing anything."""
    rows = []
    cursor = 146.0
    open_band = None
    for step in STEPS:
        if step[0] == "note":
            height = len(step[1]) * 21 + 20
            rows.append({"kind": "note", "y": cursor, "height": height})
            cursor += height + 18
        elif step[0] == "band":
            if step[1] == "begins":
                open_band = {"kind": "band", "y": cursor, "label": step[2]}
                rows.append(open_band)
                cursor += 30
            else:
                open_band["height"] = cursor - open_band["y"]
                cursor += 16
        else:
            rows.append({"kind": "arrow", "y": cursor, "height": 50})
            cursor += 50
    return rows, cursor


def render():
    """Draw the sequence diagram and save it next to the notes that embed it."""
    rows, content_bottom = layout()
    header_top = 96
    header_height = 36
    footer_top = content_bottom + 10
    height = footer_top + 98

    image = Image.new("RGB", (WIDTH * SCALE, round(height * SCALE)), PAPER)
    draw = ImageDraw.Draw(image)

    draw_line(draw, 32, 40, segments("控制权和返回值怎么传递", 22, True), HEADER)
    draw_line(draw, 32, 68, segments("以第 1 节的 `add_async` 为例，按时间从上往下读", 14), MUTED)

    bands = [row for row in rows if row["kind"] == "band"]
    for band in bands:
        draw.rounded_rectangle(
            (20 * SCALE, band["y"] * SCALE, (WIDTH - 20) * SCALE, (band["y"] + band["height"]) * SCALE),
            radius=14 * SCALE,
            fill=BAND,
        )
        draw_line(draw, 34, band["y"] + 16, segments(band["label"], 13, True), ACCENT)

    def inside_band(y: float) -> bool:
        """Report whether a label sits on a shaded band, which should show through its backing."""
        return any(band["y"] <= y <= band["y"] + band["height"] for band in bands)

    for name in PARTICIPANTS:
        x = CENTERS[name.strip("`")]
        draw_dashed_line(
            draw, (x, header_top + header_height + 6), (x, content_bottom - 6), LIFELINE, SCALE, dash=5, gap=5
        )

    for name in PARTICIPANTS:
        center = CENTERS[name.strip("`")]
        pieces = segments(name, 16, True)
        box_width = measure(pieces) / SCALE + 30
        draw.rounded_rectangle(
            (
                (center - box_width / 2) * SCALE,
                header_top * SCALE,
                (center + box_width / 2) * SCALE,
                (header_top + header_height) * SCALE,
            ),
            radius=9 * SCALE,
            fill=FILL,
        )
        draw_centered(draw, center, header_top + header_height / 2, pieces, HEADER)

    steps = iter(step for step in STEPS if step[0] != "band")
    for row in rows:
        if row["kind"] == "band":
            continue
        step = next(steps)
        y, height_or_size = row["y"], row["height"]
        if row["kind"] == "note":
            lines = step[1]
            widest = max(measure(segments(line, 14)) for line in lines) / SCALE
            box_width = widest + 26
            center = CENTERS["main"]
            draw.rounded_rectangle(
                (
                    (center - box_width / 2) * SCALE,
                    y * SCALE,
                    (center + box_width / 2) * SCALE,
                    (y + height_or_size) * SCALE,
                ),
                radius=8 * SCALE,
                fill=PAPER,
                outline=RULE,
                width=SCALE,
            )
            for index, line in enumerate(lines):
                draw_centered(draw, center, y + 21 + index * 21, segments(line, 14), INK)
        else:
            _, sender, receiver, label, highlight = step
            start = CENTERS[sender]
            stop = CENTERS[receiver]
            direction = 1 if stop > start else -1
            arrow_y = y + 30
            color = ACCENT if highlight else MUTED
            if step[0] == "call":
                draw.line(
                    (start * SCALE, arrow_y * SCALE, (stop - direction * 8) * SCALE, arrow_y * SCALE),
                    color,
                    2 * SCALE,
                )
            else:
                draw_dashed_line(draw, (start, arrow_y), (stop - direction * 9, arrow_y), color, 2 * SCALE)
            arrowhead(draw, stop * SCALE, arrow_y, direction, color)
            draw_line(
                draw,
                min(start, stop) + 6,
                y + 10,
                segments(label, 14),
                INK,
                backing=BAND if inside_band(y + 10) else PAPER,
                padding=3,
            )

    draw.line((32 * SCALE, footer_top * SCALE, (WIDTH - 32) * SCALE, footer_top * SCALE), RULE, SCALE)
    draw_line(
        draw,
        32,
        footer_top + 26,
        segments("实线：控制权交给下一个执行者　虚线：执行结束，交还控制权或返回值", 13),
        MUTED,
    )
    draw_line(
        draw,
        32,
        footer_top + 50,
        segments("白底方框：同一个协程连续执行的语句，中途不交还控制权", 13),
        MUTED,
    )
    draw_line(
        draw,
        32,
        footer_top + 74,
        segments("简化视角：事件循环「驱动协程」这一步，第 2 节会看到实际由任务（`Task`）完成", 13),
        MUTED,
    )

    OUTPUT.mkdir(exist_ok=True)
    image.save(OUTPUT / "control_handoff.png")


if __name__ == "__main__":
    render()
