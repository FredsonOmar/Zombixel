"""Frozen three-model workshop review, active only during its owned window."""
from __future__ import annotations
import hashlib
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import sys
from urllib.parse import urlsplit,parse_qs

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/workshop-service-batch'
ASSETS=ROOT/'assets/environment_3d/workshop_service_batch'
UI=ROOT/'ferramentas/catalog_ui'
sys.path.insert(0,str(ROOT/'ferramentas'))
import review_glock19 as lifecycle


def replace_once(text,old,new):
    if text.count(old)!=1:raise ValueError('Shared viewer anchor changed: '+old[:60])
    return text.replace(old,new,1)


def prepare():
    claim=json.loads((HERE/'ownership.json').read_text(encoding='utf-8'))
    manifest=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'))
    if claim['asset_id']!='workshop_service_batch' or claim['owner']!='workshop-shed-approved-follow-on-continuous-service' or manifest['owner']!=claim['owner']:
        raise ValueError('Unexpected review ownership')
    models={};routes={};records=[]
    for item in manifest['items']:
        file=ASSETS/(item['stem']+'.glb')
        if not file.resolve().is_relative_to(ASSETS.resolve()) or file.is_symlink():raise ValueError('Model escaped owned root')
        raw=file.read_bytes();meta=json.loads(file.with_suffix('.asset.json').read_text(encoding='utf-8'))
        digest=hashlib.sha256(raw).hexdigest()
        if digest!=meta['sha256'] or lifecycle.validate_glb(raw)!=meta['meshes']:
            raise ValueError('Model hash/inventory disagrees with sidecar: '+str(file))
        url='/models/'+item['id']+'.glb'
        models[item['id']]={'label':item['label'],'description':'Modelo cenográfico autoral · sem função mecânica · avaliação humana pendente','url':url}
        routes[url]=(raw,'model/gltf-binary')
        records.append({'id':item['id'],'sha256':digest,'meshes':meta['meshes'],'triangles':meta['triangles']})
    page=(UI/'viewer.html').read_text(encoding='utf-8')
    page=replace_once(page,'__MODEL_JSON__',json.dumps(models,ensure_ascii=False))
    page=replace_once(page,'<title>Modelo 3D</title>','<title>Complementos da oficina</title>')
    page=replace_once(page,'</style>', '.model-tabs{display:flex!important;position:absolute;top:12px;left:12px;gap:8px;z-index:2;flex-wrap:wrap}.model-tabs button,.views button{padding:8px 12px;background:#fff;border:1px solid #b6c0b8;border-radius:6px;cursor:pointer}.model-tabs button[aria-pressed=true]{background:#dce8df;border-color:#3c7050}.views{display:flex!important;position:absolute;bottom:12px;left:12px;gap:8px;z-index:2}</style>')
    page=replace_once(page,'<button data-view="reset">Reiniciar</button>','<button data-view="reset">3/4</button><button data-view="front">Frente</button><button data-view="reverse">Verso</button><button data-view="top">Topo</button>')
    runtime=(UI/'viewer.js').read_text(encoding='utf-8')
    runtime=replace_once(runtime,'function setView(view){','function setView(view){controls.enableDamping=false;controls.update();')
    runtime=replace_once(runtime,"if(view==='front')","if(view==='reverse'){camera.up.set(0,1,0);camera.position.set(0,targetY+fitDistance*.18,-fitDistance)}\n     else if(view==='front')")
    runtime=replace_once(runtime,'fitDistance=Math.max(size.y/(2*Math.tan(vfov/2)),size.x/(2*Math.tan(hfov/2)),size.z/(2*Math.tan(hfov/2)))*1.48;','fitDistance=radius/Math.sin(Math.min(vfov,hfov)/2)*1.12;')
    OUT.mkdir(parents=True,exist_ok=True)
    page_path=OUT/'review.html'
    if not page_path.exists() or page_path.read_text(encoding='utf-8')!=page:
        lifecycle.atomic_write(page_path,page.encode('utf-8'))
    routes.update({'/':(page.encode('utf-8'),'text/html; charset=utf-8'),'/ui/viewer.js':(runtime.encode('utf-8'),'text/javascript'),'/ui/vendor.js':((UI/'vendor.js').read_bytes(),'text/javascript')})
    batch_hash=hashlib.sha256(json.dumps(records,sort_keys=True).encode()).hexdigest()
    return routes,{'sha256':batch_hash,'models':records,'label':'Complementos da oficina'}


def create_server():
    routes,meta=prepare();token=secrets.token_urlsafe(24)
    class Handler(BaseHTTPRequestHandler):
        protocol_version='HTTP/1.1'
        def log_message(self,*args):pass
        def send(self,data,kind,status=200,initial=False):
            self.send_response(status)
            for key,value in [('Content-Type',kind),('Content-Length',str(len(data))),('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self' blob:; object-src 'none'")]:self.send_header(key,value)
            if initial:self.send_header('Set-Cookie',f'workshop_batch={token}; HttpOnly; SameSite=Strict; Path=/')
            self.end_headers()
            if self.command!='HEAD':self.wfile.write(data)
        def do_GET(self):
            if self.headers.get('Host')!=f'127.0.0.1:{self.server.server_address[1]}':return self.send(b'Invalid host','text/plain',403)
            url=urlsplit(self.path)
            initial=url.path=='/' and parse_qs(url.query).get('session')==[token]
            cookies=SimpleCookie(self.headers.get('Cookie',''));cookie=cookies.get('workshop_batch')
            if not initial and not (cookie and secrets.compare_digest(cookie.value,token)):
                return self.send(b'Forbidden','text/plain',403)
            if url.path not in routes:return self.send(b'Not found','text/plain',404)
            data,kind=routes[url.path];self.send(data,kind,initial=initial)
        do_HEAD=do_GET
        def do_POST(self):
            self.close_connection=True;self.send(b'Read only','text/plain',405)
        do_PUT=do_DELETE=do_PATCH=do_POST
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    server.daemon_threads=True;server.session_token=token
    return server,meta


def main():
    lifecycle.OUT=OUT;lifecycle.create_server=create_server;lifecycle.main()


if __name__=='__main__':
    try:main()
    except Exception:
        import traceback
        OUT.mkdir(parents=True,exist_ok=True)
        (OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8')
        raise
