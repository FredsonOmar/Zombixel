import bpy, math, json, hashlib
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2]; A=R/'assets/environment_3d/pedestrian_footbridge'; A.mkdir(parents=True,exist_ok=True); O=A/'passarela_metalica.glb'
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
records={a['asset_id']:a for a in json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']}; sources=[]
def mat(name,color,metal=0,source=None):
 m=bpy.data.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=.8
 if source:
  for role,slot in [('diffuse','Base Color'),('normal_opengl',None),('roughness','Roughness')]:
   rec=records[source]['maps'][role]; path=R/rec['path']; h=hashlib.sha256(path.read_bytes()).hexdigest(); assert h==rec['sha256']; sources.append({'path':rec['path'],'sha256':h,'provider':'Poly Haven','license':'CC0-1.0'}); t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(str(path),check_existing=True)
   if role!='diffuse': t.image.colorspace_settings.name='Non-Color'
   if slot: m.node_tree.links.new(t.outputs['Color'],p.inputs[slot])
   else:
    n=m.node_tree.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value=.35; m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']); m.node_tree.links.new(n.outputs['Normal'],p.inputs['Normal'])
 return m
concrete=mat('Concreto PBR',(1,1,1),source='concrete_floor_worn_001'); metal=mat('Aco pintado grafite',(.085,.105,.102),.45); deck=mat('Piso aco',(.15,.17,.16),.55)
p=R/'assets/environment_3d/fuel_station/textures/paint_roughness.png'; sources.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'provider':'projeto','license':'original do projeto; ferramentas/fuel_station/weather_maps.py'});
for m in (metal,deck):
 t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(str(p),check_existing=True); t.image.colorspace_settings.name='Non-Color'; m.node_tree.links.new(t.outputs['Color'],m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'])
def box(name,loc,size,ma):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(ma); return o
def bar(name,a,b,width,ma):
 a,b=Vector(a),Vector(b); o=box(name,(a+b)/2,(width,width,(b-a).length),ma); o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler(); return o
# Supports underneath ends: clear span 8 m between internal faces; top at .45.
for x in (-4.35,4.35): box('Apoio concreto',(x,0,.225),(.7,2.45,.45),concrete)
# Girders bottom .45, top .75, rest on supports
for y in (-.99,.99): box('Longarina',(0,y,.60),(8.7,.18,.30),metal)
# crossbeams between girders; upper surface .75 supports plates
for i in range(17): box('Travessa',(-4+i*.5,0,.69),(.12,1.82,.12),metal)
# panels top .80, contact crossbeams and girders
for i in range(20): box('Painel piso',(-4.275+i*.45,0,.775),(.445,2.16,.05),deck)
# posts sit on outer edge, clear corridor 1.90 m; rails and diagonal braces stay outside walk
for s in (-1,1):
 y=s*1.04
 for i in range(9):
  x=-4+i
  box('Poste guarda corpo',(x,y,1.33),(.08,.08,1.10),metal)
  box('Chapa fixacao',(x,y,.82),(.17,.16,.04),metal)
 for z in (1.16,1.85): box('Corrimao' if z>1.5 else 'Travessa guarda corpo',(0,y,z),(8.2,.07,.07),metal)
 for i in range(8):
  x=-4+i; bar('Diagonal', (x,y,.88),(x+1,y,1.78),.045,metal)
# UVs after transforms, triangulate
for o in [a for a in bpy.context.scene.objects if a.type=='MESH']:
 bpy.context.view_layer.objects.active=o; mod=o.modifiers.new('Triangles','TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=mod.name); uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
 for poly in o.data.polygons:
  n=(o.matrix_world.to_3x3()@poly.normal).normalized(); axis=max(range(3),key=lambda i:abs(n[i]))
  for li in poly.loop_indices:
   v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co; uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=str(O),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
objs=[o for o in bpy.context.scene.objects if o.type=='MESH']; pts=[o.matrix_world@Vector(c) for o in objs for c in o.bound_box]; dims=[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
meta={'file':O.name,'sha256':hashlib.sha256(O.read_bytes()).hexdigest(),'source':'ferramentas/pedestrian_footbridge/build.py','method':'geometria original por script local Mixar/bpy','dimensions_m_xyz_z_up':dims,'clear_span_m':8,'nominal_clear_width_m':1.92,'deck_top_m':.8,'guard_top_m':1.885,'meshes':len(objs),'triangles':sum(len(o.data.polygons) for o in objs),'sources':list({s['path']:s for s in sources}.values()),'scope':'Sem terreno, colisao ou integracao; medidas artisticas nao certificadas'}
O.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8'); print('META',json.dumps(meta))
