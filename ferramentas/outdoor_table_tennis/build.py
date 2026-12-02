"""Original static table; metres, Z up. Inventory/support graph:
Ground -> two pads -> two uprights -> underside rails -> mineral tabletop.
Tabletop -> two posts -> upper/lower horizontal net rails -> vertical grid ribs.
Topcoat is partitioned into adjacent solid colored tiles, not exterior overlays.
Net ribs butt into rails; joints are not interpenetrating.
"""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2]
O=R/'output/outdoor-table-tennis'
def claim_data(d):
 if (d.get('asset_id'),d.get('owner'),d.get('token')) != ('outdoor_table_tennis','water-tower-footbridge-continuous-structures','f0af5908620e4ef8961f569051aea347') or d.get('status') not in ('reserved','published_for_visual_review_not_engine_integrated'): raise RuntimeError('ownership mismatch')
def claim(): claim_data(json.loads((R/'ferramentas/outdoor_table_tennis/ownership.json').read_text()))
def main():
 import bpy,bmesh
 claim(); O.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 def mat(n,c,metal=0,rough=.7):
  m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
 stone=mat('mineral body',(.38,.40,.38),0,.88);green=mat('muted blue green playing surface',(.055,.22,.22),0,.73);line=mat('warm white lines',(.78,.80,.74),0,.7);metal=mat('charcoal coated steel',(.095,.13,.14),.5,.6)
 def box(n,loc,size,m):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m)
 # Two ground pads and independent legs/under-table load-spreading rails.
 for side,x in [('left',-.94),('right',.94)]:
  box('ground pad '+side,(x,0,.025),(.48,.86,.05),stone)
  box('upright '+side,(x,0,.34),(.24,.28,.58),stone)
  box('underside rail '+side,(x,0,.645),(.28,1.22,.03),metal)
 # Mineral structural slab, then material-partitioned upper surface.
 box('mineral tabletop',(0,0,.70),(2.8,1.5,.08),stone)
 xs=[-1.4,-1.38,1.38,1.4];ys=[-.75,-.73,-.01,.01,.73,.75]
 for i in range(len(xs)-1):
  for j in range(len(ys)-1):
   x0,x1=xs[i:i+2];y0,y1=ys[j:j+2];isline=i in (0,2) or j in (0,2,4)
   box('topcoat %02d %02d'%(i,j),((x0+x1)/2,(y0+y1)/2,.742), (x1-x0,y1-y0,.004), line if isline else green)
 # Posts extend outside tabletop edges so their inside faces anchor at side.
 for side,y in [('near',-.765),('far',.765)]:
  box('net post '+side,(0,y,.826),(.04,.03,.20),metal)
 # Horizontal bars meet posts; vertical ribs butt to the bars.
 for label,z in [('bottom',.756),('top',.906)]: box('net rail '+label,(0,0,z),(.018,1.50,.012),metal)
 for i in range(19):
  y=-.72+i*.08
  box('net rib %02d'%i,(0,y,.831),(.012,.012,.138),metal)
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];bpy.context.view_layer.update()
 for o in objs:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update();uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
 claim();bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(O/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 (O/'source-provenance.json').write_text('[]\n',encoding='utf8')
if __name__=='__main__':main()
