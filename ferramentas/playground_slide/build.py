"""Original optional static playground slide, local Mixar staging only; Z up."""
from pathlib import Path
import json,math
R=Path(__file__).resolve().parents[2]
def claim_data(d):
 if (d.get('owner'),d.get('asset_id'),d.get('token'))!=('water-tower-footbridge-continuous-structures','playground_slide','ffd81f2196ef44768a291cfacfc4ca17') or d.get('status') not in ('reserved','delivered','published_for_visual_review_not_engine_integrated'):raise ValueError('invalid claim')
def claim():claim_data(json.loads((R/'ferramentas/playground_slide/ownership.json').read_text()))
def main():
 claim()
 import bpy,bmesh
 from mathutils import Vector
 O=R/'output/playground-slide';O.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 def material(name,color,metallic,roughness):
  m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metallic;p.inputs['Roughness'].default_value=roughness;return m
 steel=material('Blue green painted steel',(.075,.19,.18),.6,.42);slide=material('Muted slide metal',(.42,.46,.44),.68,.36);concrete=material('Concrete',(.33,.34,.31),0,.9)
 def box(name,center,size,mat):
  bpy.ops.mesh.primitive_cube_add(size=1,location=center);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
 def rod(name,a,b,r,mat):
  v=Vector(b)-Vector(a);bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=r,depth=v.length,location=(Vector(a)+Vector(b))/2);o=bpy.context.object;o.name=name;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();o.data.materials.append(mat)
 # Small raised deck, grounded upright supports and restrained guards.
 for i,x in enumerate((-1.1,-.25)):
  for j,y in enumerate((-.52,.52)):
   box(f'Pad_{i}_{j}',(x,y,.08),(.28,.28,.16),concrete)
   box(f'Post_{i}_{j}',(x,y,.88),(.10,.10,1.44),steel)
   rod(f'GuardPost_{i}_{j}',(x,y,1.56),(x,y,2.48),.035,steel)
 for j,y in enumerate((-.52,.52)):
  rod(f'GuardRail_{j}',(-1.1,y,2.45),(-.25,y,2.45),.04,steel)
 box('Deck',(-.675,0,1.58),(.95,1.14,.12),steel)
 # Rear ladder: two inclined side rails, five attached horizontal rungs.
 for j,y in enumerate((-.37,.37)):
  rod(f'LadderRail_{j}',(-1.93,y,.16),(-1.12,y,1.70),.046,steel)
  box(f'LadderPad_{j}',(-1.93,y,.08),(.26,.26,.16),concrete)
  rod(f'Handrail_{j}',(-1.70,y,1.0),(-1.05,y,2.40),.035,steel)
  rod(f'HandrailLink_{j}',(-1.05,y,2.40),(-1.10,(-.52,.52)[j],2.40),.035,steel)
  for k,x in enumerate((-1.55,-1.30)):
   zl=.16+(x+1.93)*1.54/.81;zh=1.0+(x+1.70)*1.40/.65
   rod(f'HandrailSupport_{j}_{k}',(x,y,zl),(x,y,zh),.03,steel)
 for i,t in enumerate((.16,.32,.48,.64,.80)):
  x=-1.93+.81*t;z=.16+1.54*t
  rod(f'Rung_{i}',(x,-.39,z),(x,.39,z),.035,steel)
 # Open U cross-section with thickness, swept along descending centerline.
 profile=[(-.48,0),(.48,0),(.48,.27),(.42,.27),(.42,.055),(-.42,.055),(-.42,.27),(-.48,.27)]
 path=[(-.28,1.60),(-.05,1.59),(.25,1.51),(.65,1.34),(1.05,1.12),(1.45,.89),(1.85,.66),(2.20,.46),(2.50,.31),(2.75,.23),(3.00,.20)]
 verts=[(x,y,z+h) for x,z in path for y,h in profile];n=len(profile);faces=[]
 for i in range(len(path)-1):
  for j in range(n):faces.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
 faces.extend([tuple(reversed(tuple(range(n)))),tuple((len(path)-1)*n+j for j in range(n))])
 mesh=bpy.data.meshes.new('ChuteSolid');mesh.from_pydata(verts,[],faces);mesh.update();o=bpy.data.objects.new('Chute',mesh);bpy.context.collection.objects.link(o);o.data.materials.append(slide)
 for j,y in enumerate((-.48,.48)):
  box(f'RunoutPad_{j}',(2.83,y,.08),(.35,.30,.16),concrete)
  box(f'RunoutFoot_{j}',(2.83,y,.195),(.12,.12,.07),steel)
 for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update();uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   axis=max(range(3),key=lambda i:abs(poly.normal[i]))
   for li in poly.loop_indices:
    v=o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
 claim();bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(O/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 (O/'source-provenance.json').write_text('[]',encoding='utf8')
if __name__=='__main__':main()
