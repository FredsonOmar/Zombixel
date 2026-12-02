"""Create a review board only from exact current-model render records.

Inputs are explicit ID=path pairs to avoid selecting a stale or cropped image
by a directory glob. No engine, generation, network, polling or model writes.
"""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / 'ferramentas/local_railway_station/continuous-batch.json'
OUT = ROOT / 'output/continuous-structure-sequence'


def pairs(values):
    result = {}
    for value in values:
        key, separator, path = value.partition('=')
        if not separator or not key or not path or key in result:
            raise ValueError('Expected one unique ID=path pair per manifest item')
        result[key] = Path(path)
    return result


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_board(images, labels, target):
    width, height = 720, 580
    board = Image.new('RGB', (width * len(images), height), '#f5f5f2')
    font_path = Path('C:/Windows/Fonts/arial.ttf')
    font = ImageFont.truetype(str(font_path), 27) if font_path.exists() else ImageFont.load_default()
    draw = ImageDraw.Draw(board)
    for index, (image, label) in enumerate(zip(images, labels)):
        image = image.convert('RGB')
        image.thumbnail((width - 24, height - 92), Image.Resampling.LANCZOS)
        x = index * width + (width - image.width) // 2
        y = 12 + (height - 92 - image.height) // 2
        board.paste(image, (x, y))
        title = f'{index + 1}. {label}'
        # Wrap captions rather than shrinking them until illegible.
        words, lines, line = title.split(), [], ''
        for word in words:
            candidate = f'{line} {word}'.strip()
            if draw.textlength(candidate, font=font) > width - 40 and line:
                lines.append(line)
                line = word
            else:
                line = candidate
        lines.append(line)
        for offset, text in enumerate(lines):
            draw.text((index * width + 20, height - 78 + offset * 32), text, font=font, fill='#242424')
    board.save(target)
    with Image.open(target) as decoded:
        decoded.load()
    return list(board.size)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, default=MANIFEST)
    parser.add_argument('--output', type=Path, default=OUT)
    parser.add_argument('--record-relative-images', action='store_true', help='Resolve record image paths against the record folder, not the project root')
    parser.add_argument('--record', action='append', required=True, help='ID=render-manifest.json')
    parser.add_argument('--image', action='append', required=True, help='ID=chosen-current-render.png')
    args = parser.parse_args()
    records, chosen = pairs(args.record), pairs(args.image)
    manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
    items = manifest['items']
    ids = {item['id'] for item in items}
    if set(records) != ids or set(chosen) != ids:
        raise ValueError('Explicit image/record IDs must equal the complete manifest ID set')
    rows, images, labels = [], [], []
    for item in items:
        asset_id = item['id']
        image_path = chosen[asset_id].resolve()
        record_path = records[asset_id].resolve()
        record = json.loads(record_path.read_text(encoding='utf-8'))
        current_hash = digest(ROOT / item['model'])
        if record['model_sha256'] != current_hash:
            raise ValueError(f'{asset_id}: render record uses a different model revision')
        matches = []
        for entry in record['images']:
            source = entry.get('path', entry.get('file'))
            source_base = record_path.parent if args.record_relative_images else ROOT
            if source is not None and (source_base / source).resolve() == image_path:
                matches.append(entry)
        if len(matches) != 1 or digest(image_path) != matches[0]['sha256']:
            raise ValueError(f'{asset_id}: selected render missing, duplicate or hash mismatched')
        with Image.open(image_path) as image:
            image.load()
            images.append(image.copy())
        labels.append(item['label'])
        rows.append({'id': asset_id, 'model': item['model'], 'model_sha256': current_hash, 'image': str(image_path), 'image_sha256': matches[0]['sha256'], 'record': str(record_path)})
    args.output.mkdir(parents=True, exist_ok=True)
    target = args.output / 'structures-review-board.png'
    size = make_board(images, labels, target)
    report = {'scope': 'review_board_not_human_approval_or_gameplay_acceptance', 'ordered_items': rows, 'board': str(target), 'board_sha256': digest(target), 'size': size}
    (args.output / 'board-provenance.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
