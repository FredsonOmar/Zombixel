"""Original static chess furniture; metres, Z up.
Inventory/support graph: ground -> table base -> pedestal -> slab -> frame and 64 contiguous cells; ground -> each of four separate stool bases -> pedestal -> seat. Surface partitions butt without overlays. All components closed boxes; artistic dimensions only.
"""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2]; O=R/'output/outdoor-chess-table'
def claim_data(d):
 if (d.get('asset_id'),d.get('owner'),d.get('token'))!=('outdoor_chess_table','water-tower-footbridge-continuous-structures','9fdd6933eb2242f09f865967f1b443a5') or d.get('status') not in ('reserved','published_for_visual_review_not_engine_integrated'): raise RuntimeError('ownership mismatch')
def claim(): claim_data(json.loads((R/'ferramentas/outdoor_chess_table/ownership.json').read_text()))
def main():
 import bpy,bmesh
 claim(); O.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 def mat(n,c):
  m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=.88;return m
 stone=mat('warm grey mineral',(.43,.40,.35));light=mat('board light mineral',(.72,.67,.56));dark=mat('board dark mineral',(.19,.20,.19))
 def box(n,loc,size,m):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m)
 box('table base',(0,0,.04),(.58,.58,.08),stone)
 box('table pedestal',(0,0,.36),(.30,.30,.56),stone)
 box('table slab',(0,0,.68),(1.04,1.04,.08),stone)
 # Four independent frame strips and 8x8 solid squares sharing only boundaries.
 for label,x,y,sx,sy in [('north',0,.48,1.04,.08),('south',0,-.48,1.04,.08),('east',.48,0,.08,.88),('west',-.48,0,.08,.88)]:box('frame '+label,(x,y,.725),(sx,sy,.01),stone)
 for i in range(8):
  for j in range(8):box('cell %d %d'%(i,j),(-.385+i*.11,-.385+j*.11,.725),(.11,.11,.01),light if (i+j)%2==0 else dark)
 for n,x,y in [('east',.88,0),('west',-.88,0),('north',0,.88),('south',0,-.88)]:
  box('stool '+n+' base',(x,y,.035),(.38,.38,.07),stone)
  box('stool '+n+' pedestal',(x,y,.235),(.20,.20,.33),stone)
  box('stool '+n+' seat',(x,y,.42),(.42,.42,.04),stone)
 for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update();uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
 claim();bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(O/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 (O/'source-provenance.json').write_text('[]\n',encoding='utf8')
if __name__=='__main__':main()
