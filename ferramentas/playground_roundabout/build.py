"""Original static roundabout, local analytical material and geometry authoring.
Inventory/support graph: base->pedestal->deck; deck->hub, four seat legs,
four pairs of grip legs; each seat rests on its own leg; each grip bar rests
on its own two legs. Butt joints only. Dimensions in metres, Z up in authoring.
"""
from pathlib import Path
import json, math
R=Path(__file__).resolve().parents[2]
def claim_data(d):
 if (d.get('asset_id'),d.get('owner'),d.get('token'))!=('playground_roundabout','water-tower-footbridge-continuous-structures','fa7cccde2fbe4f66b6cc74bce20e13d1') or d.get('status') not in ('reserved','published_for_visual_review_not_engine_integrated'): raise RuntimeError('ownership mismatch')
def claim(): claim_data(json.loads((R/'ferramentas/playground_roundabout/ownership.json').read_text()))
def main():
 import bpy,bmesh
 claim(); out=R/'output/playground-roundabout';out.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 def mat(n,c,metal=0,rough=.75):
  m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
 frame=mat('sober blue green painted steel',(.075,.23,.23),.45);deck=mat('muted rubber deck',(.22,.25,.23),.05,.92);seat=mat('muted warm grey seats',(.43,.40,.34),.1);base=mat('muted concrete base',(.36,.36,.33),0,.95)
 def box(n,loc,size,m):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m)
 def cyl(n,r,depth,z,m):
  bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=r,depth=depth,location=(0,0,z));o=bpy.context.object;o.name=n;o.data.materials.append(m)
 cyl('base',.34,.10,.05,base);cyl('pedestal',.16,.23,.215,frame);cyl('deck',1.10,.10,.38,deck);cyl('hub',.11,.08,.47,frame)
 for label,ang in [('east',0),('north',math.pi/2),('west',math.pi),('south',3*math.pi/2)]:
  ca,sa=round(math.cos(ang)),round(math.sin(ang))
  def rb(n,r,t,z,radial,tangent,height,m):
   x=r*ca-t*sa;y=r*sa+t*ca
   box(n+' '+label,(x,y,z),(radial if ca else tangent,tangent if ca else radial,height),m)
  rb('seat leg',.72,0,.515,.13,.13,.17,frame)
  rb('seat',.72,0,.62,.34,.30,.04,seat)
  for name,r in [('inner',.40),('outer',.96)]:rb('grip leg '+name,r,.25,.655,.04,.04,.45,frame)
  rb('grip bar',.68,.25,.90,.60,.04,.04,frame)
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];bpy.context.view_layer.update()
 for o in objs:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update();uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
 claim();bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(out/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 (out/'source-provenance.json').write_text(json.dumps([],indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
