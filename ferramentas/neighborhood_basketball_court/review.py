"""Independent read-only review adapter; does not build or change assets."""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ferramentas'))
import review_glock19 as lifecycle

OUT = ROOT / 'output/neighborhood-basketball-court/viewer'
MODEL = ROOT / 'assets/environment_3d/neighborhood_basketball_court/quadra_basquete.glb'
UI = ROOT / 'ferramentas/catalog_ui'


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Shared viewer template changed: ' + old)
    return text.replace(old, new)


def prepare():
    claim = json.loads((Path(__file__).parent / 'ownership.json').read_text(encoding='utf-8'))
    if claim['asset_id'] != 'neighborhood_basketball_court' or claim['owner'] != 'hospital-corridors-doors-roadside-sequence' or claim['status'] not in ('reserved', 'delivered'):
        raise ValueError('Court ownership changed or released')
    meta = json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
    raw = MODEL.read_bytes()
    if hashlib.sha256(raw).hexdigest() != meta['sha256']:
        raise ValueError('GLB differs from recorded SHA-256')
    if lifecycle.validate_glb(raw) != meta['meshes']:
        raise ValueError('GLB mesh inventory differs from metadata')
    data = {'neighborhood-basketball-court': {'label': meta['label'], 'url': '/asset.glb', 'description': 'Quadra de bairro autoral; avaliação visual pendente'}}
    page = replace_once((UI / 'viewer.html').read_text(encoding='utf-8'), '__MODEL_JSON__', json.dumps(data, ensure_ascii=False).replace('<', '\\u003c'))
    page = replace_once(page, '<title>Modelo 3D</title>', '<title>Quadra de basquete — avaliação</title>')
    page = replace_once(page, '</style>', '.views{display:flex!important;position:absolute;bottom:12px;left:12px;gap:6px;z-index:2}.views button{padding:7px 12px;background:#fff;border:1px solid #bbb;border-radius:6px;cursor:pointer}</style>')
    page = replace_once(page, '<button data-view="reset">Reiniciar</button>', '<button data-view="reset">3/4</button><button data-view="front">Frente</button><button data-view="reverse">Verso</button><button data-view="top">Topo</button>')
    runtime = (UI / 'viewer.js').read_text(encoding='utf-8')
    runtime = replace_once(runtime, "if(view==='front')", "if(view==='reverse'){camera.up.set(0,1,0);camera.position.set(-fitDistance*.65,targetY+fitDistance*.45,-fitDistance*.7)}\n     else if(view==='front')")
    runtime = replace_once(runtime, 'fitDistance=Math.max(size.y/(2*Math.tan(vfov/2)),size.x/(2*Math.tan(hfov/2)),size.z/(2*Math.tan(hfov/2)))*1.48;', 'fitDistance=radius/Math.sin(Math.min(vfov,hfov)/2)*1.10;')
    runtime = replace_once(runtime, '     controls.target.set(0,targetY,0);', '     const damping=controls.enableDamping;controls.enableDamping=false;controls.update();controls.enableDamping=damping;\n     controls.target.set(0,targetY,0);')
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / 'review.html'
    if not path.exists() or path.read_text(encoding='utf-8') != page:
        lifecycle.atomic_write(path, page.encode('utf-8'))
    return page.encode('utf-8'), runtime.encode('utf-8'), MODEL, meta


if __name__ == '__main__':
    lifecycle.OUT = OUT
    lifecycle.prepare = prepare
    try:
        lifecycle.main()
    except Exception:
        import traceback
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'review-error.txt').write_text(traceback.format_exc(), encoding='utf-8')
        raise
