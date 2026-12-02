"""Read-only unified review of the verified structure batch.
No polling, rebuild, embedded models, startup registration or main-catalog edits.
"""
from __future__ import annotations
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'ferramentas'))
from urban_street_kit import review as server_lifecycle
from light_asset_catalog import BrowserJob, wait_for_window, owned_windows
from open_asset_catalog import project_lock, atomic_write
from asset_preview_server import validate_glb

TOOL=Path(__file__).resolve().parent
OUT=ROOT/'output/structure-completion-batch/viewer'
UI=ROOT/'ferramentas/catalog_ui'
ASSETS=ROOT/'assets/environment_3d/structure_completion_batch'
INVENTORY=ROOT/'output/structure-completion-batch/verified-inventory.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_state(path,data):
    for attempt in range(6):
        try:
            atomic_write(path,data)
            return
        except PermissionError:
            if attempt==5:
                raise
            time.sleep(.05*(attempt+1))


def prepare(_unused=None):
    owner=json.loads((TOOL/'ownership.json').read_text(encoding='utf-8'))
    scope=json.loads((TOOL/'manifest.json').read_text(encoding='utf-8'))
    inventory=json.loads(INVENTORY.read_text(encoding='utf-8'))
    expected={(r['id'],state) for r in scope['items'] for state in r['states']}
    rows=inventory['artifacts']
    actual=[(r['id'],r['state']) for r in rows]
    if owner['owner']!=scope['owner'] or inventory['owner']!=owner['owner']:
        raise ValueError('Production ownership changed')
    if inventory['scope_manifest_sha256']!=sha(TOOL/'manifest.json'):
        raise ValueError('Scope changed since collection; recollect explicitly')
    if inventory['errors'] or inventory['status']!='verified_resource_inventory' or set(actual)!=expected or len(actual)!=len(expected):
        raise ValueError('Incomplete or inconsistent batch inventory')
    routes,models,hashes={},{},{}
    labels={r['id']:r['label'] for r in scope['items']}
    state_labels={'intact':'íntegro','closed':'fechado','open':'aberto','present':'com extintor','empty_bracket':'suporte vazio','open_empty':'aberto/vazio','installed':'instalada','abandoned':'abandonada','stage_1':'etapa 1','stage_2':'etapa 2','stage_3':'etapa 3','broken':'rompida','straight':'reto','corner':'canto','gate_closed':'portão fechado','damaged':'danificado','clean':'limpo','dirty':'sujo','cracked':'rachado','panel_removed':'placa removida','stack_a':'arranjo A','stack_b':'arranjo B','stack_c':'arranjo C'}
    for row in rows:
        slug=row['slug']
        path=(ROOT/row['path']).resolve()
        path.relative_to(ASSETS.resolve())
        raw=path.read_bytes()
        digest=hashlib.sha256(raw).hexdigest()
        if path.is_symlink() or digest!=row['sha256'] or validate_glb(raw)!=row['meshes']:
            raise ValueError('Model changed or invalid: '+slug)
        url='/models/'+slug+'.glb'
        routes[url]=(raw,'model/gltf-binary')
        models[slug]={'label':labels[row['id']]+' · '+state_labels.get(row['state'],row['state']),'url':url,'description':'Modelo autoral · estado estático · avaliação estética pendente'}
        hashes[slug]=digest
    page=(UI/'viewer.html').read_text(encoding='utf-8')
    for anchor in ['__MODEL_JSON__','</style>','<title>Modelo 3D</title>','<button data-view="reset">Reiniciar</button>']:
        if page.count(anchor)!=1:
            raise ValueError('Shared viewer template changed: '+anchor)
    page=page.replace('__MODEL_JSON__',json.dumps(models,ensure_ascii=False).replace('<','\\u003c'))
    page=page.replace('<title>Modelo 3D</title>','<title>Estruturas — lote completo para revisão</title>')
    page=page.replace('</style>','''
.model-tabs{display:flex!important;position:absolute;left:0;top:0;bottom:0;width:280px;overflow-y:auto;flex-direction:column;gap:4px;padding:12px;background:#f5f6f3;border-right:1px solid #ccd2ca;z-index:3}
.model-tabs button{flex:none;text-align:left;padding:9px 10px;background:#fff;border:1px solid #c8cfc7;border-radius:5px;cursor:pointer;font:13px system-ui}
.model-tabs button[aria-pressed=true]{background:#315b49;color:#fff}.viewer{left:280px}.views{display:flex!important;position:absolute;left:12px;bottom:12px;z-index:3;gap:6px}.views button{padding:8px 12px;background:#fff;border:1px solid #aaa;border-radius:5px;cursor:pointer}
#model-title{display:block!important;position:absolute;left:294px;top:10px;margin:0;font:600 15px system-ui;max-width:calc(100% - 320px);z-index:2;pointer-events:none}.status{z-index:2}
@media(max-width:700px){.model-tabs{width:205px}.viewer{left:205px}#model-title{left:217px;font-size:12px;max-width:calc(100% - 235px)}}
</style>''')
    page=page.replace('<button data-view="reset">Reiniciar</button>','<button data-view="reset">3/4</button><button data-view="front">Frente</button><button data-view="top">Topo</button>')
    runtime=(UI/'viewer.js').read_text(encoding='utf-8')
    fit='fitDistance=Math.max(size.y/(2*Math.tan(vfov/2)),size.x/(2*Math.tan(hfov/2)),size.z/(2*Math.tan(hfov/2)))*1.48;'
    anchor='function setView(view){'
    removal='if(current)scene.remove(current);'
    for part in [fit,anchor,removal]:
        if runtime.count(part)!=1:
            raise ValueError('Shared runtime contract changed: '+part)
    runtime=runtime.replace(fit,'fitDistance=radius/Math.sin(Math.min(vfov,hfov)/2)*1.15;')
    runtime=runtime.replace(anchor,anchor+'\nconst damping=controls.enableDamping;controls.enableDamping=false;controls.update();controls.enableDamping=damping;')
    # Keep only the currently displayed model in GPU memory during exhaustive QA.
    runtime=runtime.replace(removal,'''if(current){
      scene.remove(current);const geometries=new Set(),materials=new Set(),textures=new Set();
      current.traverse(n=>{if(!n.isMesh)return;geometries.add(n.geometry);for(const m of (Array.isArray(n.material)?n.material:[n.material])){materials.add(m);for(const v of Object.values(m))if(v&&v.isTexture)textures.add(v)}});
      for(const g of geometries)g.dispose();for(const t of textures){if(t.image&&typeof t.image.close==='function')t.image.close();t.dispose()}for(const m of materials)m.dispose();
    }''')
    runtime=runtime.replace("if(!modelData[slug])return;","if(!modelData[slug])return;window.__modelViewerState={slug,meshes:0,loaded:false};")
    OUT.mkdir(parents=True,exist_ok=True)
    page_path=OUT/'review.html'
    encoded=page.encode('utf-8')
    if not page_path.is_file() or page_path.read_bytes()!=encoded:
        atomic_write(page_path,encoded)
    routes.update({'/':(encoded,'text/html; charset=utf-8'),'/ui/viewer.js':(runtime.encode('utf-8'),'text/javascript'),'/ui/vendor.js':((UI/'vendor.js').read_bytes(),'text/javascript')})
    return routes,hashes


