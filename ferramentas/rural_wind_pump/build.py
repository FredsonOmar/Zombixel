"""Original static rural wind pump; local Mixar/bpy procedural artwork; staging only."""
from pathlib import Path
import hashlib,json,math
R=Path(__file__).resolve().parents[2]
def claim():
 d=json.loads((R/'ferramentas/rural_wind_pump/ownership.json').read_text(encoding='utf8'))
 if d.get('owner')!='water-tower-footbridge-continuous-structures' or d.get('asset_id')!='rural_wind_pump': raise RuntimeError('ownership mismatch')
def main():
 claim()
 import bpy,bmesh
 from mathutils import Vector
 out=R/'output/rural-wind-pump';out.mkdir(parents=True,exist_ok=True);glb=out/'candidate.glb'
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
 concrete=mat('Concreto PBR',(1,1,1),source='concrete_floor_worn_001');steel=mat('Metal cinza analitico',(.29,.32,.31),.68);dark=mat('Metal escuro analitico',(.10,.12,.12),.65);blade=mat('Chapa cinza analitica',(.48,.50,.48),.62)
 def box(name,loc,size,ma):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(ma);return o
 def beam(name,a,b,width,ma):
  a,b=Vector(a),Vector(b);o=box(name,(a+b)/2,(width,width,(b-a).length),ma);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
 def leg(i,z):
  x,y=[(-1,-1),(-1,1),(1,1),(1,-1)][i];r=.95-(z-.3)*.125
  return Vector((x*r,y*r,z))
 for i in range(4):
  p=leg(i,.32);box('Sapata %d'%i,(p.x,p.y,.15),(.55,.55,.30),concrete);box('Chapa base %d'%i,(p.x,p.y,.315),(.32,.32,.03),steel);beam('Perna %d'%i,leg(i,.33),leg(i,4.72),.11,steel)
 for i in range(4):
  j=(i+1)%4
  for z in (.55,1.8,3.05,4.3):beam('Travessa %d'%i,leg(i,z),leg(j,z),.055,steel)
  for a,b in ((.55,1.8),(1.8,3.05),(3.05,4.3)):
   beam('Diagonal %d'%i,leg(i,a),leg(j,b),.045,steel)
 # Wheel plane XZ, hub axis Y, mounted in front of the top structure.
 for x in (-.33,.33):beam('Mancal apoio', (x,-.38,4.36),(x,-.38,4.82),.10,dark)
 beam('Eixo', (0,-.90,4.65),(0,.18,4.65),.13,dark)
 box('Cubo',(0,-.91,4.65),(.36,.24,.36),dark)
 for i in range(14):
  a=2*math.pi*i/14; radial=Vector((math.sin(a),0,math.cos(a))); tang=Vector((math.cos(a),0,-math.sin(a)));center=Vector((0,-.93,4.65))
  beam('Raio %02d'%i,center+radial*.12,center+radial*1.26,.045,steel)
  # Face-touch spoke on front depth plane, avoiding coincident exterior faces.
  o=box('Pa %02d'%i,center+radial*.94+Vector((0,-.045,0)),(.27,.045,.62),blade);o.rotation_euler[1]=a
 # tail is behind wheel on opposite side of the tower, mounted on longitudinal boom
 beam('Braco cauda',(0,0,4.65),(0,1.75,4.65),.10,dark)
 box('Cauda chapa',(0,1.63,4.72),(.055,1.05,.72),blade)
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
 meta={'file':glb.name,'sha256':hashlib.sha256(glb.read_bytes()).hexdigest(),'source':'ferramentas/rural_wind_pump/build.py','method':'geometria original por script local Mixar/bpy','dimensions_m_xyz_z_up':dims,'meshes':len(objs),'triangles':sum(len(o.data.polygons) for o in objs),'sources':sources,'materials':'Metal PBR analitico; concreto com mapas PBR existentes','status':'candidate only, not published, not visually approved'}
 (out/'candidate.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('META',json.dumps(meta))
if __name__=='__main__':main()
