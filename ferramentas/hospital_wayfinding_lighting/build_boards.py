"""Create labeled boards only from decoded, hash-bound renders of this kit."""
from pathlib import Path
import hashlib
import json
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/hospital-wayfinding-lighting'
TOOL = Path(__file__).parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    scope = json.loads((TOOL / 'manifest.json').read_text(encoding='utf-8'))
    images = json.loads((OUT / 'render-manifest.json').read_text(encoding='utf-8'))['images']
    expected = [item['id'] + '__' + s for item in scope['items'] for s in item['states']]
    by_slug = {r['slug']: r for r in images}
    if set(by_slug) != set(expected) or len(images) != len(expected):
        raise ValueError('Render inventory incomplete or duplicate')
    states = {'recepcao':'recepção','enfermaria':'enfermaria','exames':'exames','laboratorio':'laboratório','escadas':'escadas','saida':'saída','andar_1':'andar 1','andar_2':'andar 2','intact':'íntegra','intact_off':'íntegra apagada','broken_off':'quebrada apagada'}
    labels = {item['id'] + '__' + s: item['label'] + ' · ' + states[s] for item in scope['items'] for s in item['states']}
    font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 21)
    pages = []
    for start in range(0, len(expected), 6):
        subset = expected[start:start + 6]
        rows = (len(subset) + 1) // 2
        board = Image.new('RGB', (1120, rows * 485), '#f1f2f0')
        draw = ImageDraw.Draw(board)
        for index, slug in enumerate(subset):
            row = by_slug[slug]
            path = ROOT / row['file']
            model = ROOT / 'assets/environment_3d/hospital_wayfinding_lighting' / (slug + '.glb')
            if sha(path) != row['sha256'] or sha(model) != row['model_sha256']:
                raise ValueError('Render/model hash mismatch: ' + slug)
            with Image.open(path) as im:
                im.load()
                thumb = im.convert('RGB')
                thumb.thumbnail((540, 420), Image.Resampling.LANCZOS)
            x, y = (index % 2) * 560, (index // 2) * 485
            board.paste(thumb, (x + (560-thumb.width)//2, y + 8))
            title = str(start + index + 1) + '. ' + labels[slug]
            # Wrap on actual measured width, keeping labels readable at delivery size.
            words = title.split(); lines = ['']
            for word in words:
                candidate = (lines[-1] + ' ' + word).strip()
                if draw.textlength(candidate, font=font) > 530:
                    lines.append(word)
                else:
                    lines[-1] = candidate
            for line_index, line in enumerate(lines):
                draw.text((x + 12, y + 426 + line_index * 25), line, font=font, fill='#24312b')
        file = OUT / ('prancha-' + str(len(pages) + 1) + '.jpg')
        board.save(file, quality=94)
        pages.append({'file': file.relative_to(ROOT).as_posix(), 'sha256': sha(file), 'slugs': subset})
    (OUT / 'board-manifest.json').write_text(json.dumps({'pages': pages, 'ordered_slugs': expected}, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(pages, ensure_ascii=False))


if __name__ == '__main__':
    main()
