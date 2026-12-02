import bpy, math, os, sys, json, hashlib, struct
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path('C:/Projects/jogo godot 2')
ASSET=ROOT/'assets/environment_3d/structure_completion_batch/shelter/barricades'
OUT=ROOT/'output/structure-completion-batch/shelter/barricades'
TEX=ROOT/'assets/residential_quality/textures/wood_planks'
ASSET.mkdir(parents=True,exist_ok=True); OUT.mkdir(parents=True,exist_ok=True)
args=sys.argv[sys.argv.index('--')+1:]; family=args[0]; state=args[1]
assert family in ('door_barricade','window_barricade') and state in ('stage_1','stage_2','stage_3','broken')
id=family+'_'+state
hashfile=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def clear():
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
clear()
mat=bpy.data.materials.new('reused_wood_pbr'); mat.use_nodes=True
nodes=mat.node_tree.nodes; links=mat.node_tree.links; bs=nodes.get('Principled BSDF'); bs.inputs['Roughness'].default_value=.85
for suffix, socket in [('diff','Base Color'),('rough','Roughness'),('nor_gl','Normal')]:
 p=TEX/('wood_planks_'+suffix+'_1k.jpg'); tex=nodes.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(str(p),check_existing=True)
 if suffix!='diff': tex.image.colorspace_settings.name='Non-Color'
 if suffix=='nor_gl':
  normal=nodes.new('ShaderNodeNormalMap'); normal.inputs['Strength'].default_value=.55; links.new(tex.outputs['Color'],normal.inputs['Color']); links.new(normal.outputs['Normal'],bs.inputs[socket])
 else: links.new(tex.outputs['Color'],bs.inputs[socket])
width,height=(1.12,2.12) if family=='door_barricade' else (1.35,1.1)
# Dimensions are artistic opening envelope; the framing wall is not included.
def plank(name,x,z,w,h=.16,tilt=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=(x,0,z)); o=bpy.context.object; o.name=name; o.dimensions=(w,.055,h); o.rotation_euler[1]=tilt
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 o.data.materials.append(mat)
 # Existing cube UV is finite and non-degenerate, material repeats naturally.
 return o
def snapped(name,x,z,w,h,tilt,break_right):
 # End profile runs across the grain with long, uneven splinters, not a square cut.
 import bmesh
 tip=[(-.50,.35),(-.34,.91),(-.22,.24),(-.08,.72),(.04,.03),(.18,.84),(.31,.28),(.50,.65)]
 if break_right:
  outline=[(-w/2,-h/2)]+[(w*(.27+.23*a),h*b) for b,a in tip]+[(-w/2,h/2)]
 else:
  outline=[(w/2,-h/2),(w/2,h/2)]+[(-w*(.27+.23*a),h*b) for b,a in reversed(tip)]
 count=len(outline); verts=[(px,depth,pz) for depth in (-.0275,.0275) for px,pz in outline]
 faces=[tuple(reversed(range(count))),tuple(range(count,count*2))]+[(i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count)]
 mesh=bpy.data.meshes.new(name); mesh.from_pydata(verts,[],faces); mesh.update()
 bm=bmesh.new(); bm.from_mesh(mesh); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bmesh.ops.triangulate(bm,faces=bm.faces[:]); bm.to_mesh(mesh); bm.free(); mesh.update()
 uv=mesh.uv_layers.new(name='UVMap')
 for poly in mesh.polygons:
  axis=max(range(3),key=lambda i:abs(poly.normal[i]))
  for li in poly.loop_indices:
   v=mesh.vertices[mesh.loops[li].vertex_index].co
   uv.data[li].uv= ((v.y*3,v.z*3) if axis==0 else (v.x*3,v.z*3) if axis==1 else (v.x*3,v.y*3))
 o=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(o); o.location=(x,0,z); o.rotation_euler[1]=tilt; mesh.materials.append(mat)
 return o
