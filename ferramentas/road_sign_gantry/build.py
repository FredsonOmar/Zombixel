"""Original decorative road-sign gantry, locally authored; staging only."""
from pathlib import Path
import json,hashlib,math
R=Path(__file__).resolve().parents[2]
def claim_data(d):
 if (d.get('owner'),d.get('asset_id'),d.get('token'))!=('water-tower-footbridge-continuous-structures','road_sign_gantry','4700428827994faa9cd4de76817a0fa0') or d.get('status') not in ('reserved','delivered','published_for_visual_review_not_engine_integrated'):raise ValueError('invalid claim')
def claim():claim_data(json.loads((R/'ferramentas/road_sign_gantry/ownership.json').read_text()))
def main():
 claim()
 import bpy,bmesh
 from mathutils import Vector
 O=R/'output/road-sign-gantry';O.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 def material(name,color,metal,rough):
  m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
 steel=material('Galvanized steel',(.42,.46,.47),.72,.46);paint=material('Green edges',(.025,.21,.10),.1,.55);concrete=material('Concrete',(.43,.42,.39),0,.88)
 mats=[];sources=[]
 for name in ('town','industry'):
  path=O/(name+'.png');m=material('Printed '+name,(1,1,1),0,.7);node=m.node_tree.nodes.new('ShaderNodeTexImage');node.image=bpy.data.images.load(str(path),check_existing=True);m.node_tree.links.new(node.outputs['Color'],m.node_tree.nodes.get('Principled BSDF').inputs['Base Color']);mats.append(m);sources.append({'path':path.relative_to(R).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'role':'original locally authored sign artwork'})
 def box(name,loc,size,mat):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat);return o
 def beam(name,a,b,width):
  a,b=Vector(a),Vector(b);v=b-a;o=box(name,(a+b)*.5,(width,width,v.length),steel);o.rotation_euler=v.to_track_quat('Z','Y').to_euler();return o
 for i,x in enumerate((-3.7,3.7)):
  box('Pad'+str(i),(x,0,.12),(1.05,1.05,.24),concrete)
  box('Footplate'+str(i),(x,0,.27),(.65,.65,.06),steel)
  box('Post'+str(i),(x,0,2.33),(.24,.24,4.06),steel)
 # Two parallel open triangular webs with spaced cross ties.
 for j,y in enumerate((-.24,.24)):
  for k,z in enumerate((4.36,4.98)):beam('Chord%d_%d'%(j,k),(-3.82,y,z),(3.82,y,z),.13)
  for k in range(12):
   a=-3.72+k*.62;b=a+.62
   beam('Web%d_%02d'%(j,k),(a,y,4.36 if k%2==0 else 4.98),(b,y,4.98 if k%2==0 else 4.36),.065)
 for k in range(7):
  x=-3.72+k*1.24
  for z in (4.36,4.98):beam('Cross%d_%s'%(k,z),(x,-.24,z),(x,.24,z),.07)
 # Two separately supported printed panels. Brackets reach back to truss front chord.
 for i,x in enumerate((-1.78,1.78)):
  for j,dx in enumerate((-.95,.95)):
   box('Bracket%d_%d'%(i,j),(x+dx,-.32,4.35),(.10,.34,.10),steel)
   box('PanelHanger%d_%d'%(i,j),(x+dx,-.48,4.22),(.10,.10,.36),steel)
  o=box('Panel%d'%i,(x,-.56,3.87),(3.35,.08,.90),paint);o.data.materials.append(mats[i])
  for p in o.data.polygons:
   if p.normal.y<-.9:p.material_index=1
 for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update();uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=poly.normal;axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    v=o.data.vertices[o.data.loops[li].vertex_index].co
    if o.name.startswith('Panel') and not o.name.startswith('PanelHanger') and poly.material_index==1: uv.data[li].uv=(v.x/3.35+.5,v.z/.90+.5)
    else:uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
 claim();bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(O/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 (O/'source-provenance.json').write_text(json.dumps(sources,indent=2),encoding='utf8')
if __name__=='__main__':main()
