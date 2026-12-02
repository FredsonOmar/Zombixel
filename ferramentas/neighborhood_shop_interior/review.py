"""Shop interior-only configuration of the existing read-only review lifecycle.
No source polling, gameplay changes, model copies, or shared viewer edits.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ferramentas'))
import review_glock19 as review

OUT = ROOT / 'ferramentas/neighborhood_shop_interior/runtime'
MODEL = ROOT / 'assets/environment_3d/neighborhood_shop_interior/neighborhood_shop_interior.glb'
UI = ROOT / 'ferramentas/catalog_ui'


def prepare():
    OUT.mkdir(parents=True, exist_ok=True)
    meta = json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
    raw = MODEL.read_bytes()
    if hashlib.sha256(raw).hexdigest() != meta['sha256']:
        raise ValueError('Shop model and provenance hash differ')
    if review.validate_glb(raw) != meta['meshes']:
        raise ValueError('Shop mesh inventory differs from provenance')
    models = {'neighborhood-shop-interior': {
        'label': meta['label'], 'url': '/asset.glb',
        'description': 'Interior autoral local por script; avaliação visual pendente',
    }}
    page = (UI / 'viewer.html').read_text(encoding='utf-8')
    page = page.replace('__MODEL_JSON__', json.dumps(models, ensure_ascii=False))
    page = page.replace('<title>Modelo 3D</title>', '<title>Loja de bairro — interior</title>')
    page = page.replace('</style>', '.views{display:flex!important;position:absolute;bottom:12px;left:12px;gap:6px;z-index:2}.views button{padding:7px 12px;background:#fff;border:1px solid #bbb;border-radius:6px;cursor:pointer}</style>')
    page = page.replace('<button data-view="reset">Reiniciar</button>', '<button data-view="reset">3/4</button><button data-view="front">Frente</button><button data-view="reverse">Outro lado</button><button data-view="top">Topo</button>')
    runtime = (UI / 'viewer.js').read_text(encoding='utf-8')
    anchor = "if(view==='front')"
    if runtime.count(anchor) != 1:
        raise ValueError('Existing viewer camera anchor changed; review adapter needs maintenance')
    runtime = runtime.replace(anchor, "if(view==='reverse'){camera.up.set(0,1,0);camera.position.set(0,targetY+fitDistance*.18,-fitDistance)}\n     else if(view==='front')")
    page_path = OUT / 'review.html'
    if not page_path.is_file() or page_path.read_text(encoding='utf-8') != page:
        review.atomic_write(page_path, page.encode('utf-8'))
    return page.encode('utf-8'), runtime.encode('utf-8'), MODEL, meta


if __name__ == '__main__':
    review.OUT = OUT
    review.prepare = prepare
    try:
        review.main()
    except Exception:
        import traceback
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'review-error.txt').write_text(traceback.format_exc(), encoding='utf-8')
        raise
