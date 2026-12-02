import bpy, math, os, json, hashlib
from mathutils import Vector
from pathlib import Path
R=Path('C:/Projects/jogo godot 2'); owner=R/'ferramentas/agricultural_grain_silo/ownership.json'
def guard():
 assert json.loads(owner.read_text())['owner']=='walled_gateway_laboratory_sequence'
guard()
A=R/'assets/environment_3d/agricultural_grain_silo'; A.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def mat(name,color,metal=0,rough=.65):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough; return m
metal=mat('Galvanizado cinza',(.30,.32,.33),.72,.72); dark=mat('Ferragens',(.16,.18,.19),.55,.68); concrete=mat('Concreto PBR',(.55,.55,.53),0,.85)
# Original, restrained zinc grain baked into browser-compatible images.
# No photograph or external generator is used for these material pixels.
import random
rng=random.Random(7241); pixels=[]; rough_pixels=[]
for j in range(256):
 for i in range(256):
  grain=rng.uniform(-.017,.017); broad=.008*math.sin(i*.23)*math.sin(j*.31)
  c=.31+grain+broad; pixels.extend((c*.96,c,c*1.02,1))
  q=.78+rng.uniform(-.06,.06); rough_pixels.extend((q,q,q,1))
for name,values,slot in [('Original zinc grain',pixels,'Base Color'),('Original zinc roughness',rough_pixels,'Roughness')]:
 im=bpy.data.images.new(name,width=256,height=256); im.pixels.foreach_set(values); im.pack()
 if slot=='Roughness':im.colorspace_settings.name='Non-Color'
 node=metal.node_tree.nodes.new('ShaderNodeTexImage'); node.image=im
 metal.node_tree.links.new(node.outputs['Color'],metal.node_tree.nodes.get('Principled BSDF').inputs[slot])
tex=R/'assets/residential_quality/textures/concrete_floor_worn_001'
source_record=next(a for a in json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))['assets'] if a['asset_id']=='concrete_floor_worn_001')
sources=[]
p=concrete.node_tree.nodes.get('Principled BSDF'); nodes=concrete.node_tree.nodes; links=concrete.node_tree.links
for suffix,kind in [('diff','color'),('rough','rough'),('nor_gl','normal')]:
 f=tex/('concrete_floor_worn_001_'+suffix+'_1k.jpg'); assert f.exists(),f
 role={'diff':'diffuse','rough':'roughness','nor_gl':'normal_opengl'}[suffix]
 digest=hashlib.sha256(f.read_bytes()).hexdigest(); assert digest==source_record['maps'][role]['sha256'],str(f)
 sources.append({'path':f.relative_to(R).as_posix(),'role':role,'sha256':digest,'license':source_record['license'],'asset_page':source_record['asset_page'],'authors':source_record['authors']})
 n=nodes.new('ShaderNodeTexImage'); n.image=bpy.data.images.load(str(f),check_existing=True)
 if kind!='color': n.image.colorspace_settings.name='Non-Color'
 if kind=='color': links.new(n.outputs['Color'],p.inputs['Base Color'])
 elif kind=='rough': links.new(n.outputs['Color'],p.inputs['Roughness'])
 else:
  nm=nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=.45; links.new(n.outputs['Color'],nm.inputs['Color']); links.new(nm.outputs['Normal'],p.inputs['Normal'])
def assign(o,m): o.data.materials.append(m); return o
def cyl(name,r,d,z,m,loc=(0,0),vertices=64):
 bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=d,location=(loc[0],loc[1],z)); o=bpy.context.object; o.name=name; assign(o,m); return o
def box(name,loc,scale,m):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); assign(o,m); return o
def rod(name,a,b,r,m):
 a,b=Vector(a),Vector(b); mid=(a+b)/2; v=b-a; bpy.ops.mesh.primitive_cylinder_add(vertices=10,radius=r,depth=v.length,location=mid); o=bpy.context.object; o.name=name; o.rotation_euler=v.to_track_quat('Z','Y').to_euler(); assign(o,m)
cyl('Fundacao',2.9,.35,.175,concrete)
# Closed profile, vertical geometric corrugation repeated in Z, outward winding.
N=96; levels=120; verts=[]; faces=[]
for j in range(levels+1):
 z=.35+j*6/levels; r=2.62+.055*math.cos(2*math.pi*j/4)
 for i in range(N):
  t=2*math.pi*i/N; verts.append((r*math.cos(t),r*math.sin(t),z))
for j in range(levels):
 for i in range(N):
  k=(i+1)%N; faces.append((j*N+i,j*N+k,(j+1)*N+k,(j+1)*N+i))
faces.append(tuple(reversed(tuple(range(N))))); faces.append(tuple(levels*N+i for i in range(N)))
mesh=bpy.data.meshes.new('Chapa ondulada geometrica'); mesh.from_pydata(verts,[],faces); mesh.update(); o=bpy.data.objects.new('Corpo corrugado',mesh); bpy.context.collection.objects.link(o); assign(o,metal)
# Closed solid cone, seated slightly over body, finite cap
bpy.ops.mesh.primitive_cone_add(vertices=96,radius1=2.72,radius2=.15,depth=1.48,location=(0,0,7.07)); o=bpy.context.object; o.name='Cobertura conica'; assign(o,metal)
cyl('Tampa ventilacao',.35,.18,7.88,dark)
for z in (.43,2.35,4.35,6.28):
 cyl('Anel de junta',2.68,.024,z,metal)
 for i in range(24):
  t=2*math.pi*i/24; a=(2.671*math.cos(t),2.671*math.sin(t),z); b=(2.697*math.cos(t),2.697*math.sin(t),z)
  rod('Parafuso junta',a,b,.019,dark)
