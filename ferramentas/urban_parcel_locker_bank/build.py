"""Original local static locker bank, metres, offline Mixar only."""
from pathlib import Path
import json, sys
import bpy
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/urban-parcel-locker-bank'
claim = json.loads((ROOT/'ferramentas/urban_parcel_locker_bank/ownership.json').read_text(encoding='utf8'))
if claim.get('id') != 'urban_parcel_locker_bank' or claim.get('owner') != 'fountain-follow-on-parcel-lockers':
    raise RuntimeError('ownership mismatch')
args = sys.argv[sys.argv.index('--')+1:]
if len(args) != 1 or args[0] not in ('locker_a.glb','locker_b.glb'):
    raise RuntimeError('expected locker_a.glb or locker_b.glb')
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def mat(name, color, metallic):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Metallic'].default_value=metallic; p.inputs['Roughness'].default_value=.65
    return m
frame=mat('neutral charcoal metal',(.17,.19,.20),.55)
door=mat('soft grey coated metal',(.35,.38,.38),.45)
hardware=mat('dark satin hardware',(.09,.105,.11),.55)
def box(name,lo,hi,material):
    pos=tuple((a+b)/2 for a,b in zip(lo,hi)); dims=tuple(b-a for a,b in zip(lo,hi))
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
    o=bpy.context.object; o.name=name; o.dimensions=dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
box('plinth',(-1.2,-.325,0),(1.2,.325,.08),frame)
box('left',(-1.2,-.30,.08),(-1.15,.30,2.1),frame)
box('right',(1.15,-.30,.08),(1.2,.30,2.1),frame)
box('bottom',(-1.15,-.30,.08),(1.15,.30,.14),frame)
box('top',(-1.15,-.30,2.04),(1.15,.30,2.1),frame)
box('back',(-1.15,-.275,.14),(1.15,.30,2.04),frame)
for c, n in enumerate((3,2,4)):
    x0=-1.14+c*.76; x1=x0+.75
    for r in range(n):
        z0=.15+r*(1.88/n); z1=.15+(r+1)*(1.88/n)-.01
        name=f'{c}_{r}'
        box('door_'+name,(x0,-.30,z0),(x1,-.275,z1),door)
        box('pull_'+name,(x1-.13,-.325,(z0+z1)/2-.035),(x1-.035,-.30,(z0+z1)/2+.035),hardware)
        box('pad_'+name,(x0+.025,-.307,(z0+z1)/2-.025),(x0+.075,-.30,(z0+z1)/2+.025),hardware)
bpy.ops.export_scene.gltf(filepath=str(OUT/args[0]),export_format='GLB',export_texcoords=False,export_normals=True,export_materials='EXPORT',export_yup=True)
