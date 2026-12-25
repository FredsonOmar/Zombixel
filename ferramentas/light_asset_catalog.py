"""Read-only on-open catalog. No source watcher, public filesystem or startup.

The old standalone packager remains only for historical regression fixtures.
Production uses URL-addressed originals and immutable engine export generations.
"""
from __future__ import annotations
import hashlib
import html
import json
import mimetypes
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading
import time
from urllib.parse import quote, unquote, urlsplit

import asset_preview_server as preview
import open_asset_catalog as legacy
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/'output/asset_catalog_open'
UI=ROOT/'ferramentas/catalog_ui'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes(root):
    return {p.relative_to(root).as_posix():sha(p) for name in ('assets','codigo','cenas','dados')
            for p in sorted((root/name).rglob('*')) if p.is_file()}


def engine_fingerprint(root):
    """UI/classifier edits must not rebuild geometry. Engine inputs still do."""
    paths=[root/'project.godot']
    for name in ('assets','codigo','cenas','dados'):
        paths.extend(p for p in (root/name).rglob('*') if p.is_file())
    paths.extend(root/'ferramentas'/name for name in ('asset_preview_capture.gd','asset_preview_campaign.gd','export_preview_models.gd'))
    digest=hashlib.sha256()
    for path in sorted(paths):
        digest.update(path.relative_to(root).as_posix().encode()+b'\0'+path.read_bytes()+b'\0')
    # The capture driver's implementation matters; CSS/classifier/page edits
    # in the same Python module do not. Parse exact method source, not mtimes.
    driver=root/'ferramentas/asset_preview_server.py'
    if driver.is_file():
        import ast
        text=driver.read_text(encoding='utf-8')
        tree=ast.parse(text)
        for node in tree.body:
            if isinstance(node,ast.FunctionDef) and node.name=='capture_source_files':
                digest.update(ast.get_source_segment(text,node).encode()+b'\0')
            if isinstance(node,ast.ClassDef) and node.name=='PreviewState':
                for method in node.body:
                    if isinstance(method,ast.FunctionDef) and method.name in {'capture_scene','_assemble_model_turntables'}:
                        digest.update(ast.get_source_segment(text,method).encode()+b'\0')
    if legacy.GODOT.is_file():
        digest.update(sha(legacy.GODOT).encode())
    return digest.hexdigest()


def godot_reference_specs(slug):
    """Only explicit associations from the capture driver, never name similarity."""
    if slug in preview.MODEL_PREVIEWS:
        return [(f"/godot-reference/{slug}/{i:02d}.png",
                 f"asset-preview-model-frames/{slug}-{i:02d}.png",f"Giro Godot: {i*30} graus")
                for i in range(preview.MODEL_TURN_FRAMES)]
    if slug=="campaign-hospital":
        return [("/campaign-scene/campaign-hospital-exterior.png",None,"Hospital: exterior"),
                ("/campaign-scene/campaign-hospital-corridor.png",None,"Hospital: corredor")]
    if slug=="residential-house":
        return [("/campaign-scene/residential-quality.png",None,"Cena residencial")]
    return []


