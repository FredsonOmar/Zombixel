"""Retain all old geometry; reassign storefront frames and merge new beads."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,os,struct,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;BASE=ROOT/'output/soviet-grocery-store/v15-storefront';C=json.loads((HERE/'revision.json').read_text(encoding='utf-8'))
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit

def boxes():
 out=[]
 for i,(a,b) in enumerate(C['openings_Zup'],1):
  c=(a+b)/2
  for label,x0,x1,z0,z1 in [('left',a+.015,a+.065,1.33,3.52),('right',b-.065,b-.015,1.33,3.52),('center',c-.021,c+.021,1.34,3.51)]:out.append((f'window-{i}-{label}',np.array([x0,-3.57,z0]),np.array([x1,-3.33,z1])))
  for label,z0,z1 in [('bottom',1.305,1.355),('top',3.485,3.535)]:out.append((f'window-{i}-{label}',np.array([a,-3.50,z0]),np.array([b,-3.43,z1])))
 return out

def selected(role,world):
 if role!='Dull charcoal painted metal':return None
 matches=[label for label,lo,hi in boxes() if ((world>=lo-2e-6)&(world<=hi+2e-6)).all()]
 if len(matches)>1:raise ValueError('Ambiguous frame component envelope '+str(matches))
 return matches[0] if matches else None

def chunks(path):
 raw=path.read_bytes();magic,version,total=struct.unpack_from('<4sII',raw);n,k=struct.unpack_from('<I4s',raw,12);nb,kb=struct.unpack_from('<I4s',raw,20+n)
 if (magic,version,total,k,kb)!=(b'glTF',2,len(raw),b'JSON',b'BIN\0') or len(raw)!=28+n+nb:raise ValueError('Expected JSON+BIN GLB')
 return json.loads(raw[20:20+n]),raw[28+n:]

def build(out,raw_parts):
 out=Path(out).resolve();out.relative_to(BASE.resolve())
 if out.exists():raise FileExistsError(out)
 source=ROOT/C['baseline'];assert hashlib.sha256(source.read_bytes()).hexdigest()==C['baseline_sha256'];a=Audit(source);assert not a.run()['errors'];part=Audit(raw_parts);part_report=part.run();assert not part_report['errors'];assert part_report['statistics']['triangles']==324
 doc,old_binary=chunks(source);extra,part_binary=chunks(raw_parts);doc=copy.deepcopy(doc);binary=bytearray(old_binary);counts=Counter();changed=[]
 new_frame=len(doc['materials']);material=copy.deepcopy(doc['materials'][1]);assert material['name']=='Dull charcoal painted metal';material['name']='V15 Storefront retained main frame light gray';material['pbrMetallicRoughness'].update({'baseColorFactor':[.29,.30,.26,1],'metallicFactor':.12,'roughnessFactor':.68});doc['materials'].append(material)
 def indices(values):
  array=np.asarray(values,dtype='<u4').ravel()
  while len(binary)%4:binary.append(0)
  vi=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(binary),'byteLength':array.nbytes,'target':34963});binary.extend(array.tobytes());idx=len(doc['accessors']);doc['accessors'].append({'bufferView':vi,'componentType':5125,'count':len(array),'type':'SCALAR'});return idx
 for mi,mesh in enumerate(a.doc['meshes']):
  result=[]
  for pi,p in enumerate(mesh['primitives']):
   role=a.doc['materials'][p['material']]['name'];positions=np.array(a.accessor(p['attributes']['POSITION'])[1]);ids=np.array(a.accessor(p['indices'])[1],dtype=int).reshape(-1,3);keep=[];paint=[]
   for triangle in ids:
    world=positions[triangle][:,[0,2,1]]*np.array([1,-1,1]);label=selected(role,world)
    if label:counts[label]+=1;paint.append(triangle)
    else:keep.append(triangle)
   if not paint:result.append(copy.deepcopy(p));continue
   assert keep,'Unexpected whole primitive replacement'
   q=copy.deepcopy(p);q['indices']=indices(keep);result.append(q);q=copy.deepcopy(p);q['indices']=indices(paint);q['material']=new_frame;result.append(q);changed.append({'mesh':mi,'source_primitive':pi,'reassigned_triangles':len(paint)})
  doc['meshes'][mi]['primitives']=result
 assert len(counts)==15 and set(counts.values())=={108},counts
 assert not extra.get('images') and not extra.get('textures') and not extra.get('animations') and not extra.get('skins')
 while len(binary)%4:binary.append(0)
 byte_offset=len(binary);view_offset=len(doc['bufferViews']);accessor_offset=len(doc['accessors']);material_offset=len(doc['materials']);mesh_offset=len(doc['meshes']);node_offset=len(doc['nodes']);binary.extend(part_binary)
 for view in extra['bufferViews']:
  assert view['buffer']==0;q=copy.deepcopy(view);q['byteOffset']=q.get('byteOffset',0)+byte_offset;doc['bufferViews'].append(q)
 for accessor in extra['accessors']:
  assert 'sparse' not in accessor;q=copy.deepcopy(accessor);q['bufferView']+=view_offset;doc['accessors'].append(q)
 for material in extra['materials']:
  assert material['name'].startswith('V15');doc['materials'].append(copy.deepcopy(material))
 for mesh in extra['meshes']:
  q=copy.deepcopy(mesh)
  for p in q['primitives']:
   p['attributes']={k:v+accessor_offset for k,v in p['attributes'].items()};p['indices']+=accessor_offset;p['material']+=material_offset
  doc['meshes'].append(q)
 for node in extra['nodes']:
  assert node['name'].startswith('V15') and not any(k in node for k in ('matrix','rotation','translation','scale','children'));q=copy.deepcopy(node);q['mesh']+=mesh_offset;doc['nodes'].append(q)
 roots=extra['scenes'][extra.get('scene',0)]['nodes'];doc['scenes'][doc.get('scene',0)]['nodes'].extend(i+node_offset for i in roots);doc['buffers'][0]['byteLength']=len(binary);text=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode('utf-8');text+=b' '*(-len(text)%4);binary+=b'\0'*(-len(binary)%4);payload=struct.pack('<4sII',b'glTF',2,28+len(text)+len(binary))+struct.pack('<I4s',len(text),b'JSON')+text+struct.pack('<I4s',len(binary),b'BIN\0')+binary
 out.mkdir(parents=True);model=out/'soviet_grocery_store_v15.glb';model.write_bytes(payload);audit=Audit(model).run();assert not audit['errors'],audit['errors'];meta={'id':'soviet_grocery_store_v15','label':'Mercearia — perfis das vitrines','sha256':hashlib.sha256(payload).hexdigest(),**audit['statistics'],'render_mesh_instances':sum(len(doc['meshes'][n['mesh']]['primitives']) for n in doc['nodes'] if 'mesh' in n),'baseline_sha256':C['baseline_sha256'],'raw_parts_sha256':hashlib.sha256(Path(raw_parts).read_bytes()).hexdigest(),'frame_material':'V15 Storefront retained main frame light gray','frame_components':dict(counts),'reassigned_triangles':sum(counts.values()),'added_triangles':324,'added_node_names':[n['name'] for n in extra['nodes']],'scope':C['scope'],'human_visual_acceptance':'pending','engine_gameplay_integration':'not_authorized'};model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');(out/'glb-audit.json').write_text(json.dumps(audit,indent=2)+'\n');print(json.dumps(meta,ensure_ascii=False))
if __name__=='__main__':build(os.environ.get('GROCERY_V15_OUT',str(BASE/'candidate-a')),Path(os.environ.get('GROCERY_V15_PARTS',str(BASE/'frame-parts-a/raw_parts.glb'))))
