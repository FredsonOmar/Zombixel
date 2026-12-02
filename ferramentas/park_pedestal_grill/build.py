"""Original park pedestal grill, authored in metres Z-up; static art.
Support graph: ground > concrete pad > metal footplate > pedestal > firebox floor >
three windguard walls and low front lip; side walls > two ledges > each grate bar.
Right side wall > two handle legs > handle crossbar. Components are closed boxes.
"""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2]; O=R/'output/park-pedestal-grill'
def claim_data(d):
 if (d.get('asset_id'),d.get('owner'),d.get('token'))!=('park_pedestal_grill','water-tower-footbridge-continuous-structures','222898d5291d40a79e6f0c1851815662') or d.get('status') not in ('reserved','published_for_visual_review_not_engine_integrated'): raise RuntimeError('ownership mismatch')
def claim():claim_data(json.loads((R/'ferramentas/park_pedestal_grill/ownership.json').read_text()))
def main():
 import bpy,bmesh
 claim();O.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 def mat(n,c,metal,rough):
  m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
 stone=mat('concrete',(.43,.41,.37),0,.9);steel=mat('dark painted steel',(.105,.12,.125),.75,.55);grate=mat('grate steel',(.22,.23,.22),.8,.48)
 def box(n,lo,hi,m):
  loc=tuple((a+b)/2 for a,b in zip(lo,hi));size=tuple(b-a for a,b in zip(lo,hi));assert min(size)>0
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m)
 box('pad',(-.42,-.34,0),(.42,.34,.08),stone)
 box('footplate',(-.18,-.16,.08),(.18,.16,.10),steel)
 box('pedestal',(-.075,-.075,.10),(.075,.075,.73),steel)
 box('firebox floor',(-.32,-.23,.73),(.32,.23,.75),steel)
 box('wall left',(-.32,-.23,.75),(-.30,.23,1.0),steel)
 box('wall right',(.30,-.23,.75),(.32,.23,1.0),steel)
 box('wall back',(-.30,.21,.75),(.30,.23,1.0),steel)
 box('front lip',(-.30,-.23,.75),(.30,-.21,.80),steel)
 box('ledge left',(-.30,-.21,.82),(-.26,.21,.84),steel)
 box('ledge right',(.26,-.21,.82),(.30,.21,.84),steel)
 for i in range(9):
  y=-.18+i*.045;box('grate bar %02d'%i,(-.28,y-.007,.84),(.28,y+.007,.854),grate)
 for y,n in [(-.14,'front'),(.14,'back')]:box('handle leg '+n,(.32,y-.01,.90),(.45,y+.01,.92),steel)
 box('handle crossbar',(.45,-.15,.90),(.47,.15,.92),steel)
 for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update();uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
 claim();bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(O/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 (O/'source-provenance.json').write_text('[]\n',encoding='utf8')
if __name__=='__main__':main()