def inspect_exports(root, export_root, inventory):
    """Reconcile IDs, GLB integrity, images, source categories and hashes."""
    entries=inventory.get('models',[])
    if {e['slug'] for e in entries}!=preview.expected_model_ids(root) or len(entries)!=len({e['slug'] for e in entries}):
        raise ValueError('Inventário de modelos incompleto/duplicado')
    models=[]
    for entry in entries:
        path=export_root/'asset-preview-model-frames'/(entry['slug']+'.glb')
        data=path.read_bytes()
        meshes=preview.validate_glb(data)
        if meshes!=entry['meshes'] or hashlib.sha256(data).hexdigest()!=entry['sha256']:
            raise ValueError('Export divergente: '+entry['slug'])
        models.append({**{k:v for k,v in entry.items() if k!='gzip'},'path':path.relative_to(root).as_posix(),'url':'/glb/'+entry['slug']+'.glb','statistics':preview.glb_statistics(data),'materials':preview.glb_material_inventory(data)})
    categories=preview.classify_images(root)
    images=[]
    for item in categories:
        path=root/item['source']
        if path.suffix.lower()=='.svg':
            preview.validate_svg(path.read_bytes())
        else:
            with Image.open(path) as image: image.verify()
        images.append({**item,'path':item['source'],'url':'/asset/'+quote(item['source'].removeprefix('assets/')),'sha256':sha(path)})
    for source,url,relative in preview.scene_capture_specs(root):
        path=export_root/relative
        with Image.open(path) as image: image.verify()
        images.append({'source':source,'category':'cena','path':path.relative_to(root).as_posix(),'url':url,'sha256':sha(path)})
    captures={item["url"]:item for item in images if item["category"]=="cena"}
    for model in models:
        references=[]
        for url,relative,label in godot_reference_specs(model["slug"]):
            if relative is None:
                if url in captures:
                    references.append({"url":url,"label":label,"kind":"scene"})
                continue
            path=export_root/relative
            if not path.is_file():
                continue
            with Image.open(path) as image:
                if image.format!="PNG":raise ValueError("Godot reference must be PNG")
                image.verify()
            references.append({"url":url,"label":label,"kind":"turntable",
                               "path":path.relative_to(root).as_posix(),"sha256":sha(path)})
        model["godot_references"]=references
    return {'models':models,'images':images,'image_categories':categories,'export_root':export_root.relative_to(root).as_posix(),'source_hashes':source_hashes(root),'unit':inventory.get('unit','runtime prop / campaign kind')}


def asset_routes(root,manifest):
    routes={}
    export_root=(root/manifest['export_root']).resolve()
    export_root.relative_to((root/'output/asset_catalog_open').resolve())
    expected_ids=preview.expected_model_ids(root)
    if {m['slug'] for m in manifest['models']}!=expected_ids or len(manifest['models'])!=len(expected_ids):
        raise ValueError('Inventário de modelos inválido')
    sources={item['source'] for item in preview.classify_images(root)}
    specs=preview.scene_capture_specs(root)
    if {item['source'] for item in manifest['images']}!=sources|{source for source,_,_ in specs} or len(manifest['images'])!=len(sources)+len(specs):
        raise ValueError('Inventário de imagens inválido')
    captures={source:(url,export_root/relative) for source,url,relative in specs}
    for item in manifest['models']+manifest['images']:
        path=(root/item['path']).resolve()
        path.relative_to(root.resolve())
        if 'slug' in item:
            allowed_url='/glb/'+item['slug']+'.glb'
            allowed_path=export_root/'asset-preview-model-frames'/(item['slug']+'.glb')
        elif item['source'] in captures:
            allowed_url,allowed_path=captures[item['source']]
        else:
            allowed_url='/asset/'+quote(item['source'].removeprefix('assets/'))
            allowed_path=root/item['source']
            allowed_path.resolve().relative_to((root/'assets').resolve())
        if path!=allowed_path.resolve() or item['url']!=allowed_url:
            raise ValueError('Rota/caminho fora da allowlist: '+str(path))
        if path.is_symlink() or not path.is_file(): raise ValueError('Asset indisponível: '+str(path))
        if sha(path)!=item['sha256']: raise ValueError('Asset alterado: '+str(path))
        if path.suffix.lower()=='.svg': preview.validate_svg(path.read_bytes())
        routes[item['url']]=path
    for model in manifest["models"]:
        allowed={url:(relative,label) for url,relative,label in godot_reference_specs(model["slug"])}
        seen=set()
        for ref in model.get("godot_references",[]):
            url=ref["url"]
            if url not in allowed or url in seen:raise ValueError("Unexpected Godot reference")
            seen.add(url)
            relative,label=allowed[url]
            if ref["label"]!=label:raise ValueError("Invalid Godot reference label")
            if relative is None:
                if ref["kind"]!="scene" or url not in routes:raise ValueError("Missing scene reference")
                continue
            path=root/ref["path"]
            expected=export_root/relative
            if (ref["kind"]!="turntable" or path.is_symlink() or path.resolve()!=expected
                    or not path.is_file() or sha(path)!=ref["sha256"]):
                raise ValueError("Invalid Godot turntable reference")
            routes[url]=expected
    return routes


