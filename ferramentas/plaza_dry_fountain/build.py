"""Local original fountain geometry; Mixar/bpy export, no engine integration."""
from pathlib import Path
import bpy,math,json,hashlib,sys,struct,importlib.util
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/environment_3d/plaza_dry_fountain/chafariz_seco.glb'
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
rec=next(x for x in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets'] if x['asset_id']=='concrete_floor_worn_001')
sources=[]
m=bpy.data.materials.new('Mineral concreto envelhecido');m.use_nodes=True
p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Roughness'].default_value=.84
for role,slot in [('diffuse','Base Color'),('normal_opengl',None),('roughness','Roughness')]:
 r=rec['maps'][role];path=ROOT/r['path'];assert hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256'];sources.append({'role':role,**r,'license':rec['license'],'source':rec['asset_page']})
 t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(path),check_existing=True)
 if role!='diffuse':t.image.colorspace_settings.name='Non-Color'
 if slot:m.node_tree.links.new(t.outputs['Color'],p.inputs[slot])
 else:
  n=m.node_tree.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.22;m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']);m.node_tree.links.new(n.outputs['Normal'],p.inputs['Normal'])
# Closed surface of revolution: profile traverses bottom outward, then up outer,
# then inward across top, closing at axis. Ring radii may never be zero.
def lathe(name,profile,N=64):
 verts=[(r*math.cos(2*math.pi*i/N),r*math.sin(2*math.pi*i/N),z) for r,z in profile for i in range(N)]
 faces=[]
 for j in range(len(profile)-1):
  for i in range(N):
   k=(i+1)%N;a=j*N+i;b=j*N+k;c=(j+1)*N+k;d=(j+1)*N+i
   faces.append((a,b,c,d))
 # Profiles are clockwise in r,z plane => face orientation above is outward.
 if profile[0][0]==profile[-1][0] and profile[0][1]==profile[-1][1]:
  # instead use shared topological ring by connecting last unique to first
  raise ValueError('duplicate profile ring')
 for i in range(N):
  k=(i+1)%N;a=(len(profile)-1)*N+i;b=(len(profile)-1)*N+k;c=k;d=i;faces.append((a,b,c,d))
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update();o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);o.data.materials.append(m);return o
def sector(name,profile,start,end,N=4):
 verts=[(r*math.cos(start+(end-start)*i/N),r*math.sin(start+(end-start)*i/N),z) for r,z in profile for i in range(N+1)]
 faces=[];row=N+1
 for j in range(len(profile)):
  nj=(j+1)%len(profile)
  for i in range(N):faces.append((j*row+i,j*row+i+1,nj*row+i+1,nj*row+i))
 faces.append(tuple(j*row for j in reversed(range(len(profile)))))
 faces.append(tuple(j*row+N for j in range(len(profile))))
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
 import bmesh
 bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));assert all(e.is_manifold for e in bm.edges);assert bm.calc_volume(signed=True)>0;bm.to_mesh(mesh);bm.free()
 o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);o.data.materials.append(m);return o
# Disks via a finite small central core; fill central opening with a true capped cylinder.
def cylinder(name,r,z0,z1):
 bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=r,depth=z1-z0,location=(0,0,(z0+z1)/2));o=bpy.context.object;o.name=name;o.data.materials.append(m);return o
cylinder('Base slab',2.17,0,.30)
# Continuous backing keeps the tank closed behind shallow exterior masonry joints.
lathe('Tank wall',[(1.67,.30),(2.115,.30),(2.115,.64),(1.67,.64)])
for i in range(24):
 start=2*math.pi*i/24+.0018;end=2*math.pi*(i+1)/24-.0018
 sector('Tank masonry segment',[(2.115,.30),(2.16,.30),(2.16,.62),(2.14,.64),(2.115,.64)],start,end)
 sector('Coping block',[(1.62,.64),(2.22,.64),(2.25,.67),(2.25,.72),(2.22,.75),(1.65,.75),(1.62,.72)],start,end)
cylinder('Pedestal foot',.43,.30,.40)
lathe('Column',[(.02,.40),(.39,.40),(.32,.47),(.25,1.20),(.32,1.30),(.34,1.35),(.02,1.35)])
# Small positive-radius profile is capped separately at bottom and inner floor.
lathe('Bowl',[(.04,1.35),(.25,1.35),(.45,1.40),(.66,1.50),(.80,1.66),(.86,1.78),(.86,1.83),(.80,1.85),(.74,1.83),(.73,1.77),(.67,1.66),(.53,1.57),(.35,1.51),(.12,1.49),(.04,1.49)])
cylinder('Bowl center solid',.04,1.35,1.49)
cylinder('Small nozzle',.035,1.49,1.61)
objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];bpy.context.view_layer.update()
for o in objs:
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
 mod=o.modifiers.new('Triangulate','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=mod.name)
 uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
 for poly in o.data.polygons:
  normal=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(normal[i]))
  for li in poly.loop_indices:
   v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=(v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z))
OUT.parent.mkdir(parents=True,exist_ok=True);bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=str(OUT),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
sys.path.insert(0,str(ROOT/'ferramentas/structure_completion_batch'));from tangent_check import audit_tangent_basis
spec=importlib.util.spec_from_file_location('gltf_audit',ROOT/'ferramentas/soviet_housing/validate.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
a=module.Audit(OUT);a.container();a.make_views();t=audit_tangent_basis(a);print('RAW_TANGENT',t)
if not t['passed']:
 if not (t['checked_corners'] and t['bad_corners']==t['checked_corners'] and not t['uv_degenerate_triangles'] and not t['attribute_errors'] and t['min_tangent_alignment']>.98 and t['min_signed_bitangent_alignment']<-.99):raise RuntimeError('Tangent defect not uniform, refusing correction')
 raw=bytearray(OUT.read_bytes());start=12+8+struct.unpack_from('<I',raw,12)[0]+8;seen=set()
 for mesh in a.doc['meshes']:
  for prim in mesh['primitives']:
   ai=prim['attributes']['TANGENT']
   if ai in seen:continue
   seen.add(ai);ac=a.doc['accessors'][ai];bv=a.doc['bufferViews'][ac['bufferView']];assert ac['componentType']==5126 and ac['type']=='VEC4'
   off=start+bv.get('byteOffset',0)+ac.get('byteOffset',0);stride=bv.get('byteStride',16)
   for i in range(ac['count']):
    q=off+i*stride+12;struct.pack_into('<f',raw,q,-struct.unpack_from('<f',raw,q)[0])
 OUT.write_bytes(raw);a=module.Audit(OUT);a.container();a.make_views();assert audit_tangent_basis(a)['passed']
meta={'label':'Chafariz seco ornamental de praça','sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),'meshes':len(objs),'triangles':sum(len(o.data.polygons) for o in objs),'provenance':{'method':'Original local script-authored geometry in Mixar/bpy; no external generator','material_sources':sources,'scope':'Static; no water, collision, mechanics or engine integration'}}
OUT.with_suffix('.asset.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n',encoding='utf8');print('RESULT',json.dumps({k:v for k,v in meta.items() if k!='provenance'}))
