"""Local authored closed freight container. Mixar background; output staging only."""
from pathlib import Path
import bpy, bmesh, math, json, sys, struct, hashlib, importlib.util
ROOT=Path(__file__).resolve().parents[2]
assert json.loads((ROOT/'ferramentas/freight_storage_container/ownership.json').read_text(encoding='utf8'))['owner']=='fountain-follow-on-freight-container'
OUT=Path(sys.argv[sys.argv.index('--')+1]).resolve()
assert OUT.parent==(ROOT/'output/freight-storage-container').resolve() and OUT.name in ('container_a.glb','container_b.glb')
OUT.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def mat(n,c,metal=.5,rough=.76):
 m=bpy.data.materials.new(n);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
paint=mat('Muted green grey painted steel',(.23,.32,.30)); edge=mat('Frame painted steel',(.16,.23,.22)); iron=mat('Dark steel hardware',(.09,.12,.12),.7)
def box(n,pos,dim,m):
 bpy.ops.mesh.primitive_cube_add(size=1,location=pos);o=bpy.context.object;o.name=n;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);return o
def solid(n,verts,faces,m):
 me=bpy.data.meshes.new(n);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);o.data.materials.append(m);bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));assert bm.calc_volume(signed=True)>0;bm.to_mesh(me);bm.free();return o
def profile(n,axis,coord0,coord1,profile,m):
 # Remove coincident profile points to avoid degenerate edges and UV triangles.
 clean=[]
 for point in profile:
  if not clean or any(abs(a-b)>1e-8 for a,b in zip(point,clean[-1])): clean.append(point)
 if all(abs(a-b)<1e-8 for a,b in zip(clean[0],clean[-1])):clean.pop()
 profile=clean
 verts=[(x,y,z) if axis=='y' else (y,x,z) for z in (coord0,coord1) for x,y in profile];N=len(profile)
 faces=[tuple(reversed(range(N))),tuple(range(N,2*N))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]
 return solid(n,verts,faces,m)
def wall(n,axis,side,L,count):
 # corrugated sheet with solid inside face and trapezoid outer profile
 p=[(-L/2,side*1.095),(L/2,side*1.095)]
 for i in range(count-1,-1,-1):
  a=-L/2+L*i/count; w=L/count
  p.extend([(a+w,side*1.12),(a+w*.78,side*1.17),(a+w*.22,side*1.17),(a,side*1.12)])
 return profile(n,axis,.19,2.38,p,paint)
# base and corner framework
box('floor',(0,0,.095),(5.72,2.08,.19),edge)
for x in (-2.93,2.93):
 for y in (-1.12,1.12):
  box('corner_post',(x,y,1.3),(.14,.16,2.6),edge)
for y in (-1.12,1.12):
 box('lower_long_rail',(0,y,.095),(5.72,.16,.19),edge)
 box('upper_long_rail',(0,y,2.49),(5.72,.16,.22),edge)
for x in (-2.93,2.93):
 box('end_bottom_rail',(x,0,.095),(.14,2.08,.19),edge)
 box('end_top_rail',(x,0,2.49),(.14,2.08,.22),edge)
wall('long_wall_left','y',-1,5.72,24);wall('long_wall_right','y',1,5.72,24)
# back wall corrugation along y, separate from corners; position on +X
p=[(-1.04,2.84),(1.04,2.84)]
for i in range(8-1,-1,-1):
 a=-1.04+2.08*i/8;w=2.08/8;p.extend([(a+w,2.88),(a+w*.78,2.93),(a+w*.22,2.93),(a,2.88)])
profile('back_corrugated','x',.19,2.38,p,paint)
# closed roof, crowned continuous extrusion; edge meets top frame.
verts=[]
for x in (-2.86,2.86):
 for y,z in [(-1.04,2.4),(1.04,2.4),(1.04,2.57),(0,2.60),(-1.04,2.57)]:verts.append((x,y,z))