def validate_light_page(page,manifest):
    from html.parser import HTMLParser
    if any(token in page for token in ('base64,','srcdoc=','/api/version','viewer-runtime-gzip')):
        raise ValueError('Payload incorporado ou polling no frontend leve')
    class Document(HTMLParser):
        def __init__(self):
            super().__init__();self.stack=[];self.images=[];self.frames=[];self.tabs=[];self.panels=[]
        def handle_starttag(self,tag,attributes):
            attrs=dict(attributes)
            panel=next((v for _,v in reversed(self.stack) if v),None)
            if tag=='iframe':
                if attrs.get('src') or attrs.get('srcdoc') or 'hidden' not in attrs or not attrs.get('data-src'):
                    raise ValueError('Preview iframe must be deferred')
                self.frames.append(attrs['data-src'])
            if tag=='img':self.images.append((attrs,panel))
            if attrs.get('role')=='tab':self.tabs.append(attrs.get('aria-controls'))
            if attrs.get('role')=='tabpanel':self.panels.append(attrs.get('id'))
            if tag not in {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}:
                self.stack.append((tag,attrs.get('id') if attrs.get('role')=='tabpanel' else None))
        def handle_endtag(self,tag):
            for i in range(len(self.stack)-1,-1,-1):
                if self.stack[i][0]==tag:del self.stack[i:];break
    document=Document();document.feed(page)
    expected_frames=['/viewer/'+m['slug'] for m in manifest['models']]
    if sorted(document.frames)!=sorted(expected_frames):raise ValueError('Tiles de modelos ausentes/duplicados')
    expected={item['source']:item for item in manifest['images']}
    sources=[]
    for attrs,panel in document.images:
        source=attrs.get('data-source');item=expected.get(source)
        if not item or attrs.get('data-category')!=item['category'] or panel!='panel-'+item['category'] or attrs.get('src','').split('?',1)[0]!=item['url']:
            raise ValueError('Imagem/categoria/painel/URL diverge do manifesto')
        sources.append(source)
    if len(sources)!=len(set(sources)) or set(sources)!=set(expected):raise ValueError('Inventário de imagens ausente/duplicado')
    panels={'panel-modelos','panel-cena','panel-personagens'}|{'panel-'+i['category'] for i in manifest['image_categories']}
    if sorted(document.tabs)!=sorted(panels) or sorted(document.panels)!=sorted(panels):raise ValueError('Abas ausentes/duplicadas')


def prepare_catalog(root=ROOT):
    cache=root/'output/asset_catalog_open'
    state_path=cache/'light-state.json'
    page_path=cache/'catalog.html'
    with legacy.project_lock(cache):
        legacy.recover_publication(page_path,state_path)
        current=legacy.fingerprint(root)
        engine=engine_fingerprint(root)
        old=legacy.read_cached_state(state_path)
        if old.get('schema')==3 and old.get('fingerprint')==current and page_path.is_file() and sha(page_path)==old.get('html_sha256'):
            asset_routes(root,old['inventory'])
            return {'rebuilt':False,'engine_rebuilt':False,'path':str(page_path),'manifest':old}
        engine_rebuilt=old.get('engine_fingerprint')!=engine
        if engine_rebuilt:
            export_root=cache/'generations'/(engine[:16]+'-'+secrets.token_hex(4))
            state=preview.PreviewState(export_root,str(legacy.GODOT),root)
            if not state.capture_scene():
                raise RuntimeError(state.capture_status)
            inventory=state.inventory
        else:
            inventory=old['inventory']
            export_root=root/inventory['export_root']
            state=preview.PreviewState(export_root,None,root)
        manifest=inspect_exports(root,export_root,inventory)
        state.inventory=manifest
        state.viewer_models={m['slug']:m for m in manifest['models']}
        state.version=current[:16]
        state.capture_status='Prévia em cache · atualização apenas ao abrir'
        page=preview.make_light_page(state)
        validate_light_page(page,manifest)
        asset_routes(root,manifest)
        if legacy.fingerprint(root)!=current or engine_fingerprint(root)!=engine:
            raise RuntimeError('Fontes alteradas durante a captura; geração anterior preservada')
        checkpoint={'schema':3,'fingerprint':current,'engine_fingerprint':engine,'inventory':manifest,'generated_at':time.time(),'html_bytes':len(page.encode())}
        legacy.publish_pair(page_path,state_path,page.encode('utf-8'),checkpoint)
        return {'rebuilt':True,'engine_rebuilt':engine_rebuilt,'path':str(page_path),'manifest':legacy.read_cached_state(state_path)}


