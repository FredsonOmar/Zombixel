"""Original modular walled entrance, scripted geometry in metres; Mixar bpy."""
import bpy, math, json, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/environment_3d/walled_gateway/acesso_murado.glb'
OUT.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
records={a['asset_id']:a for a in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']}
used=[]
def material(name,color,metal=0,rough=.8,source=None):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*color,1); bs.inputs['Metallic'].default_value=metal; bs.inputs['Roughness'].default_value=rough
 if source:
  for suffix,role,slot,cs in [('diff','diffuse','Base Color','sRGB'),('rough','roughness','Roughness','Non-Color'),('nor_gl','normal_opengl',None,'Non-Color')]:
   p=ROOT/f'assets/residential_quality/textures/{source}/{source}_{suffix}_1k.jpg'; digest=hashlib.sha256(p.read_bytes()).hexdigest()
   assert digest==records[source]['maps'][role]['sha256'],str(p)
   used.append({'path':p.relative_to(ROOT).as_posix(),'sha256':digest,'role':role,'asset':source,'license':records[source]['license'],'asset_page':records[source]['asset_page'],'authors':records[source]['authors']})
   n=m.node_tree.nodes.new('ShaderNodeTexImage'); n.image=bpy.data.images.load(str(p),check_existing=True); n.image.colorspace_settings.name=cs
   if slot: m.node_tree.links.new(n.outputs['Color'],bs.inputs[slot])
   else:
    normal=m.node_tree.nodes.new('ShaderNodeNormalMap'); normal.inputs['Strength'].default_value=.38; m.node_tree.links.new(n.outputs['Color'],normal.inputs['Color']); m.node_tree.links.new(normal.outputs['Normal'],bs.inputs['Normal'])
 return m
brick=material('Alvenaria tijolo',(.7,.7,.7),source='brick_wall_006')
concrete=material('Concreto capeamento',(.6,.6,.6),source='concrete_floor_worn_001')
steel=material('Aco pintado grafite',(.075,.09,.085),.65,.73)
rust=material('Metal desgaste moderado',(.4,.4,.4),.55,.8,source='rust_coarse_01')
def box(name,loc,size,mat):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(mat); return o
def cylinder(name,loc,r,depth,mat):
 bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=r,depth=depth,location=loc); o=bpy.context.object; o.name=name; o.data.materials.append(mat)
 import bmesh
 bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm,faces=list(bm.faces)); bm.to_mesh(o.data); bm.free(); return o
# Assembly front faces -Y. Separate named objects are modular visual parts.
# 4m vehicular opening centered; pedestrian access right; 2m masonry modules.
for x in (-5.9,-3.9,3.9,7.8):
 box('Modulo alvenaria', (x,0,1.12),(1.88,.26,2.24),brick)
 box('Capeamento muro',(x,0,2.28),(1.91,.37,.12),concrete)
 box('Rodape concreto',(x,0,.13),(1.88,.32,.26),concrete)
# Short infill closes the interval between pedestrian pillar and next module.
box('Modulo curto alvenaria',(6.525,0,1.12),(.67,.26,2.24),brick)
box('Capa modulo curto',(6.525,0,2.28),(.67,.37,.12),concrete)
box('Rodape modulo curto',(6.525,0,.13),(.67,.32,.26),concrete)
# corner return extends backwards (+Y)
for y in (1.08,3.02):
 box('Modulo retorno canto',(8.72,y,1.12),(.26,1.88,2.24),brick)
 box('Capa retorno',(8.72,y,2.28),(.37,1.91,.12),concrete)
 box('Rodape retorno',(8.72,y,.13),(.32,1.88,.26),concrete)
for x in (-6.88,-4.9,-2.95,2.95,4.87,6.0,8.75):
 box('Pilar alvenaria',(x,0,1.24),(.38,.45,2.48),brick)
 box('Base pilar',(x,0,.16),(.46,.52,.32),concrete)
 box('Capa pilar',(x,0,2.54),(.56,.62,.14),concrete)
box('Pilar fim retorno',(8.72,4.02,1.24),(.42,.42,2.48),brick)
box('Capa fim retorno',(8.72,4.02,2.54),(.60,.60,.14),concrete)
# Gate spans -2.76 .. 2.76; two open-work leaves with real negative space.
def leaf(label,left,right):
 mid=(left+right)/2
 for x in (left,right): box(label+' montante',(x,-.015,1.18),(.075,.09,2.14),steel)
 for z in (.14,.62,1.86,2.22): box(label+' travessa',(mid,-.015,z),(right-left,.085,.07),steel)
 count=int((right-left)/.18)
 for i in range(1,count):
  x=left+(right-left)*i/count
  box(label+' grade vertical',(x,-.015,1.43),(.027,.038,1.55),steel)
 # lower solid protective sheet, set behind frame
 box(label+' chapa inferior',(mid,.025,.39),(right-left-.10,.025,.45),steel)
for left,right,label in [(-2.72,-.035,'Folha esquerda'),(.035,2.72,'Folha direita'),(5.09,5.78,'Portinhola')]: leaf(label,left,right)
for x in (-2.72,2.72,5.09):
 for z in (.35,1.91):
  cylinder('Dobradiça eixo',(x,-.085,z),.045,.22,rust)
  box('Chapa dobradiça',(x,-.075,z),(.19,.035,.09),steel)
# Closing latch, strike and handle on front
box('Fecho central',(.02,-.09,1.08),(.35,.07,.07),rust)
box('Trinco suporte',(-.12,-.10,1.08),(.07,.035,.18),steel)
box('Macaneta portinhola',(5.63,-.10,1.05),(.18,.06,.055),rust)
box('Batente portinhola',(5.82,0,1.15),(.06,.13,2.3),steel)
# World-space planar UVs retain continuous texture scale per module.
bpy.context.view_layer.update()
for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
 if o.name.startswith('Dobradiça eixo'): continue  # retain valid cylinder UVs
 uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
 for p in o.data.polygons:
  n=(o.matrix_world.to_3x3() @ p.normal).normalized()
  for i in p.loop_indices:
   v=o.matrix_world @ o.data.vertices[o.data.loops[i].vertex_index].co
   uv.data[i].uv=(v.x/2,v.y/2) if abs(n.z)>.6 else ((v.x/2,v.z/2) if abs(n.y)>.6 else (v.y/2,v.z/2))
bpy.ops.wm.save_as_mainfile(filepath=str(OUT.with_suffix('.blend')))
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=str(OUT),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
meta={'label':'Acesso murado modular','sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),'meshes':len(objects),'triangles':sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in objects),'method':'geometria original por script local Mixar/bpy','scope':'estático; sem colisão, animação ou integração','units':'metros propostos artisticamente','sources':used,'provenance_manifest':'assets/residential_quality/PROVENANCE.json'}
OUT.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('ASSET_META',json.dumps(meta,ensure_ascii=False))
