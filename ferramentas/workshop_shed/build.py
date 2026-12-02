"""Original workshop exterior; local scripted Mixar/bpy authoring, metres."""
import bpy, math, json, hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/environment_3d/workshop_shed/galpao_oficina.glb'
OUT.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
for m in list(bpy.data.materials): bpy.data.materials.remove(m)
used=[]
source_manifest=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))
source_records={entry['asset_id']:entry for entry in source_manifest['assets']}
def mat(name,color,metal=0,rough=.8,source=None):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*color,1); bs.inputs['Metallic'].default_value=metal; bs.inputs['Roughness'].default_value=rough
 if source:
  for suffix,slot,cs in [('diff','Base Color','sRGB'),('rough','Roughness','Non-Color'),('nor_gl',None,'Non-Color')]:
   p=ROOT/f'assets/residential_quality/textures/{source}/{source}_{suffix}_1k.jpg'; used.append(p)
   role={'diff':'diffuse','rough':'roughness','nor_gl':'normal_opengl'}[suffix]
   if hashlib.sha256(p.read_bytes()).hexdigest()!=source_records[source]['maps'][role]['sha256']:
    raise ValueError('Material source differs from recorded provenance: '+str(p))
   tex=m.node_tree.nodes.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(str(p),check_existing=True); tex.image.colorspace_settings.name=cs
   if slot: m.node_tree.links.new(tex.outputs['Color'],bs.inputs[slot])
   else:
    n=m.node_tree.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value=.55; m.node_tree.links.new(tex.outputs['Color'],n.inputs['Color']); m.node_tree.links.new(n.outputs['Normal'],bs.inputs['Normal'])
 return m
brick=mat('Alvenaria tijolo envelhecido',(0.7,.7,.7),source='brick_wall_006')
concrete=mat('Concreto sujo',(.65,.65,.65),source='concrete_floor_worn_001')

