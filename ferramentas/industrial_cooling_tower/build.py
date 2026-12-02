"""Original cooling tower, staged locally in Mixar. No engine import."""
from pathlib import Path
import bpy, math, json, hashlib, sys, struct, importlib.util
ROOT=Path(__file__).resolve().parents[2]
assert json.loads((ROOT/'ferramentas/industrial_cooling_tower/ownership.json').read_text(encoding='utf8'))['owner']=='fountain-follow-on-cooling-tower'
OUT=ROOT/'output/industrial-cooling-tower/candidate.glb'; OUT.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
records=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']; sources=[]
rec=next(r for r in records if r['asset_id']=='concrete_floor_worn_001')
m=bpy.data.materials.new('aged concrete'); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF')
for role,slot in [('diffuse','Base Color'),('normal_opengl',None),('roughness','Roughness')]:
 r=rec['maps'][role]; path=ROOT/r['path']; assert hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256']; sources.append({'asset_id':rec['asset_id'],'role':role,**r,'license':rec['license'],'source':rec['asset_page']})
 t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(str(path),check_existing=True)
 if role!='diffuse': t.image.colorspace_settings.name='Non-Color'
 if slot: m.node_tree.links.new(t.outputs['Color'],p.inputs[slot])
 else:
  n=m.node_tree.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value=.22; m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']); m.node_tree.links.new(n.outputs['Normal'],p.inputs['Normal'])
# Closed shell, two surfaces and end annuli. Z is up in the authoring space.
N=96; H=32; verts=[]
for inside in (False,True):
 for k in range(H+1):
  z=1.55+7.65*k/H; t=k/H; radius=2.60-1.65*t+1.15*t*t-(.18 if inside else 0)
  for j in range(N):
   a=2*math.pi*j/N; verts.append((radius*math.cos(a),radius*math.sin(a),z))
L=(H+1)*N; faces=[]
for k in range(H):
 for j in range(N):
  a=k*N+j; b=k*N+(j+1)%N; c=(k+1)*N+(j+1)%N; d=(k+1)*N+j
  faces.extend([(a,b,c,d),(L+d,L+c,L+b,L+a)])
for j in range(N):
 q=(j+1)%N; faces.extend([(j,L+j,L+q,q),(H*N+j,H*N+q,L+H*N+q,L+H*N+j)])
mesh=bpy.data.meshes.new('hollow concrete shell'); mesh.from_pydata(verts,[],faces); mesh.update(); o=bpy.data.objects.new('SHELL',mesh); bpy.context.collection.objects.link(o); o.data.materials.append(m)
for poly in o.data.polygons:
 if abs(poly.normal.z)<.95: poly.use_smooth=True
# Circular low floor and posts exactly overlapping shell lower annulus.
bpy.ops.mesh.primitive_cylinder_add(vertices=N,radius=2.78,depth=.18,location=(0,0,.09)); o=bpy.context.object; o.name='COLLECTION_FLOOR'; o.data.materials.append(m)
# Low perimeter annulus sits on the floor, retaining visual lower openings.
def ring(name,outer,inner,z0,z1):
 v=[]
 for z in (z0,z1):
  for r in (outer,inner):
   for j in range(N):
    a=2*math.pi*j/N; v.append((r*math.cos(a),r*math.sin(a),z))
 f=[]
 for j in range(N):
  q=(j+1)%N; f.extend([(j,q,2*N+q,2*N+j),(N+q,N+j,3*N+j,3*N+q),(2*N+j,2*N+q,3*N+q,3*N+j),(q,j,N+j,N+q)])
 me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); me.update(); ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob); ob.data.materials.append(m)
ring('LOW_BASE_RING',2.78,2.58,.18,.32)
for i in range(12):
 a=2*math.pi*i/12; r=2.50
 bpy.ops.mesh.primitive_cube_add(size=1,location=(r*math.cos(a),r*math.sin(a),(.18+1.55)/2)); ob=bpy.context.object; ob.name='SUPPORT_%02d'%i; ob.rotation_euler.z=a; ob.dimensions=(.42,.40,1.37); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); ob.data.materials.append(m)
objs=[o for o in bpy.context.scene.objects if o.type=='MESH']; bpy.context.view_layer.update()
for o in objs:
 bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
 mod=o.modifiers.new('Triangulate','TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=mod.name)
 uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
 for poly in o.data.polygons:
  normal=(o.matrix_world.to_3x3()@poly.normal).normalized(); axis=max(range(3),key=lambda i:abs(normal[i]))
  for li in poly.loop_indices:
   v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co; uv.data[li].uv=(v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z))
bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=str(OUT),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
sys.path.insert(0,str(ROOT/'ferramentas/structure_completion_batch')); from tangent_check import audit_tangent_basis
spec=importlib.util.spec_from_file_location('gltf_audit',ROOT/'ferramentas/soviet_housing/validate.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
a=module.Audit(OUT); a.container(); a.make_views(); t=audit_tangent_basis(a); print('RAW_TANGENT',json.dumps(t))
if not t['passed']:
 if not (t['checked_corners'] and t['bad_corners']==t['checked_corners'] and not t['uv_degenerate_triangles'] and not t['attribute_errors'] and t['min_tangent_alignment']>.98 and t['min_signed_bitangent_alignment']<0): raise RuntimeError('Mixed or invalid tangent defect; refusing correction')
 raw=bytearray(OUT.read_bytes()); start=12+8+struct.unpack_from('<I',raw,12)[0]+8; seen=set()
 for mesh in a.doc['meshes']:
  for prim in mesh['primitives']:
   ai=prim['attributes']['TANGENT']
   if ai in seen: continue
   seen.add(ai); ac=a.doc['accessors'][ai]; bv=a.doc['bufferViews'][ac['bufferView']]; assert ac['componentType']==5126 and ac['type']=='VEC4'; off=start+bv.get('byteOffset',0)+ac.get('byteOffset',0); stride=bv.get('byteStride',16)
   for i in range(ac['count']):
    q=off+i*stride+12; struct.pack_into('<f',raw,q,-struct.unpack_from('<f',raw,q)[0])
 OUT.write_bytes(raw); a=module.Audit(OUT); a.container(); a.make_views(); assert audit_tangent_basis(a)['passed']
(OUT.parent/'sources.json').write_text(json.dumps(sources,indent=2),encoding='utf8')
print('STAGED',OUT,hashlib.sha256(OUT.read_bytes()).hexdigest())
