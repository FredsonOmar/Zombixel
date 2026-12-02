"""Original wash bay, staging only. Run with Mixar --python build.py -- destination.glb."""
from pathlib import Path
import json,sys,math
ROOT=Path(__file__).resolve().parents[2]
def main():
 import bpy
 from mathutils import Vector
 claim=json.loads((ROOT/'ferramentas/open_vehicle_wash_bay/ownership.json').read_text(encoding='utf8'))
 assert claim['owner']=='hospital-corridors-doors-court-continuous-sequence' and claim['asset_id']=='open_vehicle_wash_bay' and claim['status'] in ('reserved','delivered')
 dest=Path(sys.argv[sys.argv.index('--')+1]).resolve(); assert (ROOT/'output/open-vehicle-wash-bay').resolve() in dest.parents and dest.suffix=='.glb'; dest.parent.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
 def mat(name,c,rough=.8,metal=0):
  m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;return m
 concrete=mat('Mineral concrete',(.37,.39,.37)); coping=mat('Coping concrete',(.49,.50,.46)); steel=mat('Painted steel',(.115,.17,.17),.55,.65); grate=mat('Drain steel',(.18,.20,.19),.6,.75); rubber=mat('Black rubber',(.035,.045,.04),.85)
 def box(n,p,d,m):
  bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.name=n;o.dimensions=d;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);return o
 def bar(n,a,b,r,m):
  a,b=Vector(a),Vector(b);delta=b-a;bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=r,depth=delta.length,location=(a+b)/2);o=bpy.context.object;o.name=n;o.rotation_euler=delta.to_track_quat('Z','Y').to_euler();bpy.ops.object.transform_apply(location=False,rotation=True,scale=True);o.data.materials.append(m);return o
 # Lane runs Y, drain continuous centrally; both slabs slope down to channel.
 for side in (-1,1):
  inner=side*.25;outer=side*2.75
  verts=[(inner,-4,-.35),(outer,-4,-.35),(outer,4,-.35),(inner,4,-.35),(inner,-4,.02),(outer,-4,.14),(outer,4,.14),(inner,4,.02)]
  faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
  if side < 0: faces=[tuple(reversed(face)) for face in faces]
  me=bpy.data.meshes.new('Sloped slab mesh');me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new('Sloped slab '+str(side),me);bpy.context.collection.objects.link(o);o.data.materials.append(concrete)
  box('Splash wall '+str(side),(side*2.62,0,.62),(.25,7.4,1.0),concrete)
  box('Coping '+str(side),(side*2.62,0,1.16),(.40,7.52,.12),coping)
  box('Upright foot '+str(side),(side*2.62,0,1.27),(.29,.34,.10),steel)
  box('Upright '+str(side),(side*2.62,0,2.44),(.16,.16,2.3),steel)
 box('Channel recessed bottom',(0,0,-.26),(.50,8,.18),concrete)
 # Grate rails are separate solids; gaps remain genuinely open to recessed bottom.
 for x in (-.235,.235):box('Drain longitudinal rail',(x,0,.005),(.04,7.7,.07),grate)
 for i in range(61):box('Drain transverse bar %02d'%i,(0,-3.78+i*.126,.005),(.43,.048,.07),grate)
 box('Crosshead',(0,0,3.57),(5.4,.18,.18),steel)
 box('Fixed hose boom',(0,-.68,3.55),(.16,1.40,.16),steel)
 # Hanger and draped hose as joined-up cylindrical segments, static cosmetic only.
 bar('Hanger',(0,-1.30,3.50),(0,-1.30,3.23),.035,steel)
 points=[(0,-1.30,3.23),(.10,-1.31,3.15),(.24,-1.31,3.02),(.37,-1.31,2.80),(.43,-1.31,2.52),(.42,-1.31,2.25),(.37,-1.31,2.03),(.27,-1.31,1.87),(.12,-1.31,1.78),(-.03,-1.31,1.82),(-.13,-1.31,1.97),(-.14,-1.31,2.13)]
 for i,(a,b) in enumerate(zip(points,points[1:])):bar('Hose %02d'%i,a,b,.045,rubber)
 for o in [x for x in bpy.context.scene.objects if x.type=='MESH']:
  bpy.context.view_layer.objects.active=o;mod=o.modifiers.new('Triangulate','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=mod.name)
  uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co
    uv.data[li].uv=(p.x,p.y) if axis==2 else ((p.x,p.z) if axis==1 else (p.y,p.z))
 bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(dest),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 print('STAGING_EXPORT',dest,flush=True)
if __name__=='__main__':main()
