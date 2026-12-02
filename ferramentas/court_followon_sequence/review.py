"""Configured review for this sequence; original GLB, owned window only."""
from pathlib import Path
import json,importlib.util,traceback,sys
from geometry import ROOT,sha
from build_checked import claim_for


def replace(text,old,new):
    if text.count(old)!=1:raise ValueError('Viewer contract changed: '+old)
    return text.replace(old,new)


def run(asset):
    sys.path.insert(0,str(ROOT/'ferramentas'))
    claim=claim_for(asset);out=ROOT/claim['output_namespace']/'viewer';model=ROOT/claim['asset_namespace']/claim['filename'];ui=ROOT/'ferramentas/catalog_ui'
    spec=importlib.util.spec_from_file_location('followon_owned_browser',ROOT/'ferramentas/review_glock19.py');lifecycle=importlib.util.module_from_spec(spec);spec.loader.exec_module(lifecycle)
    def prepare():
        claim_for(asset);meta=json.loads(model.with_suffix('.asset.json').read_text(encoding='utf8'))
        assert sha(model)==meta['sha256'] and lifecycle.validate_glb(model.read_bytes())==meta['meshes']
        data={asset:{'label':meta['label'],'url':'/asset.glb','description':'Modelo ambiental autoral; aparência humana e integração pendentes'}}
        page=replace((ui/'viewer.html').read_text(encoding='utf8'),'__MODEL_JSON__',json.dumps(data,ensure_ascii=False).replace('<','\\u003c'))
        page=replace(page,'<title>Modelo 3D</title>','<title>'+meta['label']+' — avaliação</title>')
        page=replace(page,'</style>','.views{display:flex!important;position:absolute;bottom:12px;left:12px;gap:6px;z-index:2}.views button{padding:7px 12px;background:#fff;border:1px solid #bbb;border-radius:6px;cursor:pointer}</style>')
        page=replace(page,'<button data-view="reset">Reiniciar</button>','<button data-view="reset">3/4</button><button data-view="front">Frente</button><button data-view="reverse">Verso</button><button data-view="top">Topo</button>')
        runtime=(ui/'viewer.js').read_text(encoding='utf8')
        runtime=replace(runtime,"if(view==='front')","if(view==='reverse'){camera.up.set(0,1,0);camera.position.set(-fitDistance*.65,targetY+fitDistance*.45,-fitDistance*.7)}\n     else if(view==='front')")
        runtime=replace(runtime,'fitDistance=Math.max(size.y/(2*Math.tan(vfov/2)),size.x/(2*Math.tan(hfov/2)),size.z/(2*Math.tan(hfov/2)))*1.48;','fitDistance=radius/Math.sin(Math.min(vfov,hfov)/2)*1.10;')
        runtime=replace(runtime,'     controls.target.set(0,targetY,0);','     const damping=controls.enableDamping;controls.enableDamping=false;controls.update();controls.enableDamping=damping;\n     controls.target.set(0,targetY,0);')
        out.mkdir(parents=True,exist_ok=True);pagefile=out/'review.html'
        if not pagefile.exists() or pagefile.read_text(encoding='utf8')!=page:lifecycle.atomic_write(pagefile,page.encode('utf8'))
        return page.encode('utf8'),runtime.encode('utf8'),model,meta
    lifecycle.OUT=out;lifecycle.prepare=prepare
    try:lifecycle.main()
    except Exception:
        out.mkdir(parents=True,exist_ok=True);(out/'review-error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
