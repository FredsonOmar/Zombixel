"""Original static chimney, authored locally with Mixar/bpy. Stages GLB only."""
from pathlib import Path
import bpy, math, json, hashlib
ROOT=Path(__file__).resolve().parents[2]
assert json.loads((ROOT/'ferramentas/concrete_sports_bleachers/ownership.json').read_text(encoding='utf8'))['owner']=='fountain-follow-on-continuous-batch'
OUT=ROOT/'output/concrete-sports-bleachers/candidate.glb'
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
concrete=material('concrete_floor_worn_001')
metal=bpy.data.materials.new('Guardrail dark metal');metal.diffuse_color=(.105,.12,.13,1);metal.use_nodes=True;p=metal.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=metal.diffuse_color;p.inputs['Metallic'].default_value=.65;p.inputs['Roughness'].default_value=.6
def box(name,loc,dim,mat):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat);return o
# Five seating tiers, each split by the unobstructed central stair.
for r in range(5):
 top=.5+r*.4
 for side,x in [('Left',-2.85),('Right',2.85)]:
  box(f'Seat row {r+1} {side}',(x,r*.8+.4,top-.09),(4.3,.8,.18),concrete)
  box(f'Support row {r+1} {side}',(x,r*.8+.4,(top-.18)/2),(3.9,.62,top-.18),concrete)
# Each step has its own nonoverlapping footprint and is founded on the ground.
for s in range(10):
 top=.3+s*.2
 box(f'Aisle step {s+1}',(0,s*.4+.2,top/2),(1.4,.4,top),concrete)
box('Rear platform',(0,4.35,1.05),(10,.7,2.1),concrete)
# Metal guard rails sit on the platform and outer ends; the front stays open.
for x in (-4.9,4.9):
 box(f'Rear post {x}',(x,4.62,2.65),(.09,.09,1.1),metal)
 box(f'Side rear post {x}',(x,4.05,2.65),(.09,.09,1.1),metal)
 box(f'Side guard {x}',(x,4.34,3.16),(.09,.66,.09),metal)
box('Rear guard',(0,4.62,3.16),(9.9,.09,.09),metal)
for x in (-2.5,0,2.5):box(f'Rear intermediate post {x}',(x,4.62,2.65),(.07,.07,1.1),metal)
for side,x in [('Left',-4.95),('Right',4.95)]:
 for r in range(5):
  z=.5+r*.4
  for d in (.08,.72): box(f'Side post {side} {r} {d}',(x,r*.8+d,z+.51),(.08,.08,1.02),metal)
  box(f'Side rail {side} {r}',(x,r*.8+.4,z+1.02),(.08,.72,.08),metal)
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
