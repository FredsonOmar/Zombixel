"""Build original static mine vignette, in staging only. Coordinates in metres, Z up.
Run Mixar -b --factory-startup --threads 4 --python-exit-code 5 --python build.py -- output.glb
"""
from pathlib import Path
import bpy, math, json, hashlib, sys, struct, importlib.util
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
assert json.loads((ROOT/'ferramentas/timber_mine_entrance/ownership.json').read_text(encoding='utf8'))['owner']=='fountain-follow-on-mine-entrance'
args=sys.argv[sys.argv.index('--')+1:]; assert len(args)==1
OUT=Path(args[0]).resolve(); assert OUT.parent==(ROOT/'output/timber-mine-entrance').resolve() and OUT.suffix=='.glb'
OUT.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
records=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']; sources=[]
def textured(asset):
 rec=next(r for r in records if r['asset_id']==asset); m=bpy.data.materials.new(asset); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF')
 for role,slot in [('diffuse','Base Color'),('normal_opengl',None),('roughness','Roughness')]:
  r=rec['maps'][role]; path=ROOT/r['path']; assert hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256'],str(path)
  sources.append({'asset_id':asset,'role':role,**r,'license':rec['license'],'source':rec['asset_page']})
  t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(str(path),check_existing=True)
  if role!='diffuse': t.image.colorspace_settings.name='Non-Color'
  if slot: m.node_tree.links.new(t.outputs['Color'],p.inputs[slot])
  else:
   n=m.node_tree.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value=.22; m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']); m.node_tree.links.new(n.outputs['Normal'],p.inputs['Normal'])
 return m
def mat(name,color,metal=0,rough=.7):
 m=bpy.data.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough; return m
wood=textured('wood_planks'); rock=textured('gravel'); stone=textured('concrete_floor_worn_001'); iron=mat('blank dark iron',(.105,.095,.08),.75,.68)
def box(name,loc,dim,m):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=dim; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m); return o
def beam(name,a,b,width,m):
 a,b=Vector(a),Vector(b); o=box(name,(a+b)/2,(width,width,(b-a).length),m); o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler(); return o
# The visible portal is y=0. Interior extends to y=3.0; frames sit at y=0,1.15,2.30.
for i,y in enumerate((0,1.15,2.30)):
 for side,x in [('left',-1.30),('right',1.30)]:
  box(f'shoe_{i}_{side}',(x,y,.16),(.44,.48,.32),stone)
  box(f'jamb_{i}_{side}',(x,y,1.63),(.27,.28,2.62),wood) # base .32; top 2.94
  box(f'plate_{i}_{side}',(x,y-.147,2.77),(.30,.018,.20),iron)
 box(f'lintel_{i}',(0,y,3.075),(2.96,.30,.27),wood) # bottom 2.94
for side,s in [('left',-1),('right',1)]:
 beam('brace_'+side,(s*1.30,-.18,2.14),(s*.70,-.18,3.02),.18,wood)
 box('plate_brace_'+side,(s*1.25,-.29,2.22),(.19,.018,.19),iron)
# Each rock solid is an irregular closed slab with a faceted inner face. Stable analytic noise.
def rough(name,nu,nv,point,outer,material):
 verts=[]
 for surface in range(2):
  for j in range(nv+1):
   for i in range(nu+1):
    u=i/nu; v=j/nv
    noise=.055*math.sin(i*11.73+j*7.19)+.035*math.sin(i*3.8-j*12.5)
    verts.append(point(u,v,noise) if surface==0 else outer(u,v))
 n=(nu+1)*(nv+1); faces=[]
 for j in range(nv):
  for i in range(nu):
   a=j*(nu+1)+i; b=a+1; c=a+nu+2; d=a+nu+1
   faces.extend([(a,b,c),(a,c,d),(n+c,n+b,n+a),(n+d,n+c,n+a)])
 edge=list(range(nu+1))+[j*(nu+1)+nu for j in range(1,nv+1)]+[nv*(nu+1)+i for i in range(nu-1,-1,-1)]+[j*(nu+1) for j in range(nv-1,0,-1)]
 for k,a in enumerate(edge):
  b=edge[(k+1)%len(edge)]; faces.append((a,n+a,n+b,b))
 me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
 # Closed slabs on opposite sides have opposite sweep orientation. Repair source
 # winding before UV/tangent generation, after the frozen export exposed two
 # negative-volume solids (right wall and roof).
 import bmesh
 bm=bmesh.new(); bm.from_mesh(me)
 assert all(edge.is_manifold for edge in bm.edges),name
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 if bm.calc_volume(signed=True)<0: bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
 assert bm.calc_volume(signed=True)>0,name
 bm.to_mesh(me); bm.free(); me.update()
 ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob); ob.data.materials.append(material)
# Keep inner gallery and timber unchanged; deform only the exposed rock shell.
# A tapered profile and independent low-frequency facets break all box outlines.
for side,s in [('left',-1),('right',1)]:
 rough('rock_'+side,12,10,lambda u,v,n,s=s:(s*(1.52+n),3*u,3.22*v),
       lambda u,v,s=s:(s*(2.38-.36*v+.17*math.sin(11*v+4*u)+.10*math.sin(23*v-13*u)),
                       3*u-(1-u)*(.18+.11*math.sin(15*v+2*s)),
                       3.22*v+.07*math.sin(16*u+13*v)*math.sin(math.pi*v)),rock)
rough('rock_ceiling',16,12,lambda u,v,n:(-2.4+4.8*u,3*v,3.24+n),
      lambda u,v:(-2.15+4.3*u,3*v-(1-v)*(.18+.10*math.sin(17*u)),
                  3.61+.52*math.sin(math.pi*u)**2+.16*math.sin(13*u+7*v)+.09*math.sin(31*u-18*v)),rock)
rough('rock_rear',16,12,lambda u,v,n:(-2.4+4.8*u,3.0+n*.3,3.78*v),
      lambda u,v:((-2.4+4.8*u)*(1-.12*v),3.29+.15*math.sin(15*u+9*v)+.08*math.sin(33*u-17*v),
                  3.78*v+.20*v*math.sin(14*u)+.09*v*math.sin(29*u)),rock)
box('floor',(0,1.50,-.09),(4.8,3.22,.18),rock)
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
sys.dont_write_bytecode=True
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
 OUT.write_bytes(raw); a=module.Audit(OUT); a.container(); a.make_views(); t=audit_tangent_basis(a); assert t['passed']
(OUT.parent/'sources.json').write_text(json.dumps(sources,indent=2),encoding='utf8')
print('TANGENT_FINAL',json.dumps(t)); print('OBJECTS',json.dumps(sorted(o.name for o in objs))); print('STAGED',OUT,hashlib.sha256(OUT.read_bytes()).hexdigest())
