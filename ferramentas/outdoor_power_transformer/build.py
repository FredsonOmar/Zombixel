"""Original static outdoor transformer art, local staging only."""
from pathlib import Path
import hashlib,json,math
R=Path(__file__).resolve().parents[2]
def claim_data(d):
 if (d.get('owner'),d.get('asset_id'),d.get('token'))!=('water-tower-footbridge-continuous-structures','outdoor_power_transformer','2be688745e8845c4be9445e1646ac282') or d.get('status') not in ('reserved','delivered','published_for_visual_review_not_engine_integrated'): raise ValueError('invalid claim')
def claim(): claim_data(json.loads((R/'ferramentas/outdoor_power_transformer/ownership.json').read_text()))
def main():
 claim()
 import bpy,bmesh
 from mathutils import Vector
 O=R/'output/outdoor-power-transformer';O.mkdir(parents=True,exist_ok=True)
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
 def mat(name,c,metal,rough):
  m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
 green=mat('Desaturated painted steel',(.12,.18,.14),.45,.55); dark=mat('Dark steel',(.045,.055,.05),.7,.48); ceramic=mat('Off-white ceramic',(.73,.72,.65),.05,.32)
 def box(name,loc,dim,m):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);return o
 def cyl(name,a,b,r,m):
  v=Vector(b)-Vector(a);bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=r,depth=v.length,location=(Vector(a)+Vector(b))/2);o=bpy.context.object;o.name=name;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();o.data.materials.append(m);return o
 box('Plinth',(0,0,.15),(3,2.45,.3),concrete)
 for i,y in enumerate((-.7,.7)):box('Runner_%d'%i,(0,y,.39),(2.55,.18,.18),dark)
 box('Tank',(0,0,1.25),(2.35,1.5,1.54),green)
 # Two side radiator banks, fins terminate at rails; no exterior coplanar overlaps.
 for s in (-1,1):
  tag='L' if s<0 else 'R'
  for z in (.76,1.69):box('Rail_%s_%s'%(tag,z),(0,s*.81,z),(2.15,.12,.12),dark)
  for i in range(10):box('Fin_%s_%02d'%(tag,i),(-.945+i*.21,s*.995,1.225),(.085,.33,.81),green)
 # Top bases and three continuous closed turned ceramic profiles.
 profile=[(0,.09),(.035,.09),(.07,.13),(.11,.13),(.15,.08),(.19,.12),(.23,.12),(.27,.075),(.31,.115),(.35,.115),(.39,.07),(.43,.10),(.47,.10),(.51,.065),(.55,.065)]
 for i,x in enumerate((-.72,0,.72)):
  box('Bushing_plate_%d'%i,(x,0,2.055),(.35,.35,.07),dark)
  verts=[];N=24
  for z,r in profile:
   for j in range(N):
    a=2*math.pi*j/N;verts.append((x+r*math.cos(a),r*math.sin(a),2.09+z))
  faces=[]
  for k in range(len(profile)-1):
   for j in range(N):q=(j+1)%N;faces.append((k*N+j,k*N+q,(k+1)*N+q,(k+1)*N+j))
  faces.append(tuple(reversed(range(N))));faces.append(tuple((len(profile)-1)*N+j for j in range(N)))
  mesh=bpy.data.meshes.new('ceramic_profile');mesh.from_pydata(verts,[],faces);mesh.update();o=bpy.data.objects.new('Bushing_%d'%i,mesh);bpy.context.collection.objects.link(o);o.data.materials.append(ceramic)
 # Short horizontal reservoir has two real brackets meeting lid and cylinder.
 for i,x in enumerate((-.48,.48)):box('Reservoir_bracket_%d'%i,(x,.48,2.155),(.12,.16,.27),dark)
 cyl('Reservoir',(-.72,.48,2.43),(.72,.48,2.43),.25,green)
 box('Hatch',(0,-.782,1.33),(.48,.064,.45),dark)
 for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update();uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=poly.normal;axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    v=o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
 claim();bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(O/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 (O/'source-provenance.json').write_text(json.dumps(sources,indent=2),encoding='utf8')
if __name__=='__main__':main()
