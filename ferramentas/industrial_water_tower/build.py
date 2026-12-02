"""Build original industrial water tower using Mixar/bpy; dimensions in metres."""
import bpy, math, json, hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/environment_3d/industrial_water_tower/torre_agua.glb'
OUT.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
records={x['asset_id']:x for x in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))['assets']}
used=[]
def material(name,color,metal=0,rough=.7,source=None):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*color,1); bs.inputs['Metallic'].default_value=metal; bs.inputs['Roughness'].default_value=rough
 if source:
  for suf,role,slot,cs in [('diff','diffuse','Base Color','sRGB'),('rough','roughness','Roughness','Non-Color'),('nor_gl','normal_opengl',None,'Non-Color')]:
   r=records[source]['maps'][role]; p=ROOT/r['path']; digest=hashlib.sha256(p.read_bytes()).hexdigest()
   if digest!=r['sha256']: raise ValueError('source hash mismatch '+str(p))
   im=bpy.data.images.load(str(p),check_existing=True); im.colorspace_settings.name=cs
   if not im.has_data: im.reload()
   tex=m.node_tree.nodes.new('ShaderNodeTexImage'); tex.image=im
   if slot: m.node_tree.links.new(tex.outputs['Color'],bs.inputs[slot])
   else:
    n=m.node_tree.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value=.45; m.node_tree.links.new(tex.outputs['Color'],n.inputs['Color']); m.node_tree.links.new(n.outputs['Normal'],bs.inputs['Normal'])
   used.append({'path':r['path'],'sha256':digest,'role':role,'license':'CC0-1.0 Poly Haven'})
 return m
concrete=material('Concreto PBR',(.5,.5,.5),source='concrete_floor_worn_001')
steel=material('Aco estrutural pintado',(.105,.135,.135),.65,.66)
tank=material('Chapa pintada cinza',(.26,.31,.30),.55,.64)
edge=material('Aco de borda',(.15,.18,.17),.7,.62)
rust=material('Ferrugem PBR',(.3,.2,.15),.35,.8,source='rust_coarse_01')
def box(name,loc,size,mat):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat);return o
def cyl(name,loc,r,depth,mat,verts=32,r2=None):
 if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=depth,location=loc)
 else: bpy.ops.mesh.primitive_cone_add(vertices=verts,radius1=r,radius2=r2,depth=depth,location=loc)
 o=bpy.context.object;o.name=name;o.data.materials.append(mat);return o
def beam(name,a,b,width,mat):
 a,b=Vector(a),Vector(b);o=box(name,(a+b)/2,(width,width,(b-a).length),mat);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
def rod(name,a,b,r,mat,verts=12):
 a,b=Vector(a),Vector(b);o=cyl(name,(a+b)/2,r,(b-a).length,mat,verts);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
# Four footings and splayed legs; two tiers of crossed bracing.
for x in (-1,1):
 for y in (-1,1):
  box('Sapata concreta',(x*2.45,y*2.45,.25),(1.15,1.15,.5),concrete)
  box('Placa de ancoragem',(x*2.45,y*2.45,.53),(.65,.65,.08),edge)
  beam('Pilar principal',(x*2.45,y*2.45,.56),(x*1.95,y*1.95,7.9),.26,steel)
for axis in (0,1):
 for side in (-1,1):
  def point(t,z):
   w=2.45-(z-.56)*.5/7.34
   return (side*w,t*w,z) if axis==0 else (t*w,side*w,z)
  for lo,hi in [(1.0,4.3),(4.3,7.6)]:
   beam('Contraventamento',point(-1,lo),point(1,hi),.115,steel);beam('Contraventamento',point(1,lo),point(-1,hi),.115,steel)
  beam('Travessa estrutural',point(-1,4.3),point(1,4.3),.16,steel)
# Platform square with ladder opening in front and rails on all remaining edges.
box('Plataforma principal',(0,0,7.72),(5.6,5.6,.20),edge)
for x in (-2.72,2.72):
 box('Guarda rodape',(x,0,7.90),(.1,5.45,.25),steel)
 for y in (-2.6,0,2.6): rod('Montante guarda corpo',(x,y,7.82),(x,y,8.95),.045,steel)
 for z in (8.4,8.95): rod('Corrimao',(x,-2.6,z),(x,2.6,z),.045,steel)
for y in (-2.72,2.72):
 for x in (-2.6,-1.3,0,1.3,2.6):
  if y<0 and abs(x)<.7: continue
  rod('Montante guarda corpo',(x,y,7.82),(x,y,8.95),.045,steel)
 for z in (8.4,8.95):
  if y<0:
   for a,b in [(-2.6,-.48),(.48,2.6)]: rod('Corrimao acesso',(a,y,z),(b,y,z),.045,steel)
  else: rod('Corrimao',( -2.6,y,z),(2.6,y,z),.045,steel)
# Reservoir, lower and upper rim, shallow conical roof.
cyl('Reservatorio cilindrico',(0,0,10.1),2.2,4.5,tank,64)
for z in (7.88,9.2,10.65,12.3): cyl('Faixa e junta reservatorio',(0,0,z),2.235,.085,edge,64)
cyl('Cobertura conica baixa',(0,0,12.48),2.28,.36,tank,64,r2=.15)
cyl('Tampa de inspecao',(.55,.2,12.66),.30,.12,edge,32)
# External ladder rails and rungs meet platform opening; handholds extend above platform.
for x in (-.42,.42):
 rod('Longarina escada',(x,-2.91,.055),(x,-2.91,8.95),.055,steel)
 rod('Apoio escada inferior',(x,-2.91,1.0),(x,-2.4,1.0),.045,steel)
 rod('Apoio escada superior',(x,-2.91,7.5),(x,-2.68,7.5),.045,steel)
for i in range(27): rod('Degrau escada',(-.42,-2.91,.2+i*.29),(.42,-2.91,.2+i*.29),.032,edge)
# Cosmetic outlet pipe descends beside one leg and bends to side.
rod('Tubo de saida',(1.2,.4,7.9),(1.2,.4,1.05),.16,edge,24)
rod('Tubo horizontal',(1.2,.4,1.05),(2.5,.4,1.05),.16,edge,24)
for z in (1.3,4.0,7.5): cyl('Flange tubo',(1.2,.4,z),.24,.08,rust,24)
# Apply transforms so exported normals and tangents are well-defined, retain primitive UVs.
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
for o in meshes:
 bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.select_set(False)
 if not o.data.uv_layers: raise RuntimeError('missing UV '+o.name)
 # n-gon cylinder caps must be triangulated before glTF tangent calculation.
 import bmesh
 bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm,faces=list(bm.faces)); bm.to_mesh(o.data); bm.free(); o.data.update()
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=str(OUT),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
tri=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes)
bpy.context.view_layer.update()
points=[o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
size=[round(max(p[i] for p in points)-min(p[i] for p in points),4) for i in range(3)]
meta={'dimensions_xyz_m':size,'label':'Torre de agua industrial','method':'geometria original por script local Mixar/bpy','scope':'exterior visual; sem colisao, interior ou integracao; medidas artisticas sem certificacao estrutural','sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),'meshes':len(meshes),'triangles':tri,'sources':used}
OUT.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('WATER_TOWER_META',json.dumps(meta))
