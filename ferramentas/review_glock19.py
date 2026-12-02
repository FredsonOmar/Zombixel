"""Window-scoped, read-only review of the manually authored G19 prop.
Reuses the existing renderer and original GLB; no embedded model copies,
watcher, regeneration during viewing, or change to the main catalog.
"""
from __future__ import annotations
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading
import time
from urllib.parse import urlsplit, parse_qs

from light_asset_catalog import BrowserJob, wait_for_window, owned_windows
from open_asset_catalog import project_lock, atomic_write
from asset_preview_server import validate_glb

ROOT = Path(__file__).resolve().parents[1]
ASSET = 'fabarm_stf12' if '--fabarm' in sys.argv else 'glock19_gen5'
SLUG = 'fabarm-stf12' if ASSET == 'fabarm_stf12' else 'glock19-gen5'
OUT = ROOT/('output/fabarm-reference' if ASSET == 'fabarm_stf12' else 'output/glock19-reference')
if '--hk416' in sys.argv:
    ASSET, SLUG, OUT = 'hk416_a5', 'hk416-a5', ROOT/'output/hk416-reference'
UI = ROOT/'ferramentas/catalog_ui'


def prepare():
    OUT.mkdir(parents=True, exist_ok=True)
    path = ROOT/'assets/weapons'/f'{ASSET}.glb'
    meta = json.loads(path.with_suffix('.asset.json').read_text(encoding='utf-8'))
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=meta['sha256']:
        raise ValueError('GLB and provenance disagree; rebuild explicitly before review')
    if validate_glb(raw)!=meta['meshes']:
        raise ValueError('GLB inventory mismatch')
    # Merely validate on open. No full-project rebuild and no polling.
    data = {SLUG:{'label':meta['label'],'description':'Modelagem local manual · em avaliação','url':'/asset.glb'}}
    page = (UI/'viewer.html').read_text(encoding='utf-8').replace('__MODEL_JSON__',json.dumps(data,ensure_ascii=False))
    page = page.replace('<title>Modelo 3D</title>', '<title>'+meta['label']+' — avaliação do modelo manual</title>')
    page = page.replace('</style>', '.views{display:flex!important;position:absolute;bottom:12px;left:12px;gap:6px}.views button{padding:7px 12px;background:#fff;border:1px solid #bbb;border-radius:6px;cursor:pointer}#model-title{display:block!important;position:absolute;left:14px;top:0;z-index:1;font:600 15px system-ui;pointer-events:none}</style>')
    page = page.replace('<button data-view="reset">Reiniciar</button>', '<button data-view="reset">3/4</button><button data-view="front">Lateral</button><button data-view="reverse">Outro lado</button><button data-view="top">Topo</button>')
    runtime=(UI/'viewer.js').read_text(encoding='utf-8')
    runtime=runtime.replace("powerPreference:'high-performance'", "powerPreference:'high-performance',preserveDrawingBuffer:true")
    runtime=runtime.replace("controls.maxPolarAngle=Math.PI/2-.035", "controls.maxPolarAngle=Math.PI-.035")
    runtime=runtime.replace("ground.receiveShadow=true;scene.add(ground)", "ground.receiveShadow=true")
    runtime=runtime.replace("targetY+fitDistance*.18,fitDistance", "targetY,fitDistance")
    runtime=runtime.replace("if(view==='front')", "if(view==='reverse'){camera.up.set(0,1,0);camera.position.set(0,targetY,-fitDistance)}\n     else if(view==='front')")
    runtime=runtime.replace("fitDistance*.60,targetY+fitDistance*.39,fitDistance*.69", "-fitDistance*.35,targetY+fitDistance*.27,fitDistance*.86")
    runtime=runtime.replace('))*1.48;', '))*1.20;')
    anchor='renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;'
    studio='''
    const studio=document.createElement('canvas');studio.width=512;studio.height=256;
    const p=studio.getContext('2d');p.fillStyle='#92959a';p.fillRect(0,0,512,256);
    p.fillStyle='#ffffff';p.fillRect(30,20,140,150);p.fillRect(330,30,90,110);
    p.fillStyle='#35393e';p.fillRect(0,200,512,56);
    const tex=new THREE.CanvasTexture(studio);tex.mapping=THREE.EquirectangularReflectionMapping;tex.colorSpace=THREE.SRGBColorSpace;
    const pmrem=new THREE.PMREMGenerator(renderer);scene.environment=pmrem.fromEquirectangular(tex).texture;pmrem.dispose();tex.dispose();
'''
    runtime=runtime.replace(anchor,anchor+studio)
    page_path=OUT/'review.html'
    if not page_path.is_file() or page_path.read_text(encoding='utf-8')!=page:
        atomic_write(page_path,page.encode('utf-8'))
    return page.encode('utf-8'), runtime.encode('utf-8'), path, meta


