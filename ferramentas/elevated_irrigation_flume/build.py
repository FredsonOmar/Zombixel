"""Original dry elevated open-ended U flume. Artistic, not engineering design."""
import bpy,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/elevated-irrigation-flume'
claim=ROOT/'ferramentas/elevated_irrigation_flume/ownership.json'
d=json.loads(claim.read_text(encoding='utf8'));assert d['id']=='elevated_irrigation_flume' and d['owner']=='fountain-follow-on-irrigation-flume'
name=sys.argv[sys.argv.index('--')+1];assert name in ('flume_a.glb','flume_b.glb')
assert not OUT.is_symlink() and not (OUT/name).is_symlink() and not (OUT/name).exists()
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
m=bpy.data.materials.new('Warm gray matte concrete');m.diffuse_color=(.38,.355,.315,1);m.use_nodes=True
p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.38,.355,.315,1);p.inputs['Metallic'].default_value=0;p.inputs['Roughness'].default_value=.88
if 'Specular IOR Level' in p.inputs:p.inputs['Specular IOR Level'].default_value=.24
def box(n,x0,x1,y0,y1,z0,z1):
 v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
 f=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);me.update();ob=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(ob);me.materials.append(m)
for i,x in enumerate((-1.9,0,1.9)):
 box(f'foundation_{i}',x-.275,x+.275,-.75,.75,0,.18)
 for tag,y in [('left',-.43),('right',.43)]:box(f'pier_{i}_{tag}',x-.15,x+.15,y-.13,y+.13,.18,1.28)
 box(f'crosshead_{i}',x-.23,x+.23,-.65,.65,1.28,1.5)
box('channel_floor',-2.5,2.5,-.65,.65,1.5,1.7)
box('wall_left',-2.5,2.5,-.65,-.49,1.7,2.2)
box('wall_right',-2.5,2.5,.49,.65,1.7,2.2)
bpy.ops.export_scene.gltf(filepath=str(OUT/name),export_format='GLB',export_apply=True)
assert json.loads(claim.read_text(encoding='utf8'))==d
print('CANDIDATE',OUT/name)
