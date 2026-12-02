"""Exterior-only base-colour revision; original geometry and inside are frozen."""
from pathlib import Path
from collections import Counter
import copy,hashlib,importlib.util,json,os,struct,sys
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;BASE=ROOT/'output/soviet-grocery-store/v13-exterior-finish'
C=json.loads((HERE/'revision.json').read_text(encoding='utf-8'))
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
KEYS={'red_front','red_side','plaster_front','plaster_side','plaster_plain','concrete_vertical','concrete_horizontal'}
ORIGINAL={'red_front':7,'red_side':7,'plaster_front':6,'plaster_side':6,'plaster_plain':6,'concrete_vertical':5,'concrete_horizontal':5,'concrete_soffit':5}

def choose(role,node,world,normal):
 if role=='Textured worn terracotta paint':
  side=world[:,0].mean()<-6.48 and np.ptp(world[:,0])<.06
  return ('red_side','Y') if side else ('red_front','X')
 if role=='Textured stained cast concrete':
  if normal[2]<-.65:return 'concrete_soffit','XY'
  if normal[2]>.65:return 'concrete_horizontal','XY'
  return 'concrete_vertical','X' if abs(normal[1])>=abs(normal[0]) else 'Y'
 if role=='Textured weathered mineral plaster' and node=='Grocery - Textured weathered mineral plaster':
  if world[:,1].max()<=-3.40 and normal[1]<-.01:return 'plaster_front','X'
  if world[:,0].max()<=-6.49 and normal[0]<-.01:return 'plaster_side','Y'
  if world[:,0].min()>=6.49 and normal[0]>.01:return 'plaster_plain','Y'
  if world[:,1].min()>=3.35 and normal[1]>.01:return 'plaster_plain','X'
 return None

def uv_for(positions,projection):
 world=positions[:,[0,2,1]]*np.array([1,-1,1])
 if projection=='XY':return np.stack(((world[:,0]+7)/14,1-(world[:,1]+7)/14),axis=1)
 coordinate=world[:,0] if projection=='X' else world[:,1]
 return np.stack(((coordinate+7)/14,1-world[:,2]/6),axis=1)

