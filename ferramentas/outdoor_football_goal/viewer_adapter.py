"""Viewer isolado da trave; helpers compartilhados somente leitura."""
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ferramentas'))
import review_glock19 as lifecycle

OUT = ROOT / 'output/outdoor-football-goal/viewer'
MODEL = ROOT / 'assets/environment_3d/outdoor_football_goal/trave_minifutebol.glb'
UI = ROOT / 'ferramentas/catalog_ui'
_original_atomic_write = lifecycle.atomic_write


def atomic_write_retry(path, data):
    for attempt in range(20):
        try:
            return _original_atomic_write(path, data)
        except PermissionError:
            if attempt == 19:
                raise
            time.sleep(.05)


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Template compartilhado mudou: ' + old)
    return text.replace(old, new)


def check_owner():
    receipt = json.loads((ROOT / 'ferramentas/outdoor_football_goal/ownership.json').read_text(encoding='utf-8'))
    if ((receipt.get('asset_id'), receipt.get('owner'), receipt.get('token')) != ('outdoor_football_goal', 'water-tower-footbridge-continuous-structures', 'a7d4fd7d9c804c5ebf685eb3a267120f') or receipt.get('status') not in {'reserved', 'published_for_visual_review_not_engine_integrated'}):
        raise RuntimeError('Conflito de propriedade da trave')


def prepare():
    check_owner()
    if not MODEL.is_file():
        raise FileNotFoundError(f'Modelo GLB da trave ainda não disponível: {MODEL}')
    provenance = MODEL.with_suffix('.asset.json')
    if not provenance.is_file():
        raise FileNotFoundError(f'Metadados finais da trave ainda não disponíveis: {provenance}')
    raw = MODEL.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    meshes = lifecycle.validate_glb(raw)
    metadata = json.loads(provenance.read_text(encoding='utf-8'))
    if metadata.get('sha256') != digest or metadata.get('meshes') != meshes:
        raise ValueError('GLB diverge do hash ou quantidade de malhas dos metadados')
    meta = {'label': 'Trave de minifutebol', 'sha256': digest, 'meshes': meshes}
    data = {'outdoor-football-goal': {'label': meta['label'], 'url': '/asset.glb', 'description': 'Trave de minifutebol · avaliação visual pendente'}}
    page = (UI / 'viewer.html').read_text(encoding='utf-8')
    for old, new in [
        ('__MODEL_JSON__', json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')),
        ('<title>Modelo 3D</title>', '<title>Trave de minifutebol — avaliação</title>'),
        ('</style>', '.views{display:flex!important;position:absolute;bottom:12px;left:12px;gap:6px;z-index:2}.views button{padding:7px 12px;background:#fff;border:1px solid #bbb;border-radius:6px;cursor:pointer}</style>'),
        ('<button data-view="reset">Reiniciar</button>', '<button data-view="reset">3/4</button><button data-view="front">Frente</button><button data-view="reverse">Outro ângulo</button><button data-view="top">Topo</button>'),
    ]:
        page = replace_once(page, old, new)
    runtime = (UI / 'viewer.js').read_text(encoding='utf-8')
    # Local presentation only: retain cast shadows on the ground; this viewer
    # does not evaluate self-shadow. GLB materials/geometry stay unchanged.
    runtime = replace_once(runtime, 'n.castShadow=true;n.receiveShadow=true', 'n.castShadow=true;n.receiveShadow=false')
    runtime = replace_once(runtime, "if(view==='front')", "if(view==='reverse'){camera.up.set(0,1,0);camera.position.set(fitDistance*.25,targetY+fitDistance*.8,-fitDistance)}\n     else if(view==='front')")
    fit = 'fitDistance=Math.max(size.y/(2*Math.tan(vfov/2)),size.x/(2*Math.tan(hfov/2)),size.z/(2*Math.tan(hfov/2)))*1.48;'
    runtime = replace_once(runtime, fit, 'fitDistance=radius/Math.sin(Math.min(vfov,hfov)/2)*1.10;')
    check_owner()
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / 'review.html'
    if not path.is_file() or path.read_text(encoding='utf-8') != page:
        atomic_write_retry(path, page.encode('utf-8'))
    class FrozenModel:
        def read_bytes(self):
            return raw
    return page.encode('utf-8'), runtime.encode('utf-8'), FrozenModel(), meta


def main():
    lifecycle.OUT = OUT
    lifecycle.prepare = prepare
    lifecycle.atomic_write = atomic_write_retry
    lifecycle.main()


if __name__ == '__main__':
    try:
        main()
    except Exception:
        check_owner()
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'review-error.txt').write_text(traceback.format_exc(), encoding='utf-8')
        raise
