"""Visible concrete colour bindings only; retain all original geometry/resources."""
from pathlib import Path
from collections import Counter
import copy,hashlib,importlib.util,json,os,struct,sys
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;BASE=ROOT/'output/soviet-grocery-store/v17-concrete'
C=json.loads((HERE/'revision.json').read_text(encoding='utf-8'))
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'));from validate import Audit
ROLES={'V13 Exterior concrete_vertical','V13 Exterior concrete_horizontal'}
def world(p):return np.asarray(p)[...,[0,2,1]]*np.array([1,-1,1])
def select(role,w):
 if role not in ROLES:return None
 center=w.mean(0)
 if center[2]>=4.1:return None
 n=np.cross(w[1]-w[0],w[2]-w[0]);n/=np.linalg.norm(n)
 step=(-4.60<=center[0]<=-.80 and -5.5<=center[1]<=-3.27 and -.01<=center[2]<=.72)
 front=center[1]<-3.33 and n[1]<-.01
 left=center[0]<-6.49 and n[0]<-.01
 if role.endswith('horizontal'):
  if n[2]<=.65 or not(step or center[1]<-3.33 or center[0]<-6.49):return None
  return 'horizontal_stairs' if step else 'horizontal_trim'
 if not(step or front or left):return None
 return 'vertical_side' if abs(n[0])>abs(n[1]) else 'vertical_front'
def preflight():
 source=ROOT/C['baseline'];raw=source.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=C['baseline_sha256']:raise RuntimeError('Baseline drift')
 if hashlib.sha256((ROOT/C['reference']).read_bytes()).hexdigest()!=C['reference_sha256']:raise RuntimeError('Reference drift')
 a=Audit(source);report=a.run()
 if report['errors']:raise RuntimeError(report['errors'])
 groups={};counts=Counter()
 for mi,mesh in enumerate(a.doc['meshes']):
  for pi,p in enumerate(mesh['primitives']):
   role=a.doc['materials'][p['material']]['name']
   if role not in ROLES:continue
   pos=world(np.array(a.accessor(p['attributes']['POSITION'])[1]));ids=np.array(a.accessor(p['indices'])[1],dtype=int).reshape(-1,3);selection={}
   for t in ids:
    key=select(role,pos[t]);selection.setdefault(key,[]).append(t)
    if key is not None:counts[key]+=1
   if any(k is not None for k in selection):groups[(mi,pi)]=selection
 if set(counts)!=set(C['maps']):raise RuntimeError('Missing concrete region '+str(counts))
 return a,raw,groups,counts

def build(out):
 out=Path(out).resolve();out.relative_to(BASE.resolve())
 if out.exists():raise FileExistsError('Fresh concrete candidate required')
 a,raw,groups,counts=preflight()
 spec=importlib.util.spec_from_file_location('owned_concrete_maps',HERE/'make_maps.py');maps=importlib.util.module_from_spec(spec);spec.loader.exec_module(maps)
 out.mkdir(parents=True);paths=maps.generate(out/'maps')
 if set(paths)!=set(C['maps']):raise RuntimeError('Map identity drift')
 n,tag=struct.unpack_from('<I4s',raw,12);nb,bt=struct.unpack_from('<I4s',raw,20+n)
 if tag!=b'JSON' or bt!=b'BIN\0' or len(raw)!=28+n+nb:raise ValueError('Unsupported GLB chunks')
 doc=copy.deepcopy(a.doc);binary=bytearray(raw[28+n:]);materials={};map_records=[]
 def append_bytes(data,target=None):
  while len(binary)%4:binary.append(0)
  view={'buffer':0,'byteOffset':len(binary),'byteLength':len(data)}
  if target is not None:view['target']=target
  i=len(doc['bufferViews']);doc['bufferViews'].append(view);binary.extend(data);return i
 def append_indices(triangles):
  values=np.asarray(triangles,dtype='<u4').ravel();view=append_bytes(values.tobytes(),34963);i=len(doc['accessors']);doc['accessors'].append({'bufferView':view,'componentType':5125,'count':len(values),'type':'SCALAR'});return i
 for key in sorted(paths):
  path=Path(paths[key]).resolve();path.relative_to(out)
  with Image.open(path) as im:
   im.load()
   if im.mode!='RGB' or list(im.size)!=C['atlas_size']:raise ValueError('Map decode/dimensions drift')
  oldname='V13 Exterior concrete_horizontal' if key.startswith('horizontal') else 'V13 Exterior concrete_vertical'
  old=next(m for m in a.doc['materials'] if m['name']==oldname);oldtex=doc['textures'][old['pbrMetallicRoughness']['baseColorTexture']['index']]
  image=len(doc['images']);data=path.read_bytes();doc['images'].append({'name':'V17 '+key+' concrete base colour','mimeType':'image/png','bufferView':append_bytes(data)})
  ti=len(doc['textures']);texture=copy.deepcopy(oldtex);texture['source']=image;doc['textures'].append(texture)
  mat=copy.deepcopy(old);mat['name']='V17 Concrete '+key;mat['pbrMetallicRoughness']['baseColorTexture']['index']=ti;materials[key]=len(doc['materials']);doc['materials'].append(mat)
  map_records.append({'key':key,'path':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(data).hexdigest(),'material_index':materials[key],'source_material':oldname})
 for mi,mesh in enumerate(a.doc['meshes']):
  replacements=[]
  for pi,p in enumerate(mesh['primitives']):
   if (mi,pi) not in groups:replacements.append(copy.deepcopy(p));continue
   selected=groups[(mi,pi)]
   if None in selected:
    q=copy.deepcopy(p);q['indices']=append_indices(selected[None]);replacements.append(q)
   for key in sorted(k for k in selected if k is not None):
    q=copy.deepcopy(p);q['indices']=append_indices(selected[key]);q['material']=materials[key];replacements.append(q)
  doc['meshes'][mi]['primitives']=replacements
 doc['buffers'][0]['byteLength']=len(binary);text=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode();text+=b' '*(-len(text)%4);binary+=b'\0'*(-len(binary)%4)
 payload=struct.pack('<4sII',b'glTF',2,28+len(text)+len(binary))+struct.pack('<I4s',len(text),b'JSON')+text+struct.pack('<I4s',len(binary),b'BIN\0')+binary
 model=out/'soviet_grocery_store_v17.glb'
 with model.open('xb') as f:f.write(payload)
 audit=Audit(model).run();(out/'glb-audit.json').write_text(json.dumps(audit,indent=2)+'\n',encoding='utf-8')
 if audit['errors']:raise RuntimeError(audit['errors'])
 meta={'id':'soviet_grocery_store_v17','label':'Mercearia — concreto externo refinado','sha256':hashlib.sha256(payload).hexdigest(),**audit['statistics'],'render_mesh_instances':sum(len(doc['meshes'][node['mesh']]['primitives']) for node in doc['nodes'] if 'mesh' in node),'baseline_sha256':C['baseline_sha256'],'selected_triangles':dict(counts),'new_maps':map_records,'scope':C['scope'],'human_visual_acceptance':'pending','engine_gameplay_integration':'not_authorized'}
 model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(meta,ensure_ascii=False))
if __name__=='__main__':
 if '--preflight' in sys.argv:
  a,raw,groups,counts=preflight();print(json.dumps({'selected_triangles':dict(counts),'changed_source_primitives':len(groups),'original_meshes':len(a.doc['meshes'])}))
 else:build(os.environ.get('GROCERY_V17_OUT',str(BASE/'candidate-c')))