positions=[.27,.51,.75,.39,.63,.87]
if state=='broken':
 snapped('fragment_left',-width*.37,height*.43,width*.26,.14,-.08,True)
 snapped('fragment_right',width*.38,height*.66,width*.24,.13,.10,False)
 n=2
else:
 n={'stage_1':2,'stage_2':4,'stage_3':6}[state]
 for i in range(n): plank('board_%02d'%i,0,height*positions[i],width*1.12,.14 if family.startswith('door') else .10,((- .045,.035,-.025,.025,0,.02)[i] if family.startswith('door') else (-.005,.005,0,.005,0,-.005)[i]))
glb=ASSET/(id+'.glb')
bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',export_tangents=True,export_yup=True)
# This exporter inverted handedness for every audited box loop, while tangent XYZ
# matched the UV derivative. Correct only these proven per-asset attributes.
raw=bytearray(glb.read_bytes()); jlen=struct.unpack_from('<I',raw,12)[0]; gltf=json.loads(raw[20:20+jlen]); base=28+jlen
for mesh in gltf['meshes']:
 for primitive in mesh['primitives']:
  a=gltf['accessors'][primitive['attributes']['TANGENT']]; v=gltf['bufferViews'][a['bufferView']]
  assert a['componentType']==5126 and a['type']=='VEC4'
  for i in range(a['count']):
   at=base+v.get('byteOffset',0)+a.get('byteOffset',0)+i*v.get('byteStride',16)+12
   w=struct.unpack_from('<f',raw,at)[0]; assert abs(abs(w)-1)<1e-6; struct.pack_into('<f',raw,at,-w)
glb.write_bytes(raw)
if os.environ.get('STRUCTURE_SKIP_RENDER')=='1':
 print('EXPORTED',glb,hashfile(glb),flush=True);raise SystemExit(0)
clear(); bpy.ops.import_scene.gltf(filepath=str(glb))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']; assert len(meshes)==n
# Reimported meshes: triangulate evaluated loops, validate UV basis from each triangle.
tris=[]; uv_degenerate=0; geometric_degenerate=0; tangent_bad=0; triangle_count=0
for o in meshes:
 m=o.data; m.calc_loop_triangles(); assert m.uv_layers.active; m.calc_tangents(uvmap=m.uv_layers.active.name)
 for tri in m.loop_triangles:
  triangle_count+=1; loops=[m.loops[i] for i in tri.loops]; p=[m.vertices[l.vertex_index].co.copy() for l in loops]; uv=[m.uv_layers.active.data[i].uv.copy() for i in tri.loops]
  e1=p[1]-p[0]; e2=p[2]-p[0]; du1=uv[1]-uv[0]; du2=uv[2]-uv[0]; det=du1.x*du2.y-du1.y*du2.x
  if e1.cross(e2).length<1e-9: geometric_degenerate+=1; continue
  if abs(det)<1e-10: uv_degenerate+=1; continue
  t=(e1*du2.y-e2*du1.y)/det; b=(e2*du1.x-e1*du2.x)/det
  for l in loops:
   nn=l.normal; tt=l.tangent; ref=(t-nn*t.dot(nn)).normalized(); sign=nn.cross(tt).dot(b)*l.bitangent_sign
   if abs(tt.length-1)>1e-3 or abs(nn.dot(tt))>1e-3 or ref.dot(tt)<.99 or sign<=0: tangent_bad+=1
  tris.append([o.matrix_world @ v for v in p])
assert geometric_degenerate==0 and uv_degenerate==0 and tangent_bad==0,(geometric_degenerate,uv_degenerate,tangent_bad)
# Rays against only barricade: central opening sample grid, front->back in source coordinate system after importer.
verts=[v for tri in tris for v in tri]; polygons=[(i,i+1,i+2) for i in range(0,len(verts),3)]; bvh=BVHTree.FromPolygons(verts,polygons)
# Imported mesh transforms in Mixar space; Y is depth.
samples=0; clear_count=0
for ix in range(15):
 for iz in range(19):
  x=width*(-.45+.9*ix/14); z=height*(.08+.84*iz/18)
  hit=bvh.ray_cast(Vector((x,-2,z)),Vector((0,1,0)),4)[0]; samples+=1; clear_count+=hit is None
