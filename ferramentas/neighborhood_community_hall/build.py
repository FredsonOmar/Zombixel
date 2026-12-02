"""Original community-hall exterior, local Mixar script, source Z-up metres."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'ferramentas/neighborhood_community_hall';OUT=ROOT/'output/neighborhood-community-hall/raw-build'
args=sys.argv[sys.argv.index('--')+1:]
if len(args)!=1 or args[0] not in ('hall_a.glb','hall_b.glb'):raise ValueError('Expected exclusive hall_a.glb or hall_b.glb target')
target=OUT/args[0]
if OUT.is_symlink() or target.is_symlink() or target.exists():raise FileExistsError(target)
if OUT.exists() and any(p.name.casefold().startswith(target.stem.casefold()+'.') for p in OUT.iterdir()):raise FileExistsError('Target stem already occupied')
claim=json.loads((SOURCE/'ownership.json').read_text(encoding='utf8'))
if (claim.get('id'),claim.get('owner'))!=('neighborhood_community_hall','fountain-follow-on-community-hall'):raise ValueError('Foreign ownership')
import bpy
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def material(name,color,rough):
    m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*color,1)
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=0
    return m
mats={n:material(n,c,r) for n,c,r in [('foundation',(.32,.33,.30),.94),('plaster',(.70,.66,.56),.91),('roof',(.40,.16,.10),.9),('door',(.22,.16,.105),.88),('door_right',(.18,.125,.08),.88),('window',(.10,.17,.20),.78)]}
def mesh(name,verts,faces,mat):
    data=bpy.data.meshes.new(name);data.from_pydata(verts,[],faces);data.update()
    obj=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(obj);data.materials.append(mats[mat])
def box(name,lo,hi,mat):
    x,y,z=lo;X,Y,Z=hi
    mesh(name,[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
box('foundation',(-3.2,-2.2,0),(3.2,2.2,.2),'foundation')
box('body',(-3,-2,.2),(3,2,3.2),'plaster')
# Six-vertex convex four-slope hip roof: solid closed underside, actual ridge.
mesh('hip_roof',[(-3.3,-2.3,3.2),(3.3,-2.3,3.2),(3.3,2.3,3.2),(-3.3,2.3,3.2),(-1,0,4.6),(1,0,4.6)],[(0,3,2,1),(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4)],'roof')
# All door/window panels are opaque solid overlays seated against real body faces.
box('door_left',(-.68,-2.045,.2),(0,-2,2.35),'door')
box('door_right',(0,-2.045,.2),(.68,-2,2.35),'door_right')
box('window_front_left',(-2.38,-2.035,1.15),(-1.22,-2,2.35),'window')
box('window_front_right',(1.22,-2.035,1.15),(2.38,-2,2.35),'window')
box('window_side_left',(-3.035,-.58,1.15),(-3,.58,2.35),'window')
box('window_side_right',(3,-.58,1.15),(3.035,.58,2.35),'window')
if target.exists() or any(p.name.casefold().startswith(target.stem.casefold()+'.') for p in OUT.iterdir()):raise FileExistsError('Target appeared during authoring')
if 'FINISHED' not in bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',export_apply=True):raise RuntimeError('Export failed')
assert json.loads((SOURCE/'ownership.json').read_text(encoding='utf8'))==claim,'Claim changed during build'
print('EXPORTED',target)
