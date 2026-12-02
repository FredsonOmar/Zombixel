"""Original exterior, authored locally using Mixar/bpy; art scale in metres."""
import bpy, math, json, hashlib
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2]; O=R/'assets/environment_3d/fuel_station/fuel_station.glb'; O.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
records={a['asset_id']:a for a in json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']}; sources=[]
def material(name,c,rough=.8,metal=0,source=None):
 m=bpy.data.materials.new(name); m.diffuse_color=(*c,1); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; b=n.get('Principled BSDF'); b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
 if source:
  for role,slot,cs in [('diffuse','Base Color','sRGB'),('normal_opengl',None,'Non-Color'),('roughness','Roughness','Non-Color')]:
   rec=records[source]['maps'][role]; p=R/rec['path']; h=hashlib.sha256(p.read_bytes()).hexdigest(); assert h==rec['sha256'],str(p); sources.append({'path':rec['path'],'sha256':h,'license':'CC0-1.0 Poly Haven'})
   tex=n.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(str(p),check_existing=True); tex.image.colorspace_settings.name=cs
   if slot: l.new(tex.outputs['Color'],b.inputs[slot])
   else:
    nm=n.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=.5; l.new(tex.outputs['Color'],nm.inputs['Color']); l.new(nm.outputs['Normal'],b.inputs['Normal'])
 return m
concrete=material('Concreto gasto',(1,1,1),source='concrete_floor_worn_001'); plaster=material('Reboco',(1,1,1),source='white_plaster_02'); pale=material('Esmalte cinza claro',(.52,.55,.52)); dark=material('Metal escuro',(.075,.085,.083),.7,.4); red=material('Faixa oxidada vermelha',(.25,.075,.05)); glass=material('Vidro fosco',(.08,.14,.15),.32,.2); rubber=material('Borracha',(.025,.03,.029),.85); yellow=material('Protecao amarela gasta',(.40,.27,.055))
for m,stem in ((pale,'paint_pale'),(red,'paint_red'),(yellow,'paint_yellow')):
 for filename,slot,space in ((stem+'_albedo.png','Base Color','sRGB'),('paint_roughness.png','Roughness','Non-Color')):
  p=O.parent/'textures'/filename
  tex=m.node_tree.nodes.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(str(p),check_existing=True); tex.image.colorspace_settings.name=space
  m.node_tree.links.new(tex.outputs['Color'],m.node_tree.nodes.get('Principled BSDF').inputs[slot])
  sources.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'license':'Original project-authored; recipe ferramentas/fuel_station/weather_maps.py'})
def box(name,loc,size,mat,bevel=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(mat)
 if bevel:
  # Leave a real central strip: opposite bevels meeting at half-thickness
  # create nanometre slivers whose UVs collapse when exported as FLOAT.
  mod=o.modifiers.new('Cantos','BEVEL'); mod.width=min(bevel,min(size)*.4); mod.segments=3; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier=mod.name)
 return o
def tube(name,pts,r,mat):
 cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.resolution_u=12; cu.bevel_depth=r; cu.bevel_resolution=3; sp=cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts)-1)
 for p,co in zip(sp.bezier_points,pts): p.co=co; p.handle_left_type='AUTO'; p.handle_right_type='AUTO'
 ob=bpy.data.objects.new(name,cu); bpy.context.collection.objects.link(ob); ob.data.materials.append(mat); bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active=ob; bpy.ops.object.convert(target='MESH')
box('Pavimento',(0,0,-.13),(22,16,.26),concrete)
for x in (-8,-4,0,4,8): box('Junta piso',(x,0,.003),(.025,16,.008),dark)
for y in (-4,0,4): box('Junta piso',(0,y,.004),(22,.025,.008),dark)
box('Canal drenagem',(0,-6.9,.012),(17,.3,.025),dark)
for x in [i*.3-8.4 for i in range(57)]: box('Grelha',(x,-6.9,.03),(.055,.28,.025),pale)
# canopy deliberately broad with rounded perimeter
box('Marquise estrutura',(0,-1.3,5.05),(17,8.1,.55),pale,.25)
box('Faixa frontal',(0,-5.36,5.08),(16.5,.045,.20),red,.02)
box('Beiral inferior',(0,-1.3,4.77),(16.6,7.75,.06),dark,.12)
for x in (-6.6,6.6):
 for y in (-3.65,1):
  box('Coluna',(x,y,2.42),(.42,.42,4.8),pale,.045); box('Sapata',(x,y,.15),(.8,.8,.3),concrete,.06)
