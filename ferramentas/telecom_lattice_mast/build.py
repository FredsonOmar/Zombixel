"""Original cosmetic telecom tower; import-safe Mixar script; metres, Z up."""
from pathlib import Path
import json, hashlib, math
R=Path(__file__).resolve().parents[2]
def claim():
 d=json.loads((R/'ferramentas/telecom_lattice_mast/ownership.json').read_text(encoding='utf8'))
 if d.get('owner')!='water-tower-footbridge-continuous-structures' or d.get('asset_id')!='telecom_lattice_mast': raise RuntimeError('ownership mismatch')
def main():
 claim()
 import bpy,bmesh
 from mathutils import Vector
 out=R/'assets/environment_3d/telecom_lattice_mast';out.mkdir(parents=True,exist_ok=True); glb=out/'mastro_telecom.glb'
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 records={x['asset_id']:x for x in json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']};sources=[]
 def mat(name,color,metal=0,source=None):
  m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=.72
  if source:
   for role,slot in [('diffuse','Base Color'),('normal_opengl',None),('roughness','Roughness')]:
    r=records[source]['maps'][role];path=R/r['path'];h=hashlib.sha256(path.read_bytes()).hexdigest()
    if h!=r['sha256']:raise ValueError('PBR source hash mismatch')
    sources.append({'path':r['path'],'sha256':h,'role':role,'provider':'Poly Haven','license':'CC0-1.0'})
    t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(path),check_existing=True)
    if role!='diffuse':t.image.colorspace_settings.name='Non-Color'
    if slot:m.node_tree.links.new(t.outputs['Color'],p.inputs[slot])
    else:
     n=m.node_tree.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.3;m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']);m.node_tree.links.new(n.outputs['Normal'],p.inputs['Normal'])
  return m
 concrete=mat('Concreto PBR',(1,1,1),source='concrete_floor_worn_001');steel=mat('Aco galvanizado analitico',(.27,.30,.29),.68);dark=mat('Cabo preto analitico',(.035,.04,.04),.05);panel=mat('Painel antena pintado analitico',(.59,.61,.58),.15)
 def box(name,loc,size,ma):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(ma);return o
 def beam(name,a,b,width,ma):
  a,b=Vector(a),Vector(b);o=box(name,(a+b)/2,(width,width,(b-a).length),ma);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
 def leg(i,z):
  angle=2*math.pi*i/3+math.pi/2;r=1.35-(z-.34)*.065
  return Vector((r*math.cos(angle),r*math.sin(angle),z))
 for i in range(3):
  p=leg(i,.34);box('Sapata %d'%i,(p.x,p.y,.15),(.80,.80,.30),concrete);box('Chapa %d'%i,(p.x,p.y,.32),(.46,.46,.04),steel);beam('Montante %d'%i,leg(i,.34),leg(i,10.3),.16,steel)
 for i in range(3):
  j=(i+1)%3
  for z in (.65,2.55,4.45,6.35,8.25,10.15):beam('Travessa %d'%i,leg(i,z),leg(j,z),.075,steel)
  for a,b in zip((.65,2.55,4.45,6.35,8.25),(2.55,4.45,6.35,8.25,10.15)):
   beam('Diagonal A %d'%i,leg(i,a),leg(j,b),.065,steel);beam('Diagonal B %d'%i,leg(j,a),leg(i,b),.065,steel)
 for i in range(3):
  p=leg(i,9.0);rad=Vector((p.x,p.y,0)).normalized();tangent=Vector((-rad.y,rad.x,0));center=p+rad*.52
  o=box('Painel antena %d'%i,(center.x,center.y,9.15),(.52,.14,1.62),panel);o.rotation_euler.z=math.atan2(tangent.y,tangent.x)
  for z in (8.6,9.7):beam('Suporte painel %d'%i,leg(i,z),Vector((center.x,center.y,z)),.075,steel)
  beam('Cabo cosmetico %d'%i,leg(i,.5)+rad*.11,leg(i,8.55)+rad*.11,.028,dark)
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];bpy.context.view_layer.update()
 for o in objs:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update()
  uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
 bpy.ops.object.select_all(action='SELECT');claim();bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 pts=[o.matrix_world@Vector(v.co) for o in objs for v in o.data.vertices];dims=[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
 meta={'file':glb.name,'sha256':hashlib.sha256(glb.read_bytes()).hexdigest(),'source':'ferramentas/telecom_lattice_mast/build.py','method':'geometria original por script local Mixar/bpy','dimensions_m_xyz_z_up':dims,'meshes':len(objs),'triangles':sum(len(o.data.polygons) for o in objs),'sources':sources,'materials':'Metal e pintura PBR analiticos, nao scans; concreto com mapas PBR existentes','scope':'exterior cosmetico, sem funcionalidade, colisao, certificacao ou integracao; dimensoes artisticas'}
 glb.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('META',json.dumps(meta))
if __name__=='__main__':main()