def create_server():
    page, runtime, model, meta=prepare()
    token=secrets.token_urlsafe(24)
    # Freeze bytes for the viewing lifetime: no source checks or rebuild loops.
    routes={'/':(page,'text/html; charset=utf-8'),'/ui/viewer.js':(runtime,'text/javascript'),
            '/ui/vendor.js':((UI/'vendor.js').read_bytes(),'text/javascript'),
            '/asset.glb':(model.read_bytes(),'model/gltf-binary')}
    class Handler(BaseHTTPRequestHandler):
        protocol_version='HTTP/1.1'
        def log_message(self,*args): pass
        def send(self,data,kind,status=200,cookie=False):
            self.send_response(status)
            self.send_header('Content-Type',kind)
            self.send_header('Content-Length',str(len(data)))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self' blob:; object-src 'none'")
            if cookie:self.send_header('Set-Cookie',f'g19review={token}; HttpOnly; SameSite=Strict; Path=/')
            self.end_headers()
            if self.command!='HEAD':self.wfile.write(data)
        def do_GET(self):
            url=urlsplit(self.path)
            port=self.server.server_address[1]
            if self.headers.get('Host')!=f'127.0.0.1:{port}':
                self.send(b'Invalid host','text/plain',403);return
            initial=url.path=='/' and parse_qs(url.query).get('session')==[token]
            from http.cookies import SimpleCookie
            cookies=SimpleCookie(self.headers.get('Cookie',''))
            auth=cookies.get('g19review') and secrets.compare_digest(cookies['g19review'].value,token)
            if not initial and not auth:
                self.send(b'Forbidden','text/plain',403);return
            if url.path not in routes:
                self.send(b'Not found','text/plain',404);return
            data,kind=routes[url.path]
            self.send(data,kind,cookie=initial)
        do_HEAD=do_GET
        def do_POST(self):
            self.close_connection=True
            self.send(b'Read only','text/plain',405)
        do_PUT=do_POST
        do_DELETE=do_POST
        do_PATCH=do_POST
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    server.daemon_threads=True
    server.session_token=token
    return server,meta


def main():
    with project_lock(OUT/'window-lock',timeout=2):
        server,meta=create_server()
        thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.1},daemon=True)
        thread.start()
        url=f'http://127.0.0.1:{server.server_address[1]}/?session={server.session_token}'
        edge=Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
        profile=OUT/'browser-profile'
        session=OUT/'review-session.json'
        record={'server_pid':os.getpid(),'port':server.server_address[1],'profile':str(profile),'sha256':meta['sha256'],'opened_at':time.time()}
        process=None; job=None
        try:
            if not edge.is_file():raise FileNotFoundError(edge)
            args=[str(edge),'--user-data-dir='+str(profile),'--app='+url,'--no-first-run','--no-default-browser-check','--disable-background-mode','--disable-sync','--disable-component-update','--disable-features=msEdgeSidebarV2,msEdgeStartupBoost,msEdgeShoppingAssistant']
            if os.environ.get('G19_REVIEW_QA')=='1':args+=['--remote-debugging-port=0','--remote-debugging-address=127.0.0.1']
            job=BrowserJob()
            process=subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:job.assign(process)
            except Exception:
                process.terminate();process.wait(timeout=10);raise
            record['browser_pid']=process.pid
            atomic_write(session,json.dumps(record,indent=2).encode())
            record['exit_reason']=wait_for_window(process,lambda:bool(owned_windows(process.pid)))
        finally:
            if job:job.close()
            if process:
                try:process.wait(timeout=10)
                except subprocess.TimeoutExpired:process.kill();process.wait(timeout=5)
            server.shutdown();server.server_close();thread.join(3)
            record['closed_at']=time.time()
            atomic_write(session,json.dumps(record,indent=2).encode())
        print(json.dumps(record))


if __name__=='__main__':
    try:
        main()
    except Exception:
        import traceback
        OUT.mkdir(parents=True,exist_ok=True)
        (OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8')
        raise
