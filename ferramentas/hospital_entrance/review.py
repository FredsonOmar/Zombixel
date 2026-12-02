"""Revisão individual da entrada do hospital usando o viewer compartilhado."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ferramentas'))
import review_glock19 as lifecycle

OUT = ROOT / 'output/hospital-entrance'
MODEL = ROOT / 'assets/environment_3d/hospital_entrance/hospital_entrance.glb'
UI = ROOT / 'ferramentas/catalog_ui'


def prepare():
    OUT.mkdir(parents=True, exist_ok=True)
    if not MODEL.is_file():
        raise FileNotFoundError(f'Modelo GLB ainda não disponível: {MODEL}')
    raw = MODEL.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    meshes = lifecycle.validate_glb(raw)
    meta_path = MODEL.with_suffix('.asset.json')
    if meta_path.is_file():
        provenance = json.loads(meta_path.read_text(encoding='utf-8'))
        if 'sha256' in provenance and provenance['sha256'] != digest:
            raise ValueError('GLB diverge do hash de proveniência')
        if 'meshes' in provenance and provenance['meshes'] != meshes:
            raise ValueError('GLB diverge da contagem de malhas de proveniência')
    meta = {'label': 'Entrada do hospital', 'sha256': digest, 'meshes': meshes}
    data = {'hospital-entrance': {'label': meta['label'], 'url': '/asset.glb',
            'description': 'Entrada do hospital · avaliação visual pendente'}}
    page = (UI / 'viewer.html').read_text(encoding='utf-8')
    if page.count('__MODEL_JSON__') != 1:
        raise ValueError('Template compartilhado do viewer mudou')
    page = page.replace('__MODEL_JSON__', json.dumps(data, ensure_ascii=False))
    page = page.replace('<title>Modelo 3D</title>', '<title>Entrada do hospital — avaliação</title>')
    page = page.replace('</style>', '.views{display:flex!important;position:absolute;bottom:12px;left:12px;gap:6px;z-index:2}.views button{padding:7px 12px;background:#fff;border:1px solid #bbb;border-radius:6px;cursor:pointer}</style>')
    page = page.replace('<button data-view="reset">Reiniciar</button>', '<button data-view="reset">3/4</button><button data-view="front">Frente (+Z)</button><button data-view="reverse">Trás (-Z)</button><button data-view="top">Cobertura</button>')
    runtime = (UI / 'viewer.js').read_text(encoding='utf-8')
    anchor = "if(view==='front')"
    if runtime.count(anchor) != 1:
        raise ValueError('API de câmera do viewer compartilhado mudou')
    runtime = runtime.replace(anchor, "if(view==='reverse'){camera.up.set(0,1,0);camera.position.set(0,targetY+fitDistance*.18,-fitDistance)}\n     else if(view==='front')")
    page_path = OUT / 'review.html'
    if not page_path.is_file() or page_path.read_text(encoding='utf-8') != page:
        lifecycle.atomic_write(page_path, page.encode('utf-8'))
    return page.encode('utf-8'), runtime.encode('utf-8'), MODEL, meta


def main():
    lifecycle.OUT = OUT
    lifecycle.prepare = prepare
    lifecycle.main()


if __name__ == '__main__':
    try:
        main()
    except Exception:
        import traceback
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'review-error.txt').write_text(traceback.format_exc(), encoding='utf-8')
        raise
