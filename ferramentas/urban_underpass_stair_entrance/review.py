"""Stair-access-only adapter of the existing read-only viewer/lifecycle."""
from pathlib import Path
import hashlib,json,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'ferramentas'))
import review_glock19 as lifecycle
OUT=ROOT/'output/urban-underpass-stair-entrance'
MODEL=ROOT/'assets/environment_3d/urban_underpass_stair_entrance/acesso_rebaixado_escada.glb'
UI=ROOT/'ferramentas/catalog_ui'

def prepare():
 claim=json.loads((ROOT/'ferramentas/urban_underpass_stair_entrance/ownership.json').read_text(encoding='utf8'))
 if claim['id']!='urban_underpass_stair_entrance' or claim['owner']!='fountain-follow-on-underpass-stair':raise ValueError('Claim divergente')
 meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf8'));raw=MODEL.read_bytes()
 if meta.get('id')!=claim['id'] or hashlib.sha256(raw).hexdigest()!=meta['sha256']:raise ValueError('Modelo/metadados divergentes')
 if lifecycle.validate_glb(raw)!=meta['meshes']:raise ValueError('Inventário de malhas divergente')
 models={'urban-underpass-stair-entrance':{'label':meta['label'],'url':'/asset.glb','description':'Acesso urbano em corte com 12 desníveis; sem terreno ou gameplay, avaliação visual pendente'}}
 page=(UI/'viewer.html').read_text(encoding='utf8')
 if page.count('__MODEL_JSON__')!=1:raise ValueError('Template mudou')
 page=page.replace('__MODEL_JSON__',json.dumps(models,ensure_ascii=False).replace('<','\\u003c'))
 page=page.replace('<title>Modelo 3D</title>','<title>Acesso rebaixado com escada — avaliação</title>')
 page=page.replace('</style>','.views{display:flex!important;position:absolute;bottom:12px;left:12px;gap:6px;z-index:2}.views button{padding:7px 12px;background:#fff;border:1px solid #bbb;border-radius:6px;cursor:pointer}</style>')
 page=page.replace('<button data-view="reset">Reiniciar</button>','<button data-view="reset">3/4</button><button data-view="front">Frente</button><button data-view="reverse">Verso</button><button data-view="top">Topo</button>')
 runtime=(UI/'viewer.js').read_text(encoding='utf8').replace('\r\n','\n')
 for old,new in [("if(view==='front')","if(view==='reverse'){camera.up.set(0,1,0);camera.position.set(-fitDistance*.65,targetY+fitDistance*.45,-fitDistance*.7)}\n     else if(view==='front')"),('fitDistance=Math.max(size.y/(2*Math.tan(vfov/2)),size.x/(2*Math.tan(hfov/2)),size.z/(2*Math.tan(hfov/2)))*1.48;','fitDistance=radius/Math.sin(Math.min(vfov,hfov)/2)*1.10;'),('     controls.target.set(0,targetY,0);','     const damping=controls.enableDamping;controls.enableDamping=false;controls.update();controls.enableDamping=damping;\n     controls.target.set(0,targetY,0);')]:
  if runtime.count(old)!=1:raise ValueError('Contrato de câmera mudou: '+old)
  runtime=runtime.replace(old,new)
 # Scoped light volume includes the six-metre stair entrance and its ground shadow.
 old='key.shadow.bias=-.0003;scene.add(key);'
 if runtime.count(old)!=1:raise ValueError('Contrato da sombra mudou')
 runtime=runtime.replace(old,'key.shadow.bias=.00002;key.shadow.normalBias=.01;key.shadow.mapSize.set(2048,2048);key.shadow.camera.left=-6;key.shadow.camera.right=6;key.shadow.camera.top=6;key.shadow.camera.bottom=-6;key.shadow.camera.near=.5;key.shadow.camera.far=25;scene.add(key);')
 for old,new in [("camera.position.set(0,targetY+fitDistance*.18,fitDistance)","camera.position.set(-fitDistance*.85,targetY+fitDistance*.60,fitDistance*.16)"),("camera.position.set(fitDistance*.60,targetY+fitDistance*.39,fitDistance*.69)","camera.position.set(-fitDistance*.85,targetY+fitDistance*.65,fitDistance*.20)"),("camera.position.set(-fitDistance*.65,targetY+fitDistance*.45,-fitDistance*.7)","camera.position.set(fitDistance*.85,targetY+fitDistance*.65,-fitDistance*.20)")]:
  if runtime.count(old)!=1:raise ValueError('Contrato de escada mudou: '+old)
  runtime=runtime.replace(old,new)
 old='key.position.set(-5,10,7);'
 if runtime.count(old)!=1:raise ValueError('Contrato da luz mudou')
 runtime=runtime.replace(old,'key.position.set(-4,15,5);')
 # Keep stair surfaces within a useful camera depth range.
 old='camera.near=Math.max(radius/1000,.005);'
 if runtime.count(old)!=1:raise ValueError('Contrato do plano próximo mudou')
 runtime=runtime.replace(old,'camera.near=Math.max(radius/50,.01);')
 OUT.mkdir(parents=True,exist_ok=True);target=OUT/'review.html'
 if not target.exists() or target.read_text(encoding='utf8')!=page:lifecycle.atomic_write(target,page.encode('utf8'))
 return page.encode('utf8'),runtime.encode('utf8'),MODEL,meta

if __name__=='__main__':
 lifecycle.OUT=OUT;lifecycle.prepare=prepare
 try:lifecycle.main()
 except Exception:
  import traceback
  OUT.mkdir(parents=True,exist_ok=True);(OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf8');raise