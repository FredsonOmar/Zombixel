"""Build one staged original bicycle shelter with local Mixar/bpy."""
from pathlib import Path
import bpy, math, json, hashlib, sys, struct, importlib.util
ROOT=Path(__file__).resolve().parents[2]
assert json.loads((ROOT/'ferramentas/bicycle_parking_shelter/ownership.json').read_text(encoding='utf8'))['owner']=='fountain-follow-on-bicycle-shelter'
OUT=ROOT/'output/bicycle-parking-shelter/candidate.glb'; OUT.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
records=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']; sources=[]
def textured(asset):
 rec=next(r for r in records if r['asset_id']==asset); m=bpy.data.materials.new(asset); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF')
 for role,slot in [('diffuse','Base Color'),('normal_opengl',None),('roughness','Roughness')]:
  r=rec['maps'][role]; path=ROOT/r['path']; assert hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256']; sources.append({'asset_id':asset,'role':role,**r,'license':rec['license'],'source':rec['asset_page']})
  t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(str(path),check_existing=True)
  if role!='diffuse': t.image.colorspace_settings.name='Non-Color'
  if slot: m.node_tree.links.new(t.outputs['Color'],p.inputs[slot])
  else:
   n=m.node_tree.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value=.22; m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']); m.node_tree.links.new(n.outputs['Normal'],p.inputs['Normal'])
 return m
def metal(name,color,metallic,rough):
 m=bpy.data.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Metallic'].default_value=metallic; p.inputs['Roughness'].default_value=rough; return m
concrete=textured('concrete_floor_worn_001'); steel=metal('painted steel charcoal',(0.075,.12,.13),.72,.37); roofmat=metal('muted blue green roof',(.18,.31,.30),.65,.43); rackmat=metal('galvanized bicycle tubes',(.43,.47,.45),.85,.28); joint=metal('concrete joints',(.18,.18,.16),0,.9)
def box(name,loc,dim,mat):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=dim; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(mat); return o
box('PAD',(0,0,.06),(5,3,.12),concrete)
for i,x in enumerate((-1.66,-.83,0,.83,1.66)): box('JOINT_%d'%i,(x,0,.1206),(.013,2.94,.001),joint)
def bottom(y): return 2.14+.26*(1-(y/1.5)**2)
# Closed roof sheet: two surface grids plus perimeter, real material thickness.
N=24; verts=[]
for dz in (0,.10):
 for x in (-2.5,2.5):
  for j in range(N+1):
   y=-1.5+3*j/N; verts.append((x,y,bottom(y)+dz))
k=N+1; faces=[]
for j in range(N):
 faces += [(j,j+1,k+j+1,k+j),(2*k+j,3*k+j,3*k+j+1,2*k+j+1),(j,2*k+j,2*k+j+1,j+1),(k+j,k+j+1,3*k+j+1,3*k+j)]
faces += [(0,k,3*k,2*k),(N,2*k+N,3*k+N,k+N)]
mesh=bpy.data.meshes.new('arched roof solid'); mesh.from_pydata(verts,[],faces); mesh.update(); o=bpy.data.objects.new('ROOF',mesh); bpy.context.collection.objects.link(o); o.data.materials.append(roofmat)
for i,(x,y) in enumerate([(x,y) for x in (-2.12,2.12) for y in (-1.15,1.15)]):
 z=bottom(y); box('POST_%d'%i,(x,y,(.12+z)/2),(.12,.12,z-.12),steel)
 # Base collar is decorative but bottom of post itself contacts slab.
 box('POST_BASE_%d'%i,(x,y,.135),(.20,.20,.03),steel)
for i,y in enumerate((-1.52,1.52)):
 box('GUTTER_%d'%i,(0,y,2.14),(5.05,.10,.11),steel)
 box('GUTTER_RIM_%d'%i,(0,y+(-.06 if y<0 else .06),2.20),(5.05,.025,.025),rackmat)
# Curved steel loops swept in YZ plane: twelve ends land on pad.
for i in range(6):
 x=-1.8+i*.72; points=[(-.68,.12),(-.68,.75)]
 for j in range(1,9):
  a=math.pi-j*math.pi/16; points.append((-.49+.19*math.cos(a),.75+.19*math.sin(a)))
 points.append((.49,.94))
 for j in range(1,9):
  a=math.pi/2-j*math.pi/16; points.append((.49+.19*math.cos(a),.75+.19*math.sin(a)))
 points.append((.68,.12)); vs=[]; seg=10; radius=.037
 for q,(y,z) in enumerate(points):
  prev=points[max(0,q-1)]; nxt=points[min(len(points)-1,q+1)]; dy=nxt[0]-prev[0]; dz=nxt[1]-prev[1]; l=math.hypot(dy,dz); ny,nz=-dz/l,dy/l
  for j in range(seg):
   a=2*math.pi*j/seg; vs.append((x+radius*math.cos(a),y+radius*math.sin(a)*ny,z+radius*math.sin(a)*nz))
 fs=[]
 for q in range(len(points)-1):
  for j in range(seg): fs.append((q*seg+j,q*seg+(j+1)%seg,(q+1)*seg+(j+1)%seg,(q+1)*seg+j))
 fs.extend([tuple(reversed(range(seg))),tuple((len(points)-1)*seg+j for j in range(seg))])
 mesh=bpy.data.meshes.new('loop'); mesh.from_pydata(vs,[],fs); mesh.update(); o=bpy.data.objects.new('RACK_%d'%i,mesh); bpy.context.collection.objects.link(o); o.data.materials.append(rackmat)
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
 for m in a.doc['meshes']:
  for prim in m['primitives']:
   ai=prim['attributes']['TANGENT']
   if ai in seen: continue
   seen.add(ai); ac=a.doc['accessors'][ai]; bv=a.doc['bufferViews'][ac['bufferView']]; assert ac['componentType']==5126 and ac['type']=='VEC4'; off=start+bv.get('byteOffset',0)+ac.get('byteOffset',0); stride=bv.get('byteStride',16)
   for i in range(ac['count']):
    q=off+i*stride+12; struct.pack_into('<f',raw,q,-struct.unpack_from('<f',raw,q)[0])
 OUT.write_bytes(raw); a=module.Audit(OUT); a.container(); a.make_views(); assert audit_tangent_basis(a)['passed']
(OUT.parent/'sources.json').write_text(json.dumps(sources,indent=2),encoding='utf8')
config={'tolerance':.015,'slab':'PAD','roof':'ROOF','posts':['POST_%d'%i for i in range(4)],'racks':['RACK_%d'%i for i in range(6)],'roof_axis':2,'rack_axis':2,'roof_min_rise':.12,'roof_min_thickness':.09}
(OUT.parent/'geometry-config.json').write_text(json.dumps(config,indent=2),encoding='utf8')
print('STAGED',OUT,hashlib.sha256(OUT.read_bytes()).hexdigest())
