"""Topology-preserving local grille deformation, no other scene edits."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,os,struct,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;BASE=ROOT/'output/soviet-grocery-store/v16-grilles';C=json.loads((HERE/'revision.json').read_text(encoding='utf-8'));sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
BAYS=C['openings_Zup'];ROLE='Worn steel rails and grille'

def to_world(p):return np.asarray(p)[:,[0,2,1]]*np.array([1,-1,1])
def to_gltf(p):return np.asarray(p)[:,[0,2,1]]*np.array([1,1,-1])
def panel(role,world):
 if role!=ROLE:return None
 for i,(a,b) in enumerate(BAYS):
  lo=np.array([a+.065-.007002,-3.537002,1.372998]);hi=np.array([b-.065+.007002,-3.522998,3.467002])
  if ((world>=lo)&(world<=hi)).all():return i
 return None

def field(world,i):
 p=np.asarray(world,dtype=float);a,b=BAYS[i];u=np.clip((p[:,0]-(a+.065))/(b-a-.13),0,1);v=np.clip((p[:,2]-1.38)/2.08,0,1);envelope=np.sin(np.pi*u)**2*np.sin(np.pi*v)**2
 # Different broad pulls per panel; no per-vertex noise or topology changes.
 phases=(.8,2.1,3.7);q=phases[i]
 dx=.027*np.sin(6.7*v+q)*np.cos(3.9*u-q)+.018*np.exp(-((u-(.29+.15*i))/.21)**2-((v-.64)/.24)**2)
 dz=.021*np.cos(5.3*u+q)*np.sin(4.4*v-q)-.014*np.exp(-((u-.67)/.25)**2-((v-(.28+.09*i))/.23)**2)
 dy=-.009*np.sin(4.5*u+q)*np.cos(5.1*v-q)
 return p+np.stack((dx,dy,dz),axis=1)*envelope[:,None]

def build(out):
 out=Path(out).resolve();out.relative_to(BASE.resolve())
 if out.exists():raise FileExistsError(out)
 source=ROOT/C['baseline'];raw=source.read_bytes();assert hashlib.sha256(raw).hexdigest()==C['baseline_sha256'];a=Audit(source);report=a.run();assert not report['errors'];n,k=struct.unpack_from('<I4s',raw,12);nb,kb=struct.unpack_from('<I4s',raw,20+n);assert k==b'JSON' and kb==b'BIN\0' and len(raw)==28+n+nb;doc=copy.deepcopy(a.doc);binary=bytearray(raw[28+n:]);counts=Counter();changed=[];max_delta=0
 def append(values,kind):
  values=np.asarray(values,dtype='<f4')
  while len(binary)%4:binary.append(0)
  vi=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(binary),'byteLength':values.nbytes,'target':34962});binary.extend(values.tobytes());idx=len(doc['accessors']);ac={'bufferView':vi,'componentType':5126,'count':len(values),'type':kind}
  if kind=='VEC3':ac.update({'min':values.min(0).astype(float).tolist(),'max':values.max(0).astype(float).tolist()})
  doc['accessors'].append(ac);return idx
 for mi,mesh in enumerate(a.doc['meshes']):
  for pi,p in enumerate(mesh['primitives']):
   role=a.doc['materials'][p['material']]['name']
   if role!=ROLE:continue
   positions=np.array(a.accessor(p['attributes']['POSITION'])[1],dtype=float);normals=np.array(a.accessor(p['attributes']['NORMAL'])[1],dtype=float);tangents=np.array(a.accessor(p['attributes']['TANGENT'])[1],dtype=float);ids=np.array(a.accessor(p['indices'])[1],dtype=int).reshape(-1,3);world=to_world(positions);groups={};kept=set()
   for t in ids:
    i=panel(role,world[t])
    if i is None:kept.update(t.tolist())
    else:groups.setdefault(i,set()).update(t.tolist());counts[str(i+1)]+=1
   if not groups:continue
   selected=set().union(*groups.values());assert not selected&kept,'Selected vertices shared with protected geometry';assert sum(len(x) for x in groups.values())==len(selected)
   for i,indices in groups.items():
    ix=np.array(sorted(indices),dtype=int);old=world[ix];new=field(old,i);delta=np.linalg.norm(new-old,axis=1);max_delta=max(max_delta,float(delta.max()));assert delta.max()<=C['maximum_position_displacement'];h=1e-5;jac=np.empty((len(ix),3,3))
    for axis in range(3):
     step=np.zeros(3);step[axis]=h;jac[:,:,axis]=(field(old+step,i)-field(old-step,i))/(2*h)
    assert (np.linalg.det(jac)>.8).all();nw=np.einsum('nij,nj->ni',np.linalg.inv(jac).transpose(0,2,1),to_world(normals[ix]));nw/=np.linalg.norm(nw,axis=1)[:,None];tw=np.einsum('nij,nj->ni',jac,to_world(tangents[ix,:3]));tw-=nw*np.einsum('ni,ni->n',nw,tw)[:,None];tw/=np.linalg.norm(tw,axis=1)[:,None];positions[ix]=to_gltf(new);normals[ix]=to_gltf(nw);tangents[ix,:3]=to_gltf(tw)
   q=doc['meshes'][mi]['primitives'][pi];q['attributes']['POSITION']=append(positions,'VEC3');q['attributes']['NORMAL']=append(normals,'VEC3');q['attributes']['TANGENT']=append(tangents,'VEC4');changed.append({'mesh':mi,'primitive':pi,'selected_vertices':len(selected),'vertices_per_panel':{str(i+1):len(v) for i,v in groups.items()}})
 assert set(counts)=={'1','2','3'} and min(counts.values())>0,counts
 doc['buffers'][0]['byteLength']=len(binary);text=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode();text+=b' '*(-len(text)%4);binary+=b'\0'*(-len(binary)%4);payload=struct.pack('<4sII',b'glTF',2,28+len(text)+len(binary))+struct.pack('<I4s',len(text),b'JSON')+text+struct.pack('<I4s',len(binary),b'BIN\0')+binary;out.mkdir(parents=True);model=out/'soviet_grocery_store_v16.glb';model.write_bytes(payload);audit=Audit(model).run();assert not audit['errors'],audit['errors'];meta={'id':'soviet_grocery_store_v16','label':'Mercearia — grades menos regulares','sha256':hashlib.sha256(payload).hexdigest(),**audit['statistics'],'render_mesh_instances':125,'baseline_sha256':C['baseline_sha256'],'grille_triangles_per_panel':dict(counts),'changed_primitives':changed,'maximum_displacement':max_delta,'scope':C['scope'],'human_visual_acceptance':'pending','engine_gameplay_integration':'not_authorized'};model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');(out/'glb-audit.json').write_text(json.dumps(audit,indent=2)+'\n');print(json.dumps(meta,ensure_ascii=False))
if __name__=='__main__':build(os.environ.get('GROCERY_V16_OUT',str(BASE/'candidate-a')))
