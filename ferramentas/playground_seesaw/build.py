"""Original static playground seesaw, local procedural mesh authoring only."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2]
def claim_data(d):
 if (d.get('asset_id'),d.get('owner'),d.get('token'))!=('playground_seesaw','water-tower-footbridge-continuous-structures','5d4cde45a1cb43d888c90fc25914cd8b') or d.get('status') not in ('reserved','published_for_visual_review_not_engine_integrated'):raise RuntimeError('ownership mismatch')
def claim():claim_data(json.loads((R/'ferramentas/playground_seesaw/ownership.json').read_text()))
def main():
 import bpy,bmesh
 claim();out=R/'output/playground-seesaw';out.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 def mat(name,color,metal=0):
  m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=.7;return m
 frame=mat('restrained blue green painted steel',(.065,.25,.25),.5);seat=mat('muted rubber',(.20,.19,.16));concrete=mat('concrete pads',(.39,.39,.36));axlemat=mat('axle dark steel',(.12,.14,.14),.65)
 def box(name,loc,size,ma):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(ma)
 box('beam',(0,0,.78),(3.6,.24,.16),frame)
 for side in [-1,1]:
  tag='left' if side<0 else 'right'
  box(tag+' pad',(0,side*.25,.05),(.68,.30,.10),concrete)
  box(tag+' footplate',(0,side*.25,.11),(.40,.18,.02),axlemat)
  box(tag+' cheek',(0,side*.25,.46),(.30,.12,.68),frame)
  box(tag+' seat',(side*1.42,0,.89),(.48,.43,.06),seat)
  # U profiles: legs start on beam top, top rail butts their upper ends.
  for y in [-.115,.115]:box(tag+' grip leg '+('front' if y<0 else 'back'),(side*1.04,y,1.00),(.055,.055,.28),frame)
  box(tag+' grip crossbar',(side*1.04,0,1.1675),(.055,.285,.055),frame)
  box(tag+' buffer foot',(side*1.56,0,.05),(.42,.42,.10),concrete)
  box(tag+' buffer',(side*1.56,0,.32),(.16,.16,.44),seat)
 # Intended shaft laps the central beam and cheeks; end caps are outside the cheeks.
 bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=.065,depth=.80,location=(0,0,.78),rotation=(1.5707963267948966,0,0));o=bpy.context.object;o.name='cosmetic axle';bpy.ops.object.transform_apply(location=False,rotation=True,scale=True);o.data.materials.append(axlemat)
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
