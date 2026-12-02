"""Original static goal; metres, source Z-up. Inventory/support graph:
Ground -> two runners -> two posts -> crossbar; rear crossmember butts runners;
left/right diagonal braces seat against the corresponding post and runner.
All eight pieces are closed solids; no net or gameplay certification.
"""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2]; O=R/'output/outdoor-football-goal'
def claim_data(d):
 if (d.get('asset_id'),d.get('owner'),d.get('token'))!=('outdoor_football_goal','water-tower-footbridge-continuous-structures','a7d4fd7d9c804c5ebf685eb3a267120f') or d.get('status') not in ('reserved','published_for_visual_review_not_engine_integrated'): raise RuntimeError('ownership mismatch')
def claim(): claim_data(json.loads((R/'ferramentas/outdoor_football_goal/ownership.json').read_text()))
def main():
 import bpy,bmesh
 claim(); O.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
 m=bpy.data.materials.new('off-white painted metal');m.diffuse_color=(.77,.76,.70,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.77,.76,.70,1);p.inputs['Metallic'].default_value=.35;p.inputs['Roughness'].default_value=.48
 def box(n,loc,size):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m)
 for side,x in [('left',-1.46),('right',1.46)]:
  box('runner '+side,(x,.46,.04),(.08,1,.08));box('post '+side,(x,0,1),(.08,.08,1.84))
  # Extruded trapezoid with vertical and horizontal end cuts; the full end faces meet post/runner.
  yz=[(.04,1.4),(.04,1.52),(.85,.08),(.75,.08)]
  vs=[(x+dx,y,z) for dx in (-.03,.03) for y,z in yz]
  faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
  mesh=bpy.data.meshes.new('brace '+side);mesh.from_pydata(vs,[],faces);mesh.update();o=bpy.data.objects.new('brace '+side,mesh);bpy.context.collection.objects.link(o);o.data.materials.append(m)
 box('crossbar',(0,0,1.96),(3,.08,.08));box('rear crossmember',(0,.92,.04),(2.84,.08,.08))
 for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update();uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
 claim();bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(O/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 (O/'source-provenance.json').write_text('[]\n',encoding='utf8')
if __name__=='__main__':main()