# Narrow standing seams distinguish the roof panels without fake wear bands.
for i in range(12):
 t=2*math.pi*i/12
 rod('Junta radial cobertura',(.20*math.cos(t),.20*math.sin(t),7.79),(2.70*math.cos(t),2.70*math.sin(t),6.35),.012,dark)
# access panel oriented on negative Y
hatch_before=set(bpy.context.scene.objects)
box('Portinhola fechada',(0,-2.686,1.18),(.72,.10,.88),dark)
box('Painel portinhola',(0,-2.75,1.18),(.61,.045,.77),metal)
for x in (-.26,.26): rod('Dobradiça',(x,-2.79,.93),(x,-2.79,1.02),.028,dark)
box('Fecho',(.19,-2.80,1.18),(.08,.05,.16),dark)
# Rotate the complete hatch assembly around the silo, away from the ladder.
from mathutils import Matrix
turn=Matrix.Rotation(.44,4,'Z')
for part in set(bpy.context.scene.objects)-hatch_before:
 part.matrix_world=turn @ part.matrix_world
# Ladder to upper platform in front of silo; radial brackets join corrugated surface
for x in (-.34,.34):
 rod('Montante escada',(x,-3.02,.38),(x,-3.02,5.95),.036,dark)
 for z in (1,2.8,4.6,5.4): rod('Apoio escada',(x,-3.02,z),(x,-2.48,z),.025,dark)
for j in range(17):
 z=.55+j*.30; rod('Degrau',(-.34,-3.02,z),(.34,-3.02,z),.025,metal)
# platform contiguous with shell and ladder
box('Plataforma',(0,-2.96,5.45),(1.35,.90,.10),dark)
for x in (-.52,.52):
 rod('Suporte diagonal plataforma',(x,-2.48,4.95),(x,-3.30,5.40),.035,dark)
 rod('Ligacao plataforma corpo',(x,-2.48,5.40),(x,-3.30,5.40),.035,dark)
box('Acesso superior fechado',(0,-2.63,5.95),(.63,.18,.65),dark)
box('Painel acesso superior',(0,-2.736,5.95),(.53,.035,.54),metal)
for x in (-.64,.64):
 rod('Guarda corpo montante',(x,-3.35,5.5),(x,-3.35,6.4),.025,dark)
 rod('Guarda corpo lateral',(x,-3.35,6.4),(x,-2.62,6.4),.025,dark)
rod('Guarda corpo frontal',(-.64,-3.35,6.4),(.64,-3.35,6.4),.025,dark)
# UV projection per object, triangulate before export; smooth only corrugated cylinder sides kept flat for accuracy
for o in list(bpy.context.scene.objects):
 if o.type!='MESH': continue
 bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
 bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.uv.smart_project(island_margin=.01); bpy.ops.object.mode_set(mode='OBJECT')
 for mod in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=mod.name)
# save editable source and export exact asset
guard(); bpy.ops.wm.save_as_mainfile(filepath=str(A/'silo_agricola.blend'))
guard(); bpy.ops.export_scene.gltf(filepath=str(A/'silo_agricola.glb'),export_format='GLB',export_tangents=True)
# Mixar exporter produced opposite tangent handedness for this triangulated asset;
# audit_glb.py measured every corner before this targeted correction.
import struct
f=A/'silo_agricola.glb'; data=bytearray(f.read_bytes()); jl=struct.unpack_from('<I',data,12)[0]; g=json.loads(data[20:20+jl]); start=20+jl+8
seen=set()
for m in g['meshes']:
 for primitive in m['primitives']:
  idx=primitive['attributes']['TANGENT']
  if idx in seen: continue
  seen.add(idx); ac=g['accessors'][idx]; view=g['bufferViews'][ac['bufferView']]; assert ac['componentType']==5126 and ac['type']=='VEC4'; stride=view.get('byteStride',16); off=start+view.get('byteOffset',0)+ac.get('byteOffset',0)
  for j in range(ac['count']):
   p=off+j*stride+12; w=struct.unpack_from('<f',data,p)[0]; assert abs(w)==1; struct.pack_into('<f',data,p,-w)
guard(); f.write_bytes(data)
meta={'asset_id':'agricultural_grain_silo','file':'silo_agricola.glb','sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'meshes':len(g['meshes']),'triangles':sum(g['accessors'][p['indices']]['count']//3 for m in g['meshes'] for p in m['primitives']),'method':'Geometria autoral local por script Mixar/bpy','unit':'metros artísticos','sources':sources,'authored_textures':['Original zinc grain 256x256','Original zinc roughness 256x256'],'visual_approval':'pending','engine_import':'not tested'}
(A/'silo_agricola.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('SILO_BUILD_OK')
