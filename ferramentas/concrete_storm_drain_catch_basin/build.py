"""Original local static catch basin; metres, Z up. Staging only."""
import bpy, json, sys
from pathlib import Path
ROOT=Path('C:/Projects/jogo godot 2')
OUT=ROOT/'output/concrete-storm-drain-catch-basin'
claim=ROOT/'ferramentas/concrete_storm_drain_catch_basin/ownership.json'
d=json.loads(claim.read_text(encoding='utf8'))
assert d['id']=='concrete_storm_drain_catch_basin' and d['owner']=='fountain-follow-on-storm-drain'
assert not OUT.is_symlink() and OUT.resolve().parent==(ROOT/'output').resolve()
name=sys.argv[sys.argv.index('--')+1]
assert name in ('drain_a.glb','drain_b.glb')
target=OUT/name
assert not target.is_symlink() and target.resolve().parent==OUT.resolve()
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def material(name,color,metal):
 m=bpy.data.materials.new(name);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=.88
 return m
concrete=material('Mineral cinza',(.31,.32,.30),0)
steel=material('Metal escuro',(.09,.105,.11),.65)
def box(name,center,size,mat):
 bpy.ops.mesh.primitive_cube_add(size=1,location=center);o=bpy.context.object;o.name=name;o.dimensions=size
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
box('slab',(0,0,.06),(1.8,1.2,.12),concrete)
for s in (-1,1):
 tag='L' if s<0 else 'R'
 box('wall_'+tag,(s*.825,0,.46),(.15,1.2,.68),concrete)
 box('ledge_'+tag,(s*.70,0,.675),(.10,.9,.05),concrete)
 box('frame_'+tag,(s*.70,0,.73),(.10,.9,.06),steel)
for s in (-1,1):
 tag='B' if s<0 else 'F'
 box('wall_'+tag,(0,s*.525,.46),(1.5,.15,.68),concrete)
 box('ledge_'+tag,(0,s*.40,.675),(1.3,.10,.05),concrete)
 box('frame_'+tag,(0,s*.40,.73),(1.3,.10,.06),steel)
for i in range(7):box('bar_%02d'%i,(0,-.30+i*.10,.78),(1.5,.035,.04),steel)
assert json.loads(claim.read_text(encoding='utf8'))==d
bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',export_animations=False)
print('EXPORTED',target)