assert state!='broken' or clear_count/samples>.65
# Parse actual GLB chunk structure and exported tangents, indices and hashes.
data=glb.read_bytes(); magic,version,total=struct.unpack_from('<4sII',data); assert magic==b'glTF' and version==2 and total==len(data)
jsonlen,typ=struct.unpack_from('<I4s',data,12); assert typ==b'JSON'; doc=json.loads(data[20:20+jsonlen]); offset=20+jsonlen; blen,btype=struct.unpack_from('<I4s',data,offset); assert btype==b'BIN\0' and offset+8+blen==len(data)
prims=[p for mesh in doc['meshes'] for p in mesh['primitives']]; assert all('TANGENT' in p['attributes'] and 'TEXCOORD_0' in p['attributes'] for p in prims)
for p in prims:
 a=doc['accessors'][p['indices']]; v=doc['bufferViews'][a['bufferView']]; count=a['count']; fmt={5121:'B',5123:'H',5125:'I'}[a['componentType']]; start=offset+8+v.get('byteOffset',0)+a.get('byteOffset',0); idx=struct.unpack_from('<'+str(count)+fmt,data,start); assert max(idx)<doc['accessors'][p['attributes']['POSITION']]['count']
for a in doc['accessors']:
 if 'bufferView' in a:
  v=doc['bufferViews'][a['bufferView']]; assert v.get('byteOffset',0)+v['byteLength']<=blen
# Real reimport render.
scene=bpy.context.scene; scene.render.engine='CYCLES'; scene.cycles.samples=16; scene.render.resolution_x=700; scene.render.resolution_y=700; scene.render.resolution_percentage=100
scene.world.color=(.23,.23,.23)
def aim(obj,target): obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.light_add(type='AREA',location=(0,-3,4)); light=bpy.context.object; light.data.energy=550; light.data.shape='DISK'; light.data.size=5; aim(light,(0,0,height/2))
bpy.ops.object.camera_add(location=(width*.8,-3.7,height*.72)); camera=bpy.context.object; aim(camera,(0,0,height*.56)); camera.data.type='ORTHO'; camera.data.ortho_scale=max(height*1.27,width*1.45); scene.camera=camera
scene.render.image_settings.file_format='PNG'; image=OUT/(id+'.png'); scene.render.filepath=str(image); bpy.ops.render.render(write_still=True)
sources={p.name:hashfile(p) for p in sorted(TEX.glob('*.jpg'))}
record={'id':id,'family':family,'state':state,'glb':str(glb.relative_to(ROOT)),'glb_sha256':hashfile(glb),'render':str(image.relative_to(ROOT)),'render_sha256':hashfile(image),'render_source':'Mixar reimport of the exact GLB','boards_or_fragments':n,'triangles':triangle_count,'sampled_opening':{'rays':samples,'clear':clear_count,'region':'15x19 grid within 90% width and 8–92% height; front-to-back; barricade only','finite_samples_not_exhaustive':True},'audit':{'glb_container_lengths':True,'indices_in_range':True,'tangent_and_uv_present':True,'geometric_degenerate_triangles':geometric_degenerate,'uv_degenerate_triangles':uv_degenerate,'invalid_reimported_tangent_loop_bases':tangent_bad},'texture_sha256':sources,'source':'Poly Haven wood_planks; project PROVENANCE.json; CC0-1.0','dimensions':'artistic opening envelope %.2f x %.2f m; no wall included'%(width,height),'limitations':['Godot import and runtime untested','No collision or LOD','Human aesthetic approval pending','Tangent basis calculated on reimported mesh; direct exported tangent values not independently validated']}
(OUT/(id+'.json')).write_text(json.dumps(record,indent=2,ensure_ascii=False),encoding='utf-8')
print('COMPLETE',id,hashfile(glb),triangle_count,clear_count,'/',samples)
