"""Revisão isolada dos placas e luminárias, sem Godot, rebuild ou watcher."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ferramentas'))
from urban_street_kit import review as shared_lifecycle
from open_asset_catalog import project_lock, atomic_write as _atomic_write
from light_asset_catalog import BrowserJob, wait_for_window, owned_windows
from asset_preview_server import validate_glb

OUT = ROOT / 'output/hospital-wayfinding-lighting/viewer'
ASSETS = ROOT / 'assets/environment_3d/hospital_wayfinding_lighting'
UI = ROOT / 'ferramentas/catalog_ui'
# Aceita nomes comuns do produtor, mas rejeita duplicidades para não mostrar
# uma versão errada silenciosamente. Cada modelo deve ser autocontido em GLB.
SCOPE = json.loads((Path(__file__).parent / 'manifest.json').read_text(encoding='utf-8'))
OWNER = json.loads((Path(__file__).parent / 'ownership.json').read_text(encoding='utf-8'))
if SCOPE['owner'] != OWNER['owner']:
    raise ValueError('Ownership differs from scope')
STATE_LABELS = {'recepcao':'Recepção','enfermaria':'Enfermaria','exames':'Exames','laboratorio':'Laboratório','escadas':'Escadas','saida':'Saída','andar_1':'Andar 1','andar_2':'Andar 2','intact':'íntegra','intact_off':'íntegra apagada','broken_off':'quebrada apagada'}
MODULES = {item['id']+'__'+state: (item['label']+' · '+STATE_LABELS[state], (item['id']+'__'+state,)) for item in SCOPE['items'] for state in item['states']}



def atomic_write(path, data):
    for attempt in range(6):
        try:
            return _atomic_write(path, data)
        except PermissionError:
            if attempt == 5:
                raise
            time.sleep(.05 * (attempt + 1))


def discover(asset_root=ASSETS):
    paths = {}
    for slug, (_, aliases) in MODULES.items():
        candidates = [p for alias in aliases for p in (asset_root / (alias + '.glb'), asset_root / alias / 'model.glb') if p.is_file()]
        if len(candidates) != 1:
            raise FileNotFoundError(f'Módulo {slug}: esperado exatamente um GLB; encontrados {len(candidates)}: {candidates} em {asset_root}')
        paths[slug] = candidates[0]
    if len(set(paths.values())) != len(MODULES):
        raise ValueError('Um GLB não pode representar múltiplos módulos')
    return paths


def prepare(asset_root=ASSETS):
    paths = discover(asset_root)
    routes, models, hashes = {}, {}, {}
    for slug, path in paths.items():
        raw = path.read_bytes()
        meta = json.loads(path.with_suffix('.asset.json').read_text(encoding='utf-8'))
        if hashlib.sha256(raw).hexdigest() != meta['sha256']:
            raise ValueError('Model provenance mismatch: '+slug)
        try:
            meshes = validate_glb(raw)
            if not meshes:
                raise ValueError('nenhuma malha')
        except Exception as exc:
            raise ValueError(f'{path}: GLB inválido: {exc}') from exc
        url = '/models/' + slug + '.glb'
        routes[url] = (raw, 'model/gltf-binary')
        models[slug] = {'label': MODULES[slug][0], 'url': url,
                        'description': 'Placas e luminárias hospitalares — avaliação visual pendente'}
        hashes[slug] = hashlib.sha256(raw).hexdigest()
    page = (UI / 'viewer.html').read_text(encoding='utf-8')
    for anchor in ('__MODEL_JSON__', '</style>', '<title>Modelo 3D</title>', '<button data-view="reset">Reiniciar</button>'):
        if page.count(anchor) != 1:
            raise ValueError(f'Template compartilhado mudou: {anchor}')
    page = page.replace('__MODEL_JSON__', json.dumps(models, ensure_ascii=False).replace('<', '\\u003c'))
    page = page.replace('<title>Modelo 3D</title>', '<title>Placas e luminárias hospitalares — revisão</title>')
    page = page.replace('</style>', '.model-tabs{display:flex!important;position:absolute;left:0;top:0;bottom:0;width:285px;overflow-y:auto;flex-direction:column;padding:10px;z-index:3;gap:5px;background:#f5f6f3}.model-tabs button{flex:none;text-align:left}.views{display:flex!important;position:absolute;left:12px;bottom:12px;z-index:3;gap:6px}.model-tabs button,.views button{padding:8px 12px;background:#fff;border:1px solid #aaa;border-radius:5px;cursor:pointer}.model-tabs button[aria-pressed=true]{background:#315b49;color:white}.viewer{inset:0 0 0 285px}.status{z-index:2}</style>')
    page = page.replace('<button data-view="reset">Reiniciar</button>', '<button data-view="reset">3/4</button><button data-view="front">Frente</button><button data-view="top">Topo</button>')
    runtime = (UI / 'viewer.js').read_text(encoding='utf-8')
    camera_anchor = "function setView(view){"
    fit_anchor = "fitDistance=Math.max(size.y/(2*Math.tan(vfov/2)),size.x/(2*Math.tan(hfov/2)),size.z/(2*Math.tan(hfov/2)))*1.48;"
    for anchor in (camera_anchor, fit_anchor):
        if runtime.count(anchor) != 1:
            raise ValueError('Shared viewer camera contract changed: ' + anchor)
    # Clear residual orbit/zoom damping before changing models or view presets.
    runtime = runtime.replace(camera_anchor, camera_anchor + "\n     const damping=controls.enableDamping;controls.enableDamping=false;controls.update();controls.enableDamping=damping;")
    # Fit the complete bounding sphere; the width-only fit clips long diagonals.
    runtime = runtime.replace(fit_anchor, "fitDistance=radius/Math.sin(Math.min(vfov,hfov)/2)*1.15;")
    runtime = runtime.replace('ground.receiveShadow=true;scene.add(ground)', 'ground.receiveShadow=true')
    runtime = runtime.replace('controls.maxPolarAngle=Math.PI/2-.035', 'controls.maxPolarAngle=Math.PI-.035')
    runtime = runtime.replace('camera.lookAt(controls.target);controls.update();', "if(currentSlug.startsWith('ceiling_fixture')&&view==='three-quarter')camera.position.set(fitDistance*.6,targetY-fitDistance*.45,fitDistance*.7);camera.lookAt(controls.target);controls.update();")
    OUT.mkdir(parents=True, exist_ok=True)
    page_path = OUT / 'review.html'
    if not page_path.is_file() or page_path.read_text(encoding='utf-8') != page:
        atomic_write(page_path, page.encode('utf-8'))
    routes.update({'/': (page.encode('utf-8'), 'text/html; charset=utf-8'),
                   '/ui/viewer.js': (runtime.encode('utf-8'), 'text/javascript'),
                   '/ui/vendor.js': ((UI / 'vendor.js').read_bytes(), 'text/javascript')})
    return routes, hashes


def create_server(asset_root=ASSETS):
    # Reutiliza servidor read-only, token e CSP existentes sem editá-los.
    shared_lifecycle.prepare = lambda _root: prepare(asset_root)
    return shared_lifecycle.create_server(asset_root)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with project_lock(OUT / 'window-lock', timeout=2):
        server, hashes = create_server()
        thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': .1}, daemon=True)
        thread.start()
        url = f'http://127.0.0.1:{server.server_address[1]}/?session={server.session_token}'
        edge = Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
        profile = OUT / 'browser-profile'
        record = {'server_pid': os.getpid(), 'port': server.server_address[1], 'profile': str(profile), 'sha256': hashes, 'opened_at': time.time()}
        process = job = None
        try:
            if not edge.is_file():
                raise FileNotFoundError(edge)
            args = [str(edge), '--user-data-dir=' + str(profile), '--app=' + url, '--no-first-run', '--no-default-browser-check', '--disable-background-mode', '--disable-sync', '--disable-component-update', '--disable-features=msEdgeSidebarV2,msEdgeStartupBoost,msEdgeShoppingAssistant']
            if os.environ.get('HOSPITAL_WAYFINDING_REVIEW_QA') == '1':
                args += ['--remote-debugging-port=0', '--remote-debugging-address=127.0.0.1']
            job = BrowserJob()
            process = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                job.assign(process)
            except Exception:
                process.terminate()
                process.wait(timeout=10)
                raise
            record['browser_pid'] = process.pid
            atomic_write(OUT / 'review-session.json', json.dumps(record, indent=2).encode())
            record['exit_reason'] = wait_for_window(process, lambda: bool(owned_windows(process.pid)))
        finally:
            if job:
                job.close()
            if process:
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
            server.shutdown()
            server.server_close()
            thread.join(3)
            record['closed_at'] = time.time()
            atomic_write(OUT / 'review-session.json', json.dumps(record, indent=2).encode())


if __name__ == '__main__':
    try:
        main()
    except Exception:
        import traceback
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'review-error.txt').write_text(traceback.format_exc(), encoding='utf-8')
        raise