"""Original neighborhood garage exterior, local scripted Mixar/bpy authoring."""
import bpy, json, hashlib, math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2]
claim=json.loads((R/'ferramentas/neighborhood_garage_row/ownership.json').read_text())
assert claim['owner']=='fuel-station-reception-wayfinding-garage-sequence' and claim['token']=='b42d00b2a4a74860b7e771ec4612ddfc'
O=R/'assets/environment_3d/neighborhood_garage_row/garagens_bairro.glb'; O.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
records={a['asset_id']:a for a in json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']}; sources=[]
def mat(name,c,rough=.8,metal=0,source=None):
 m=bpy.data.materials.new(name); m.diffuse_color=(*c,1); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; b=n.get('Principled BSDF'); b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
 if source:
  for role,slot,cs in [('diffuse','Base Color','sRGB'),('normal_opengl',None,'Non-Color'),('roughness','Roughness','Non-Color')]:
   rec=records[source]['maps'][role]; p=R/rec['path']; h=hashlib.sha256(p.read_bytes()).hexdigest(); assert h==rec['sha256'],str(p); sources.append({'path':rec['path'],'sha256':h,'license':'CC0-1.0 Poly Haven','source':records[source]['asset_page']})
   tex=n.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(str(p),check_existing=True); tex.image.colorspace_settings.name=cs
   if slot: l.new(tex.outputs['Color'],b.inputs[slot])
   else:
    nm=n.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=.35; l.new(tex.outputs['Color'],nm.inputs['Color']); l.new(nm.outputs['Normal'],b.inputs['Normal'])
 return m
plaster=mat('Reboco mineral',(1,1,1),source='white_plaster_02'); concrete=mat('Concreto',(1,1,1),source='concrete_floor_worn_001'); door=mat('Esmalte verde cinza',(.24,.29,.25),.66,.35); trim=mat('Metal zincado',(.22,.23,.21),.6,.65); dark=mat('Juntas',(.045,.052,.045),.86); roof=mat('Cobertura metal',(.19,.2,.19),.7,.6)
def box(name,loc,size,material):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(material); return o
box('Base', (0,0,.09),(10.9,6.8,.18),concrete)
# back wall and side walls do not overlap each other
box('Parede fundo',(0,3.15,1.65),(10.6,.3,2.94),plaster)
for x in (-5.15,5.15): box('Parede lateral',(x,-.1,1.65),(.3,6.2,2.94),plaster)
# front load bearing columns and lintel; openings remain open behind closed doors
for x in (-4.83,-1.63,1.63,4.83): box('Pilastra',(x,-3,1.395),(.34,.40,2.43),plaster)
box('Verga',(0,-3,2.89),(10.0,.4,.56),plaster)
for i,x in enumerate((-3.25,0,3.25),1):
 box(f'Portao_{i}',(x,-2.83,1.40),(2.85,.12,2.40),door)
 box(f'Soleira_{i}',(x,-3.12,.20),(2.85,.44,.04),concrete)
 for z in (.46,.94,1.42,1.90,2.38): box(f'Junta_{i}',(x,-2.902,z),(2.82,.025,.024),dark)
 for dx in (-1.27,1.27):
  box(f'Tira_{i}',(x+dx,-2.90,1.40),(.048,.02,2.29),trim)
  for z in (.46,.94,1.42,1.90,2.38): box(f'Ferragem_{i}',(x+dx,-2.916,z),(.12,.012,.075),trim)
 box(f'Puxador_{i}',(x+.85,-2.9125,.93),(.22,.045,.045),trim)
# Low roof slopes down toward the rear gutter. Close the tapered space with
# actual wall meshes; shifting a slab alone leaves a gap above the shell.
pitch=.025
def roof_height(y, upper=False):
 return 3.31-math.tan(pitch)*y+(.09 if upper else -.09)/math.cos(pitch)
def infill(name,x0,x1,y0,y1,bottom):
 assert min(roof_height(y0),roof_height(y1))>bottom
 verts=[(x0,y0,bottom),(x1,y0,bottom),(x1,y1,bottom),(x0,y1,bottom),
        (x0,y0,roof_height(y0)),(x1,y0,roof_height(y0)),
        (x1,y1,roof_height(y1)),(x0,y1,roof_height(y1))]
 faces=[(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
 obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj);mesh.materials.append(plaster)
infill('Fechamento frontal',-5,5,-3.2,-2.8,3.17)
infill('Fechamento fundo',-5.3,5.3,3,3.3,3.12)
infill('Fechamento lateral esquerdo',-5.3,-5,-3.2,3,3.12)
infill('Fechamento lateral direito',5,5.3,-3.2,3,3.12)
slab=box('Cobertura inclinada',(0,0,3.31),(10.95,6.75,.18),roof);slab.rotation_euler.x=-pitch
box('Rufo frontal',(0,-3.38,roof_height(-3.38,True)-.06),(11,.07,.2),trim)
# An open trough rather than a floating solid bar. Downspout meets its base.
box('Calha base',(0,3.435,3.1575),(10.98,.27,.025),trim)
for y in (3.315,3.555): box('Calha borda',(0,y,3.25),(10.98,.03,.16),trim)
for x in (-5.48,5.48): box('Calha tampa',(x,3.435,3.25),(.02,.21,.16),trim)
box('Descida',(5.22,3.435,1.6825),(.13,.13,2.925),trim)
for z in (.55,1.6,2.65): box('Suporte descida',(5.22,3.3675,z),(.18,.135,.055),trim)
for y in (-2.25,-.75,.75,2.25): box('Costura cobertura',(0,y,roof_height(y,True)+.015),(10.87,.035,.03),trim)
for o in [a for a in bpy.context.scene.objects if a.type=='MESH']:
 bpy.context.view_layer.objects.active=o; tri=o.modifiers.new('tri','TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=tri.name)
 uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
 for poly in o.data.polygons:
  n=(o.matrix_world.to_3x3()@poly.normal).normalized(); axis=max(range(3),key=lambda i:abs(n[i]))
  for li in poly.loop_indices:
   p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co
   uv.data[li].uv=((p.x,p.y) if axis==2 else ((p.x,p.z) if axis==1 else (p.y,p.z)))
bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=str(O),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
objs=[o for o in bpy.context.scene.objects if o.type=='MESH']; pts=[o.matrix_world@Vector(c) for o in objs for c in o.bound_box]; dims=[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
meta={'label':'Fileira de garagens de bairro','sha256':hashlib.sha256(O.read_bytes()).hexdigest(),'meshes':len(objs),'triangles':sum(len(o.data.polygons) for o in objs),'dimensions':{'x_m':dims[0],'y_m':dims[1],'z_m':dims[2],'coordinate_system':'Mixar Z-up; artistic'},'sources':list({s['path']:s for s in sources}.values()),'method':'geometria original por script local Mixar/bpy','scope':'exterior fechado sem colisao ou integracao'}
O.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8'); print('META',json.dumps(meta,ensure_ascii=False))
