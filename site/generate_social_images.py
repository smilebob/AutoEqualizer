"""Generate crisp branded OpenGraph and GitHub Social Preview PNG assets."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ICON_PATH = ROOT / "custom_components" / "auto_equalizer" / "brand" / "icon@2x.png"
OG_OUT = ROOT / "site" / "static" / "og-default.png"
SOCIAL_OUT = ROOT / "docs" / "seo" / "social-preview.png"


def _load_font(
    size: int, *, bold: bool = False
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _draw_card(width: int, height: int, out_path: Path) -> None:
    img = Image.new("RGB", (width, height), (11, 15, 23))
    draw = ImageDraw.Draw(img)

    for x in range(0, width, 80):
        draw.line([(x, 0), (x, height)], fill=(20, 28, 44), width=1)
    for y in range(0, height, 80):
        draw.line([(0, y), (width, y)], fill=(20, 28, 44), width=1)

    eq_x = [int(width * f) for f in (0.56, 0.62, 0.68, 0.74, 0.80, 0.86, 0.92)]
    eq_y = [int(height * f) for f in (0.76, 0.68, 0.56, 0.48, 0.44, 0.52, 0.34)]
    for i, (cx, cy) in enumerate(zip(eq_x, eq_y, strict=True)):
        bar_w = 22
        draw.rounded_rectangle(
            [cx - bar_w // 2, cy, cx + bar_w // 2, int(height * 0.84)],
            radius=8,
            fill=(28, 42, 66) if i % 2 == 0 else (36, 53, 82),
        )
    draw.line(
        list(zip(eq_x, eq_y, strict=True)), fill=(255, 107, 44), width=6, joint="curve"
    )
    for cx, cy in zip(eq_x, eq_y, strict=True):
        draw.ellipse(
            [cx - 9, cy - 9, cx + 9, cy + 9],
            fill=(255, 107, 44),
            outline=(255, 255, 255),
            width=2,
        )

    if ICON_PATH.exists():
        icon = (
            Image.open(ICON_PATH)
            .convert("RGBA")
            .resize((112, 112), Image.Resampling.LANCZOS)
        )
        img.paste(icon, (72, 76), icon)

    draw.rectangle([0, 0, 12, height], fill=(255, 107, 44))

    title_font = _load_font(58, bold=True)
    sub_font = _load_font(30, bold=False)
    pill_font = _load_font(22, bold=True)

    draw.text((206, 86), "AutoEqualizer", fill=(241, 245, 249), font=title_font)
    draw.text(
        (208, 152), "for Home Assistant (HACS)", fill=(56, 189, 248), font=sub_font
    )

    draw.text(
        (72, 260),
        "AI 7-Band Automatic EQ\nfor JBL Bar Soundbars",
        fill=(248, 250, 252),
        font=_load_font(44, bold=True),
        spacing=12,
    )
    draw.text(
        (72, 412),
        "Bar 300 • 500 • 700 • 800 • 1000 • 1300 • 1300X (MK1 & MK2)",
        fill=(148, 163, 184),
        font=_load_font(24, bold=False),
    )

    pills = ["ai_task / Ollama", "14 EQ Profiles", "Auto Cinema Restore"]
    px = 72
    for text in pills:
        bbox = draw.textbbox((0, 0), text, font=pill_font)
        pw = bbox[2] - bbox[0] + 34
        draw.rounded_rectangle(
            [px, 492, px + pw, 542],
            radius=24,
            fill=(30, 41, 59),
            outline=(255, 107, 44),
            width=2,
        )
        draw.text((px + 17, 504), text, fill=(255, 237, 213), font=pill_font)
        px += pw + 18

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)


def main() -> None:
    _draw_card(1200, 630, OG_OUT)
    _draw_card(1280, 640, SOCIAL_OUT)
    print(f"Generated {OG_OUT} and {SOCIAL_OUT}")


if __name__ == "__main__":
    main()
