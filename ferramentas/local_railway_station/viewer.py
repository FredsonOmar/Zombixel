"""Viewer individual: adapta o ciclo de vida compartilhado sem modificar suas fontes."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sys
import traceback
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ferramentas'))
import review_glock19 as lifecycle

OUT = ROOT / 'output/local-railway-station/viewer_runtime'
MODEL = ROOT / 'assets/environment_3d/local_railway_station/estacao_ferroviaria.glb'
UI = ROOT / 'ferramentas/catalog_ui'
_atomic_write_once = lifecycle.atomic_write


def atomic_write_with_retry(path, data):
    """Windows readers can briefly deny replacement; never bypass atomicity."""
    for attempt in range(20):
        try:
            return _atomic_write_once(path, data)
        except PermissionError:
            if attempt == 19:
                raise
            time.sleep(0.05)


def prepare():
    if not MODEL.is_file():
        raise FileNotFoundError(f'Modelo GLB ainda não disponível: {MODEL}')
    raw = MODEL.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    meshes = lifecycle.validate_glb(raw)
    provenance_path = MODEL.with_suffix('.asset.json')
    if provenance_path.is_file():
        provenance = json.loads(provenance_path.read_text(encoding='utf-8'))
        if 'sha256' in provenance and provenance['sha256'] != digest:
            raise ValueError('GLB diverge do hash de proveniência')
        if 'meshes' in provenance and provenance['meshes'] != meshes:
            raise ValueError('GLB diverge da contagem de malhas de proveniência')
    meta = {'label': 'Estacao ferroviaria', 'sha256': digest, 'meshes': meshes}
    data = {'local-railway-station': {'label': meta['label'], 'url': '/asset.glb',
                              'description': 'Estacao ferroviaria · avaliação visual pendente'}}
    page = (UI / 'viewer.html').read_text(encoding='utf-8')
    replacements = {
        '__MODEL_JSON__': json.dumps(data, ensure_ascii=False),
        '<title>Modelo 3D</title>': '<title>Estacao ferroviaria — avaliação</title>',
        '</style>': '.views{display:flex!important;position:absolute;bottom:12px;left:12px;gap:6px;z-index:2}.views button{padding:7px 12px;background:#fff;border:1px solid #bbb;border-radius:6px;cursor:pointer}</style>',
        '<button data-view="reset">Reiniciar</button>': '<button data-view="reset">3/4</button><button data-view="front">Frente (+Z)</button><button data-view="reverse">Trás (-Z)</button><button data-view="top">Topo</button>',
    }
    for old, new in replacements.items():
        if page.count(old) != 1:
            raise ValueError(f'Template compartilhado do viewer mudou: {old}')
        page = page.replace(old, new)
    runtime = (UI / 'viewer.js').read_text(encoding='utf-8')
    anchor = "if(view==='front')"
    if runtime.count(anchor) != 1:
        raise ValueError('API de câmera do viewer compartilhado mudou')
    runtime = runtime.replace(anchor, "if(view==='reverse'){camera.up.set(0,1,0);camera.position.set(0,targetY+fitDistance*.18,-fitDistance)}\n     else if(view==='front')")
    OUT.mkdir(parents=True, exist_ok=True)
    page_path = OUT / 'review.html'
    if not page_path.is_file() or page_path.read_text(encoding='utf-8') != page:
        lifecycle.atomic_write(page_path, page.encode('utf-8'))
    return page.encode('utf-8'), runtime.encode('utf-8'), MODEL, meta


def main():
    global MODEL
    # Fixture override is only accepted in explicit isolated QA mode.
    if os.environ.get('G19_REVIEW_QA') == '1' and os.environ.get('STATION_QA_FOOTBRIDGE') == '1':
        MODEL = ROOT / 'assets/environment_3d/pedestrian_footbridge/passarela_metalica.glb'
    lifecycle.OUT = OUT
    lifecycle.prepare = prepare
    lifecycle.atomic_write = atomic_write_with_retry
    lifecycle.main()


if __name__ == '__main__':
    try:
        main()
    except Exception:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'review-error.txt').write_text(traceback.format_exc(), encoding='utf-8')
        raise
