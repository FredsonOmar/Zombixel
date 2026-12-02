"""Original local volleyball-court GLB. Run Mixar background with -- output.glb."""
import bpy, sys, json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
claim=json.loads((Path(__file__).parent/'ownership.json').read_text(encoding='utf8'))
if claim.get('owner') != 'fountain-follow-on-volleyball-court' or claim.get('id') != 'outdoor_volleyball_court':
 raise ValueError('incorrect ownership claim')
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
allowed=(ROOT/'output/outdoor-volleyball-court').resolve()
if out not in {(allowed/'court_a.glb').resolve(), (allowed/'court_b.glb').resolve()}:
 raise ValueError('output must be court_a.glb or court_b.glb inside owned output directory')
out.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def mat(name,color,roughness,metal=0):
 m=bpy.data.materials.new(name); m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Roughness'].default_value=roughness; p.inputs['Metallic'].default_value=metal
 return m
slab=mat('Mineral court',(.25,.31,.29),.9); paint=mat('Warm ivory markings',(.77,.75,.66),.82)
metal=mat('Coated steel',(.16,.19,.2),.55,.55); cord=mat('Net cord',(.13,.15,.14),.85); tape=mat('Net canvas tape',(.72,.72,.66),.85)
def box(name,lo,hi,material):
 x,y,z=lo; X,Y,Z=hi
 verts=[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)]
 faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(3,7,6,2),(0,4,7,3),(1,2,6,5)]
 mesh=bpy.data.meshes.new(name); mesh.from_pydata(verts,[],faces); mesh.update(); obj=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(obj); obj.data.materials.append(material)
box('slab',(-11,-6.5,0),(11,6.5,.15),slab)
# Corner-safe non-overlapping markings, all resting on the slab.
w=.05
for x,n in [(-9,'west'),(9-w,'east')]: box('paint_'+n,(x,-4.5,.15),(x+w,4.5,.154),paint)
for y,n in [(-4.5,'south'),(4.5-w,'north')]: box('paint_'+n,(-9+w,y,.15),(9-w,y+w,.154),paint)
for x,n in [(0,'center'),(-3,'attack_w'),(3,'attack_e')]: box('paint_'+n,(x-w/2,-4.5+w,.15),(x+w/2,4.5-w,.154),paint)
for side,y in [('south',-4.7),('north',4.7)]:
 box('plate_'+side,(-.2,y-.2,.15),(.2,y+.2,.19),metal)
 box('post_'+side,(-.06,y-.06,.19),(.06,y+.06,2.55),metal)
# Net lies in the X=0 plane; continuous horizontal ribbons and butt-jointed verticals.
# 45 columns by 10 rows: openings approx 0.19 by 0.09 m.
box('net_bottom',(-.018,-4.5,1.42),(.018,4.5,1.46),tape)
box('net_top',(-.018,-4.5,2.42),(.018,4.5,2.48),tape)
for j in range(1,10):
 z=1.46+j*.096
 box('net_horizontal_%02d'%j,(-.008,-4.5,z-.004),(.008,4.5,z+.004),cord)
for i in range(46):
 y=max(-4.496,min(4.496,-4.5+i*.2))
 for j in range(10):
  low=1.46 if j==0 else 1.46+j*.096+.004
  high=2.42 if j==9 else 1.46+(j+1)*.096-.004
  box('net_vertical_%02d_%02d'%(i,j),(-.008,y-.004,low),(.008,y+.004,high),cord)
# Narrow straps span from the canvas ends to post faces.
for side,a,b in [('south',-4.64,-4.5),('north',4.5,4.64)]:
 for z,n in [(1.44,'bottom'),(2.45,'top')]: box('attachment_'+side+'_'+n,(-.014,a,z-.012),(.014,b,z+.012),tape)
bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_apply=True,export_yup=True)
print('WROTE',out)
