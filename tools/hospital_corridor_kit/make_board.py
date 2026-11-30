"""Build the labeled delivery board from actual reimported GLB renders."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/hospital-corridor-kit'
ITEMS = [('straight', '1 — Corredor reto'), ('corner_L', '2 — Curva em L'),
         ('junction_T', '3 — Junção em T'), ('cross', '4 — Cruzamento')]


def main():
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 26)
    board = Image.new('RGB', (1440, 1160), '#303030')
    draw = ImageDraw.Draw(board)
    for index, (stem, label) in enumerate(ITEMS):
        image = Image.open(OUT / (stem + '.png'))
        image.load()
        image = image.convert('RGB')
        image.thumbnail((700, 515), Image.Resampling.LANCZOS)
        x, y = (index % 2) * 720, (index // 2) * 580
        draw.text((x + 22, y + 15), label, fill='#ffffff', font=font)
        board.paste(image, (x + (720 - image.width) // 2, y + 60))
    target = OUT / 'quadro-corredores.png'
    board.save(target)
    decoded = Image.open(target)
    decoded.load()
    print(target, decoded.size)


if __name__ == '__main__':
    main()
