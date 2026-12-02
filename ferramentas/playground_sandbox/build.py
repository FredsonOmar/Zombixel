"""Original sandbox: local static geometry, analytic mineral and sand finishes."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2]
def claim_data(d):
 if (d.get('asset_id'),d.get('owner'),d.get('token'))!=('playground_sandbox','water-tower-footbridge-continuous-structures','192bb1f2f0f94d7fa8a64e1ffc912d75') or d.get('status') not in ('reserved','published_for_visual_review_not_engine_integrated'):raise RuntimeError('ownership mismatch')
def claim():claim_data(json.loads((R/'ferramentas/playground_sandbox/ownership.json').read_text()))
def main():
 import bpy,bmesh
 claim();out=R/'output/playground-sandbox';out.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 def mat(name,c):
  m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=.9;return m
 mineral=mat('warm grey mineral',(.35,.33,.29));sand=mat('analytic natural sand',(.58,.47,.31));seat=mat('pale mineral seat',(.48,.46,.40))
 def box(name,loc,size,ma):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(ma)
 # Component graph: base supports 4 blocks, 4 walls and sand; each cap on its corner block.
 box('base',(0,0,.06),(2.8,2.8,.12),mineral)
 for x in [-1,1]:
  for y in [-1,1]:
   n=('%s %s'%('east' if x>0 else 'west','north' if y>0 else 'south'))
   box('block '+n,(x*1.25,y*1.25,.25),(.3,.3,.26),mineral)
   box('seat '+n,(x*1.25,y*1.25,.405),(.3,.3,.05),seat)
 for v in [-1,1]:
  box('wall '+('east' if v>0 else 'west'),(v*1.25,0,.25),(.3,2.2,.26),mineral)
  box('wall '+('north' if v>0 else 'south'),(0,v*1.25,.25),(2.2,.3,.26),mineral)
 box('sand',(0,0,.195),(2.2,2.2,.15),sand)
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
