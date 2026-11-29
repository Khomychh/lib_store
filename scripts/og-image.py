"""Картинка для прев'ю посилань og-image.jpg (1200x630) — як шапка сайту: фото сторінок, скляна табличка,
назва золотим курсивом Literata і тонкі золоті лінії від назви до країв таблички (див. .plaque і .brand у styles.css).

Після зміни назви магазину чи стилю шапки перегенеруйте її:
    python scripts/og-image.py "КнигоСкинія"
Потрібен Pillow: pip install pillow
Шрифт Literata (той самий, що на сайті з Google Fonts) скрипт при першому запуску завантажить сам
у тимчасову папку, якщо його немає в системі.
"""

import os
import sys
import tempfile
import urllib.request
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "pages.jpg")
OUT = os.path.join(ROOT, "og-image.jpg")
W, H = 1200, 630

# Literata Italic зі змінною вагою й оптичним розміром — як font: italic 500 … Literata на сайті
FONT_URL = "https://github.com/google/fonts/raw/main/ofl/literata/Literata-Italic%5Bopsz,wght%5D.ttf"
FONT_CACHE = os.path.join(tempfile.gettempdir(), "Literata-Italic[opsz,wght].ttf")
FONTS = [
    "C:/Windows/Fonts/Literata-Italic[opsz,wght].ttf",
    os.path.expanduser("~/AppData/Local/Microsoft/Windows/Fonts/Literata-Italic[opsz,wght].ttf"),
    os.path.expanduser("~/Library/Fonts/Literata-Italic[opsz,wght].ttf"),
    FONT_CACHE,
]

# золото назви — --brand-foil зі світлої теми (сайт у прев'ю — світлий): зверху вниз, темна смуга посередині
FOIL = [(0, "#b8913f"), (0.45, "#8a6420"), (0.60, "#5f430f"), (0.85, "#94702c"), (1, "#b08a40")]
GILT = (179, 142, 69)  # --gilt: золото ліній


def find_font():
    path = next((f for f in FONTS if os.path.exists(f)), None)
    if path:
        return path
    print("Завантажую шрифт Literata…")
    urllib.request.urlretrieve(FONT_URL, FONT_CACHE)
    return FONT_CACHE


def hex_rgb(h):
    return tuple(int(h[i : i + 2], 16) for i in (1, 3, 5))


def foil(width, height):
    """Вертикальний градієнт золотої фольги заданого розміру."""
    stops = [(p, hex_rgb(c)) for p, c in FOIL]
    col = Image.new("RGB", (1, height))
    for y in range(height):
        t = y / max(1, height - 1)
        for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
            if p0 <= t <= p1:
                k = (t - p0) / (p1 - p0)
                col.putpixel((0, y), tuple(round(a + (b - a) * k) for a, b in zip(c0, c1)))
                break
    return col.resize((width, height))


lines = sys.argv[1:]
if not lines:
    sys.exit(__doc__)
font_path = find_font()


def literata(size):
    f = ImageFont.truetype(font_path, size)
    f.set_variation_by_axes([min(72, size), 500])  # оптичний розмір — як font-optical-sizing: auto
    return f


# фото: кадр з центру, трохи приглушене, як на сайті
im = Image.open(SRC).convert("RGB")
im = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS)
top = (im.height - H) // 2
im = im.crop((0, top, W, top + H))
im = ImageEnhance.Brightness(im).enhance(0.9)

# віньєтка по краях
vig = Image.new("L", (W, H), 0)
ImageDraw.Draw(vig).ellipse((-W * 0.15, -H * 0.25, W * 1.15, H * 1.25), fill=255)
im = Image.composite(im, Image.new("RGB", (W, H)), vig.filter(ImageFilter.GaussianBlur(120)))

# табличка — як на сайті (620px завширшки, назва 56px), лише в 1.35 раза більша
PW, PAD_X, GAP, RADIUS = 840, 50, 26, 32
probe = ImageDraw.Draw(im)
size = 92
while size > 30:
    font = literata(size)
    text_w = max(probe.textlength(t, font=font) for t in lines)
    # місце для ліній обабіч назви — хоч по 60px
    if text_w <= PW - 2 * PAD_X - 2 * (GAP + 60) and size * len(lines) * 1.15 <= 360:
        break
    size -= 2
font = literata(size)
boxes = [probe.textbbox((0, 0), t, font=font) for t in lines]
gap = round(size * 0.15)
text_h = sum(b[3] - b[1] for b in boxes) + gap * (len(lines) - 1)
text_w = max(probe.textlength(t, font=font) for t in lines)

pw, ph = PW, text_h + 2 * 64
px, py = (W - pw) // 2, (H - ph) // 2

# тінь, скло (розмите фото під світлим шаром) і світлий край
mask = Image.new("L", (W, H), 0)
ImageDraw.Draw(mask).rounded_rectangle((px, py, px + pw, py + ph), RADIUS, fill=255)
shadow = Image.new("L", (W, H), 0)
ImageDraw.Draw(shadow).rounded_rectangle((px, py + 18, px + pw, py + ph + 18), RADIUS, fill=150)
im = Image.composite(Image.new("RGB", (W, H)), im, shadow.filter(ImageFilter.GaussianBlur(28)))
glass = Image.blend(im.filter(ImageFilter.GaussianBlur(22)), Image.new("RGB", (W, H), (246, 246, 244)), 0.8)
im = Image.composite(glass, im, mask)
edge = Image.new("L", (W, H), 0)
ImageDraw.Draw(edge).rounded_rectangle((px, py, px + pw, py + ph), RADIUS, outline=100, width=2)
im = Image.composite(Image.new("RGB", (W, H), (255, 255, 255)), im, edge)

# золоті лінії: від країв таблички (прозорі) до назви (60% золота)
cy = py + ph // 2
left_end = round((W - text_w) / 2) - GAP
right_start = round((W + text_w) / 2) + GAP
line_mask = Image.new("L", (W, H), 0)
for x in range(px + PAD_X, left_end):
    a = round(153 * (x - px - PAD_X) / max(1, left_end - px - PAD_X))
    line_mask.putpixel((x, cy), a)
    line_mask.putpixel((x, cy + 1), a // 2)
for x in range(right_start, px + pw - PAD_X):
    a = round(153 * (px + pw - PAD_X - x) / max(1, px + pw - PAD_X - right_start))
    line_mask.putpixel((x, cy), a)
    line_mask.putpixel((x, cy + 1), a // 2)
im = Image.composite(Image.new("RGB", (W, H), GILT), im, line_mask)

# назва: маска тексту, залита золотою фольгою по висоті рядків
text_mask = Image.new("L", (W, H), 0)
draw = ImageDraw.Draw(text_mask)
y = cy - text_h / 2
for t, b in zip(lines, boxes):
    draw.text(((W - draw.textlength(t, font=font)) / 2, y - b[1]), t, font=font, fill=255)
    y += b[3] - b[1] + gap
ty = round(cy - text_h / 2)
gold = Image.new("RGB", (W, H))
gold.paste(foil(W, text_h + 4), (0, ty - 2))
im = Image.composite(gold, im, text_mask)

im.save(OUT, quality=86, optimize=True, progressive=True)
print("Готово:", os.path.normpath(OUT))
