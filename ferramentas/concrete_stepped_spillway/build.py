import bpy, sys, json, hashlib, struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
claim=json.loads((ROOT/'ferramentas/concrete_stepped_spillway/ownership.json').read_text())
if (claim['asset_id'],claim['owner']) != ('concrete_stepped_spillway','bus-guardhouse-dock-gantry-continuous') or claim['status'] not in ('reserved','delivered_pending_visual_review'): raise RuntimeError('invalid claim')
round_name=sys.argv[sys.argv.index('--')+1]
if round_name not in ('round-a','round-b'): raise ValueError('invalid round')
out=ROOT/'output/concrete-stepped-spillway'/round_name
out.mkdir(parents=True,exist_ok=True)
model=out/'vertedouro_escalonado.glb'
if model.exists() or model.with_suffix('.asset.json').exists(): raise FileExistsError('round already exists')
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def material(name,color):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=.88
 return m
bed=material('Concreto mineral',(.35,.36,.34));curb=material('Concreto guias',(.42,.42,.39))
def box(name,lo,hi,mat):
 bpy.ops.mesh.primitive_cube_add(size=1, location=[(a+b)/2 for a,b in zip(lo,hi)])
 o=bpy.context.object;o.name=name;o.dimensions=[b-a for a,b in zip(lo,hi)]
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
sections=['upper']+[f'{i:02}' for i in range(1,8)]+['lower']
# Seven central landing levels create exactly six drops. Both aprons are
# flush with their adjacent landing, so they do not invent extra falls.
heights=[1.95,1.95,1.7,1.45,1.2,.95,.70,.45,.45]
lengths=[.7]+[.8]*7+[.7]
y=-3.5
for s,h,l in zip(sections,heights,lengths):
 y1=y+l
 box('bed_'+s,(-1.6,y,0),(1.6,y1,h),bed)
 box('curb_L_'+s,(-1.6,y,h),(-1.24,y1,h+.43),curb)
 box('curb_R_'+s,(1.24,y,h),(1.6,y1,h+.43),curb)
 y=y1
bpy.ops.export_scene.gltf(filepath=str(model),export_format='GLB',export_yup=True,export_apply=True)
data=model.read_bytes();n=struct.unpack_from('<I',data,12)[0];doc=json.loads(data[20:20+n]);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
triangles=sum(doc['accessors'][p['indices']]['count']//3 for m in doc['meshes'] for p in m['primitives'])
meta={'id':'concrete_stepped_spillway','owner':claim['owner'],'label':'Vertedouro escalonado seco','sha256':sha(model),'meshes':len(doc['meshes']),'triangles':triangles,'materials':len(doc.get('materials',[])),'sources':[],'recipe_sha256':sha(Path(__file__)),'visual_approval':False,'method':'original local scripted geometry; analytical concrete materials','scope':claim['scope']}
model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(meta))
