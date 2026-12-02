"""Reuse the existing white texture on inside shell faces; preserve exterior."""
from pathlib import Path
import copy,hashlib,importlib.util,json,os,struct,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
BASE=ROOT/'output/soviet-grocery-store/v12-white-interior'
C=json.loads((HERE/'revision.json').read_text(encoding='utf-8'))
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
spec=importlib.util.spec_from_file_location('retained_polygon_clipper',HERE.parent/'v11/open_apertures.py');clip=importlib.util.module_from_spec(spec);spec.loader.exec_module(clip)


def classify(role,world,normal):
 if role=='Textured worn terracotta paint':return 'inner_red_wall',None
 if role=='Closed dark backing':
  if normal[1]>.001:return 'window_inner_back',None
  return 'window_inner_return',-3.28
 if role=='Textured stained cast concrete':
  if np.max(np.abs(world[:,2]-.34))<1e-6 and normal[2]>.9:return 'floor',-3.28
  if np.max(np.abs(world[:,1]+3.28))<1e-6 and normal[1]>.9:return 'inner_threshold_back',None
  if world[:,2].max()>=1.20:
   return 'ceiling' if normal[2]<-.9 and np.max(np.abs(world[:,2]-4.26))<1e-6 else 'inner_concrete_trim',-3.28 if normal[2]<-.9 and np.max(np.abs(world[:,2]-4.26))<1e-6 else None
 return None,None


