"""Original visual-only service cabin, authored in Mixar/bpy. Run as script, not on import."""
from pathlib import Path
import json, hashlib, math
R=Path(__file__).resolve().parents[2]
OWNER='water_tower_footbridge_approved_sequence'
def claim():
 d=json.loads((R/'ferramentas/electrical_service_cabin/ownership.json').read_text(encoding='utf8'))
 if d.get('owner')!=OWNER or d.get('asset_id')!='electrical_service_cabin': raise RuntimeError('Ownership mismatch')
def main():
 claim()
 import bpy, bmesh
 from mathutils import Vector
 A=R/'assets/environment_3d/electrical_service_cabin'; A.mkdir(parents=True,exist_ok=True); O=A/'cabine_energia.glb'
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
 records={x['asset_id']:x for x in json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']}; sources=[]
 def mat(name,color,metal=0,source=None):
  m=bpy.data.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=.8
  if source:
   for role,slot in [('diffuse','Base Color'),('normal_opengl',None),('roughness','Roughness')]:
    rec=records[source]['maps'][role]; path=R/rec['path']; h=hashlib.sha256(path.read_bytes()).hexdigest()
    if h!=rec['sha256']: raise ValueError('PBR hash mismatch '+str(path))
    sources.append({'path':rec['path'],'sha256':h,'role':role,'provider':'Poly Haven','license':'CC0-1.0'})
    t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(str(path),check_existing=True)
    if role!='diffuse': t.image.colorspace_settings.name='Non-Color'
    if slot: m.node_tree.links.new(t.outputs['Color'],p.inputs[slot])
    else:
     n=m.node_tree.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value=.3; m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']); m.node_tree.links.new(n.outputs['Normal'],p.inputs['Normal'])
  return m
 concrete=mat('Concreto mineral PBR',(1,1,1),source='concrete_floor_worn_001'); steel=mat('Metal grafite pintado',(.115,.14,.14),.42); dark=mat('Recuo escuro',(.035,.045,.044),.1); roof=mat('Cobertura metal cinza',(.21,.235,.225),.48); edge=mat('Rufos metal',(.13,.15,.145),.5)
 def box(name,loc,size,ma):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(ma); return o
 def rod(name,a,b,r,ma):
  a,b=Vector(a),Vector(b); bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=r,depth=(b-a).length,location=(a+b)/2); o=bpy.context.object;o.name=name;o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();o.data.materials.append(ma);return o
 box('Base continua',(0,0,.12),(5.18,3.68,.24),concrete)
 # Nonoverlapping wall sections butt together: a closed solid shell, no interior.
 box('Parede frontal',(0,-1.65,1.55),(5,.20,2.62),concrete)
 box('Parede posterior',(0,1.65,1.55),(5,.20,2.62),concrete)
 for x in (-2.4,2.4): box('Parede lateral',(x,0,1.55),(.20,3.10,2.62),concrete)
 # Two independent closed metal panels; openings in their sheets reveal dark recess, not an interior.
 for x in (-.72,.72):
  for dx in (-.57,.57): box('Montante marco porta',(x+dx,-1.77,1.37),(.07,.14,2.28),edge)
  box('Travessa marco porta',(x,-1.77,2.55),(1.21,.14,.08),edge)
  box('Porta chapa inferior',(x,-1.795,.66),(1.05,.07,.77),steel)
  box('Porta chapa superior',(x,-1.795,2.13),(1.05,.07,.72),steel)
  for dx in (-.485,.485): box('Porta chapa lateral',(x+dx,-1.795,1.39),(.08,.07,.70),steel)
  box('Fundo recesso ventilacao',(x,-1.757,1.39),(.89,.025,.70),dark)
  for i in range(7):
   sl=box('Palheta ventilacao',(x,-1.855,1.10+i*.095),(.87,.095,.037),steel);sl.rotation_euler.x=math.radians(-25)
  box('Puxador',(x+.34,-1.87,1.45),(.045,.075,.30),edge)
  for z in (.56,2.25): box('Dobradiça',(x-.55,-1.86,z),(.07,.10,.17),edge)
 # shallow mono-pitch roof, fitted to shell; mesh uses thick slab with slight slope to rear
 verts=[(-2.63,-1.88,2.86),(2.63,-1.88,2.86),(2.63,1.88,2.86),(-2.63,1.88,2.86),(-2.63,-1.88,3.10),(2.63,-1.88,3.10),(2.63,1.88,2.94),(-2.63,1.88,2.94)]
 faces=[(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]
 mesh=bpy.data.meshes.new('Cobertura inclinada');mesh.from_pydata(verts,[],faces);mesh.update();o=bpy.data.objects.new('Cobertura inclinada espessa',mesh);bpy.context.collection.objects.link(o);o.data.materials.append(roof)
 for x in (-2.63,2.63):
  b=box('Rufo lateral',(x,0,3.02),(.055,3.76,.09),edge); b.rotation_euler.x=math.atan2(-.16,3.76)
 box('Rufo frontal',(0,-1.88,3.10),(5.31,.07,.09),edge)
 box('Calha traseira',(0,1.92,2.91),(5.30,.16,.13),edge)
 rod('Descida pluvial',(2.48,1.94,2.91),(2.48,1.94,.24),.065,edge)
 # Cosmetic exterior junction box and conduit on side
 box('Caixa externa cosmetica',(2.54,.35,1.35),(.17,.48,.55),steel)
 rod('Conduite cosmetico',(2.59,.35,1.07),(2.59,.35,.35),.035,edge)
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH']; bpy.context.view_layer.update()
 for o in objs:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update()
  uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=(o.matrix_world.to_3x3()@poly.normal).normalized(); axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
 bpy.ops.object.select_all(action='SELECT');claim();bpy.ops.export_scene.gltf(filepath=str(O),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 pts=[o.matrix_world@Vector(v.co) for o in objs for v in o.data.vertices]; dims=[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
 meta={'file':O.name,'sha256':hashlib.sha256(O.read_bytes()).hexdigest(),'source':'ferramentas/electrical_service_cabin/build.py','method':'geometria original por script Mixar/bpy','dimensions_m_xyz_z_up':dims,'meshes':len(objs),'triangles':sum(len(o.data.polygons) for o in objs),'sources':sources,'scope':'Exterior visual sem interior, funcao eletrica, colisao ou integracao; dimensoes artisticas nao certificadas.'}
 O.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8'); print('META',json.dumps(meta))
if __name__=='__main__': main()
