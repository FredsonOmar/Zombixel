"""Inspect reimported wheel triangles in world space; synthetic duplicate control."""
import bpy,sys,json,math
from mathutils import Vector
from mathutils.geometry import intersect_point_tri
p=sys.argv[sys.argv.index('--')+1]
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=p);bpy.context.view_layer.update()
objs={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
def triangles(o):
 o.data.calc_loop_triangles(); return [[o.matrix_world@o.data.vertices[i].co for i in t.vertices] for t in o.data.loop_triangles]
def overlap(a,b):
 # coplanar positive overlap via projected point-in-triangle and edge intersection; report plane offsets and parallel triangle pairs
 out=[]
 for i,x in enumerate(a):
  n=(x[1]-x[0]).cross(x[2]-x[0]); n.normalize()
  for j,y in enumerate(b):
   m=(y[1]-y[0]).cross(y[2]-y[0]);m.normalize()
   if abs(n.dot(m))<.99999 or max(abs(n.dot(v-x[0])) for v in y)>1e-5:continue
   # centroid strictly interior, or vertices strictly interior (positive area)
   def interior(p,t):
    v0=t[1]-t[0];v1=t[2]-t[0];v2=p-t[0];d00=v0.dot(v0);d01=v0.dot(v1);d11=v1.dot(v1);d20=v2.dot(v0);d21=v2.dot(v1);den=d00*d11-d01*d01
    if abs(den)<1e-15:return False
    u=(d11*d20-d01*d21)/den;v=(d00*d21-d01*d20)/den
    return u>1e-6 and v>1e-6 and u+v<1-1e-6
   if interior(sum(x,Vector())/3,y) or interior(sum(y,Vector())/3,x) or any(interior(v,y) for v in x) or any(interior(v,x) for v in y):out.append([i,j])
 return out
names=[x for x in objs if x.startswith(('wheel_spoke_','wheel_rim_','wheel_blade_')) or x=='axle']
ts={n:triangles(objs[n]) for n in names}
for n in ['wheel_spoke_left_1','wheel_spoke_left_3','wheel_spoke_left_5','wheel_spoke_right_1','wheel_spoke_right_5']:
 print('VERTICES',n,[tuple(round(c,6) for c in objs[n].matrix_world@v.co) for v in objs[n].data.vertices]); print('SELF_COPLANAR',n,[(i,j) for i,j in overlap(ts[n],ts[n]) if i<j]);print('DUPLICATE_CONTROL',n,len(overlap(ts[n],ts[n])))
for i,a in enumerate(names):
 for b in names[i+1:]:
  if 'spoke' not in a and 'spoke' not in b:continue
  hits=overlap(ts[a],ts[b])
  if hits:print('COPLANAR',a,b,hits)
if '--isolate' in sys.argv:
 from pathlib import Path
 root=Path(__file__).resolve().parents[2]; code=(root/'ferramentas/rural_watermill/render.py').read_text(); code=code[:code.index("render('whole',")]
 sys.argv=[sys.argv[0],'--',p]; exec(compile(code,str(root/'ferramentas/rural_watermill/render.py'),'exec'),globals())
 OUT=root/'output/rural-watermill/joint-isolate';OUT.mkdir(exist_ok=True)
 for o in meshes:
  if o.name != 'wheel_spoke_left_3':o.hide_render=True
 for m in bpy.data.materials:
  if m.use_nodes:
   bs=m.node_tree.nodes.get('Principled BSDF')
   if bs:
    for slot in ('Normal','Base Color','Roughness','Metallic'):
     for link in list(bs.inputs[slot].links):m.node_tree.links.remove(link)
    bs.inputs['Base Color'].default_value=(.32,.19,.09,1);bs.inputs['Roughness'].default_value=.7
 for light in [o for o in bpy.context.scene.objects if o.type=='LIGHT']:light.data.use_shadow=False
 render('detail')