def create_server():
    server_lifecycle.prepare=prepare
    return server_lifecycle.create_server(ASSETS)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    with project_lock(OUT/'window-lock',timeout=2):
        server,hashes=create_server()
        thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.1},daemon=True)
        thread.start()
        edge=Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
        profile=OUT/'browser-profile'
        url=f'http://127.0.0.1:{server.server_address[1]}/?session={server.session_token}'
        record={'server_pid':os.getpid(),'port':server.server_address[1],'profile':str(profile),'sha256':hashes,'opened_at':time.time()}
        process=job=None
        try:
            if not edge.is_file():
                raise FileNotFoundError(edge)
            args=[str(edge),'--user-data-dir='+str(profile),'--app='+url,'--no-first-run','--no-default-browser-check','--disable-background-mode','--disable-sync','--disable-component-update','--disable-features=msEdgeSidebarV2,msEdgeStartupBoost,msEdgeShoppingAssistant']
            if os.environ.get('STRUCTURE_BATCH_REVIEW_QA')=='1':
                args+=['--remote-debugging-port=0','--remote-debugging-address=127.0.0.1']
            job=BrowserJob()
            process=subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                job.assign(process)
            except Exception:
                process.terminate();process.wait(timeout=10)
                raise
            record['browser_pid']=process.pid
            write_state(OUT/'review-session.json',json.dumps(record,indent=2).encode())
            record['exit_reason']=wait_for_window(process,lambda:bool(owned_windows(process.pid)))
        finally:
            if job:
                job.close()
            if process:
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill();process.wait(timeout=5)
            server.shutdown();server.server_close();thread.join(3)
            record['closed_at']=time.time()
            write_state(OUT/'review-session.json',json.dumps(record,indent=2).encode())


if __name__=='__main__':
    try:
        main()
    except Exception:
        import traceback
        OUT.mkdir(parents=True,exist_ok=True)
        (OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8')
        raise