# Two islands each two pumps
for x in (-3.6,3.6):
 box('Ilha',(x,-1.5,.17),(2.2,5.3,.34),concrete,.16)
 for y in (-2.8,-.2):
  box('Bomba pedestal',(x,y,1.03),(.9,.65,1.45),pale,.08)
  box('Cabeca bomba',(x,y,1.82),(1.04,.72,.42),pale,.07)
  for side in (-1,1):
   box('Painel sem inscricao',(x,y+side*.369,1.83),(.68,.025,.21),glass,.015)
  box('Painel lateral',(x-.46,y,1.22),(.035,.46,.46),dark,.01)
  tube('Mangueira curva',[(x+.46,y,1.48),(x+.76,y,1.20),(x+.82,y,.55),(x+.57,y,.48),(x+.49,y,1.16)],.045,rubber)
  box('Bico apoiado',(x+.51,y,1.28),(.13,.17,.31),dark,.025)
  tube('Alca exterior bico',[(x+.57,y-.08,1.39),(x+.70,y-.08,1.34),(x+.69,y-.08,1.18),(x+.57,y-.08,1.15)],.018,dark)
  tube('Saida curva bico',[(x+.51,y,1.42),(x+.54,y,1.55),(x+.48,y,1.63),(x+.44,y,1.63)],.026,pale)
 for y in (-4.35,1.35):
  for dx in (-.68,.68):
   bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=.085,depth=.85,location=(x+dx,y,.54)); bpy.context.object.name='Defensa'; bpy.context.object.data.materials.append(yellow)
# compact closed technical booth behind islands
box('Quiosque fechado',(0,5.1,1.7),(4.6,3.6,3.4),plaster,.035)
box('Cobertura quiosque',(0,5.1,3.46),(4.95,3.95,.18),dark,.06)
box('Porta servico',(-1.2,3.27,1.18),(1,.07,2.22),dark,.02)
box('Puxador',(-.85,3.21,1.15),(.05,.06,.25),pale,.01)
box('Janela de servico',(.8,3.26,1.9),(1.65,.08,.85),glass,.02)
for x in (-.06,.8,1.66): box('Moldura janela',(x,3.19,1.9),(.06,.08,.95),dark)
for z in (1.43,2.37): box('Moldura janela',(.8,3.19,z),(1.78,.08,.06),dark)
box('Caixa eletrica lateral',(2.34,5,1.5),(.12,.85,1.1),pale,.03)
# Triangulate before UV generation so every surface has a defined tangent basis.
# Smart Project collapses narrow bevel islands on thin panels at its default
# area threshold; project each planar triangle on its dominant world axis instead.
for o in [a for a in bpy.context.scene.objects if a.type=='MESH']:
 bpy.context.view_layer.objects.active=o
 tri=o.modifiers.new('Export triangles','TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=tri.name)
 uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap'); tile=3 if o.active_material==concrete else 1
 if o.name.startswith('Mangueira curva'):
  bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(island_margin=.02); bpy.ops.object.mode_set(mode='OBJECT'); continue
 for poly in o.data.polygons:
  n=(o.matrix_world.to_3x3()@poly.normal).normalized()
  axis=max(range(3),key=lambda i:abs(n[i]))
  for li in poly.loop_indices:
   p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co
   uv.data[li].uv=((p.x/tile,p.y/tile) if axis==2 else ((p.x/tile,p.z/tile) if axis==1 else (p.y/tile,p.z/tile)))
bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=str(O),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
objs=[o for o in bpy.context.scene.objects if o.type=='MESH']; pts=[o.matrix_world@Vector(c) for o in objs for c in o.bound_box]; dims=[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
meta={'label':'Posto de combustível abandonado','sha256':hashlib.sha256(O.read_bytes()).hexdigest(),'meshes':len(objs),'triangles':sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in objs),'dimensions':{'x_m':dims[0],'y_m':dims[1],'z_m':dims[2],'coordinate_system':'Mixar Z-up; artistic'},'sources':list({s['path']:s for s in sources}.values()),'method':'geometria original por script local Mixar/bpy','scope':'exterior apenas; sem colisao ou integracao'}
O.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8'); print('META',json.dumps(meta,ensure_ascii=False))
