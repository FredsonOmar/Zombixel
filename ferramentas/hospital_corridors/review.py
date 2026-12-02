"""Four corridor models in the existing window-scoped viewer; no polling."""
from pathlib import Path
import hashlib
import importlib.util
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ferramentas'))
spec = importlib.util.spec_from_file_location('_corridor_viewer_lifecycle', ROOT / 'ferramentas/urban_street_kit/review.py')
lifecycle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lifecycle)
OUT = ROOT / 'output/hospital-corridors'
ASSETS = ROOT / 'assets/environment_3d/hospital_corridors'
KEYS = ('straight', 'corner', 't', 'cross')


def prepare(asset_root=ASSETS):
    routes, models, hashes = {}, {}, {}
    for key in KEYS:
        path = asset_root / ('corridor_' + key + '.glb')
        raw = path.read_bytes()
        meta = json.loads(path.with_suffix('.asset.json').read_text(encoding='utf-8'))
        digest = hashlib.sha256(raw).hexdigest()
        if digest != meta['sha256'] or lifecycle.validate_glb(raw) != meta['meshes']:
            raise ValueError('Modelo difere do inventário: ' + key)
        url = '/models/' + key + '.glb'
        models[key] = {'label': meta['label'], 'url': url, 'description': 'Estudo visual autoral — sem integração ao jogo'}
        hashes[key] = digest
        routes[url] = (raw, 'model/gltf-binary')
    page = (lifecycle.UI / 'viewer.html').read_text(encoding='utf-8')
    if page.count('__MODEL_JSON__') != 1:
        raise ValueError('Template compartilhado mudou')
    page = page.replace('__MODEL_JSON__', json.dumps(models, ensure_ascii=False).replace('<', '\\u003c'))
    page = page.replace('<title>Modelo 3D</title>', '<title>Corredores hospitalares — avaliação</title>')
    page = page.replace('</style>', '.model-tabs{display:flex!important;position:absolute;left:12px;top:12px;z-index:3;gap:6px;flex-wrap:wrap}.views{display:flex!important;position:absolute;left:12px;bottom:12px;z-index:3;gap:6px}.model-tabs button,.views button{padding:8px 12px;border:1px solid #aaa;border-radius:5px;background:white;cursor:pointer}.model-tabs button[aria-pressed=true]{background:#315b49;color:white}</style>')
    page = page.replace('<button data-view="reset">Reiniciar</button>', '<button data-view="reset">3/4</button><button data-view="top">Topo</button>')
    runtime = (lifecycle.UI / 'viewer.js').read_text(encoding='utf-8')
    runtime = runtime.replace('ground.receiveShadow=true;scene.add(ground)', 'ground.receiveShadow=true')
    runtime = runtime.replace('targetY+fitDistance*.39', 'targetY+fitDistance*.75')
    routes.update({'/': (page.encode('utf-8'), 'text/html; charset=utf-8'),
                   '/ui/viewer.js': (runtime.encode('utf-8'), 'text/javascript'),
                   '/ui/vendor.js': ((lifecycle.UI / 'vendor.js').read_bytes(), 'text/javascript')})
    OUT.mkdir(parents=True, exist_ok=True)
    lifecycle.atomic_write(OUT / 'review.html', page.encode('utf-8'))
    return routes, hashes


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
