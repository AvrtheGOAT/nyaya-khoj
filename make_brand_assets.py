"""Generate the favicon set and the Open Graph image into assets/.

Run once (or after changing the brand):  python make_brand_assets.py
Draws with Pillow from system fonts (Georgia for Latin, Nirmala UI for
Devanagari), so no image model or external service is involved.
"""

import os

from PIL import Image, ImageDraw, ImageFont

from nyaya.logo import draw, svg

OUT = "assets"
MIDNIGHT = (13, 14, 18)
SNOW = (255, 250, 250)
SNOW_2 = (240, 241, 246)
TEXT_2 = (70, 71, 76)
RED_ORANGE = (255, 69, 0)
PUNK = (255, 214, 0)
LINE = (232, 226, 225)

FONTS = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")


def font(name, size, index=0):
    return ImageFont.truetype(os.path.join(FONTS, name), size, index=index)


def deva(size, bold=True):
    # Nirmala.ttc: 0 = Nirmala UI, 1 = Nirmala UI Semilight, 2 = Bold (varies);
    # try bold faces first and fall back to regular.
    for idx in ((2, 0) if bold else (0,)):
        try:
            return font("Nirmala.ttc", size, idx)
        except OSError:
            continue
    return font("Nirmala.ttc", size)


def icon(size: int) -> Image.Image:
    """Midnight rounded square, Lady Justice in snow, blindfold and pans in red-orange."""
    scale = 4
    s = size * scale
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.22), fill=MIDNIGHT)
    weight = 1.0 if size >= 120 else (1.35 if size >= 32 else 1.7)
    inset = s * 0.12
    draw(d, inset, inset, (s - 2 * inset) / 46, SNOW, RED_ORANGE, weight=weight)
    return im.resize((size, size), Image.LANCZOS)


def og_image():
    W, H = 1200, 630
    S = 2
    im = Image.new("RGB", (W * S, H * S), SNOW)
    d = ImageDraw.Draw(im)
    pad = 88 * S
    # mark and name
    draw(d, pad - 6 * S, 64 * S, 1.5 * S, MIDNIGHT, RED_ORANGE)
    d.text((pad + 70 * S, 74 * S), "Nyaya Khoj", font=font("georgia.ttf", 34 * S), fill=MIDNIGHT)
    # headline
    head = font("georgia.ttf", 80 * S)
    d.text((pad, 190 * S), "Find the law in", font=head, fill=MIDNIGHT)
    d.text((pad, 286 * S), "your own words", font=head, fill=MIDNIGHT)
    d.text((pad, 410 * S), "जो हुआ, अपने शब्दों में लिखिए। हम क़ानून की धारा दिखाएँगे।",
           font=deva(30 * S, bold=False), fill=TEXT_2)
    d.text((pad, 482 * S), "Bharatiya Nyaya Sanhita, 2023 in 22 Indian languages, by Param 2 Embedding",
           font=font("segoeui.ttf", 26 * S), fill=TEXT_2)
    d.rounded_rectangle([pad, 548 * S, pad + 132 * S, 556 * S], radius=4 * S, fill=RED_ORANGE)
    # the seal, in yellow punk
    sx, sy, sw, sh = 880 * S, 180 * S, 232 * S, 232 * S
    d.rounded_rectangle([sx, sy, sx + sw, sy + sh], radius=32 * S, fill=PUNK)
    hi = deva(38 * S, bold=False)
    bb = d.textbbox((0, 0), "धारा", font=hi)
    d.text((sx + (sw - (bb[2] - bb[0])) / 2 - bb[0], sy + 30 * S), "धारा", font=hi, fill=MIDNIGHT)
    num = font("georgiab.ttf", 96 * S)
    bb = d.textbbox((0, 0), "303", font=num)
    d.text((sx + (sw - (bb[2] - bb[0])) / 2 - bb[0], sy + 96 * S), "303", font=num, fill=MIDNIGHT)
    return im.resize((W, H), Image.LANCZOS)


def favicon_svg() -> str:
    """Scalable favicon; swaps to light strokes when the browser UI is dark."""
    body = svg(ink="var(--ink)", accent="#FF4500")
    style = ("<style>:root{--ink:#0D0E12}"
             "@media (prefers-color-scheme: dark){:root{--ink:#F0F1F6}}</style>")
    return body.replace('focusable="false">', 'focusable="false">' + style, 1)


def main():
    os.makedirs(OUT, exist_ok=True)
    big = icon(512)
    big.save(os.path.join(OUT, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])
    icon(32).save(os.path.join(OUT, "favicon-32.png"))
    icon(16).save(os.path.join(OUT, "favicon-16.png"))
    icon(180).convert("RGB").save(os.path.join(OUT, "apple-touch-icon.png"))
    icon(192).save(os.path.join(OUT, "icon-192.png"))
    icon(512).save(os.path.join(OUT, "icon-512.png"))
    og_image().save(os.path.join(OUT, "og-image.png"), optimize=True)
    with open(os.path.join(OUT, "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(favicon_svg())
    print("wrote favicon.ico, favicon-16/32.png, apple-touch-icon.png, icon-192/512.png, og-image.png, favicon.svg")


if __name__ == "__main__":
    main()
