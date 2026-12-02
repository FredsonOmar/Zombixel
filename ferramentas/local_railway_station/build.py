"""Original exterior railway station; run in Mixar, never executes on import."""
from pathlib import Path
import hashlib,json,math
R=Path(__file__).resolve().parents[2]
def claim():
 d=json.loads((R/'ferramentas/local_railway_station/ownership.json').read_text(encoding='utf8'))
 if d.get('asset_id')!='local_railway_station' or d.get('owner')!='water-tower-footbridge-continuous-structures': raise RuntimeError('Ownership mismatch')
def main():
 claim()
 import bpy,bmesh
 from mathutils import Vector
 A=R/'assets/environment_3d/local_railway_station';A.mkdir(parents=True,exist_ok=True);O=A/'estacao_ferroviaria.glb'
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 records={x['asset_id']:x for x in json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']}; sources=[]
 def mat(name,color,metal=0,source=None):
  m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=.8
  if source:
   for role,slot in [('diffuse','Base Color'),('normal_opengl',None),('roughness','Roughness')]:
    rec=records[source]['maps'][role];path=R/rec['path'];h=hashlib.sha256(path.read_bytes()).hexdigest()
    if h!=rec['sha256']: raise ValueError('PBR hash mismatch '+str(path))
    sources.append({'path':rec['path'],'sha256':h,'role':role,'provider':'Poly Haven','license':'CC0-1.0'})
    t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(path),check_existing=True)
    if role!='diffuse':t.image.colorspace_settings.name='Non-Color'
    if slot:m.node_tree.links.new(t.outputs['Color'],p.inputs[slot])
    else:
     n=m.node_tree.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.25;m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']);m.node_tree.links.new(n.outputs['Normal'],p.inputs['Normal'])
  return m
 plaster=mat('Reboco PBR',(1,1,1),source='white_plaster_02'); concrete=mat('Concreto PBR',(1,1,1),source='concrete_floor_worn_001'); wood=mat('Madeira PBR',(1,1,1),source='wood_planks'); steel=mat('Metal pintado',(.10,.13,.14),.5); glass=mat('Vidro opaco simplificado',(.07,.13,.15),.15);roof=mat('Cobertura metal',(.16,.19,.19),.5)
 def box(name,loc,size,ma):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(ma);return o
 def prism(name,verts,faces,ma):
  me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);o.data.materials.append(ma);return o
 # Platform and exterior shell, boxes butt without overlapping corner volumes.
 box('Plataforma baixa',(0,-.8,.12),(9.5,5.9,.24),concrete)
 # Non-overlapping front courses: true window holes, solid door wall retained.
 box('Parede frontal inferior',(0,-1.9,.69),(9,.2,.94),plaster)
 box('Parede frontal superior',(0,-1.9,2.86),(9,.2,.72),plaster)
 for left,right in [(-4.5,-3.565),(-1.935,1.935),(3.565,4.5)]:
  box('Parede frontal montante',((left+right)/2,-1.9,1.83),(right-left,.2,1.34),plaster)
 box('Parede posterior',(0,1.9,1.72),(9,.2,3),plaster)
 for x in (-4.4,4.4):box('Parede lateral',(x,0,1.72),(.2,3.6,3),plaster)
 # Closed gable infill triangular prisms, meeting underside of roof at z3.22 to apex4.42.
 for x in (-4.4,4.4):
  a,b=x-.1,x+.1;vs=[(a,-2,3.22),(a,2,3.22),(a,0,4.42),(b,-2,3.22),(b,2,3.22),(b,0,4.42)]
  prism('Empena fechada',vs,[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)],plaster)
 # two solid slopes; roof underside lies on infill profile.
 for side in (-1,1):
  yy=side*2.35;zz=4.42-1.2*2.35/2
  vs=[(-4.75,0,4.42),(4.75,0,4.42),(4.75,yy,zz),(-4.75,yy,zz),(-4.75,0,4.56),(4.75,0,4.56),(4.75,yy,zz+.14),(-4.75,yy,zz+.14)]
  prism('Agua espessa',vs,[(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)] if side<0 else [(0,1,2,3),(4,5,1,0),(5,6,2,1),(6,7,3,2),(7,4,0,3),(7,6,5,4)],roof)
 # shallow front canopy and four supported columns at platform side
 box('Marquise',(0,-2.7,2.91),(9.1,1.55,.16),roof)
 for x in (-4.25,-1.4,1.4,4.25):box('Pilar marquise',(x,-3.35,1.535),(.13,.13,2.59),steel)
 # Glazing sits inside the opening behind the exterior face; no interior.
 for x in (-2.75,2.75):
  box('Painel janela recuado',(x,-1.96,1.83),(1.55,.025,1.18),glass)
  for dx in (-.79,.79):box('Janela montante',(x+dx,-2.07,1.83),(.08,.14,1.34),wood)
  for z in (1.20,2.46):box('Janela travessa',(x,-2.07,z),(1.66,.14,.08),wood)
  box('Janela divisao',(x,-2.08,1.83),(.055,.14,1.18),wood);box('Peitoril',(x,-2.10,1.14),(1.78,.26,.09),concrete)
 box('Porta fechada',(0,-2.025,1.36),(1.18,.05,2.25),wood)
 for x in (-.65,.65):box('Marco porta',(x,-2.075,1.4),(.11,.15,2.4),steel)
 box('Verga porta',(0,-2.075,2.57),(1.4,.15,.1),steel);box('Puxador',(.40,-2.13,1.34),(.06,.08,.25),steel)
 for x in (-3.5,-2.8,-2.1,-1.4,-.7,0,.7,1.4,2.1,2.8,3.5):box('Junta cobertura',(x,-1.16,3.79),(.035,2.46,.035),steel).rotation_euler.x=math.atan(.6)
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];bpy.context.view_layer.update()
 for o in objs:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update();uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for p in o.data.polygons:
   n=(o.matrix_world.to_3x3()@p.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
   for li in p.loop_indices:
    v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
 bpy.ops.object.select_all(action='SELECT');claim();bpy.ops.export_scene.gltf(filepath=str(O),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 pts=[o.matrix_world@Vector(v.co) for o in objs for v in o.data.vertices];dims=[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
 meta={'file':O.name,'sha256':hashlib.sha256(O.read_bytes()).hexdigest(),'source':'ferramentas/local_railway_station/build.py','method':'geometria original local script Mixar/bpy','dimensions_m_xyz_z_up':dims,'meshes':len(objs),'triangles':sum(len(o.data.polygons) for o in objs),'sources':sources,'scope':'Exterior visual sem interior, trem, trilhos, colisao ou integracao; dimensoes artisticas'}
 O.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('META',json.dumps(meta))
if __name__=='__main__':main()
