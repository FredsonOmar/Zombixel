"""Move only three pull POSITION fields, preserving all other BIN bytes."""
from pathlib import Path
import copy,hashlib,json,os,struct,sys
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
BASE=ROOT/'output/soviet-grocery-store/v10-pull-metal'
C=json.loads((HERE/'revision.json').read_text(encoding='utf-8'))
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit

def build(out):
 out=Path(out).resolve();out.relative_to(BASE.resolve())
 if out.exists():raise FileExistsError('Fresh pull revision required')
 source=ROOT/C['baseline'];raw=source.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=C['baseline_sha256']:raise RuntimeError('Current baseline drift')
 a=Audit(source);ar=a.run()
 if ar['errors']:raise RuntimeError(ar['errors'])
 n,k=struct.unpack_from('<I4s',raw,12);length,kind=struct.unpack_from('<I4s',raw,20+n)
 if k!=b'JSON' or kind!=b'BIN\0' or 28+n+length!=len(raw):raise ValueError('GLB layout')
 doc=copy.deepcopy(a.doc);binary=bytearray(raw[28+n:]);delta=C['new_pull_center_x']-C['old_pull_center_x'];selected=[];changed=[]
 for name in C['target_nodes']:
  nodes=[node for node in doc['nodes'] if node['name']==name]
  if len(nodes)!=1:raise ValueError('Target node ambiguity '+name)
  node=nodes[0]
  if set(node)!={'name','mesh'}:raise ValueError('Target transform/hierarchy')
  for p in doc['meshes'][node['mesh']]['primitives']:
   index=p['attributes']['POSITION'];accessor=doc['accessors'][index];view=doc['bufferViews'][accessor['bufferView']]
   users=[nd['name'] for nd in doc['nodes'] for pr in doc['meshes'][nd['mesh']]['primitives'] if pr['attributes'].get('POSITION')==index]
   if users!=[name]:raise ValueError('Shared POSITION accessor')
   if accessor['componentType']!=5126 or accessor['type']!='VEC3' or 'sparse' in accessor or view.get('buffer',0)!=0:raise ValueError('Unsupported positions')
   offset=view.get('byteOffset',0)+accessor.get('byteOffset',0);stride=view.get('byteStride',12);points=[]
   for i in range(accessor['count']):
    at=offset+i*stride;xyz=list(struct.unpack_from('<3f',binary,at));new_x=struct.unpack('<f',struct.pack('<f',xyz[0]+delta))[0];struct.pack_into('<f',binary,at,new_x);xyz[0]=new_x;points.append(xyz);changed.append([at,at+4])
   accessor['min']=[min(p[k] for p in points) for k in range(3)];accessor['max']=[max(p[k] for p in points) for k in range(3)]
   selected.append({'node':name,'accessor':index,'vertices':len(points),'bounds_gltf':[accessor['min'],accessor['max']]})
 text=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode('utf-8');text+=b' '*(-len(text)%4)
 data=struct.pack('<4sII',b'glTF',2,28+len(text)+len(binary))+struct.pack('<I4s',len(text),b'JSON')+text+struct.pack('<I4s',len(binary),b'BIN\0')+binary
 out.mkdir(parents=True);model=out/'soviet_grocery_store_v10.glb'
 with model.open('xb') as f:f.write(data)
 result=Audit(model).run();(out/'glb-audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 if result['errors']:raise RuntimeError(result['errors'])
 metadata={'id':'soviet_grocery_store_v10','label':'Mercearia — puxador na moldura metálica','sha256':hashlib.sha256(data).hexdigest(),**result['statistics'],'render_mesh_instances':sum(len(doc['meshes'][nd['mesh']]['primitives']) for nd in doc['nodes']),'baseline_sha256':C['baseline_sha256'],'changed_parts':selected,'x_translation':delta,'scope':C['scope'],'glass_preserved':True,'human_visual_acceptance':'pending','engine_gameplay_integration':'not_authorized'}
 model.with_suffix('.asset.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 (out/'edited-byte-ranges.json').write_text(json.dumps(changed)+'\n',encoding='utf-8');print(json.dumps(metadata,ensure_ascii=False))
if __name__=='__main__':build(os.environ.get('GROCERY_V10_OUT',str(BASE/'candidate')))
