"""Local authored SVGs. Stdlib only; no network, ML, or external artwork.
Run explicitly with Python; runtime/regression never executes this authoring tool.
"""
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parent


def svg(width, height, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">{body}</svg>\n'


def write(name, width, height, body):
    (ROOT / name).write_text(svg(width, height, body), encoding="utf-8")


MAP = '''<g stroke-linejoin="round" stroke-linecap="round">
<path d="M15 38 39 29 65 38 89 29 114 38 112 108 88 100 65 109 40 100 16 108Z" fill="#8c7653" stroke="#423e32" stroke-width="3"/>
<path d="M16 34 40 25 65 34 89 25 113 34 111 103 88 95 65 104 40 95 17 104Z" fill="#e4d4ae" stroke="#423e32" stroke-width="3"/>
<path d="M40 25 65 34 65 104 40 95Z" fill="#c3b18a"/>
<path d="M89 25 113 34 111 103 88 95Z" fill="#cab992"/>
<path d="M40 27 40 95M65 35 65 102M89 27 88 94" fill="none" stroke="#877558" stroke-width="1.4"/>
<path d="M42 30 42 92M67 38 67 97M91 30 90 91" fill="none" stroke="#f5e6c3" stroke-opacity=".55" stroke-width="1.4"/>
<g fill="none" stroke="#59574a" stroke-width="2.5" opacity=".9">
<path d="m24 81 9-4 8 2 8-7 15 3 12-11 13 4 13-8"/>
<path d="m29 46 5 15 12 3 4 9m18-29 3 13 17-5 3 15m-7 18-9-4-7 7"/>
</g><path d="m22 95 6-2m22-54 5 2m42 43 7 2" stroke="#8d7855" stroke-width="1.4"/>
</g>'''
PAPER = '''<g stroke-linejoin="round" stroke-linecap="round">
<path d="m27 19 61-3 18 20-2 77-76 2-4-27Z" fill="#9a8563" stroke="#4c4638" stroke-width="3"/>
<path d="m25 16 60-2 19 20-2 76-75 2-3-28Z" fill="#e8d9b6" stroke="#4c4638" stroke-width="3"/>
<path d="m85 14-1 23 20-3" fill="#bfae87" stroke="#6d604b" stroke-width="2"/>
<path d="m29 21 43-2m-43 5 9-1m55 77-9 4-16-2m-40-7 2 11 8-1M30 77l9-4-9-7" fill="none" stroke="#b9a17a" stroke-width="1.7"/>
<path d="m32 32 9-3m-10 5 7-1m49 58 9-4m-9 7 6-2" stroke="#b19a72" stroke-width="1" opacity=".7"/>
<path d="m31 48 3 5-3 6m59-9 7-6-3-4" fill="none" stroke="#d0bc94" stroke-width="2"/>
</g>'''
PENCIL = '''<g stroke-linejoin="round" stroke-linecap="round">
<path d="m17 111 8-31 65-66q5-5 10 0l11 11q5 5 0 10l-65 66Z" fill="#484336" stroke="#3d3b31" stroke-width="3"/>
<path d="m25 80 18 18 59-59-18-18Z" fill="#bd8a39"/>
<path d="m25 80 6 6 60-59-7-6Z" fill="#e1b760"/>
<path d="m37 92 6 6 59-59-6-6Z" fill="#8d622b"/>
<path d="m18 109 8-29 17 18Z" fill="#d6bc8c" stroke="#655641" stroke-width="1.5"/>
<path d="m18 109 4-13 7 7Z" fill="#3d3e37"/>
<path d="m84 21 8-8q4-4 8 0l12 12q4 4 0 8l-9 8Z" fill="#ac7d73" stroke="#4d4439" stroke-width="2"/>
<path d="m81 24 19 19 7-7-19-19Z" fill="#a4a59a" stroke="#5e6258" stroke-width="1.5"/>
<path d="m84 23 18 18m-14-22 18 18" stroke="#d8d6bb" stroke-width="1.3"/>
<path d="m36 77 42-42" stroke="#f0c878" stroke-width="1.3"/>
</g>'''
PEN = '''<g stroke-linejoin="round" stroke-linecap="round">
<path d="m17 112 8-25 62-72q5-5 10-1l14 12q5 4 1 10l-63 73-27 7Z" fill="#263b3d" stroke="#30372f" stroke-width="3"/>
<path d="m26 86 19 17 48-55-19-17Z" fill="#365457"/>
<path d="m30 85 5 4 46-53-5-3Z" fill="#64817b"/>
<path d="m19 111 8-25 18 17Z" fill="#afb5a6" stroke="#47544e" stroke-width="1.5"/>
<path d="m18 113 5-13 6 5Z" fill="#303b36"/>
<path d="m74 31 18 16 20-22-18-15Z" fill="#243d3f" stroke="#4e635e" stroke-width="1.5"/>
<path d="m88 18 12 11-22 25-4-4 18-22-7-6Z" fill="#bdc6b5" stroke="#67796e" stroke-width="1.4"/>
<path d="m48 98 4 3m24-68 15 13" stroke="#b4bba9" stroke-width="2"/>
</g>'''


def background():
    rng = random.Random(20261025)
    parts = ['''<defs>
<radialGradient id="paper"><stop stop-color="#e9dbb9"/><stop offset=".7" stop-color="#e7d8b5"/><stop offset="1" stop-color="#d0ba8c"/></radialGradient>
<radialGradient id="stain"><stop stop-color="#98713f" stop-opacity=".24"/><stop offset="1" stop-color="#98713f" stop-opacity="0"/></radialGradient>
<linearGradient id="edge" x2="0" y2="1"><stop stop-color="#8e744e" stop-opacity=".22"/><stop offset=".10" stop-color="#8e744e" stop-opacity="0"/><stop offset=".9" stop-color="#8e744e" stop-opacity="0"/><stop offset="1" stop-color="#8e744e" stop-opacity=".20"/></linearGradient>
</defs><path d="M0 0H1024V640H0Z" fill="url(#paper)"/><path d="M0 0H1024V640H0Z" fill="url(#edge)"/>''']
    # Fibres, crumple networks, stains confined to the outside 12%; clean center.
    for _ in range(650):
        side = rng.randrange(4)
        if side == 0:
            x, y = rng.uniform(3, 1021), rng.uniform(3, 61)
        elif side == 1:
            x, y = rng.uniform(3, 1021), rng.uniform(579, 637)
        elif side == 2:
            x, y = rng.uniform(3, 96), rng.uniform(66, 574)
        else:
            x, y = rng.uniform(928, 1021), rng.uniform(66, 574)
        dx, dy = rng.uniform(-6, 8), rng.uniform(-2, 3)
        parts.append(f'<path d="m{x:.1f} {y:.1f} {dx:.1f} {dy:.1f}" stroke="{rng.choice(["#aa956b", "#fff2ce"])}" stroke-width="{rng.uniform(.35,.9):.2f}" opacity="{rng.uniform(.15,.4):.2f}"/>')
    for x, y, rx, ry in [(46, 29, 100, 42), (980, 139, 48, 70), (91, 610, 130, 34), (950, 609, 100, 48), (17, 402, 38, 92), (668, 13, 130, 33)]:
        parts.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="url(#stain)"/>')
    folds = ['M0 19 38 31 67 7 92 35 142 9 175 18', 'M3 180 37 204 17 233 58 264 28 302 4 316', 'M1023 327 986 349 1008 389 967 420 1012 445', 'M241 640 282 606 327 627 354 591 396 625 441 638', 'M716 0 737 34 771 15 807 47 836 21 889 4', 'M1024 603 985 587 960 620 926 597 897 638']
    for path in folds:
        parts.append(f'<path d="{path}" fill="none" stroke="#9c8057" stroke-width="2.2" opacity=".22"/><path d="{path}" transform="translate(1.8 2)" fill="none" stroke="#fff1cc" stroke-width="1.7" opacity=".48"/>')
    for path in ['M1 6 23 9 37 3 69 8 103 3', 'M1020 44 1015 62 1021 86 1016 108', 'M3 537 9 555 3 574 10 602', 'M864 637 889 631 914 637 944 632 975 638']:
        parts.append(f'<path d="{path}" fill="none" stroke="#786347" stroke-width="2" opacity=".48"/>')
    return ''.join(parts)


def main():
    for name, body in [('map_folded.svg', MAP), ('paper.svg', PAPER), ('pencil.svg', PENCIL), ('pen.svg', PEN)]:
        write(name, 128, 128, body)
    write('paper_background.svg', 1024, 640, background())
    # Reuse the exact icon vector groups, with both writing alternatives and no text.
    recipe = f'''<g transform="translate(0 8) scale(.88)">{PAPER}</g>
<path d="M111 62v16m-8-8h16" stroke="#c8b58f" stroke-width="3" stroke-linecap="round"/>
<g transform="translate(121 1) scale(.55)">{PENCIL}</g>
<path d="m184 60-16 23" stroke="#a29272" stroke-width="2"/>
<g transform="translate(144 65) scale(.55)">{PEN}</g>
<path d="M222 72h26m-9-9 10 9-10 9" fill="none" stroke="#c8b58f" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
<g transform="translate(258 5)">{MAP}</g>'''
    write('map_recipe.svg', 384, 144, recipe)
    # Stable integration filenames; older descriptive names remain byte-identical aliases.
    write('map.svg', 128, 128, MAP)
    write('recipe.svg', 384, 144, recipe)


if __name__ == '__main__':
    main()
