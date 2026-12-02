"""Original square clock tower, script-authored locally. Writes staging only."""
from pathlib import Path
import hashlib,json,math
R=Path(__file__).resolve().parents[2]
def claim():
 d=json.loads((R/'ferramentas/plaza_clock_tower/ownership.json').read_text())
 if d.get('owner')!='water-tower-footbridge-continuous-structures' or d.get('asset_id')!='plaza_clock_tower':raise RuntimeError('ownership mismatch')
def main():
 claim()
 import bpy,bmesh
 from mathutils import Vector, Matrix
 out=R/'output/plaza-clock-tower';out.mkdir(parents=True,exist_ok=True);glb=out/'candidate.glb'
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 records={x['asset_id']:x for x in json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']};sources=[]
 def mat(name,color,metal=0,source=None):
  m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=.77
  if source:
   for role,slot in [('diffuse','Base Color'),('normal_opengl',None),('roughness','Roughness')]:
    r=records[source]['maps'][role];path=R/r['path'];h=hashlib.sha256(path.read_bytes()).hexdigest()
    if h!=r['sha256']:raise ValueError('PBR hash mismatch')
    sources.append({'path':r['path'],'sha256':h,'role':role,'provider':'Poly Haven','license':'CC0-1.0'})
    t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(path),check_existing=True)
    if role!='diffuse':t.image.colorspace_settings.name='Non-Color'
    if slot:m.node_tree.links.new(t.outputs['Color'],p.inputs[slot])
    else:
     n=m.node_tree.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.22;m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']);m.node_tree.links.new(n.outputs['Normal'],p.inputs['Normal'])
  return m
 stone=mat('Pedra mineral',(.7,.7,.68),source='concrete_floor_worn_001');plaster=mat('Reboco',(.7,.7,.68),source='white_plaster_02');metal=mat('Metal escuro',(.105,.12,.12),.7);face=mat('Mostrador claro',(.68,.66,.57));trim=mat('Cantaria',(.36,.35,.31))
 def box(name,loc,size,ma):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(ma);return o
 def cylinder(name,loc,r,depth,axis,ma,vertices=48):
  bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=depth,location=loc);o=bpy.context.object;o.name=name;o.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler();o.data.materials.append(ma);return o
 box('Pedestal inferior',(0,0,.16),(2.9,2.9,.32),stone)
 box('Pedestal superior',(0,0,.42),(2.65,2.65,.20),trim)
 box('Corpo',(0,0,2.66),(2.32,2.32,4.28),plaster)
 box('Cornija baixa',(0,0,4.84),(2.52,2.52,.20),trim)
 box('Camara macica do relogio',(0,0,5.75),(2.38,2.38,1.62),stone)
 box('Coroa inferior',(0,0,6.60),(2.65,2.65,.20),trim)
 box('Coroa superior',(0,0,6.80),(2.83,2.83,.20),stone)
 # Hip roof is a closed pyramid with thickness and two triangular underside faces.
 verts=[(-1.54,-1.54,6.9),(1.54,-1.54,6.9),(1.54,1.54,6.9),(-1.54,1.54,6.9),(0,0,8.05)]
 faces=[(0,2,1),(0,3,2),(0,1,4),(1,2,4),(2,3,4),(3,0,4)]
 mesh=bpy.data.meshes.new('Cobertura fechada');mesh.from_pydata(verts,[],faces);mesh.update();o=bpy.data.objects.new('Cobertura quatro aguas',mesh);bpy.context.collection.objects.link(o);o.data.materials.append(metal)
 # Raised dial back overlaps wall by 1cm; pale disc and hands layer on it.
 for i,(nx,ny) in enumerate([(0,-1),(1,0),(0,1),(-1,0)]):
  n=Vector((nx,ny,0));u=Vector((-ny,nx,0));z=Vector((0,0,1));c=n*1.20+z*5.76
  cylinder('Aro apoio %d'%i,c,.68,.08,n,metal)
  cylinder('Face %d'%i,c+n*.048,.605,.025,n,face)
  # 12 relief ticks, each bottom touching face front. local box orientation around outward normal
  for j in range(12):
   a=2*math.pi*j/12;rad=u*math.sin(a)+z*math.cos(a);pos=c+n*.0795+rad*.49
   o=box('Marcacao %d %02d'%(i,j),pos,(.038,.038,.12),metal);o.rotation_euler=Matrix((n.cross(rad),n,rad)).transposed().to_euler()
  for name,a,length,width in [('Hora',math.radians(300),.31,.055),('Minuto',math.radians(60),.40,.035)]:
   rad=u*math.sin(a)+z*math.cos(a);o=box('%s %d'%(name,i),c+n*.0795+rad*(length/2),(width,.038,length),metal);o.rotation_euler=Matrix((n.cross(rad),n,rad)).transposed().to_euler()
  cylinder('Pino %d'%i,c+n*.12,.052,.06,n,metal,16)
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];bpy.context.view_layer.update()
 for o in objs:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update()
  uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
 bpy.ops.object.select_all(action='SELECT');claim();bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 pts=[o.matrix_world@Vector(v.co) for o in objs for v in o.data.vertices];dims=[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
 meta={'file':glb.name,'sha256':hashlib.sha256(glb.read_bytes()).hexdigest(),'source':'ferramentas/plaza_clock_tower/build.py','method':'geometria original por script local Mixar/bpy','dimensions_m_xyz_z_up':dims,'meshes':len(objs),'triangles':sum(len(o.data.polygons) for o in objs),'sources':sources,'status':'staging, not published or aesthetically approved'}
 (out/'candidate.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('META',json.dumps(meta))
if __name__=='__main__':main()