def build(out):
 out=Path(out).resolve();out.relative_to(BASE.resolve())
 if out.exists():raise FileExistsError('Fresh interior candidate required')
 source=ROOT/C['baseline'];data=source.read_bytes()
 if hashlib.sha256(data).hexdigest()!=C['baseline_sha256']:raise RuntimeError('Current baseline drift')
 a=Audit(source);ar=a.run()
 if ar['errors']:raise RuntimeError(ar['errors'])
 n,k=struct.unpack_from('<I4s',data,12);nb,kb=struct.unpack_from('<I4s',data,20+n)
 if k!=b'JSON' or kb!=b'BIN\0' or len(data)!=28+n+nb:raise ValueError('Expected JSON+BIN')
 doc=copy.deepcopy(a.doc);binary=bytearray(data[28+n:]);target=next(i for i,m in enumerate(doc['materials']) if m['name']==C['target_material'])
 lo=np.array(C['interior_clip_Zup']['min'],dtype=np.float32).astype(float);hi=np.array(C['interior_clip_Zup']['max'],dtype=np.float32).astype(float)
 additions={};counts={};selected=[];source_changed_area=0.;generated_area=0.
 def append(values,kind):
  values=np.asarray(values,dtype='<u4' if kind=='SCALAR' else '<f4')
  while len(binary)%4:binary.append(0)
  vi=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(binary),'byteLength':values.nbytes,'target':34963 if kind=='SCALAR' else 34962});binary.extend(values.tobytes());idx=len(doc['accessors']);ac={'bufferView':vi,'componentType':5125 if kind=='SCALAR' else 5126,'count':len(values),'type':kind}
  if kind=='VEC3':ac.update({'min':values.min(0).astype(float).tolist(),'max':values.max(0).astype(float).tolist()})
  doc['accessors'].append(ac);return idx
 def emit(poly,key):
  nonlocal generated_area
  for i in range(1,len(poly)-1):
   tri=[poly[0],poly[i],poly[i+1]];pts=np.array([p['POSITION'] for p in tri],dtype=np.float32).astype(float);area=np.linalg.norm(np.cross(pts[1]-pts[0],pts[2]-pts[0]))*.5
   if area<1e-12:continue
   additions.setdefault(key,[]).extend(tri);generated_area+=float(area)
 for mi,mesh in enumerate(a.doc['meshes']):
  for pi,p in enumerate(mesh['primitives']):
   role=a.doc['materials'][p['material']]['name']
   if role not in ('Textured worn terracotta paint','Closed dark backing','Textured stained cast concrete'):continue
   attrs={k:np.array(a.accessor(v)[1],dtype=float) for k,v in p['attributes'].items()};ids=np.array(a.accessor(p['indices'])[1],dtype=int).reshape(-1,3);keep=[];whole=[]
   for indices in ids:
    xyz=attrs['POSITION'][indices];world=xyz[:,[0,2,1]]*np.array([1,-1,1]);cross=np.cross(world[1]-world[0],world[2]-world[0]);normal=cross/np.linalg.norm(cross);label,ymin=classify(role,world,normal)
    if label is None or np.any(world.max(0)<lo) or np.any(world.min(0)>hi):keep.append(indices);continue
    planes=[(axis,float(lo[axis]),True) for axis in range(3)]+[(axis,float(hi[axis]),False) for axis in range(3)]
    if ymin is not None:planes.append((1,float(np.float32(ymin)),True))
    if role=='Textured stained cast concrete' and label=='inner_concrete_trim':planes.append((2,float(np.float32(1.20)),True))
    poly=[]
    for vertex in indices:
     corner={k:v[vertex].copy() for k,v in attrs.items()};corner['POSITION']=corner['POSITION'][[0,2,1]]*np.array([1,-1,1]);poly.append(corner)
    inside=poly;outside=[]
    for axis,bound,greater in planes:
     distances=[(p['POSITION'][axis]-bound)*(1 if greater else -1) for p in inside]
     # A face exactly on the boundary belongs to the inside once, not both halves.
     if min(distances)>=0:continue
     if max(distances)<0:outside.append(inside);inside=[];break
     part=clip.half(inside,axis,bound,not greater)
     if clip.polygon_area(part)>1e-11:outside.append(part)
     inside=clip.half(inside,axis,bound,greater)
     if not inside:break
    if clip.polygon_area(inside)<1e-11:keep.append(indices);continue
    source_changed_area+=float(np.linalg.norm(np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0]))*.5)
    counts[label]=counts.get(label,0)+1
    if not outside:
     whole.append(indices);generated_area+=float(np.linalg.norm(np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0]))*.5)
    else:
     for piece in outside+[inside]:
      for corner in piece:corner['POSITION']=corner['POSITION'][[0,2,1]]*np.array([1,1,-1])
     for part in outside:emit(part,(mi,pi,p['material']))
     emit(inside,(mi,pi,target))
    selected.append({'mesh':mi,'primitive':pi,'indices':indices.tolist(),'source_role':role,'surface':label,'split':bool(outside)})
   if len(keep)==len(ids):continue
   if not keep:raise ValueError('Whole source primitive unexpectedly selected')
   doc['meshes'][mi]['primitives'][pi]['indices']=append(np.array(keep).ravel(),'SCALAR')
   if whole:
    q=copy.deepcopy(p);q['indices']=append(np.array(whole).ravel(),'SCALAR');q['material']=target;doc['meshes'][mi]['primitives'].append(q)
 for (mi,pi,material),corners in additions.items():
  p=a.doc['meshes'][mi]['primitives'][pi];q=copy.deepcopy(p);q['attributes']={name:append([v[name] for v in corners],'VEC2' if name=='TEXCOORD_0' else 'VEC4' if name=='TANGENT' else 'VEC3') for name in p['attributes']};q['indices']=append(np.arange(len(corners)),'SCALAR');q['material']=material;doc['meshes'][mi]['primitives'].append(q)
 if not counts.get('floor') or not counts.get('ceiling') or not counts.get('inner_red_wall'):raise ValueError('Required interior category absent')
 if abs(generated_area-source_changed_area)>1e-4:raise ValueError('Clipping surface-area drift')
 doc['buffers'][0]['byteLength']=len(binary);text=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode('utf-8');text+=b' '*(-len(text)%4);binary+=b'\0'*(-len(binary)%4)
 payload=struct.pack('<4sII',b'glTF',2,28+len(text)+len(binary))+struct.pack('<I4s',len(text),b'JSON')+text+struct.pack('<I4s',len(binary),b'BIN\0')+binary
 out.mkdir(parents=True);model=out/'soviet_grocery_store_v12.glb'
 with model.open('xb') as f:f.write(payload)
 audit=Audit(model).run();(out/'glb-audit.json').write_text(json.dumps(audit,indent=2)+'\n',encoding='utf-8')
 if audit['errors']:raise RuntimeError(audit['errors'])
 meta={'id':'soviet_grocery_store_v12','label':'Mercearia — interior na mesma textura branca','sha256':hashlib.sha256(payload).hexdigest(),**audit['statistics'],'render_mesh_instances':sum(len(doc['meshes'][n['mesh']]['primitives']) for n in doc['nodes']),'baseline_sha256':C['baseline_sha256'],'surface_source_triangle_counts':counts,'source_area':source_changed_area,'new_area':generated_area,'scope':C['scope'],'reused_material':C['target_material'],'material_scope_override':'Existing white slot now additionally covers inward shell walls/returns/ceiling/floor. Same images/fields, no new white artwork.','human_visual_acceptance':'pending','engine_gameplay_integration':'not_authorized'}
 model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');(out/'selected-original-faces.json').write_text(json.dumps(selected,indent=2)+'\n',encoding='utf-8');print(json.dumps(meta,ensure_ascii=False))
if __name__=='__main__':build(os.environ.get('GROCERY_V12_OUT',str(BASE/'candidate-a')))
