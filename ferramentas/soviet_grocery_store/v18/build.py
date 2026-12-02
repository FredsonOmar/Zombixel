"""Reconcile only overlapping left corner surfaces; retain original resource payloads."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,os,struct,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;BASE=ROOT/'output/soviet-grocery-store/v18-corner';C=json.loads((HERE/'revision.json').read_text(encoding='utf-8'))
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'));from validate import Audit

def world(p):return np.asarray(p)[...,[0,2,1]]*np.array([1,-1,1])
def gltf(p):return np.asarray(p)[...,[0,2,1]]*np.array([1,1,-1])
def selected(role,w):
 if role=='V13 Exterior concrete_vertical':
  lo=w.min(0);hi=w.max(0)
  if lo[0]>=-6.570002 and hi[0]<=-6.557998 and lo[1]>=-3.550002 and hi[1]<=-3.259998 and lo[2]>=4.349998 and hi[2]<=4.440002:
   n=np.cross(w[1]-w[0],w[2]-w[0]);n/=np.linalg.norm(n)
   if n[0]<-.01:return 'coping_return'
  return None
 if role not in ('V13 Exterior plaster_front','V13 Exterior plaster_side','V13 Exterior red_front','V13 Exterior red_side'):return None
 lo=w.min(0);hi=w.max(0)
 if not(lo[0]>=-6.500002 and hi[0]<=-6.491998 and lo[2]>=.339 and hi[2]<=4.351):return None
 n=np.cross(w[1]-w[0],w[2]-w[0]);n/=np.linalg.norm(n)
 if n[0]>=-.01:return None
 if role.startswith('V13 Exterior plaster'):
  if lo[1]>=-3.520002 and hi[1]<=-3.279998:return 'plaster_return'
  return None
 if lo[1]>=-3.545002 and hi[1]<=-3.304998:return 'red_return'
 return None

def clipped(corners,cut):
 out=[]
 for last,current in zip(corners[-1:]+corners[:-1],corners):
  ld=cut-world(last['POSITION'])[1];cd=cut-world(current['POSITION'])[1]
  if (ld>=0)!=(cd>=0):
   t=ld/(ld-cd);value={k:last[k]+t*(current[k]-last[k]) for k in last};wp=world(value['POSITION']);wp[1]=cut;value['POSITION']=gltf(wp);out.append(value)
  if cd>=0:out.append(current)
 return out

def frame(corners):
 # Derive the frame from the positions actually exported as FLOAT. A tiny
 # plane-clip sliver can rotate after quantization even if double geometry
 # was valid. Never compute shading against unexported double positions.
 p=np.asarray([v['POSITION'] for v in corners],dtype=np.float32).astype(float);uv=np.asarray([v['TEXCOORD_0'] for v in corners],dtype=np.float32).astype(float)
 for i,c in enumerate(corners):c['POSITION']=p[i];c['TEXCOORD_0']=uv[i]
 e1=p[1]-p[0];e2=p[2]-p[0];n=np.cross(e1,e2);length=np.linalg.norm(n)
 if length<1e-11:return None
 n/=length;d1=uv[1]-uv[0];d2=uv[2]-uv[0];det=d1[0]*d2[1]-d1[1]*d2[0]
 if abs(det)<1e-14:raise RuntimeError('Degenerate local UV frame')
 t=(e1*d2[1]-e2*d1[1])/det;b=(e2*d1[0]-e1*d2[0])/det;t-=n*(n@t);t/=np.linalg.norm(t);hand=1. if np.cross(n,t)@b>=0 else -1.
 for c in corners:c['NORMAL']=n.copy();c['TANGENT']=np.append(t,hand)
 return corners

def build(out):
 out=Path(out).resolve();out.relative_to(BASE.resolve())
 if out.exists():raise FileExistsError(out)
 source=ROOT/C['baseline'];raw=source.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=C['baseline_sha256']:raise RuntimeError('Baseline drift')
 a=Audit(source);report=a.run()
 if report['errors']:raise RuntimeError(report['errors'])
 n,tag=struct.unpack_from('<I4s',raw,12);nb,bt=struct.unpack_from('<I4s',raw,20+n)
 if tag!=b'JSON' or bt!=b'BIN\0' or len(raw)!=28+n+nb:raise ValueError('Unexpected GLB chunks')
 doc=copy.deepcopy(a.doc);binary=bytearray(raw[28+n:]);removed=Counter();added=Counter();changes=[]
 def append(values,kind):
  arr=np.asarray(values,dtype='<u4' if kind=='SCALAR' else '<f4')
  while len(binary)%4:binary.append(0)
  vi=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(binary),'byteLength':arr.nbytes,'target':34963 if kind=='SCALAR' else 34962});binary.extend(arr.tobytes());ac={'bufferView':vi,'componentType':5125 if kind=='SCALAR' else 5126,'count':len(arr),'type':kind}
  if kind=='VEC3':ac.update({'min':arr.min(0).astype(float).tolist(),'max':arr.max(0).astype(float).tolist()})
  idx=len(doc['accessors']);doc['accessors'].append(ac);return idx
 for mi,mesh in enumerate(a.doc['meshes']):
  extras=[]
  for pi,p in enumerate(mesh['primitives']):
   role=a.doc['materials'][p['material']]['name']
   if 'plaster' not in role and 'red_' not in role and role!='V13 Exterior concrete_vertical':continue
   attrs={k:np.array(a.accessor(v)[1],dtype=float) for k,v in p['attributes'].items()};ids=np.array(a.accessor(p['indices'])[1],dtype=int).reshape(-1,3);keep=[];new=[]
   for tri in ids:
    w=world(attrs['POSITION'][tri]);kind=selected(role,w)
    if kind is None:keep.append(tri);continue
    removed[kind]+=1;corners=[{k:v[i].copy() for k,v in attrs.items()} for i in tri];cut=float(np.float32(C[{'plaster_return':'plaster_front_return_end_y','red_return':'red_front_return_end_y','coping_return':'coping_return_end_y'}[kind]]));poly=clipped(corners,cut)
    if kind=='red_return':
     inner=float(np.float32(C['red_inner_bevel_x']));outer=float(np.float32(C['red_outer_plane']));old_outer=float(np.float32(-6.5))
     for corner in poly:
      wp=world(corner['POSITION']);fraction=np.clip((inner-wp[0])/(inner-old_outer),0,1);wp[0]=inner+(outer-inner)*fraction;corner['POSITION']=gltf(wp)
    for j in range(1,len(poly)-1):
     t=[copy.deepcopy(poly[k]) for k in (0,j,j+1)]
     # Rebuild selected corner shading from POSITION/UV. Inherited rounded
     # tangent vectors are nonunit/nonorthogonal; do not normalize protected
     # shared buffers or weaken the new-frame observer.
     t=frame(t)
     if t is not None:new.append(t);added[kind]+=1
   if len(keep)==len(ids):continue
   if not keep:raise RuntimeError('Unexpected complete primitive removal')
   doc['meshes'][mi]['primitives'][pi]['indices']=append(np.array(keep).ravel(),'SCALAR')
   if new:
    kinds={'POSITION':'VEC3','NORMAL':'VEC3','TANGENT':'VEC4','TEXCOORD_0':'VEC2','TEXCOORD_1':'VEC2'};newattrs={key:append(np.array([corner[key] for tri in new for corner in tri]),kinds[key]) for key in attrs};q=copy.deepcopy(p);q['attributes']=newattrs;q['indices']=append(np.arange(len(new)*3),'SCALAR');extras.append(q)
   changes.append({'mesh':mi,'primitive':pi,'role':role,'removed':len(ids)-len(keep),'added':len(new)})
  doc['meshes'][mi]['primitives'].extend(extras)
 if not removed or not added:raise RuntimeError('Missing corner surface correction')
 doc['buffers'][0]['byteLength']=len(binary);text=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode();text+=b' '*(-len(text)%4);binary+=b'\0'*(-len(binary)%4);payload=struct.pack('<4sII',b'glTF',2,28+len(text)+len(binary))+struct.pack('<I4s',len(text),b'JSON')+text+struct.pack('<I4s',len(binary),b'BIN\0')+binary
 out.mkdir(parents=True);model=out/'soviet_grocery_store_v18.glb'
 with model.open('xb') as f:f.write(payload)
 audit=Audit(model).run();(out/'glb-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
 if audit['errors']:raise RuntimeError(audit['errors'])
 meta={'id':'soviet_grocery_store_v18','label':'Mercearia — junção da quina esquerda','sha256':hashlib.sha256(payload).hexdigest(),**audit['statistics'],'render_mesh_instances':sum(len(doc['meshes'][n['mesh']]['primitives']) for n in doc['nodes'] if 'mesh' in n),'baseline_sha256':C['baseline_sha256'],'removed':dict(removed),'added':dict(added),'changes':changes,'scope':C['scope'],'human_visual_acceptance':'pending','engine_gameplay_integration':'not_authorized'};model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(meta,ensure_ascii=False))
if __name__=='__main__':build(os.environ.get('GROCERY_V18_OUT',str(BASE/'candidate-e')))
