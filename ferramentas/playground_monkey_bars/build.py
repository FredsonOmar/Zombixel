"""Original static ladder, metres Z-up. Inventory/support graph:
Ground -> four mineral pads -> four metal plates -> four vertical posts.
Each of two long rails seats across its two corresponding post tops.
Eight transverse bars terminate at the inside faces of both long rails.
Four access bars at the west end terminate on both west post inside faces.
Each component is a closed rectangular solid; contacts are flush, not overlaps.
This is visual scenery, not certified playground equipment.
"""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];O=R/'output/playground-monkey-bars'
def claim_data(d):
 if (d.get('asset_id'),d.get('owner'),d.get('token'))!=('playground_monkey_bars','water-tower-footbridge-continuous-structures','80f9442f2f4f4abdbe474fd9486ff61e') or d.get('status') not in ('reserved','published_for_visual_review_not_engine_integrated'):raise RuntimeError('ownership mismatch')
def claim():claim_data(json.loads((R/'ferramentas/playground_monkey_bars/ownership.json').read_text()))
def main():
 import bpy,bmesh
 claim();O.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 def mat(n,c,metal,rough):
  m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
 paint=mat('muted blue green painted metal',(.075,.22,.215),.35,.48);plate=mat('dark metal plate',(.17,.20,.19),.65,.52);stone=mat('light mineral pads',(.58,.57,.52),0,.90)
 def box(n,loc,size,m):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m)
 for sx,x in [('west',-1.35),('east',1.35)]:
  for sy,y in [('south',-.34),('north',.34)]:
   n=sx+' '+sy
   box('pad '+n,(x,y,.04),(.30,.30,.08),stone)
   box('plate '+n,(x,y,.10),(.18,.18,.04),plate)
   box('post '+n,(x,y,1.08),(.12,.12,1.92),paint)
 for sy,y in [('south',-.34),('north',.34)]:box('rail '+sy,(0,y,2.10),(2.82,.12,.12),paint)
 for i in range(8):box('top rung %02d'%i,(-1.12+i*.32,0,2.10),(.07,.56,.07),paint)
 for i in range(4):box('access rung %02d'%i,(-1.35,0,.48+i*.36),(.07,.56,.07),paint)
 for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update();uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
 claim();bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(O/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 (O/'source-provenance.json').write_text('[]\n',encoding='utf8')
if __name__=='__main__':main()
