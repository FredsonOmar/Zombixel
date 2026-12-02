"""Viewer isolado: somente leitura do GLB canônico, sem executar o builder."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'output/industrial-wall-ladder/viewer'
ASSETS = ROOT / 'assets/environment_3d/industrial_wall_ladder'
UI = ROOT / 'ferramentas/catalog_ui'
ASSET_ID = 'industrial_wall_ladder'
OWNER = 'workshop-shed-continuous-wall-ladder'
sys.path.insert(0, str(ROOT / 'ferramentas'))
import review_glock19 as lifecycle


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Shared viewer anchor changed: ' + old[:60])
    return text.replace(old, new, 1)


def prepare():
    claim = json.loads((HERE / 'ownership.json').read_text(encoding='utf-8'))
    if claim.get('asset_id') != ASSET_ID or claim.get('owner') != OWNER:
        raise ValueError('Unexpected review ownership')
    # O nome do arquivo ainda não foi publicado; rejeitar ausência e ambiguidade.
    models = list(ASSETS.glob('*.glb')) if ASSETS.is_dir() and not ASSETS.is_symlink() else []
    if len(models) != 1 or models[0].name != 'escada_vertical.glb':
        raise ValueError('Expected exactly one canonical GLB in ' + str(ASSETS))
    model = models[0]
    sidecar = model.with_suffix('.asset.json')
    if model.is_symlink() or sidecar.is_symlink() or not model.resolve().is_relative_to(ASSETS.resolve()):
        raise ValueError('Model or metadata escaped owned root')
    raw = model.read_bytes()
    meta = json.loads(sidecar.read_text(encoding='utf-8'))
    digest = hashlib.sha256(raw).hexdigest()
    if digest != meta['sha256'] or lifecycle.validate_glb(raw) != meta['meshes']:
        raise ValueError('Canonical GLB hash/inventory disagrees with sidecar')
    slug = 'industrial-wall-ladder'
    data = {slug: {'label': 'Escada vertical',
                   'description': 'Módulo cenográfico · dimensões artísticas · avaliação humana pendente',
                   'url': '/asset.glb'}}
    page = (UI / 'viewer.html').read_text(encoding='utf-8')
    page = replace_once(page, '__MODEL_JSON__', json.dumps(data, ensure_ascii=False))
    page = replace_once(page, '<title>Modelo 3D</title>', '<title>Escada vertical</title>')
    page = replace_once(page, '</style>', '.views{display:flex!important;position:absolute;bottom:12px;left:12px;gap:8px;z-index:2}.views button{padding:8px 12px;background:#fff;border:1px solid #b6c0b8;border-radius:6px;cursor:pointer}</style>')
    page = replace_once(page, '<button data-view="reset">Reiniciar</button>', '<button data-view="reset">3/4</button><button data-view="front">Frente</button><button data-view="reverse">Verso</button><button data-view="top">Topo</button>')
    runtime = (UI / 'viewer.js').read_text(encoding='utf-8')
    runtime = replace_once(runtime, 'function setView(view){', 'function setView(view){controls.enableDamping=false;controls.update();')
    runtime = replace_once(runtime, "if(view==='front')", "if(view==='reverse'){camera.up.set(0,1,0);camera.position.set(-fitDistance*.55,targetY+fitDistance*.30,-fitDistance*.78)}\n     else if(view==='front')")
    runtime = replace_once(runtime, 'fitDistance=Math.max(size.y/(2*Math.tan(vfov/2)),size.x/(2*Math.tan(hfov/2)),size.z/(2*Math.tan(hfov/2)))*1.48;', 'fitDistance=radius/Math.sin(Math.min(vfov,hfov)/2)*1.12;')
    # This small prop needs a light volume scaled to its actual bounds, not
    # the shared scene-sized 24-unit shadow map and default far plane.
    runtime = replace_once(runtime, 'key.shadow.mapSize.set(1024,1024);', 'key.shadow.mapSize.set(2048,2048);')
    runtime = replace_once(runtime, 'scene.add(new THREE.HemisphereLight(0xffffff,0x78856e,2.0));', 'scene.add(new THREE.HemisphereLight(0xffffff,0x9a9c98,2.8));')
    runtime = replace_once(runtime, 'const fill=new THREE.DirectionalLight(0xdde9ff,1.2);fill.position.set(6,5,-7);scene.add(fill);', 'const fill=new THREE.DirectionalLight(0xdde9ff,2.6);fill.position.set(6,5,-7);scene.add(fill);const rearFill=new THREE.DirectionalLight(0xffffff,1.5);rearFill.position.set(-4,3,-6);scene.add(rearFill);')
    runtime = replace_once(runtime, '     camera.near=Math.max(radius/1000,.005);', '''     key.position.set(-3*radius,5*radius,4*radius);
     key.target.position.set(0,targetY,0);scene.add(key.target);
     const lightSpan=radius*2.6;
     key.shadow.camera.left=-lightSpan;key.shadow.camera.right=lightSpan;
     key.shadow.camera.top=lightSpan;key.shadow.camera.bottom=-lightSpan;
     const lightDistance=key.position.distanceTo(key.target.position);
     key.shadow.camera.near=Math.max(.01,lightDistance-radius*2.5);
     key.shadow.camera.far=lightDistance+radius*3;
     key.shadow.bias=-.00005;key.shadow.normalBias=radius*.001;
     key.shadow.camera.updateProjectionMatrix();
     camera.near=Math.max(radius/1000,.005);''')
    OUT.mkdir(parents=True, exist_ok=True)
    page_path = OUT / 'review.html'
    if not page_path.is_file() or page_path.read_text(encoding='utf-8') != page:
        lifecycle.atomic_write(page_path, page.encode('utf-8'))
    # Usar os mesmos bytes validados, congelados durante toda a sessão.
    return {'/': (page.encode('utf-8'), 'text/html; charset=utf-8'),
            '/ui/viewer.js': (runtime.encode('utf-8'), 'text/javascript'),
            '/ui/vendor.js': ((UI / 'vendor.js').read_bytes(), 'text/javascript'),
            '/asset.glb': (raw, 'model/gltf-binary')}, {'sha256': digest, 'meshes': meta['meshes'], 'label': 'Escada vertical'}


def create_server():
    # O servidor read-only do lote trata token, Host, cookie e CSP.
    import importlib.util
    spec = importlib.util.spec_from_file_location('workshop_batch_review', ROOT / 'ferramentas/workshop_service_batch/review.py')
    batch = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(batch)
    batch.prepare = prepare
    return batch.create_server()


def main():
    prepare()  # Validate canonical inputs and UI anchors before opening a window.
    lifecycle.OUT = OUT
    lifecycle.create_server = create_server
    lifecycle.main()


if __name__ == '__main__':
    try:
        main()
    except Exception:
        import traceback
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'review-error.txt').write_text(traceback.format_exc(), encoding='utf-8')
        raise