def build(out):
 out=Path(out).resolve();out.relative_to(BASE.resolve())
 if out.exists():raise FileExistsError('Fresh exterior candidate required')
 source=ROOT/C['baseline'];raw=source.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=C['baseline_sha256']:raise RuntimeError('Baseline drift')
 if hashlib.sha256((ROOT/C['reference']).read_bytes()).hexdigest()!=C['reference_sha256']:raise RuntimeError('Reference drift')
 a=Audit(source);report=a.run()
 if report['errors']:raise RuntimeError(report['errors'])
 for i,name in ((5,'Textured stained cast concrete'),(6,'Textured weathered mineral plaster'),(7,'Textured worn terracotta paint')):
  if a.doc['materials'][i]['name']!=name:raise RuntimeError('Material identity drift')
 n,k=struct.unpack_from('<I4s',raw,12);nb,kb=struct.unpack_from('<I4s',raw,20+n)
 if k!=b'JSON' or kb!=b'BIN\0' or len(raw)!=28+n+nb:raise ValueError('Unsupported GLB chunks')
 nodes={}
 for node in a.doc['nodes']:
  if 'mesh' not in node:continue
  if node['mesh'] in nodes or any(k in node for k in ('matrix','translation','rotation','scale')):raise ValueError('Non-identity/shared mesh requires resolved instance mapping')
  nodes[node['mesh']]=node['name']
 out.mkdir(parents=True)
 spec=importlib.util.spec_from_file_location('v13_maps',HERE/'make_maps.py');maps_module=importlib.util.module_from_spec(spec);spec.loader.exec_module(maps_module)
 paths=maps_module.generate(out/'maps')
 if set(paths)!=KEYS:raise ValueError('Unexpected generated material map keys')
 paths={key:Path(path).resolve() for key,path in paths.items()}
 for path in paths.values():
  path.relative_to(out)
  with Image.open(path) as image:image.load();assert image.mode=='RGB' and image.size==(2048,1024)
 # A canopy underside must not inherit the roof's rain/traffic pattern.
 with Image.open(paths['concrete_horizontal']) as image:
  pixels=np.array(image);flat=np.median(pixels[440:584,880:1168],axis=(0,1)).astype(np.uint8)
 soffit=out/'maps/concrete_soffit.png';Image.new('RGB',(16,16),tuple(int(v) for v in flat)).save(soffit);paths['concrete_soffit']=soffit
 doc=copy.deepcopy(a.doc);binary=bytearray(raw[28+n:]);sampler=len(doc.setdefault('samplers',[]));doc['samplers'].append({'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071});new_materials={};map_records=[]
 def append_bytes(data,target=None):
  while len(binary)%4:binary.append(0)
  view={'buffer':0,'byteOffset':len(binary),'byteLength':len(data)}
  if target is not None:view['target']=target
  result=len(doc['bufferViews']);doc['bufferViews'].append(view);binary.extend(data);return result
 def append_accessor(data,kind):
  values=np.asarray(data,dtype='<u4' if kind=='SCALAR' else '<f4');vi=append_bytes(values.tobytes(),34963 if kind=='SCALAR' else 34962);index=len(doc['accessors']);doc['accessors'].append({'bufferView':vi,'componentType':5125 if kind=='SCALAR' else 5126,'count':len(values),'type':kind});return index
 for key in sorted(paths):
  data=paths[key].read_bytes();view=append_bytes(data);image=len(doc['images']);doc['images'].append({'name':'V13 '+key+' base color','mimeType':'image/png','bufferView':view});texture=len(doc['textures']);doc['textures'].append({'source':image,'sampler':sampler});material=copy.deepcopy(doc['materials'][ORIGINAL[key]]);material['name']='V13 Exterior '+key;material['pbrMetallicRoughness']['baseColorTexture']={'index':texture,'texCoord':1};material['pbrMetallicRoughness']['baseColorFactor']=[1,1,1,1];new_materials[key]=len(doc['materials']);doc['materials'].append(material);map_records.append({'key':key,'image':paths[key].relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(data).hexdigest(),'material_index':new_materials[key],'original_material_index':ORIGINAL[key]})
 selected=Counter();uv_cache={};selection=[]
 for mi,mesh in enumerate(a.doc['meshes']):
  replacements=[]
  for pi,p in enumerate(mesh['primitives']):
   role=a.doc['materials'][p['material']]['name'];positions=np.array(a.accessor(p['attributes']['POSITION'])[1]);ids=np.array(a.accessor(p['indices'])[1],dtype=int).reshape(-1,3);groups={};keep=[]
   for triangle in ids:
    world=positions[triangle][:,[0,2,1]]*np.array([1,-1,1]);normal=np.cross(world[1]-world[0],world[2]-world[0]);normal/=np.linalg.norm(normal);choice=choose(role,nodes[mi],world,normal)
    if choice is None:keep.append(triangle)
    else:groups.setdefault(choice,[]).append(triangle)
   if not groups:replacements.append(copy.deepcopy(p));continue
   if 'TEXCOORD_1' in p['attributes']:raise ValueError('Selected users already own UV1')
   if keep:
    q=copy.deepcopy(p);q['indices']=append_accessor(np.array(keep).ravel(),'SCALAR');replacements.append(q)
   for (key,projection),triangles in sorted(groups.items()):
    cachekey=(p['attributes']['POSITION'],projection)
    if cachekey not in uv_cache:uv_cache[cachekey]=append_accessor(uv_for(positions,projection),'VEC2')
    q=copy.deepcopy(p);q['indices']=append_accessor(np.array(triangles).ravel(),'SCALAR');q['attributes']['TEXCOORD_1']=uv_cache[cachekey];q['material']=new_materials[key];replacements.append(q);selected[key]+=len(triangles);selection.append({'node':nodes[mi],'source_primitive':pi,'source_material':role,'new_material':'V13 Exterior '+key,'projection':projection,'triangles':len(triangles)})
  doc['meshes'][mi]['primitives']=replacements
 if set(selected)!=set(paths):raise ValueError('Expected exterior categories absent: '+str(selected))
 doc['buffers'][0]['byteLength']=len(binary);text=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode('utf-8');text+=b' '*(-len(text)%4);binary+=b'\0'*(-len(binary)%4);payload=struct.pack('<4sII',b'glTF',2,28+len(text)+len(binary))+struct.pack('<I4s',len(text),b'JSON')+text+struct.pack('<I4s',len(binary),b'BIN\0')+binary
 model=out/'soviet_grocery_store_v13.glb'
 with model.open('xb') as handle:handle.write(payload)
 audit=Audit(model).run();(out/'glb-audit.json').write_text(json.dumps(audit,indent=2)+'\n',encoding='utf-8')
 if audit['errors']:raise RuntimeError(audit['errors'])
 meta={'id':'soviet_grocery_store_v13','label':'Mercearia — acabamento externo refinado','sha256':hashlib.sha256(payload).hexdigest(),**audit['statistics'],'render_mesh_instances':sum(len(doc['meshes'][n['mesh']]['primitives']) for n in doc['nodes'] if 'mesh' in n),'baseline_sha256':C['baseline_sha256'],'selected_triangles':dict(selected),'new_material_to_original':{doc['materials'][index]['name']:a.doc['materials'][ORIGINAL[key]]['name'] for key,index in new_materials.items()},'new_maps':map_records,'selection':selection,'scope':C['scope'],'inside_preservation':'Original plaster material and all v12 inside-facing users unchanged. Outward plaster triangles selected only on original plaster node; crossing returns retained.','appearance_approval':'pending','engine_gameplay_integration':'not_authorized'}
 model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(meta,ensure_ascii=False))
if __name__=='__main__':build(os.environ.get('GROCERY_V13_OUT',str(BASE/'candidate-a')))
