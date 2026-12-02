"""Locally authored static canal sluice, staging only."""
from pathlib import Path
import hashlib,json,math
R=Path(__file__).resolve().parents[2]
def claim_data(d):
 if (d.get('owner'),d.get('asset_id'),d.get('token'))!=('water-tower-footbridge-continuous-structures','concrete_canal_sluice','e9278cde83a548b2945709cbbf611c44') or d.get('status') not in ('reserved','delivered','published_for_visual_review_not_engine_integrated'):raise ValueError('invalid claim')
def claim():claim_data(json.loads((R/'ferramentas/concrete_canal_sluice/ownership.json').read_text()))
def main():
 claim()
 import bpy,bmesh
 from mathutils import Vector
 O=R/'output/concrete-canal-sluice';O.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 records={x['asset_id']:x for x in json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']};sources=[]
 concrete=bpy.data.materials.new('Worn concrete');concrete.use_nodes=True;p=concrete.node_tree.nodes.get('Principled BSDF');p.inputs['Roughness'].default_value=.82
 for role in ('diffuse','normal_opengl','roughness'):
  r=records['concrete_floor_worn_001']['maps'][role];path=R/r['path'];h=hashlib.sha256(path.read_bytes()).hexdigest()
  if h!=r['sha256']:raise ValueError('source changed')
  sources.append(dict(path=r['path'],sha256=h,role=role,provider='Poly Haven',license='CC0-1.0',note='worn concrete approximation'))
  t=concrete.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(path),check_existing=True)
  if role!='diffuse':t.image.colorspace_settings.name='Non-Color'
  if role=='normal_opengl':
   n=concrete.node_tree.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.22;concrete.node_tree.links.new(t.outputs['Color'],n.inputs['Color']);concrete.node_tree.links.new(n.outputs['Normal'],p.inputs['Normal'])
  else:concrete.node_tree.links.new(t.outputs['Color'],p.inputs['Base Color' if role=='diffuse' else 'Roughness'])
 metal=bpy.data.materials.new('Deep green painted steel');metal.use_nodes=True;p=metal.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.055,.15,.10,1);p.inputs['Metallic'].default_value=.68;p.inputs['Roughness'].default_value=.48
 dark=bpy.data.materials.new('Dark steel');dark.use_nodes=True;p=dark.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.055,.065,.06,1);p.inputs['Metallic'].default_value=.8;p.inputs['Roughness'].default_value=.42
 def box(name,loc,dim,mat):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat);return o
 def cylinder(name,a,b,r,mat,vertices=16):
  mid=(Vector(a)+Vector(b))/2;v=Vector(b)-Vector(a);bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=v.length,location=mid);o=bpy.context.object;o.name=name;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();o.data.materials.append(mat);return o
 # X is length, Y is channel width, Z up. Bed/walls butt, not coplanar overlaps.
 box('Bed',(0,0,.15),(5,2.4,.3),concrete)
 for s,label in [(-1,'Left'),(1,'Right')]:
  box('Wall_'+label,(0,s*1.05,.85),(5,.3,1.1),concrete)
  box('Cap_'+label,(0,s*1.05,1.47),(5,.36,.14),concrete)
  box('Frame_post_'+label,(0,s*1.05,2.16),(.20,.20,1.24),metal)
  box('Gate_guide_'+label,(0,s*.86,1.91),(.18,.18,.74),dark)
 box('Crosshead',(0,0,2.86),(.20,2.30,.16),metal)
 box('Gate',(0,0,1.78),(.12,1.54,.80),metal)
 # Static spindle contacts gate top and crosshead. Wheel rim is a real closed torus.
 cylinder('Screw',(0,0,2.18),(0,0,3.18),.045,dark)
 cylinder('Wheel_hub',(0,0,3.13),(0,0,3.23),.09,dark)
 bpy.ops.mesh.primitive_torus_add(major_segments=32,minor_segments=8,location=(0,0,3.18),major_radius=.34,minor_radius=.028);bpy.context.object.name='Wheel_rim';bpy.context.object.data.materials.append(metal)
 for i in range(4):
  a=math.pi*i/2;cylinder('Wheel_spoke_%d'%i,(0,0,3.18),(.34*math.cos(a),.34*math.sin(a),3.18),.022,metal,12)
 cylinder('Handle',(.34,0,3.18),(.34,0,3.35),.035,dark,12)
 for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update();uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=poly.normal;axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    v=o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
 claim();bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(O/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 (O/'source-provenance.json').write_text(json.dumps(sources,indent=2),encoding='utf8')
if __name__=='__main__':main()
