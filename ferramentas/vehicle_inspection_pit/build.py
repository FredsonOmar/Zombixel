"""Original analytical solid-box cutaway inspection pit, staging only."""
import bpy, sys, json, hashlib, struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output'/'vehicle-inspection-pit'
OWNER='bus-guardhouse-dock-gantry-continuous'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def guard():
    c=json.loads((HERE/'ownership.json').read_text(encoding='utf8'))
    if (c['asset_id'],c['owner']) != ('vehicle_inspection_pit',OWNER) or c['status'] not in ('reserved','delivered_pending_visual_review'): raise ValueError('ownership changed')
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if len(args)!=1 or args[0] not in ('round-a','round-b'): raise ValueError('select fresh round-a or round-b')
guard()
dest=OUT/args[0]
if dest.exists(): raise FileExistsError(str(dest))
dest.mkdir(parents=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def material(name,color,metal=0,rough=.8):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
    return m
concrete=material('Concreto mineral',(0.36,0.38,0.36)); cap=material('Borda de concreto',(0.48,0.49,0.45)); steel=material('Aço pintado',(0.13,0.16,0.17),.65,.5); lens=material('Lente opaca apagada',(0.76,0.77,0.71),0,.75)
def box(name,low,high,mat):
    center=tuple((a+b)/2 for a,b in zip(low,high)); size=tuple(b-a for a,b in zip(low,high))
    bpy.ops.mesh.primitive_cube_add(size=1,location=center);o=bpy.context.object;o.name=name;o.dimensions=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
# Blender Z up, X width and Y length; base datum Z=0.
box('bottom',(-1.5,-3,0),(1.5,3,.2),concrete)
box('long_left',(-1.5,-3,.2),(-1.1,3,1.48),concrete)
box('long_right',(1.1,-3,.2),(1.5,3,1.48),concrete)
# Back is closed. Front has a true central stair opening.
box('end_back',(-1.1,2.6,.2),(1.1,3,1.48),concrete)
box('end_front',(-1.1,-3,.2),(-.5,-2.6,1.48),concrete)
box('end_front_right',(.5,-3,.2),(1.1,-2.6,1.48),concrete)
box('ledge_left',(-1.5,-3,1.48),(-1.1,3,1.6),cap)
box('ledge_right',(1.1,-3,1.48),(1.5,3,1.6),cap)
# Individually grounded, adjacent full-height volumes; final step crosses opening.
for i in range(7):
    y0=-.2-(i+1)*.4; y1=-.2-i*.4
    z=.4+i*.2
    box('stair_'+str(i),(-.5,y0,.2),(.5,y1,z),cap)
# Lenses are opaque, not lights, attached on cavity-facing side of long wall.
for i,y in enumerate((-1.0,1.1)):
    box('lamp_mount_'+str(i),(-1.1,y-.24,.95),(-1.06,y+.24,1.09),steel)
    box('lamp_lens_'+str(i),(-1.06,y-.2,.975),(-1.04,y+.2,1.065),lens)
guard()
model=dest/'fosso_inspecao.glb'
bpy.ops.export_scene.gltf(filepath=str(model),export_format='GLB',export_apply=True,export_yup=True,export_materials='EXPORT',export_animations=False)
data=model.read_bytes();length,kind=struct.unpack_from('<II',data,12);doc=json.loads(data[20:20+length].decode('utf8'))
tri=sum((doc['accessors'][p['indices']]['count'] if 'indices' in p else doc['accessors'][p['attributes']['POSITION']]['count'])//3 for mesh in doc['meshes'] for p in mesh['primitives'])
meta={'id':'vehicle_inspection_pit','owner':OWNER,'label':'Fosso de inspeção veicular','sha256':sha(model),'meshes':len(doc['meshes']),'triangles':tri,'materials':len(doc.get('materials',[])),'sources':[],'recipe_sha256':sha(Path(__file__)),'visual_approval':False,'method':'Modelagem local em caixas e materiais analíticos PBR; sem texturas ou emissão','scope':'Fosso estático isolado em corte; sem garantia estrutural, acesso certificado ou integração'}
model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(meta,ensure_ascii=False))
