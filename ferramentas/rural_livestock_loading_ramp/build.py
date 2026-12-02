"""Original livestock loading ramp, authored locally with Mixar/bpy. Stages GLB only."""
from pathlib import Path
import bpy, math, json, hashlib
ROOT=Path(__file__).resolve().parents[2]
assert json.loads((ROOT/'ferramentas/rural_livestock_loading_ramp/ownership.json').read_text(encoding='utf8'))['owner']=='fountain-follow-on-continuous-batch'
OUT=ROOT/'output/rural-livestock-loading-ramp/candidate.glb'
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
wood=material('wood_planks')
def box(name,loc,dim,mat,angle=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.rotation_euler.y=angle;o.data.materials.append(mat);return o
verts=[(-3,-1.2,0),(-3,1.2,0),(2,1.2,0),(2,-1.2,0),(-3,-1.2,.15),(-3,1.2,.15),(2,1.2,1.15),(2,-1.2,1.15)]
faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(3,7,6,2),(0,4,7,3),(1,2,6,5)]
mesh=bpy.data.meshes.new('ramp solid');mesh.from_pydata(verts,[],faces);mesh.update();o=bpy.data.objects.new('BODY_RAMP',mesh);bpy.context.collection.objects.link(o);o.data.materials.append(concrete)
box('BODY_PLATFORM',(2.5,0,.575),(1,2.4,1.15),concrete)
angle=-math.atan(.2)
for i in range(19):
 x=-2.72+i*.25;z=.15+.2*(x+3)
 box('GRIP_%02d'%i,(x,0,z+.012),(.045,1.8,.024),concrete,angle)
for side,y in [('L',1.08),('R',-1.08)]:
 for i,x in enumerate((-2.65,-1.25,.2,1.7,2.7)):
  h=.15+.2*(x+3) if x<2 else 1.15
  post=box('POST_%s_%d'%(side,i),(x,y,h+.53),(.14,.14,1.06),wood)
  # Match the actual inclined deck exactly at every point of the lower face.
  if x<2:
   for v in post.data.vertices:
    if v.co.z<0:v.co.z+=.2*v.co.x
   post.data.update()
 for j,offset in enumerate((.55,.98)):
  x=(-2.65+1.8)/2;h=.15+.2*(x+3)
  box('RAIL_%s_%d'%(side,j),(x,y,h+offset),(4.45/math.cos(angle),.11,.11),wood,angle)
  box('RAIL_%s_%d'%(side,j+2),(2.25,y,1.15+offset),(.9,.11,.11),wood)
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