def materials_panel(model):
    from urllib.parse import quote
    materials=model.get("materials",[])
    if not materials:
        return '<section class="material-inspection"><h2>Materiais PBR</h2><p>Nenhum material explicitamente definido no GLB.</p></section>'
    def fmt(value):
        if isinstance(value,list):
            return " / ".join(fmt(v) for v in value)
        if isinstance(value,(int,float)):
            return f"{value:.3g}".replace(".",",")
        return str(value)
    sections=[]
    names={"base_color":"Albedo / cor base","metallic_roughness":"Metalicidade (B) / rugosidade (G)",
           "normal":"Normal","occlusion":"Oclus\u00e3o (R)","emissive":"Emiss\u00e3o"}
    for material in materials:
        rows=[("RGBA linear",material["base_color"]),("Metalicidade",material["metallic"]),
              ("Rugosidade",material["roughness"]),("Emiss\u00e3o RGB",material["emissive"]),
              ("Escala normal",material["normal_scale"]),("For\u00e7a de oclus\u00e3o",material["occlusion_strength"]),
              ("Modo alfa",material["alpha_mode"]),("Dupla face","Sim" if material["double_sided"] else "N\u00e3o")]
        if material["alpha_cutoff"] is not None:
            rows.append(("Corte alfa",material["alpha_cutoff"]))
        if material["extensions"]:
            rows.append(("Extens\u00f5es glTF",", ".join(material["extensions"])))
        props="".join(f'<dt>{html.escape(k)}</dt><dd>{html.escape(fmt(v))}</dd>' for k,v in rows)
        maps=[]
        for key,label in names.items():
            info=material["maps"][key]
            label=html.escape(label)
            if info is None:
                maps.append(f'<li><strong>{label}</strong><small>Sem mapa</small></li>')
                continue
            image=""
            if info["preview"]:
                url="/material-image/"+quote(model["slug"],safe="")+"/"+str(info["image"])
                image=f'<img loading="lazy" src="{html.escape(url)}" alt="{label}">'
            description=f'Textura {info["texture"]} / UV{info["texcoord"]}'
            if info["name"]:
                description+=" / "+info["name"]
            if not info["preview"]:
                description+=" / sem pr\u00e9via raster"
            maps.append(f'<li><strong>{label}</strong>{image}<small>{html.escape(description)}</small></li>')
        sections.append(f'<details class="pbr-material"><summary>{html.escape(material["name"])}</summary>'
                        '<dl>'+props+'</dl><ul class="pbr-maps">'+''.join(maps)+'</ul></details>')
    return ('<section class="material-inspection"><h2>Materiais PBR</h2>'
            '<p>Valores do GLB; mapas brutos, n\u00e3o a apar\u00eancia final iluminada no Godot. '
            'Fatores padr\u00e3o glTF s\u00e3o exibidos quando omitidos.</p>'+''.join(sections)+'</section>')


