"""Build a board only from verified renders of the current GLB and renderer."""
from pathlib import Path
import hashlib
import json
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/covered-market-pavilion'
MODEL = ROOT / 'assets/environment_3d/covered_market_pavilion/pavilhao_feira.glb'
RENDER = ROOT / 'ferramentas/covered_market_pavilion/render.py'
ORDER = [('hero', 'Frente oblíqua'), ('reverse', 'Lado oposto'),
         ('roof', 'Cobertura elevada'), ('detail', 'Detalhe das bancas e apoios')]


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


if not MODEL.is_file():
    raise FileNotFoundError(f'Model not yet available: {MODEL}')
manifest_path = OUT / 'render-manifest.json'
manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
model_hash, script_hash, manifest_hash = sha(MODEL), sha(RENDER), sha(manifest_path)
if manifest['status'] != 'complete' or manifest['model_sha256'] != model_hash or manifest['script_sha256'] != script_hash:
    raise RuntimeError('Renders do not match the current GLB and render script')
rows = manifest['images']
if len(rows) != len(ORDER) or {r['view'] for r in rows} != {k for k, _ in ORDER}:
    raise RuntimeError('Expected exactly the four distinct views')
images = {row['view']: row for row in rows}
board = Image.new('RGB', (1400, 1100), '#f4f4f1')
draw = ImageDraw.Draw(board)
font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 23)
title = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 30)
draw.text((22, 12), 'Pavilhão de feira coberta · exterior autoral', font=title, fill='#202723')
draw.text((22, 52), 'Mixar / Cycles · GLB reimportado · aprovação estética pendente', font=font, fill='#434e48')
for i, (key, label) in enumerate(ORDER):
    row = images[key]
    path = OUT / (key + '.png')
    if row['file'] != path.relative_to(ROOT).as_posix() or sha(path) != row['sha256']:
        raise RuntimeError(f'Render hash/path mismatch: {key}')
    with Image.open(path) as original:
        original.load()
        if original.format != 'PNG' or original.size != (1000, 650):
            raise RuntimeError(f'Unexpected render format or size: {key}')
        tile = original.convert('RGB').resize((700, 455), Image.Resampling.LANCZOS)
    x, y = (i % 2) * 700, 100 + (i // 2) * 500
    board.paste(tile, (x, y))
    draw.text((x + 16, y + 461), label, font=font, fill='#202723')
if sha(MODEL) != model_hash or sha(RENDER) != script_hash or sha(manifest_path) != manifest_hash:
    raise RuntimeError('Inputs changed while assembling the board')
for row in rows:
    if sha(OUT / (row['view'] + '.png')) != row['sha256']:
        raise RuntimeError('Render changed while assembling the board')
path = OUT / 'prancha-pavilhao.jpg'
board.save(path, quality=94)
with Image.open(path) as saved:
    saved.load()
    if saved.size != board.size:
        raise RuntimeError('Board failed decode/size check')
result = {'model_sha256': model_hash, 'render_script_sha256': script_hash,
          'render_manifest_sha256': manifest_hash, 'board_script_sha256': sha(Path(__file__).resolve()),
          'file': path.relative_to(ROOT).as_posix(), 'sha256': sha(path),
          'views': [key for key, _ in ORDER]}
(OUT / 'board-manifest.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(path)
