"""Original static chimney, authored locally with Mixar/bpy. Stages GLB only."""
from pathlib import Path
import bpy, math, json, hashlib
ROOT=Path(__file__).resolve().parents[2]
assert json.loads((ROOT/'ferramentas/industrial_brick_chimney/ownership.json').read_text(encoding='utf8'))['owner']=='fountain-follow-on-continuous-batch'
OUT=ROOT/'output/industrial-brick-chimney/candidate.glb'
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
records=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']; sources=[]
def material(asset):
 rec=next(r for r in records if r['asset_id']==asset); m=bpy.data.materials.new(asset);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF')
 for role,slot in [('diffuse','Base Color'),('normal_opengl',None),('roughness','Roughness')]:
  r=rec['maps'][role];path=ROOT/r['path'];assert hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256'];sources.append({'asset_id':asset,'role':role,**r,'license':rec['license'],'source':rec['asset_page']})
  t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(path),check_existing=True)
  if role!='diffuse':t.image.colorspace_settings.name='Non-Color'
  if slot:m.node_tree.links.new(t.outputs['Color'],p.inputs[slot])
  else:
   n=m.node_tree.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.22;m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']);m.node_tree.links.new(n.outputs['Normal'],p.inputs['Normal'])
 return m
brick=material('brick_wall_006'); concrete=material('concrete_floor_worn_001')
metal=bpy.data.materials.new('Dark inspection door');metal.diffuse_color=(.10,.085,.075,1);metal.use_nodes=True;p=metal.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=metal.diffuse_color;p.inputs['Metallic'].default_value=.55;p.inputs['Roughness'].default_value=.75
def box(name,loc,dim,mat):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat);return o
def lathe(name,profile,mat,N=48):
 verts=[(r*math.cos(2*math.pi*i/N),r*math.sin(2*math.pi*i/N),z) for r,z in profile for i in range(N)];faces=[]
 for j in range(len(profile)):
  for i in range(N):
   k=(i+1)%N; q=(j+1)%len(profile);faces.append((j*N+i,j*N+k,q*N+k,q*N+i))
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
 import bmesh
 bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
 o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);o.data.materials.append(mat);return o
box('Concrete foundation',(0,0,.18),(3.5,3.5,.36),concrete)
# Internal lining is part of the same annular shell, terminating on the solid bottom.
lathe('Tapered brick shaft and inner wall',[(.68,.36),(1.26,.36),(1.21,.65),(.77,8.2),(.61,8.2),(.61,7.2),(.68,7.2)],brick)
lathe('Lower cornice',[(1.18,.64),(1.31,.64),(1.31,.78),(1.17,.78)],brick)
lathe('Upper cornice',[(.74,7.85),(.87,7.85),(.87,8.03),(.73,8.03)],brick)
lathe('Thick open crown',[(.60,8.02),(.88,8.02),(.90,8.30),(.60,8.30)],brick)
# A separate, genuinely recessed bottom closes the flue well below the rim.
bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=.68,depth=.10,location=(0,0,7.15));bpy.context.object.name='Recessed inner floor';bpy.context.object.data.materials.append(brick)
box('Closed inspection door',(0,-1.275,.72),(.55,.10,.72),metal)
box('Door hinge left',(-.25,-1.34,.72),(.045,.04,.60),metal)
box('Door latch',(.16,-1.34,.72),(.11,.06,.045),metal)
objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];bpy.context.view_layer.update()
for o in objs:
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
 mod=o.modifiers.new('Triangulate','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=mod.name)
 uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
 for poly in o.data.polygons:
  normal=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(normal[i]))
  for li in poly.loop_indices:
   v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=(v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z))
OUT.parent.mkdir(parents=True,exist_ok=True);bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(OUT),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
# Guarded correction only if the independent derivative audit proves all W reversed.
import sys,struct,importlib.util
sys.path.insert(0,str(ROOT/'ferramentas/structure_completion_batch'));from tangent_check import audit_tangent_basis
spec=importlib.util.spec_from_file_location('gltf_audit',ROOT/'ferramentas/soviet_housing/validate.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
a=module.Audit(OUT);a.container();a.make_views();t=audit_tangent_basis(a);print('RAW_TANGENT',json.dumps(t))
if not t['passed']:
 if not (t['checked_corners'] and t['bad_corners']==t['checked_corners'] and not t['uv_degenerate_triangles'] and not t['attribute_errors'] and t['min_tangent_alignment']>.98 and t['min_signed_bitangent_alignment']<0):raise RuntimeError('Mixed or invalid tangent defect; refusing correction')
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
(OUT.parent/'sources.json').write_text(json.dumps(sources,indent=2),encoding='utf8')
print('STAGED',OUT,hashlib.sha256(OUT.read_bytes()).hexdigest())