def statistics_panel(model):
    """Only escaped metadata; no additional asset fetch or renderer."""
    stats=model.get("statistics",{})
    def number(key):
        value=stats.get(key)
        return format(value,",").replace(",",".") if isinstance(value,int) else "\u2014"
    bounds=stats.get("bounds_m")
    dimensions=(" \u00d7 ".join(f"{v:.3f}".replace(".",",") for v in bounds)+" m"
                if bounds is not None else "Indispon\u00edvel")
    rows=[("Dimens\u00f5es X \u00d7 Y \u00d7 Z",dimensions),
          ("Malhas (inst\u00e2ncias)",number("mesh_instances")),
          ("Primitivas",number("primitives")),("V\u00e9rtices por primitiva",number("vertices")),
          ("Tri\u00e2ngulos",number("triangles")),("Materiais no GLB",number("materials")),
          ("Texturas no GLB",number("textures")),("Arquivo GLB",number("bytes")+" bytes"),
          ("ID",model["slug"]),("Origem",model.get("source") or "\u2014")]
    details="".join(f'<dt>{html.escape(label)}</dt><dd>{html.escape(value)}</dd>' for label,value in rows)
    return ('<aside class="technical-panel" aria-label="Dados t\u00e9cnicos"><h2>Dados t\u00e9cnicos</h2>'
            '<dl>'+details+'</dl><p>Caixa envolvente est\u00e1tica conservadora; '
            'pode superestimar malhas rotacionadas. Contagens da cena GLB, n\u00e3o do runtime Godot.</p>'+materials_panel(model)+'</aside>')


def inspection_template(template):
    """Expose existing viewer camera controls only in the expanded view."""
    original='<div class="views"><button data-view="reset">Reiniciar</button></div>'
    controls=('<div class="views" role="group" aria-label="Câmera do modelo">'
              '<button type="button" data-view="three-quarter">Perspectiva</button>'
              '<button type="button" data-view="front">Frontal</button>'
              '<button type="button" data-view="top">Superior</button>'
              '<button type="button" data-view="reset">Reiniciar</button></div>')
    if template.count(original)!=1:
        raise ValueError('Controles de inspeção 3D indisponíveis no template')
    style=('<style>.views{display:flex!important;position:absolute;bottom:12px;left:50%;'
           'transform:translateX(-50%);flex-wrap:wrap;justify-content:center;gap:6px;'
           'width:max-content;max-width:96%;padding:6px;background:#ffffffed;'
           'border:1px solid #c2c8c4;border-radius:6px}'
           '.views button{padding:7px 10px;color:#26362e;background:#fff;border:1px solid #89968e;'
           'border-radius:4px;font:inherit;cursor:pointer}'
           '.views button[aria-pressed="true"]{background:#315b49;color:#fff}'
           '.views button:focus-visible{outline:2px solid #315b49;outline-offset:2px}'
           '.viewer{right:240px}.technical-panel{position:absolute;right:0;top:0;bottom:0;width:240px;overflow:auto;'
           'padding:14px;border-left:1px solid #c2c8c4;background:#f5f7f6;color:#26362e}'
           '.technical-panel h2{font-size:1rem;margin:0 0 10px}.technical-panel dl{margin:0}'
           '.technical-panel dt{font-size:.8rem;color:#526057;margin-top:9px}'
           '.technical-panel dd{margin:2px 0 0;font-weight:600;overflow-wrap:anywhere;font-variant-numeric:tabular-nums}'
           '.technical-panel p{font-size:.76rem;line-height:1.4;color:#526057}'
           '.material-inspection{margin-top:14px;border-top:1px solid #c2c8c4;padding-top:12px}'
           '.pbr-material{margin-bottom:8px;padding:8px;background:#fff;border:1px solid #c2c8c4;border-radius:5px}'
           '.pbr-material summary{cursor:pointer;font-weight:600;overflow-wrap:anywhere}'
           '.pbr-maps{padding:0;list-style:none;margin:8px 0 0}.pbr-maps li{margin-top:8px;border-top:1px solid #ddd;padding-top:6px}'
           '.pbr-maps strong,.pbr-maps small{display:block;overflow-wrap:anywhere}.pbr-maps img{display:block;width:100%;max-height:130px;object-fit:contain;margin:5px 0;background:#ddd}'
           '@media(max-width:600px){.viewer{right:0;bottom:42%}.technical-panel{top:58%;width:100%;'
           'border-left:0;border-top:1px solid #c2c8c4}.technical-panel dl{display:grid;grid-template-columns:1fr 1fr;gap:4px 10px}'
           '.technical-panel dt{margin:0}.technical-panel dd{margin:0}}</style>')
    return template.replace(original,controls).replace('</style><main>','</style>'+style+'<main>',1)