trim=mat('Aco estrutural escuro',(.105,.12,.12),.55,.76)
roof=mat('Cobertura metal cinza',(.18,.21,.21),.65,.76)
shutter=mat('Portoes galvanizados',(.25,.28,.27),.65,.65)
glass=mat('Vidro industrial fosco',(.13,.20,.21),.12,.34)
def box(name,loc,size,material,rot=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=size; o.rotation_euler[1]=rot; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(material); return o
# Front at y=-6, model 18 x 12 m
box('Fundacao',(0,0,.16),(18.2,12.2,.32),concrete)
box('Parede fundos',(0,5.88,2.12),(18,.24,3.92),brick)
for x in (-8.88,8.88): box('Parede lateral',(x,0,2.12),(.24,11.6,3.92),brick)
# facade piers with real apertures behind shutter surfaces
for left,right in [(-9,-7.8),(-3.3,-2.65),(1.85,4.83),(6.07,9)]:
 box('Pilar fachada',((left+right)/2,-5.88,1.76),(right-left,.24,2.88),brick)
box('Verga fachada',(0,-5.88,3.64),(18,.24,.88),brick)
for x in (-5.55,-.4):
 box('Portao de enrolar',(x,-5.99,1.76),(4.50,.10,2.88),shutter)
 for z in [0.4+i*.16 for i in range(18)]: box('Friso horizontal portao',(x,-6.06,z),(4.4,.035,.025),trim)
 for dx in (-2.28,2.28): box('Guia portao',(x+dx,-6.06,1.76),(.12,.15,2.88),trim)
box('Parede acima da porta',(5.45,-5.88,2.935),(1.24,.24,.53),brick)
box('Porta pessoal',(5.45,-6.04,1.495),(1.24,.12,2.35),trim)
box('Degrau acesso',(5.45,-6.42,.16),(1.66,.95,.32),concrete)
box('Vidro porta',(5.45,-6.115,1.8),(.72,.03,.62),glass)
box('Puxador',(5.84,-6.14,1.15),(.05,.06,.25),shutter)
box('Marquise acesso',(5.45,-6.4,2.55),(1.8,.95,.12),roof)
# 3 roof sawteeth each 6m wide, upward to right
for i in range(3):
 x=-9+i*6
 # slab z goes from 4.12 to 5.45; actual slope in X
 ang=-math.atan2(1.33,6); length=math.hypot(6,1.33)
 box('Plano serrilhado telhado',(x+3,0,4.785),(length,12.25,.16),roof,ang)
 # End walls fill triangular roof profiles; no exposed empty interior.
 for yy in (-5.87,5.87):
  verts=[(x,yy-.12,4.08),(x+6,yy-.12,4.08),(x+6,yy-.12,5.41),(x,yy+.12,4.08),(x+6,yy+.12,4.08),(x+6,yy+.12,5.41)]
  faces=[tuple(reversed(face)) for face in [(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)]]
  mesh=bpy.data.meshes.new('Fechamento'); mesh.from_pydata(verts,[],faces); mesh.update(); ob=bpy.data.objects.new('Fechamento triangular',mesh); bpy.context.collection.objects.link(ob); ob.data.materials.append(brick)
 # glazed clerestory with mullions instead of an opaque backing
 for yy in [v for v in range(-6,7,2)]: box('Montante lanternim',(x+5.93,yy,4.76),(.14,.10,1.35),trim)
 for zz in (4.15,5.37): box('Travessa lanternim',(x+5.93,0,zz),(.14,12,.10),trim)
 for y in range(-5,6,2):
  box('Vidro lanternim',(x+5.92,y,4.76),(.05,1.8,1.02),glass)
 # seam ribs on roof plane
 for y in [v*.75-5.625 for v in range(16)]: box('Junta cobertura',(x+3,y,4.88),(length,.035,.045),shutter,ang)
 # drainage edge
 box('Calha',(x+.08,0,4.16),(.22,12.5,.18),trim)
for x in (-8.92,-2.92,3.08):
 box('Tubo descida',(x,-6.27,2.12),(.13,.13,4.08),trim)
 box('Ligacao calha',(x,-6.14,4.13),(.13,.27,.13),trim)
for y in (-3,2.8):
 # The curb penetrates the sloping deck; its bottom is not suspended above it.
 box('Base exaustor',(0,y,4.88),(.9,.8,.36),trim)
 box('Chamine',(0,y,5.38),(.56,.5,.65),shutter)
 box('Chapeu exaustor',(0,y,5.73),(.8,.72,.12),roof)
# rear windows and divided panes
for x in (-5.5,0,5.5):
 box('Janela fundos',(x,6.02,2.7),(2.4,.08,1.0),glass)
 for d in (-.8,0,.8): box('Montante janela',(x+d,6.08,2.7),(.045,.07,1.03),trim)
 box('Peitoril',(x,6.1,2.17),(2.55,.3,.1),concrete)
# Bake world-metre UVs, preserving brick scale across small piers and broad walls.
for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
 uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
 tile=2.0 if o.active_material in (brick,concrete) else 1.5
 for polygon in o.data.polygons:
  normal=(o.matrix_world.to_3x3() @ polygon.normal).normalized()
  for loop_index in polygon.loop_indices:
   point=o.matrix_world @ o.data.vertices[o.data.loops[loop_index].vertex_index].co
   if abs(normal.z)>.6: value=(point.x/tile,point.y/tile)
   elif abs(normal.y)>.6: value=(point.x/tile,point.z/tile)
   else: value=(point.y/tile,point.z/tile)
   uv.data[loop_index].uv=value
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=str(OUT),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
tri=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in bpy.context.scene.objects if o.type=='MESH')
meta={'label':'Galpão de oficina industrial','sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),'meshes':len([o for o in bpy.context.scene.objects if o.type=='MESH']),'triangles':tri,'method':'geometria original por script local Mixar/bpy','scope':'exterior visual sem interior, colisão ou integração','dimensions_note':'dimensões artísticas propostas em metros','sources':[{'path':str(p.relative_to(ROOT)).replace('\\','/'),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'license':'CC0-1.0 Poly Haven; ver assets/residential_quality/PROVENANCE.json'} for p in sorted(set(used))]}
OUT.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('WORKSHOP_META',json.dumps(meta,ensure_ascii=False))