solid('crowned_roof',verts,[(4,3,2,1,0),(5,6,7,8,9)]+[(i,(i+1)%5,(i+1)%5+5,i+5) for i in range(5)],paint)
for x in [i*.34 for i in range(-8,9)]:
 # Each rib follows the actual crown; a level box floated at both ends.
 low=2.60-.03*.98/1.04
 section=[(-.98,low),(0,2.60),(.98,low),(.98,low+.035),(0,2.635),(-.98,low+.035)]
 verts=[(xx,y,z) for xx in (x-.0225,x+.0225) for y,z in section]
 solid('roof_rib',verts,[tuple(reversed(range(6))),tuple(range(6,12))]+[(i,(i+1)%6,(i+1)%6+6,i+6) for i in range(6)],edge)
# closed end doors consist of inset backing and perimeter frame in front of it
for sign in (-1,1):
 y=sign*.52
 box('door_panel_'+str(sign),(-2.885,y,1.29),(.09,1.02,2.18),paint)
 for yy in (y-.48,y+.48):box('door_stile',(-2.95,yy,1.29),(.04,.06,2.2),edge)
 for z in (.22,2.36):box('door_crossbar',(-2.95,y,z),(.04,.90,.06),edge)
 for z in (.75,1.30,1.85):box('door_panel_rail',(-2.95,y,z),(.04,.90,.045),edge)
 # bars held by feet that reach front surface of panel
 for yy in (y-.25,y+.25):
  box('locking_bar',(-3.045,yy,1.30),(.065,.045,2.08),iron)
  for z in (.38,1.15,2.20):box('bar_bracket',(-2.99,yy,z),(.12,.11,.10),iron)
 for z in (.40,1.25,2.16):
  yy=sign*1.02
  box('hinge_leaf',(-2.99,yy,z),(.09,.16,.12),iron)
  box('hinge_knuckle',(-3.05,yy,z),(.08,.10,.17),iron)
objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];bpy.context.view_layer.update()
for o in objs:
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
 mod=o.modifiers.new('Triangulate','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=mod.name)
 uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
 for poly in o.data.polygons:
  normal=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(normal[i]))
  for li in poly.loop_indices:
   v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=(v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z))
bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(OUT),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT/'ferramentas/structure_completion_batch'));from tangent_check import audit_tangent_basis
spec=importlib.util.spec_from_file_location('gltf_audit',ROOT/'ferramentas/soviet_housing/validate.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
a=module.Audit(OUT);a.container();a.make_views();t=audit_tangent_basis(a)
if not t['passed']:
 if not (t['checked_corners'] and t['bad_corners']==t['checked_corners'] and not t['uv_degenerate_triangles'] and not t['attribute_errors'] and t['min_tangent_alignment']>.98 and t['min_signed_bitangent_alignment']<0):raise RuntimeError('Mixed or invalid tangent defect: '+str(t))
 raw=bytearray(OUT.read_bytes());start=12+8+struct.unpack_from('<I',raw,12)[0]+8;seen=set()
 for m in a.doc['meshes']:
  for prim in m['primitives']:
   ai=prim['attributes']['TANGENT']
   if ai in seen:continue
   seen.add(ai);ac=a.doc['accessors'][ai];bv=a.doc['bufferViews'][ac['bufferView']];assert ac['componentType']==5126 and ac['type']=='VEC4';off=start+bv.get('byteOffset',0)+ac.get('byteOffset',0);stride=bv.get('byteStride',16)
   for i in range(ac['count']):
    q=off+i*stride+12;struct.pack_into('<f',raw,q,-struct.unpack_from('<f',raw,q)[0])
 OUT.write_bytes(raw);a=module.Audit(OUT);a.container();a.make_views();t=audit_tangent_basis(a);assert t['passed']
print('STAGED',OUT,hashlib.sha256(OUT.read_bytes()).hexdigest(),'objects',len(objs),'tangent',t)
