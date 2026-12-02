"""Laboratory viewer adapter; shared lifecycle and renderer remain read-only."""
from __future__ import annotations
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

OUT = ROOT / 'output/hospital-laboratory/viewer'
MODEL = ROOT / 'assets/environment_3d/hospital_laboratory/laboratorio_hospitalar.glb'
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
        raise ValueError(f'Template do viewer mudou: {old}')
    return text.replace(old, new)


def prepare():
    if not MODEL.is_file():
        raise FileNotFoundError(f'Modelo GLB ainda não disponível: {MODEL}')
    raw = MODEL.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    meshes = lifecycle.validate_glb(raw)
    provenance = MODEL.with_suffix('.asset.json')
    if provenance.is_file():
        metadata = json.loads(provenance.read_text(encoding='utf-8'))
        if 'sha256' in metadata and metadata['sha256'] != digest:
            raise ValueError('GLB diverge do hash de proveniência')
        if 'meshes' in metadata and metadata['meshes'] != meshes:
            raise ValueError('GLB diverge da contagem de malhas de proveniência')
    meta = {'label': 'Laboratório hospitalar', 'sha256': digest, 'meshes': meshes}
    data = {'hospital-laboratory': {'label': meta['label'], 'url': '/asset.glb',
            'description': 'Laboratório hospitalar · avaliação visual pendente'}}
    page = (UI / 'viewer.html').read_text(encoding='utf-8')
    for old, new in [
        ('__MODEL_JSON__', json.dumps(data, ensure_ascii=False)),
        ('<title>Modelo 3D</title>', '<title>Laboratório hospitalar — avaliação</title>'),
        ('</style>', '.views{display:flex!important;position:absolute;bottom:12px;left:12px;gap:6px;z-index:2}.views button{padding:7px 12px;background:#fff;border:1px solid #bbb;border-radius:6px;cursor:pointer}</style>'),
        ('<button data-view="reset">Reiniciar</button>', '<button data-view="reset">3/4</button><button data-view="front">Frente</button><button data-view="reverse">Outro ângulo</button><button data-view="top">Planta</button>'),
    ]:
        page = replace_once(page, old, new)
    runtime = (UI / 'viewer.js').read_text(encoding='utf-8')
    runtime = replace_once(runtime, "if(view==='front')", "if(view==='reverse'){camera.up.set(0,1,0);camera.position.set(fitDistance*.25,targetY+fitDistance*.8,fitDistance)}\n     else if(view==='front')")
    runtime = replace_once(runtime, 'targetY+fitDistance*.39', 'targetY+fitDistance*.65')
    fit = 'fitDistance=Math.max(size.y/(2*Math.tan(vfov/2)),size.x/(2*Math.tan(hfov/2)),size.z/(2*Math.tan(hfov/2)))*1.48;'
    runtime = replace_once(runtime, fit, 'fitDistance=radius/Math.sin(Math.min(vfov,hfov)/2)*1.10;')
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / 'review.html'
    if not path.is_file() or path.read_text(encoding='utf-8') != page:
        atomic_write_retry(path, page.encode('utf-8'))
    return page.encode('utf-8'), runtime.encode('utf-8'), MODEL, meta


def main():
    lifecycle.OUT = OUT
    lifecycle.prepare = prepare
    lifecycle.atomic_write = atomic_write_retry
    lifecycle.main()


if __name__ == '__main__':
    try:
        main()
    except Exception:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'review-error.txt').write_text(traceback.format_exc(), encoding='utf-8')
        raise
