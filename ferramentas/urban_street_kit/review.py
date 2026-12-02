"""Revisão isolada dos quatro GLBs originais; sem Godot ou watcher."""
from __future__ import annotations
import hashlib
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading
import time
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ferramentas'))
from light_asset_catalog import BrowserJob, wait_for_window, owned_windows
from open_asset_catalog import project_lock, atomic_write
from asset_preview_server import validate_glb

HERE = Path(__file__).resolve().parent
OUT = ROOT / 'output/urban-street-kit'
UI = ROOT / 'ferramentas/catalog_ui'
ASSETS = ROOT / 'assets/environment_3d/urban_street_kit'
MODULES = {'straight': 'Trecho reto', 'corner': 'Curva', 'crossroads': 'Cruzamento', 'alley': 'Beco'}


def prepare(asset_root=ASSETS):
    routes, models, hashes = {}, {}, {}
    missing = [str(asset_root / name / 'model.glb') for name in MODULES if not (asset_root / name / 'model.glb').is_file()]
    if missing:
        raise FileNotFoundError('Módulos ainda ausentes:\n' + '\n'.join(missing))
    for name, label in MODULES.items():
        path = asset_root / name / 'model.glb'
        raw = path.read_bytes()
        if asset_root.resolve()==ASSETS.resolve():
            metadata=json.loads((asset_root/name/'asset.json').read_text(encoding='utf-8'))
            if hashlib.sha256(raw).hexdigest()!=metadata['sha256']:
                raise ValueError('Model differs from provenance: '+name)
        try:
            meshes = validate_glb(raw)
        except Exception as exc:
            raise ValueError(f'{path}: GLB inválido: {exc}') from exc
        if not meshes:
            raise ValueError(f'{path}: nenhuma malha')
        url = '/models/' + name + '.glb'
        routes[url] = (raw, 'model/gltf-binary')
        models[name] = {'label': label, 'url': url, 'description': 'Kit de ruas e calçadas — avaliação visual pendente'}
        hashes[name] = hashlib.sha256(raw).hexdigest()
    page = (UI / 'viewer.html').read_text(encoding='utf-8')
    if page.count('__MODEL_JSON__') != 1 or page.count('</style>') != 1:
        raise ValueError('Template compartilhado mudou; adaptador precisa de revisão')
    page = page.replace('__MODEL_JSON__', json.dumps(models, ensure_ascii=False).replace('<', '\\u003c'))
    page = page.replace('<title>Modelo 3D</title>', '<title>Ruas e calçadas — revisão</title>')
    page = page.replace('</style>', '''.model-tabs{display:flex!important;position:absolute;left:12px;top:12px;z-index:3;gap:6px;flex-wrap:wrap;max-width:calc(100% - 24px)}.views{display:flex!important;position:absolute;left:12px;bottom:12px;z-index:3;gap:6px}.model-tabs button,.views button{padding:8px 12px;background:#fff;border:1px solid #aaa;border-radius:5px;cursor:pointer}.model-tabs button[aria-pressed=true]{background:#315b49;color:white}.viewer{inset:0}.status{z-index:2}</style>''')
    page = page.replace('<button data-view="reset">Reiniciar</button>', '<button data-view="reset">3/4</button><button data-view="front">Frente</button><button data-view="top">Topo</button>')
    routes.update({'/': (page.encode('utf-8'), 'text/html; charset=utf-8'),
                   '/ui/viewer.js': ((UI / 'viewer.js').read_bytes(), 'text/javascript'),
                   '/ui/vendor.js': ((UI / 'vendor.js').read_bytes(), 'text/javascript')})
    return routes, hashes


def create_server(asset_root=ASSETS):
    routes, hashes = prepare(asset_root)
    token = secrets.token_urlsafe(24)
    class Handler(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        def log_message(self, *args): pass
        def send_data(self, data, kind, status=200, cookie=False):
            self.send_response(status)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self' blob:; object-src 'none'")
            if cookie: self.send_header('Set-Cookie', f'urbanreview={token}; HttpOnly; SameSite=Strict; Path=/')
            self.end_headers()
            if self.command != 'HEAD': self.wfile.write(data)
        def do_GET(self):
            url = urlsplit(self.path)
            if self.headers.get('Host') != f'127.0.0.1:{self.server.server_address[1]}':
                self.send_data(b'Invalid host', 'text/plain', 403); return
            initial = url.path == '/' and parse_qs(url.query).get('session') == [token]
            cookies = SimpleCookie(self.headers.get('Cookie', ''))
            auth = cookies.get('urbanreview') and secrets.compare_digest(cookies['urbanreview'].value, token)
            if not initial and not auth:
                self.send_data(b'Forbidden', 'text/plain', 403); return
            if url.path not in routes:
                self.send_data(b'Not found', 'text/plain', 404); return
            data, kind = routes[url.path]
            self.send_data(data, kind, cookie=initial)
        do_HEAD = do_GET
        def do_POST(self):
            self.close_connection = True
            self.send_data(b'Read only', 'text/plain', 405)
        do_PUT = do_DELETE = do_PATCH = do_POST
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    server.daemon_threads = True
    server.session_token = token
    return server, hashes


def main():
    OUT.mkdir(parents=True,exist_ok=True)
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
            if not edge.is_file(): raise FileNotFoundError(edge)
            args = [str(edge), '--user-data-dir=' + str(profile), '--app=' + url, '--no-first-run', '--no-default-browser-check', '--disable-background-mode', '--disable-sync', '--disable-component-update', '--disable-features=msEdgeSidebarV2,msEdgeStartupBoost,msEdgeShoppingAssistant']
            if os.environ.get('URBAN_REVIEW_QA')=='1':
                args+=['--remote-debugging-port=0','--remote-debugging-address=127.0.0.1']
            job = BrowserJob()
            process = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try: job.assign(process)
            except Exception:
                process.terminate(); process.wait(timeout=10); raise
            record['browser_pid'] = process.pid
            atomic_write(OUT / 'review-session.json', json.dumps(record, indent=2).encode())
            record['exit_reason'] = wait_for_window(process, lambda: bool(owned_windows(process.pid)))
        finally:
            if job: job.close()
            if process:
                try: process.wait(timeout=10)
                except subprocess.TimeoutExpired: process.kill(); process.wait(timeout=5)
            server.shutdown(); server.server_close(); thread.join(3)
            record['closed_at'] = time.time()
            atomic_write(OUT / 'review-session.json', json.dumps(record, indent=2).encode())


if __name__ == '__main__':
    try: main()
    except Exception:
        import traceback
        (HERE / 'review-error.txt').write_text(traceback.format_exc(), encoding='utf-8')
        raise
