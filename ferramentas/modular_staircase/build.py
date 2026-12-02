"""Original U stair assembly, scripted locally in Mixar; artistic units in metres."""
import bpy, math, json, hashlib
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2]; O=R/'assets/environment_3d/modular_staircase/escadaria_modular.glb'; O.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
records=json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']; rec=next(x for x in records if x['asset_id']=='concrete_floor_worn_001'); sources=[]
con=bpy.data.materials.new('Concreto PBR'); con.use_nodes=True; bs=con.node_tree.nodes.get('Principled BSDF')
for suffix,role,slot,cs in [('diff','diffuse','Base Color','sRGB'),('rough','roughness','Roughness','Non-Color'),('nor_gl','normal_opengl',None,'Non-Color')]:
 p=R/f'assets/residential_quality/textures/concrete_floor_worn_001/concrete_floor_worn_001_{suffix}_1k.jpg'; h=hashlib.sha256(p.read_bytes()).hexdigest(); assert h==rec['maps'][role]['sha256']; sources.append({'path':p.relative_to(R).as_posix(),'sha256':h,'license':'CC0-1.0 Poly Haven'}); t=con.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(str(p),check_existing=True); t.image.colorspace_settings.name=cs
 if slot: con.node_tree.links.new(t.outputs['Color'],bs.inputs[slot])
 else:
  n=con.node_tree.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value=.45; con.node_tree.links.new(t.outputs['Color'],n.inputs['Color']); con.node_tree.links.new(n.outputs['Normal'],bs.inputs['Normal'])
metal=bpy.data.materials.new('Aço pintado grafite'); metal.diffuse_color=(.09,.11,.11,1); metal.use_nodes=True; s=metal.node_tree.nodes.get('Principled BSDF'); s.inputs['Base Color'].default_value=(.09,.11,.11,1); s.inputs['Metallic'].default_value=.65; s.inputs['Roughness'].default_value=.55

def box(name,loc,dim,mat):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=dim; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(mat); return o

def beam(name,a,b,width,mat):
 a,b=Vector(a),Vector(b); d=b-a; o=box(name,(a+b)/2,(width,width,d.length),mat); o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); return o
# Two opposite 8-riser flights. Each thin tread spans 1.2 m, with stringers underneath.
for flight,x in [('inferior',-.72),('superior',.72)]:
 for i in range(8):
  y=.16+i*.32 if flight=='inferior' else 2.40-i*.32
  z=.20*(i+1) if flight=='inferior' else 1.6+.20*(i+1)
  box('Piso_'+flight+'_%02d'%i,(x,y,z-.07),(1.20,.32,.14),con)
 for dx in (-.49,.49):
  if flight=='inferior': a=(x+dx,0,-.08); b=(x+dx,2.56,1.52)
  else: a=(x+dx,2.56,1.52); b=(x+dx,0,3.12)
  beam('Viga_'+flight,a,b,.16,con)
 # side rail posts on side edges; each is seated on its respective tread
 for dx in (-.57,.57):
  for i in (0,2,4,6,7):
   y=.16+i*.32 if flight=='inferior' else 2.40-i*.32
   z=.20*(i+1) if flight=='inferior' else 1.6+.20*(i+1)
   beam('Poste_'+flight,(x+dx,y,z-.025),(x+dx,y,z+.98),.055,metal)
  if flight=='inferior': a=(x+dx,.16,1.18); b=(x+dx,2.40,2.58)
  else: a=(x+dx,2.40,2.78); b=(x+dx,.16,4.18)
  beam('Corrimão_'+flight,a,b,.065,metal)
  for h in (.32,.64):
   aa=(a[0],a[1],a[2]-.98+h); bb=(b[0],b[1],b[2]-.98+h); beam('Travessa_'+flight,aa,bb,.035,metal)
# Landing at back, slab supported by four columns; sides and rear protected.
box('Patamar',(0,3.16,1.49),(2.64,1.20,.22),con)
for x in (-1.20,1.20):
 for y in (2.65,3.66): box('Pilar_apoio',(x,y,.72),(.18,.18,1.44),con)
# guards around exposed outer sides and rear; front remains open to flights
for x in (-1.29,1.29):
 for y in (2.60,3.17,3.70): beam('Poste_patamar',(x,y,1.57),(x,y,2.58),.055,metal)
 for z in (1.92,2.24,2.58): beam('Guarda_lateral',(x,2.60,z),(x,3.70,z),.055 if z==2.58 else .035,metal)
beam('Conexao_corrimao_inferior',(-1.29,2.40,2.58),(-1.29,2.60,2.58),.065,metal)
beam('Conexao_corrimao_superior',(1.29,2.40,2.78),(1.29,2.60,2.58),.065,metal)
beam('Conexao_corrimao_central',(-.15,2.40,2.58),(.15,2.40,2.78),.065,metal)
for x in (-.65,0,.65): beam('Poste_fundos',(x,3.70,1.57),(x,3.70,2.58),.055,metal)
for z in (1.92,2.24,2.58): beam('Guarda_fundos',(-1.29,3.70,z),(1.29,3.70,z),.055 if z==2.58 else .035,metal)
for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
 uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
 for poly in o.data.polygons:
  n=(o.matrix_world.to_3x3() @ poly.normal).normalized()
  for li in poly.loop_indices:
   p=o.matrix_world @ o.data.vertices[o.data.loops[li].vertex_index].co
   uv.data[li].uv=(p.x,p.y) if abs(n.z)>.6 else (p.x,p.z) if abs(n.y)>.6 else (p.y,p.z)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=str(O),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']; tri=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes)
pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]; dims=[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
meta={'label':'Escadaria modular em U','sha256':hashlib.sha256(O.read_bytes()).hexdigest(),'meshes':len(meshes),'triangles':tri,'dimensions_m_xyz':dims,'method':'geometria original por script local Mixar/bpy','sources':sources,'dimensions_note':'proposta artística, não certificada','rise_m':.2,'tread_m':.32,'flights':2,'steps_per_flight':8,'landing_z_m':1.6}
O.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8'); print('STAIR_META',json.dumps(meta,ensure_ascii=False))
