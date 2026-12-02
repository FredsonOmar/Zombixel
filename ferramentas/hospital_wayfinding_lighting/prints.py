"""Original English hospital signage; artistic, not regulatory signage.

Uso: generate(dest), com dest apontando para a pasta autorizada de PNGs.
Não executa nem grava arquivos ao importar.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = "C:/Windows/Fonts/segoeui.ttf"
NAVY = "#103b4a"
TEAL = "#086a70"
WHITE = "#ffffff"
PALE = "#eaf5f3"


def _font(size):
    return ImageFont.truetype(FONT, size)


def _center(draw, xy, text, font, fill):
    draw.text(xy, text, font=font, fill=fill, anchor="mm")


def _arrow(draw, x, y, size, color):
    # Setas apontam para a direita; a orientação no mundo é definida pelo usuário.
    draw.polygon([(x, y-size*.16), (x+size*.56, y-size*.16),
                  (x+size*.56, y-size*.4), (x+size, y),
                  (x+size*.56, y+size*.4), (x+size*.56, y+size*.16),
                  (x, y+size*.16)], fill=color)


def _direction(label):
    im = Image.new("RGB", (1536, 384), WHITE)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 1535, 383), outline=NAVY, width=12)
    d.rectangle((12, 12, 390, 371), fill=TEAL)
    _arrow(d, 70, 192, 250, WHITE)
    font_size = 136
    while font_size > 60 and d.textbbox((0, 0), label, font=_font(font_size))[2] > 1050:
        font_size -= 2
    d.text((450, 192), label, font=_font(font_size), fill=NAVY, anchor="lm")
    return im


def _floor(number):
    im = Image.new("RGB", (768, 768), WHITE)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 10, 757, 757), radius=34, outline=NAVY, width=12)
    d.rounded_rectangle((30, 30, 737, 737), radius=23, fill=PALE)
    _center(d, (384, 196), "FLOOR", _font(100), NAVY)
    _center(d, (384, 449), str(number), _font(400), TEAL)
    return im


def _sign(kind):
    im = Image.new("RGB", (1024, 640), TEAL)
    d = ImageDraw.Draw(im)
    d.rectangle((8, 8, 1015, 631), outline=WHITE, width=12)
    if kind == "exit":
        # Porta e seta, pictograma ilustrativo e não normativo.
        d.rectangle((210, 100, 405, 370), outline=WHITE, width=20)
        d.ellipse((355, 220, 375, 240), fill=WHITE)
        _arrow(d, 450, 235, 300, WHITE)
        label = "EXIT"
    elif kind == "stairs":
        d.line([(195, 365), (310, 365), (310, 300), (425, 300),
                (425, 235), (540, 235), (540, 170), (655, 170)],
               fill=WHITE, width=24, joint="curve")
        _arrow(d, 620, 255, 180, WHITE)
        label = "STAIRS"
    else:
        # Bolsa de primeiros socorros com cruz branca sobre fundo verde.
        d.rounded_rectangle((270, 155, 754, 380), radius=28, outline=WHITE, width=20)
        d.arc((402, 80, 622, 230), 180, 360, fill=WHITE, width=20)
        d.rectangle((480, 195, 544, 340), fill=WHITE)
        d.rectangle((440, 235, 584, 300), fill=WHITE)
        label = "FIRST AID"
    size = 100
    while size > 40 and d.textbbox((0, 0), label, font=_font(size))[2] > 940:
        size -= 2
    _center(d, (512, 516), label, _font(size), WHITE)
    return im


def generate(dest):
    """Grava 11 PNGs em dest e retorna uma lista de objetos pathlib.Path.

    Arquivos existentes com os mesmos nomes são substituídos. Os pictogramas
    são fictícios e não devem ser considerados sinalização regulamentar.
    """
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    images = {
        "direction_board_recepcao.png": _direction("RECEPTION"),
        "direction_board_enfermaria.png": _direction("WARD"),
        "direction_board_exames.png": _direction("EXAM ROOMS"),
        "direction_board_laboratorio.png": _direction("LABORATORY"),
        "direction_board_escadas.png": _direction("STAIRS"),
        "direction_board_saida.png": _direction("EXIT"),
        "floor_plate_andar_1.png": _floor(1),
        "floor_plate_andar_2.png": _floor(2),
        "exit_sign_intact.png": _sign("exit"),
        "stairs_sign_intact.png": _sign("stairs"),
        "first_aid_sign_intact.png": _sign("first_aid"),
    }
    paths = []
    for name, image in images.items():
        path = dest / name
        image.save(path, format="PNG")
        paths.append(path)
    return paths
