"""Original local solid exterior; does not consume acceptance specification."""
import sys, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
claim=json.loads((Path(__file__).parent/'ownership.json').read_text(encoding='utf8'))
if (claim['id'],claim['owner']) != ('neighborhood_stepped_cinema','fountain-follow-on-stepped-cinema'): raise RuntimeError('Ownership mismatch')
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0]).resolve()
base=(ROOT/'output/neighborhood-stepped-cinema/raw-build').resolve()
if out.parent != base or out.name not in ('cinema_a.glb','cinema_b.glb') or out.exists(): raise RuntimeError('Invalid or existing model target')
import bpy
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
colors={'mineral':(0.58,0.43,0.30,1),'foundation':(0.35,0.31,0.27,1),'roof':(0.32,0.27,0.23,1),'accent':(0.33,0.15,0.11,1),'door':(0.16,0.12,0.105,1),'poster':(0.035,0.032,0.03,1),'sign':(0.72,0.61,0.46,1)}
mats={}
for k,c in colors.items():
 m=bpy.data.materials.new(k); m.diffuse_color=c; m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=c; p.inputs['Metallic'].default_value=0; p.inputs['Roughness'].default_value=0.85
 mats[k]=m

def box(name, lo, hi, mat):
 center=tuple((a+b)/2 for a,b in zip(lo,hi)); size=tuple(b-a for a,b in zip(lo,hi))
 bpy.ops.mesh.primitive_cube_add(size=1, location=center); o=bpy.context.object; o.name=name; o.dimensions=size
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(mats[mat])
box('foundation',(-4.4,-4.5,0),(4.4,5.4,.2),'foundation')
box('auditorium',(-3.8,-1,.2),(3.8,5,3.5),'mineral')
box('entrance',(-3.8,-3,.2),(3.8,-1,4.4),'mineral')
box('auditorium_roof',(-3.8,-1,3.5),(3.8,5,3.7),'roof')
box('entrance_roof',(-3.8,-3,4.4),(3.8,-1,4.6),'roof')
box('stepped_crown',(-1.8,-3,4.6),(1.8,-2.6,5.4),'mineral')
box('service_block',(-.8,3.5,3.7),(.8,4.6,4.3),'roof')
box('marquee',(-3.3,-4.2,2.7),(3.3,-3,2.9),'accent')
box('post_left',(-3.2,-4.15,.2),(-2.85,-3.8,2.7),'accent')
box('post_right',(2.85,-4.15,.2),(3.2,-3.8,2.7),'accent')
box('door_left',(-1.15,-3.06,.2),(-.035,-3,2.5),'door')
box('door_right',(.035,-3.06,.2),(1.15,-3,2.5),'door')
box('poster_left',(-3.05,-3.06,.8),(-1.8,-3,2.35),'poster')
box('poster_right',(1.8,-3.06,.8),(3.05,-3,2.35),'poster')
box('blank_fascia',(-1.55,-3.06,4.72),(1.55,-3,5.2),'sign')
out.parent.mkdir(parents=True,exist_ok=True)
if out.exists(): raise FileExistsError(out)
bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_yup=True,export_apply=True)
print('EXPORTED',out)
