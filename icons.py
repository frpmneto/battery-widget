"""Desenho dos ícones da bandeja.

Tudo é desenhado em alta resolução (S px) e reduzido para OUT px com antialiasing,
para ficar nítido nos 24 px da bandeja (escala 150%).
Barra de tarefas escura -> contornos claros.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from devices import Reading

S = 256          # resolução de trabalho
OUT = 64         # tamanho entregue ao Windows (ele reduz para 24/32 px)

GREEN, YELLOW, RED, GRAY = (46, 190, 80), (240, 180, 30), (230, 60, 50), (120, 120, 120)
OUTLINE = (235, 235, 235)
EMPTY = (255, 255, 255, 40)       # interior "vazio": branco bem transparente
BOLT = (255, 225, 40)
FONT_PATH = Path(r"C:\Windows\Fonts\segoeuib.ttf")


def level_color(r: Reading) -> tuple[int, int, int]:
    if r.percent is None:
        return GRAY
    return GREEN if r.percent >= 50 else YELLOW if r.percent >= 20 else RED


def _font(px: int) -> ImageFont.ImageFont:
    try:
        return ImageFont.truetype(str(FONT_PATH), px)
    except OSError:
        return ImageFont.load_default()


def _finish(img: Image.Image) -> Image.Image:
    return img.resize((OUT, OUT), Image.LANCZOS)


# ------------------------------------------------------------ silhuetas
# Cada silhueta é desenhada duas vezes: como máscara (preenchimento) e como contorno.
def _mouse_shapes(d: ImageDraw.ImageDraw, fill=None, outline=None, width=0) -> None:
    # Corpo visto de cima: um "ovo" alongado, mais largo atrás (embaixo)
    d.rounded_rectangle((58, 10, 198, 246), radius=70, fill=fill, outline=outline, width=width)
    if outline is not None:
        d.line((128, 18, 128, 104), fill=outline, width=width)          # divisão dos botões
        d.rounded_rectangle((116, 42, 140, 84), radius=12, outline=outline, width=width // 2 + 2)  # scroll


def _headset_shapes(d: ImageDraw.ImageDraw, fill=None, outline=None, width=0) -> None:
    # Arco da cabeça: faixa oca (contorno por fora e por dentro), para também "encher"
    band = 46
    outer = (22, 8, 234, 220)
    inner = (22 + band, 8 + band, 234 - band, 220 - band)
    if fill is not None:
        d.arc(outer, start=180, end=360, fill=fill, width=band)
    if outline is not None:
        d.arc(outer, start=180, end=360, fill=outline, width=width)
        d.arc((inner[0] - width // 2, inner[1] - width // 2, inner[2] + width // 2, inner[3] + width // 2),
              start=180, end=360, fill=outline, width=width)
    # Conchas
    for x0 in (8, 170):
        d.rounded_rectangle((x0, 108, x0 + 78, 248), radius=32, fill=fill, outline=outline, width=width)


SHAPES = {"mouse": _mouse_shapes, "fone": _headset_shapes}


def _bolt(d: ImageDraw.ImageDraw, cx: int, cy: int, scale: float = 1.0) -> None:
    pts = [(10, -64), (-34, 8), (-4, 8), (-14, 64), (34, -10), (4, -10), (16, -64)]
    pts = [(cx + x * scale, cy + y * scale) for x, y in pts]
    d.polygon(pts, fill=BOLT, outline=(20, 20, 20), width=int(8 * scale))


# --------------------------------------------------------------- estilos
def style_fill(kind: str, r: Reading) -> Image.Image:
    """A: silhueta que enche de baixo para cima conforme a bateria."""
    shape = SHAPES[kind]
    mask = Image.new("L", (S, S), 0)
    shape(ImageDraw.Draw(mask), fill=255)

    inner = Image.new("RGBA", (S, S), EMPTY)
    if r.percent is not None:
        top = S - int(S * max(r.percent, 4) / 100)   # mínimo visível de 4%
        ImageDraw.Draw(inner).rectangle((0, top, S, S), fill=level_color(r) + (255,))

    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.paste(inner, (0, 0), mask)
    outline = OUTLINE if r.percent is not None else GRAY
    shape(ImageDraw.Draw(img), outline=outline, width=16)

    if r.charging:
        _bolt(ImageDraw.Draw(img), 128, 150, 1.05)
    return _finish(img)


def style_number(kind: str, r: Reading) -> Image.Image:
    """Original: número grande em quadrado (mouse) ou círculo (fone)."""
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    color = level_color(r)
    text = "–" if r.percent is None else str(r.percent)
    if kind == "fone":
        d.ellipse((0, 0, S - 1, S - 1), fill=color)
    else:
        d.rounded_rectangle((0, 0, S - 1, S - 1), radius=56, fill=color)
    font = _font(184 if len(text) <= 2 else 136)
    box = d.textbbox((0, 0), text, font=font)
    w, h = box[2] - box[0], box[3] - box[1]
    d.text(((S - w) / 2 - box[0], (S - h) / 2 - box[1]), text, font=font, fill="white")
    if r.charging:
        _bolt(d, 196, 60, 0.75)
    return _finish(img)


def _number(d: ImageDraw.ImageDraw, r: Reading, box: tuple[int, int, int, int],
            color=(255, 255, 255), stroke=(15, 15, 15), stroke_w: int = 14) -> None:
    """Desenha a porcentagem centralizada e o maior possível dentro de box."""
    text = "–" if r.percent is None else str(r.percent)
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    size = 240
    while size > 40:
        font = _font(size)
        b = d.textbbox((0, 0), text, font=font, stroke_width=stroke_w)
        if b[2] - b[0] <= bw and b[3] - b[1] <= bh:
            break
        size -= 6
    w, h = b[2] - b[0], b[3] - b[1]
    d.text((x0 + (bw - w) / 2 - b[0], y0 + (bh - h) / 2 - b[1]), text, font=font,
           fill=color, stroke_width=stroke_w, stroke_fill=stroke)


def _silhouette(kind: str, size: int, color, width: int = 16) -> Image.Image:
    """Silhueta de contorno em uma imagem quadrada de lado `size`."""
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    SHAPES[kind](ImageDraw.Draw(img), outline=color, width=width)
    return img.resize((size, size), Image.LANCZOS)


IMAGES_DIR = Path(__file__).with_name("imagens")


def _custom_image(kind: str) -> Image.Image | None:
    """Imagem própria do usuário: imagens/mouse.png e imagens/fone.png (fundo transparente)."""
    p = IMAGES_DIR / f"{kind}.png"
    if not p.exists():
        return None
    try:
        im = Image.open(p).convert("RGBA")
    except OSError:
        return None
    im.thumbnail((S, S), Image.LANCZOS)
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    canvas.alpha_composite(im, ((S - im.width) // 2, (S - im.height) // 2))
    return canvas


def style_bar(kind: str, r: Reading) -> Image.Image:
    """B: silhueta em cima + barra de bateria embaixo."""
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    color = OUTLINE if r.percent is not None else GRAY
    img.alpha_composite(_silhouette(kind, 176, color, width=20), ((S - 176) // 2, 0))
    d = ImageDraw.Draw(img)
    bar = (14, 190, 242, 250)
    d.rounded_rectangle(bar, radius=18, fill=(255, 255, 255, 40), outline=color, width=10)
    if r.percent is not None:
        inner_w = bar[2] - bar[0] - 28
        right = bar[0] + 14 + int(inner_w * max(r.percent, 4) / 100)
        d.rounded_rectangle((bar[0] + 14, bar[1] + 14, right, bar[3] - 14), radius=8, fill=level_color(r))
    if r.charging:
        _bolt(d, 128, 90, 0.95)
    return _finish(img)


def style_number_mini(kind: str, r: Reading) -> Image.Image:
    """C: número grande colorido pelo nível + mini silhueta no canto."""
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    color = OUTLINE if r.percent is not None else GRAY
    img.alpha_composite(_silhouette(kind, 100, color, width=26), (0, 0))
    d = ImageDraw.Draw(img)
    _number(d, r, (0, 70, S, S), color=level_color(r) if r.percent is not None else GRAY)
    if r.charging:
        _bolt(d, 200, 52, 0.75)
    return _finish(img)


def style_image_number(kind: str, r: Reading) -> Image.Image:
    """D: imagem de fundo (a sua, se existir em imagens/) esmaecida + número por cima."""
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bg = _custom_image(kind)
    if bg is None:
        bg = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        SHAPES[kind](ImageDraw.Draw(bg), fill=level_color(r) + (255,), outline=OUTLINE, width=16)
    faded = bg.copy()
    faded.putalpha(faded.getchannel("A").point(lambda a: a * 55 // 100))
    img.alpha_composite(faded)
    d = ImageDraw.Draw(img)
    _number(d, r, (0, 20, S, S - 20))
    if r.charging:
        _bolt(d, 210, 46, 0.7)
    return _finish(img)


STYLES = {
    "A": ("A · Silhueta que enche", style_fill),
    "B": ("B · Silhueta + barra", style_bar),
    "C": ("C · Número + mini ícone", style_number_mini),
    "D": ("D · Imagem + número", style_image_number),
    "N": ("Número (original)", style_number),
}
DEFAULT_STYLE = "A"


def render(style: str, kind: str, r: Reading) -> Image.Image:
    return STYLES.get(style, STYLES[DEFAULT_STYLE])[1](kind, r)