def comparison_template(template):
    """Signal viewer completion to the same-origin comparison parent."""
    script="""<script>
    const compareStatus=document.getElementById('status');
    const compareObserver=new MutationObserver(()=>{
      if(compareStatus.hidden||compareStatus.classList.contains('error')){
        compareObserver.disconnect();
        parent.postMessage({type:'catalog-compare-ready'},location.origin);
      }
    });
    compareObserver.observe(compareStatus,{attributes:true,attributeFilter:['hidden','class']});
    </script>"""
    return template.replace('</html>',script+'</html>',1)


def create_server(root,page,manifest):
    """Exact allowlist, per-window capability cookie, no directory serving."""
    from http.cookies import SimpleCookie
    from http.server import BaseHTTPRequestHandler
    from urllib.parse import parse_qs
    routes=asset_routes(root,manifest)
    for name in ('viewer.js','vendor.js'):
        routes['/ui/'+name]=UI/name
    template=(UI/'viewer.html').read_text(encoding='utf-8')
    expanded_template=inspection_template(template)
    compare_template=comparison_template(template)
    models={m['slug']:m for m in manifest['models']}
    material_images={}
    for slug,model in models.items():
        for material in model.get("materials",[]):
            for info in material["maps"].values():
                if info and info["preview"]:
                    material_images[f"/material-image/{slug}/{info['image']}"]=(routes[model["url"]],info["image"])
    token=secrets.token_urlsafe(32)
    cookie_name='godot2_catalog_session'

    class Handler(BaseHTTPRequestHandler):
        protocol_version='HTTP/1.1'
        def log_message(self,*args): pass
        def send(self,body,mime,status=200,cookie=False):
            self.send_response(status)
            self.send_header('Content-Type',mime)
            self.send_header('Content-Length',str(len(body)))
            if self.close_connection:self.send_header('Connection','close')
            self.send_header('Cache-Control','no-cache')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self' blob:; frame-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'")
            if cookie:self.send_header('Set-Cookie',cookie_name+'='+token+'; HttpOnly; SameSite=Strict; Path=/')
            self.end_headers()
            if self.command!='HEAD':
                try:self.wfile.write(body)
                except (ConnectionError,BrokenPipeError):self.close_connection=True
        def do_GET(self):
            host='127.0.0.1:'+str(self.server.server_address[1])
            if self.headers.get('Host')!=host or self.headers.get('Origin', 'http://'+host)!='http://'+host or self.headers.get('Sec-Fetch-Site')=='cross-site':
                self.send(b'Forbidden','text/plain',403);return
            url=urlsplit(self.path)
            cookie=SimpleCookie()
            try:cookie.load(self.headers.get('Cookie',''))
            except Exception:pass
            authorized=cookie.get(cookie_name) and secrets.compare_digest(cookie[cookie_name].value,token)
            initial=url.path=='/' and parse_qs(url.query).get('session')==[token]
            if not authorized and not initial:
                self.send(b'Forbidden','text/plain',403);return
            path=unquote(url.path)
            if path=='/':self.send(page.encode('utf-8'),'text/html; charset=utf-8',cookie=initial);return
            if path.startswith('/viewer/') and path.removeprefix('/viewer/') in models:
                slug=path.removeprefix('/viewer/')
                data=json.dumps({slug:models[slug]},ensure_ascii=False).replace('<','\\u003c')
                query=parse_qs(url.query)
                document=(expanded_template.replace('</main>',statistics_panel(models[slug])+'</main>',1)
                          if query.get('inspect')==['1'] else compare_template if query.get('compare')==['1'] else template)
                self.send(document.replace('__MODEL_JSON__',data).encode(),'text/html; charset=utf-8');return
            if path in material_images:
                file,index=material_images[path]
                try:
                    if not file.is_file() or file.is_symlink() or file.resolve()!=file:
                        raise ValueError("Invalid image source")
                    data,mime=preview.glb_image(file.read_bytes(),index)
                except (OSError,ValueError,KeyError,IndexError):
                    self.send(b'Not found','text/plain',404);return
                self.send(data,mime);return
            if url.path in routes:
                file=routes[url.path]
                # Original allowlist paths were resolved and verified at open.
                # Reject replacement by a symlink or redirection after opening.
                if not file.is_file() or file.is_symlink() or file.resolve()!=file:
                    self.send(b'Not found','text/plain',404);return
                mime='text/javascript' if file.suffix=='.js' else ('model/gltf-binary' if file.suffix=='.glb' else mimetypes.guess_type(file.name)[0] or 'application/octet-stream')
                self.send(file.read_bytes(),mime);return
            self.send(b'Not found','text/plain',404)
        do_HEAD=do_GET
        def do_POST(self):self.close_connection=True;self.send(b'Read only','text/plain',405)
        do_PUT=do_POST
        do_DELETE=do_POST
        do_PATCH=do_POST
        do_OPTIONS=do_POST

    server=preview.PreviewHTTPServer(('127.0.0.1',0),Handler)
    server.daemon_threads=True
    server.session_token=token
    return server


