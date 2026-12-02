"""Original, static concrete halfpipe; local staging only. Blender axes X length Y width Z up."""
from pathlib import Path
import hashlib,json,math
R=Path(__file__).resolve().parents[2]
def claim_data(d):
 if (d.get('owner'),d.get('asset_id'),d.get('token'))!=('water-tower-footbridge-continuous-structures','playground_swing_frame','a57d53c2466c45d68ec998568e33e5b5') or d.get('status') not in ('reserved','delivered','published_for_visual_review_not_engine_integrated'): raise ValueError('invalid claim')
def claim(): claim_data(json.loads((R/'ferramentas/playground_swing_frame/ownership.json').read_text()))
def main():
 claim()
 import bpy,bmesh
 from mathutils import Vector
 O=R/'output/playground-swing-frame';O.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 def material(name,color,metallic,roughness):
  m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metallic;p.inputs['Roughness'].default_value=roughness;return m
 metal=material('Painted blue-green steel',(.11,.22,.21),.65,.38);rubber=material('Dark rubber',(.035,.04,.037),0,.82);concrete=material('Concrete',(.36,.37,.35),0,.9)
 def box(name,center,size,mat):
  bpy.ops.mesh.primitive_cube_add(size=1,location=center);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
 def rod(name,a,b,r,mat):
  v=Vector(b)-Vector(a);bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=r,depth=v.length,location=(Vector(a)+Vector(b))/2);o=bpy.context.object;o.name=name;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();o.data.materials.append(mat)
 for i,x in enumerate((-2.,2.)):
  for j,y in enumerate((-.82,.82)):
   box(f'Pad_{i}_{j}',(x,y,.10),(.48,.48,.20),concrete)
   box(f'Foot_{i}_{j}',(x,y,.225),(.27,.27,.05),metal)
   rod(f'Leg_{i}_{j}',(x,y,.245),(x,0,2.61),.065,metal)
  rod(f'Tie_{i}',(x,-.48,1.24),(x,.48,1.24),.035,metal)
 rod('Top_beam',(-2.15,0,2.61),(2.15,0,2.61),.085,metal)
 for i,x in enumerate((-.83,.83)):
  box(f'Seat_{i}',(x,0,.62),(.72,.27,.07),rubber)
  for j,dx in enumerate((-.29,.29)):
   xx=x+dx
   box(f'Hanger_{i}_{j}',(xx,0,2.535),(.12,.12,.10),metal)
   rod(f'Cable_{i}_{j}',(xx,0,.65),(xx,0,2.50),.012,metal)
 for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update();uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   axis=max(range(3),key=lambda i:abs(poly.normal[i]))
   for li in poly.loop_indices:
    v=o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
 claim();bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(O/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 (O/'source-provenance.json').write_text('[]',encoding='utf8')
if __name__=='__main__':main()
