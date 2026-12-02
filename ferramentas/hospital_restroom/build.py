"""Original static restroom cutaway, authored locally with Mixar/bpy. Import-safe."""
from pathlib import Path
import hashlib, json, math
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/environment_3d/hospital_restroom/hospital_restroom.glb'
OWNER=ROOT/'ferramentas/hospital_restroom/ownership.json'
def check_owner():
    c=json.loads(OWNER.read_text(encoding='utf8'))
    if c.get('id')!='hospital_restroom' or c.get('owner')!='modular-staircase-waiting-room-sequence': raise RuntimeError('Ownership changed; refusing to publish')
def main():
 import bpy
 from mathutils import Vector
 check_owner()
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
 records={r['asset_id']:r for r in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']}; sources=[]
 def material(name,color,rough=.6,metal=0,source=None):
  m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True; b=m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value=(*color,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
  if source:
   for role,slot,space in [('diffuse','Base Color','sRGB'),('normal_opengl',None,'Non-Color'),('roughness','Roughness','Non-Color')]:
    rec=records[source]['maps'][role]; p=ROOT/rec['path']; h=hashlib.sha256(p.read_bytes()).hexdigest()
    if h!=rec['sha256']: raise ValueError('PBR hash mismatch: '+str(p))
    sources.append({'path':rec['path'],'sha256':h,'role':role,'provenance':'assets/residential_quality/PROVENANCE.json','license':'CC0-1.0'})
    t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(str(p),check_existing=True); t.image.colorspace_settings.name=space
    if slot: m.node_tree.links.new(t.outputs['Color'],b.inputs[slot])
    else:
     n=m.node_tree.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value=.18; m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']); m.node_tree.links.new(n.outputs['Normal'],b.inputs['Normal'])
  return m
 floor=material('Mineral floor',(.8,.8,.8),source='concrete_floor_worn_001'); wall=material('Washable mineral',(.8,.8,.8),source='white_plaster_02'); porcelain=material('Pale porcelain',(.82,.84,.80),.27); panel=material('Muted sage partitions',(.31,.40,.38),.64); dark=material('Graphite hardware',(.07,.085,.08),.48,.35); steel=material('Satin steel',(.43,.48,.46),.3,.75); mirror=material('Mirror approximation',(.48,.57,.57),.13,.8); grout=material('Tile joints',(.47,.52,.49),.85)
 def box(name,loc,dim,mat,bevel=0):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=dim; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(mat)
  if bevel:
   mod=o.modifiers.new('soft edges','BEVEL'); mod.width=min(bevel,min(dim)*.3); mod.segments=2; bpy.ops.object.modifier_apply(modifier=mod.name)
  return o
 def rod(name,a,b,r,mat):
  v=Vector(b)-Vector(a); bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=r,depth=v.length,location=(Vector(a)+Vector(b))/2); o=bpy.context.object; o.name=name; o.rotation_euler=v.to_track_quat('Z','Y').to_euler(); o.data.materials.append(mat); return o
 def bowl(name,cx,cy,profiles,mat,n=48):
  # Profile rings run from outside bottom, over rim, down the inner cavity.
  verts=[]
  for rx,ry,z in profiles:
   for i in range(n):
    a=2*math.pi*i/n; verts.append((cx+rx*math.cos(a),cy+ry*math.sin(a),z))
  faces=[]
  for j in range(len(profiles)-1):
   for i in range(n):
    k=(i+1)%n; faces.append((j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i))
  faces.append(tuple((len(profiles)-1)*n+i for i in range(n)))
  mesh=bpy.data.meshes.new(name); mesh.from_pydata(verts,[],faces); mesh.update(); o=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(o); o.data.materials.append(mat)
  for f in mesh.polygons: f.use_smooth=True
  return o
 box('Floor slab',(0,0,-.1),(5.4,4.2,.2),floor)
 box('Rear wall',(0,2.025,1.4),(5.4,.15,2.8),wall)
 # Butt against the rear wall's inner face, not into its coplanar top.
 box('Side cutaway',(-2.625,.975,1.4),(.15,1.95,2.8),wall)
 box('Back baseboard',(0,1.94,.07),(5.25,.025,.14),dark)
 # Restrained tile joints are thin real geometry.
 for x in [i*.45 for i in range(-5,6)]: box('Rear tile vertical grout',(x,1.942,.76),(.006,.006,1.48),grout)
 for z in (.38,.76,1.14,1.52): box('Rear tile horizontal grout',(0,1.939,z),(5.2,.006,.006),grout)
 rod('Floor drain',(.15,-1.25,.003),(.15,-1.25,.012),.105,steel)
 for dx in (-.045,0,.045): box('Drain slot',(.15+dx,-1.25,.014),(.012,.13,.004),dark)
 # Two stalls in the left section, each has a genuine hollow bowl and cistern.
 for i,x in enumerate((-1.92,-.68),1):
  bowl('Toilet bowl %d'%i,x,.90,[(.23,.25,0),(.27,.32,.22),(.31,.38,.40),(.30,.37,.44),(.245,.30,.44),(.22,.27,.39),(.16,.20,.25),(.08,.10,.19)],porcelain)
  box('Toilet_%d_cistern'%i,(x,1.68,.70),(.48,.25,.49),porcelain,.025); box('Toilet_%d_cistern_lid'%i,(x,1.68,.96),(.51,.28,.04),porcelain,.01)
  rod('Flush button',(x,1.68,.981),(x,1.68,.992),.035,steel)
 # partitions fixed to floor on feet; fronts include one closed and one open door.
 for x in (-2.55,-1.30,-.05):
  box('Stall partition',(x,1.03,1.18),(.035,1.73,1.72),panel,.008)
  for y in (.30,1.68):
   rod('Partition support',(x,y,.01),(x,y,.34),.025,steel); box('Partition foot',(x,y,.015),(.12,.12,.03),steel,.004)
 for x in (-2.50,-1.25,-.10): box('Front frame post',(x,.15,1.12),(.05,.05,2.15),dark,.005)
 box('Closed stall door',(-1.92,.15,1.16),(1.10,.045,1.72),panel,.008)
 rod('Closed handle',(-1.50,.115,1.08),(-1.50,.095,1.23),.015,steel)
 # Open door swung outward from right-hand jamb; panel lies along Y, not across opening.
 box('Open stall door',(-.12,-.40,1.16),(.045,1.10,1.72),panel,.008)
 rod('Open handle',(-.15,-.82,1.08),(-.15,-.82,1.23),.015,steel)
 # Two-hole counter assembled as contiguous rectangles around elliptical openings.
 # Each basin has a polygonal counter ring, so no slab covers either cavity.
 for i,x in enumerate((.65,1.80),1):
  # central counter panel ring with rectangular outer perimeter and elliptical hole
  n=48; vs=[]
  for z in (.82,.89):
   for ring in (0,1):
    for k in range(n):
     a=2*math.pi*k/n; co=math.cos(a); si=math.sin(a)
     if ring==0:
      fac=1/max(abs(co),abs(si)); xx=.575*co*fac; yy=.39*si*fac
     else: xx=.34*co; yy=.26*si
     vs.append((x+xx,1.47+yy,z))
  fs=[]
  for k in range(n):
   j=(k+1)%n; fs.extend([(2*n+k,2*n+j,3*n+j,3*n+k),(k,j,2*n+j,2*n+k),(n+j,n+k,3*n+k,3*n+j),(j,k,n+k,n+j)])
  mesh=bpy.data.meshes.new('Counter ring'); mesh.from_pydata(vs,[],fs); mesh.update(); o=bpy.data.objects.new('Countertop ring %d'%i,mesh); bpy.context.collection.objects.link(o); o.data.materials.append(porcelain)
  bowl('Sink bowl %d'%i,x,1.47,[(.34,.26,.89),(.32,.24,.88),(.29,.21,.83),(.20,.14,.69),(.08,.06,.65)],porcelain)
  rod('Sink drain',(x,1.47,.654),(x,1.47,.66),.035,steel)
  rod('Faucet base',(x,1.78,.89),(x,1.78,1.14),.022,steel); rod('Faucet spout',(x,1.78,1.14),(x,1.55,1.14),.022,steel); rod('Faucet end',(x,1.55,1.14),(x,1.55,1.09),.022,steel)
  rod('Sink waste vertical',(x,1.47,.65),(x,1.47,.40),.025,steel); rod('Sink waste horizontal',(x,1.47,.40),(x,1.92,.40),.025,steel)
  for y in (1.17,1.78): rod('Counter leg',(x+.48,y,0),(x+.48,y,.82),.024,steel)
  box('Mirror frame %d'%i,(x,1.925,1.73),(.90,.05,.91),dark,.008); box('Mirror surface %d'%i,(x,1.893,1.73),(.85,.01,.86),mirror)
  box('Blank dispenser %d'%i,(x+.47,1.87,1.46),(.19,.12,.30),porcelain,.02); box('Dispenser button',(x+.47,1.80,1.36),(.09,.025,.025),dark,.004)
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH']; bpy.context.view_layer.update()
 for o in objs:
  bpy.context.view_layer.objects.active=o; mod=o.modifiers.new('triangulate','TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=mod.name); uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=(o.matrix_world.to_3x3()@poly.normal).normalized(); axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co; uv.data[li].uv=((p.x,p.y) if axis==2 else ((p.x,p.z) if axis==1 else (p.y,p.z)))
 pts=[o.matrix_world@Vector(c) for o in objs for c in o.bound_box]; dims=[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
 check_owner(); OUT.parent.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=str(OUT),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 # Audited against exported UV derivatives: this Mixar exporter reverses
 # handedness on every exported triangle (22,692 bad corners before fix).
 import struct
 data=bytearray(OUT.read_bytes()); size=struct.unpack_from('<I',data,12)[0]; doc=json.loads(data[20:20+size]); start=20+size+8
 ids={p['attributes']['TANGENT'] for m in doc['meshes'] for p in m['primitives']}
 for index in ids:
  a=doc['accessors'][index]; v=doc['bufferViews'][a['bufferView']]
  if a['componentType']!=5126 or a['type']!='VEC4' or a.get('sparse'): raise ValueError('Unexpected tangent accessor')
  base=start+v.get('byteOffset',0)+a.get('byteOffset',0); stride=v.get('byteStride',16)
  for j in range(a['count']):
   off=base+j*stride+12; struct.pack_into('<f',data,off,-struct.unpack_from('<f',data,off)[0])
 check_owner(); OUT.write_bytes(data)
 meta={'id':'hospital_restroom','label':'Sanitário hospitalar','owner':'modular-staircase-waiting-room-sequence','method':'geometria original local por script Mixar/bpy','sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),'authored_mesh_objects':len(objs),'authored_triangles':sum(len(o.data.polygons) for o in objs),'dimensions_m_mixar_xyz':dims,'sources':sources,'designs':1,'static_door_states':['closed','open'],'scope':'corte cosmético, medidas artísticas; sem mecânica ou certificação de acessibilidade','aesthetic_approval':'pending'}
 check_owner(); OUT.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8'); print('RESTROOM_META',json.dumps(meta,ensure_ascii=False),flush=True)
if __name__=='__main__': main()