def wait_for_window(process,visible,interval=.15,startup_timeout=25,close_grace=.75):
    started=time.monotonic()
    seen=False
    missing=None
    while True:
        if process.poll() is not None:return 'browser-exited'
        now=time.monotonic()
        if visible():seen=True;missing=None
        elif seen:
            if missing is None:missing=now
            if now-missing>=close_grace:return 'window-closed'
        elif now-started>=startup_timeout:
            raise RuntimeError('O navegador não abriu uma janela de catálogo; servidor encerrado')
        time.sleep(interval)


def owned_windows(pid):
    import ctypes
    from ctypes import wintypes
    user=ctypes.WinDLL('user32',use_last_error=True)
    user.IsWindowVisible.argtypes=[wintypes.HWND]
    user.GetWindowThreadProcessId.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)]
    user.GetClassNameW.argtypes=[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
    found=[]
    callback_type=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    def callback(hwnd,_):
        owner=wintypes.DWORD()
        user.GetWindowThreadProcessId(hwnd,ctypes.byref(owner))
        if owner.value==pid and user.IsWindowVisible(hwnd):
            name=ctypes.create_unicode_buffer(256)
            user.GetClassNameW(hwnd,name,256)
            if name.value.startswith('Chrome_WidgetWin'):found.append(int(hwnd))
        return True
    callback_ref=callback_type(callback)
    user.EnumWindows.argtypes=[callback_type,wintypes.LPARAM]
    user.EnumWindows(callback_ref,0)
    return found


class BrowserJob:
    """Kernel-owned kill-on-close group; never enumerate/kill other browsers."""
    def __init__(self):
        import ctypes
        from ctypes import wintypes as w
        self.ctypes=ctypes
        self.kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        class Basic(ctypes.Structure):
            _fields_=[('PerProcessUserTimeLimit',ctypes.c_longlong),('PerJobUserTimeLimit',ctypes.c_longlong),('LimitFlags',w.DWORD),('MinimumWorkingSetSize',ctypes.c_size_t),('MaximumWorkingSetSize',ctypes.c_size_t),('ActiveProcessLimit',w.DWORD),('Affinity',ctypes.c_size_t),('PriorityClass',w.DWORD),('SchedulingClass',w.DWORD)]
        class IO(ctypes.Structure):
            _fields_=[(name,ctypes.c_ulonglong) for name in ('ReadOperationCount','WriteOperationCount','OtherOperationCount','ReadTransferCount','WriteTransferCount','OtherTransferCount')]
        class Extended(ctypes.Structure):
            _fields_=[('BasicLimitInformation',Basic),('IoInfo',IO),('ProcessMemoryLimit',ctypes.c_size_t),('JobMemoryLimit',ctypes.c_size_t),('PeakProcessMemoryUsed',ctypes.c_size_t),('PeakJobMemoryUsed',ctypes.c_size_t)]
        self.kernel.CreateJobObjectW.argtypes=[ctypes.c_void_p,w.LPCWSTR]
        self.kernel.CreateJobObjectW.restype=w.HANDLE
        self.kernel.SetInformationJobObject.argtypes=[w.HANDLE,ctypes.c_int,ctypes.c_void_p,w.DWORD]
        self.kernel.AssignProcessToJobObject.argtypes=[w.HANDLE,w.HANDLE]
        self.kernel.CloseHandle.argtypes=[w.HANDLE]
        self.handle=self.kernel.CreateJobObjectW(None,None)
        if not self.handle:raise ctypes.WinError(ctypes.get_last_error())
        limits=Extended();limits.BasicLimitInformation.LimitFlags=0x2000
        if not self.kernel.SetInformationJobObject(self.handle,9,ctypes.byref(limits),ctypes.sizeof(limits)):
            self.close();raise ctypes.WinError(ctypes.get_last_error())
    def assign(self,process):
        if not self.kernel.AssignProcessToJobObject(self.handle,int(process._handle)):
            raise self.ctypes.WinError(self.ctypes.get_last_error())
    def close(self):
        if self.handle:self.kernel.CloseHandle(self.handle);self.handle=None


def launch_window(result,root=ROOT):
    with legacy.project_lock(root/'output/asset_catalog_open/window',timeout=2):
        return _launch_window(result,root)


def _launch_window(result,root):
    edge=Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
    if not edge.is_file():raise FileNotFoundError('Microsoft Edge indisponível: '+str(edge))
    page=Path(result['path']).read_text(encoding='utf-8')
    server=create_server(root,page,result['manifest']['inventory'])
    thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.1},daemon=True)
    thread.start()
    cache=root/'output/asset_catalog_open'
    profile=cache/'browser-profile'
    url='http://127.0.0.1:'+str(server.server_address[1])+'/?session='+server.session_token
    # Fixed private profile plus a separate lifetime lock prevents Chromium from
    # forwarding this launch into another browser process or another project.
    process=None;job=None
    session_path=cache/'window-session.json'
    record={'schema':1,'server_pid':os.getpid(),'port':server.server_address[1],'url':url,'profile':str(profile),'opened_at':time.time(),'engine_rebuilt':result['engine_rebuilt'],'rebuilt':result['rebuilt']}
    try:
        job=BrowserJob()
        arguments=[str(edge),'--user-data-dir='+str(profile),'--app='+url,'--no-first-run','--no-default-browser-check','--disable-background-mode','--disable-features=msEdgeSidebarV2,msEdgeStartupBoost,msEdgeShoppingAssistant','--disable-component-update','--disable-sync']
        # Test-only CDP attaches to THIS private profile; production opens none.
        if os.environ.get('GODOT2_CATALOG_QA_CDP')=='1':
            arguments.extend(['--remote-debugging-address=127.0.0.1','--remote-debugging-port=0'])
        process=subprocess.Popen(arguments,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:job.assign(process)
        except Exception:
            process.terminate();process.wait(timeout=10);raise
        record['browser_pid']=process.pid
        legacy.atomic_write(session_path,json.dumps(record,indent=2).encode())
        record['exit_reason']=wait_for_window(process,lambda:bool(owned_windows(process.pid)))
    finally:
        if job is not None:job.close()
        if process is not None:
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:process.kill();process.wait(timeout=5)
        server.shutdown();server.server_close();thread.join(3)
        record['closed_at']=time.time()
        record.pop('url',None)
        legacy.atomic_write(session_path,json.dumps(record,indent=2).encode())
    return record


def main():
    result=prepare_catalog()
    publish_entry()
    return launch_window(result)


def publish_entry(root=ROOT):
    """Primary file is an honest small entry, never a second asset archive."""
    page='''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Catálogo visual</title><style>body{max-width:720px;margin:12vh auto;padding:24px;background:#07182b;color:#eaf2ff;font:18px/1.6 system-ui}strong{color:#82c5ff}</style><h1>Catálogo visual leve</h1><p>Para ver modelos 3D, cenas, personagens e texturas, dê dois cliques no atalho <strong>Abrir catálogo visual</strong> nesta pasta.</p><p>O atalho verifica alterações e abre uma janela própria. Os assets são reutilizados por URL, sem cópias incorporadas. O servidor local somente leitura fecha junto com a janela.</p><p>Este arquivo é apenas a entrada informativa; não é uma cópia portátil do catálogo.</p></html>'''
    output=root/'Catalogo visual.html'
    encoded=page.encode('utf-8')
    if not output.is_file() or output.read_bytes()!=encoded:legacy.atomic_write(output,encoded)
