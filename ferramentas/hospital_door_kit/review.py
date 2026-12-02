"""Revisão isolada dos sete estados de portas, sem Godot, rebuild ou watcher."""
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
from open_asset_catalog import project_lock, atomic_write
from light_asset_catalog import BrowserJob, wait_for_window, owned_windows
from asset_preview_server import validate_glb

OUT = ROOT / 'output/hospital-door-kit/viewer'
ASSETS = ROOT / 'assets/environment_3d/hospital_door_kit'
UI = ROOT / 'ferramentas/catalog_ui'
# Aceita nomes comuns do produtor, mas rejeita duplicidades para não mostrar
# uma versão errada silenciosamente. Cada modelo deve ser autocontido em GLB.
MODULES = {
    'room_closed': ('Sala — fechada', ('room_closed',)),
    'room_open': ('Sala — aberta', ('room_open',)),
    'room_damaged': ('Sala — danificada', ('room_damaged',)),
    'double_closed': ('Dupla — fechada', ('double_closed', 'corridor_double_closed')),
    'double_open': ('Dupla — aberta', ('double_open', 'corridor_double_open')),
    'fire_closed': ('Corta-fogo — fechada', ('fire_closed', 'fire_door_closed')),
    'fire_open': ('Corta-fogo — aberta', ('fire_open', 'fire_door_open')),
}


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
        try:
            meshes = validate_glb(raw)
            if not meshes:
                raise ValueError('nenhuma malha')
        except Exception as exc:
            raise ValueError(f'{path}: GLB inválido: {exc}') from exc
        url = '/models/' + slug + '.glb'
        routes[url] = (raw, 'model/gltf-binary')
        models[slug] = {'label': MODULES[slug][0], 'url': url,
                        'description': 'Portas hospitalares — avaliação visual pendente'}
        hashes[slug] = hashlib.sha256(raw).hexdigest()
    page = (UI / 'viewer.html').read_text(encoding='utf-8')
    for anchor in ('__MODEL_JSON__', '</style>', '<title>Modelo 3D</title>', '<button data-view="reset">Reiniciar</button>'):
        if page.count(anchor) != 1:
            raise ValueError(f'Template compartilhado mudou: {anchor}')
    page = page.replace('__MODEL_JSON__', json.dumps(models, ensure_ascii=False).replace('<', '\\u003c'))
    page = page.replace('<title>Modelo 3D</title>', '<title>Portas hospitalares — revisão</title>')
    page = page.replace('</style>', '.model-tabs{display:flex!important;position:absolute;left:12px;top:12px;z-index:3;gap:6px;flex-wrap:wrap;max-width:calc(100% - 24px)}.views{display:flex!important;position:absolute;left:12px;bottom:12px;z-index:3;gap:6px}.model-tabs button,.views button{padding:8px 12px;background:#fff;border:1px solid #aaa;border-radius:5px;cursor:pointer}.model-tabs button[aria-pressed=true]{background:#315b49;color:white}.viewer{inset:0}.status{z-index:2}</style>')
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
            if os.environ.get('HOSPITAL_DOOR_REVIEW_QA') == '1':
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
