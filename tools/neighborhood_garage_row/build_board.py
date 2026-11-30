"""Render comparison board from current-hash inspection images only."""
from pathlib import Path
import hashlib
import json
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/neighborhood-garage-row'
MODEL = ROOT / 'assets/environment_3d/neighborhood_garage_row/garagens_bairro.glb'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
manifest = json.loads((OUT / 'render-manifest.json').read_text(encoding='utf-8'))
assert manifest['model_sha256'] == sha(MODEL)
images = {row['view']: row for row in manifest['images']}
order = [('hero', 'Visão geral — três boxes fechados'),
         ('reverse', 'Verso — calha e descida'),
         ('roof', 'Cobertura — fechamento e inclinação corrigidos'),
         ('detail', 'Detalhe — portão e ferragens')]
assert set(images) == {key for key, _ in order}
board = Image.new('RGB', (1400, 1100), '#f4f4f1')
draw = ImageDraw.Draw(board)
font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 23)
title = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 30)
draw.text((22, 12), 'Garagens de bairro · exterior autoral', font=title, fill='#202723')
draw.text((22, 52), 'Mixar / Cycles · modelo reimportado · aprovação estética pendente', font=font, fill='#434e48')
for i, (key, label) in enumerate(order):
    row = images[key]
    path = ROOT / row['file']
    assert sha(path) == row['sha256']
    with Image.open(path) as original:
        original.load()
        assert original.size == (1000, 650)
        tile = original.convert('RGB').resize((700, 455), Image.Resampling.LANCZOS)
    x, y = (i % 2) * 700, 100 + (i // 2) * 500
    board.paste(tile, (x, y))
    draw.text((x + 16, y + 461), label, font=font, fill='#202723')
path = OUT / 'prancha-garagens.jpg'
board.save(path, quality=94)
with Image.open(path) as saved:
    saved.load()
    assert saved.size == board.size
(OUT / 'board-manifest.json').write_text(json.dumps({'model_sha256': sha(MODEL), 'file': path.relative_to(ROOT).as_posix(), 'sha256': sha(path), 'views': [key for key, _ in order]}, indent=2), encoding='utf-8')
print(path)
