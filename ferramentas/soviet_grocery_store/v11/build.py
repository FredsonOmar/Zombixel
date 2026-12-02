"""Use the already-tested optical glass on all remaining window sheets."""
from pathlib import Path
import copy,hashlib,json,os,struct,sys
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
BASE=ROOT/'output/soviet-grocery-store/v11-all-glass'
C=json.loads((HERE/'revision.json').read_text(encoding='utf-8'))
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit

def build(out):
 out=Path(out).resolve();out.relative_to(BASE.resolve())
 if out.exists():raise FileExistsError('Fresh all-glass candidate required')
 binding_path=Path(os.environ.get('GROCERY_V11_GEOMETRY_INPUT',str(BASE/'geometry-input.json'))).resolve();binding_path.relative_to(BASE.resolve())
 binding=json.loads(binding_path.read_text(encoding='utf-8'));source=ROOT/binding['path']
 if hashlib.sha256(source.read_bytes()).hexdigest()!=binding['sha256']:raise RuntimeError('Accepted geometry input drift')
 if hashlib.sha256((ROOT/C['baseline']).read_bytes()).hexdigest()!=C['baseline_sha256']:raise RuntimeError('Current baseline drift')
 a=Audit(source);report=a.run()
 if report['errors']:raise RuntimeError(report['errors'])
 d=copy.deepcopy(a.doc);old=[i for i,m in enumerate(d['materials']) if m['name']==C['old_opaque_glass_material']];clear=[i for i,m in enumerate(d['materials']) if m['name']==C['existing_glass_material']]
 if len(old)!=1 or len(clear)!=1:raise ValueError('Glass slot ambiguity')
 changed=0
 for mesh in d['meshes']:
  for p in mesh['primitives']:
   if p['material']==old[0]:
    changed+=d['accessors'][p['indices']]['count']//3;p['material']=clear[0]
 if changed!=8:raise ValueError('Expected exactly four remaining planar sheets')
 material=d['materials'][clear[0]]
 if material['extensions']['KHR_materials_transmission']['transmissionFactor']!=1:raise ValueError('Existing optical material changed')
 count=sum(d['accessors'][p['indices']]['count']//3 for mesh in d['meshes'] for p in mesh['primitives'] if p['material']==clear[0])
 if count!=20:raise ValueError('Not all ten glass sheets covered')
 data=source.read_bytes();n,k=struct.unpack_from('<I4s',data,12);tail=data[20+n:]
 if k!=b'JSON' or tail[4:8]!=b'BIN\0':raise ValueError('Unexpected GLB layout')
 text=json.dumps(d,separators=(',',':'),ensure_ascii=False).encode('utf-8');text+=b' '*(-len(text)%4)
 result=struct.pack('<4sII',b'glTF',2,20+len(text)+len(tail))+struct.pack('<I4s',len(text),b'JSON')+text+tail
 out.mkdir(parents=True);model=out/'soviet_grocery_store_v11.glb'
 with model.open('xb') as f:f.write(result)
 r=Audit(model).run();(out/'glb-audit.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
 if r['errors']:raise RuntimeError(r['errors'])
 meta={'id':'soviet_grocery_store_v11','label':'Mercearia — todos os vidros transparentes','sha256':hashlib.sha256(result).hexdigest(),**r['statistics'],'render_mesh_instances':sum(len(d['meshes'][n['mesh']]['primitives']) for n in d['nodes']),'glass_sheets':10,'glass_triangles':count,'glass_material_users':sum(p['material']==clear[0] for mesh in d['meshes'] for p in mesh['primitives']),'newly_transparent_sheets':4,'baseline_sha256':C['baseline_sha256'],'geometry_input_sha256':binding['sha256'],'scope':C['scope'],'human_visual_acceptance':'pending','engine_gameplay_integration':'not_authorized','limits':'Existing glazing and optical material; local openings behind windows only, no room/furniture authoring. Native Godot import/runtime not asserted.'}
 model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(meta,ensure_ascii=False))
if __name__=='__main__':build(os.environ.get('GROCERY_V11_OUT',str(BASE/'candidate')))
