"""Build original static rural watermill, in staging only. Coordinates in metres, Z up.
Run Mixar -b --factory-startup --threads 4 --python-exit-code 5 --python build.py -- output.glb
"""
from pathlib import Path
import bpy, math, json, hashlib, sys, struct, importlib.util
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
assert json.loads((ROOT/'ferramentas/rural_watermill/ownership.json').read_text(encoding='utf8'))['owner']=='fountain-follow-on-watermill'
args=sys.argv[sys.argv.index('--')+1:]; assert len(args)==1
OUT=Path(args[0]).resolve(); assert OUT.parent==(ROOT/'output/rural-watermill').resolve() and OUT.suffix=='.glb'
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
wood=textured('wood_planks'); stone=textured('concrete_floor_worn_001'); tile=textured('roof_slates_02'); plaster=textured('white_plaster_02'); iron=mat('blank dark iron',(.105,.095,.08),.75,.68)
def box(name,loc,dim,m):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=dim; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m); return o
def beam(name,a,b,width,m):
 a,b=Vector(a),Vector(b); o=box(name,(a+b)/2,(width,width,(b-a).length),m); o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler(); return o

# Walls are assembled around true front window and door voids.
box('foundation',(0,0,.20),(4.4,4.4,.4),stone)
box('wall_back',(0,1.9,1.8),(4,.2,2.8),plaster)
box('wall_left',(-1.9,0,1.8),(.2,3.7,2.8),plaster)
box('wall_right',(1.9,0,1.8),(.2,3.7,2.8),plaster)
box('wall_front_left',(-1.55,-1.9,1.8),(.9,.2,2.8),plaster)
box('wall_front_right',(1.75,-1.9,1.8),(.5,.2,2.8),plaster)
box('wall_front_windowbottom',(1.0,-1.9,.85),(1,.2,.9),plaster)
box('wall_front_windowtop',(1.0,-1.9,2.65),(1,.2,1.1),plaster)
# Door opening between x=-1.1 and .5; window between x=.5 and 1.5.
box('door',( -.30,-1.84,1.42),(1.60,.10,2.04),wood)
box('door_lintel',(-.30,-1.9,2.65),(1.60,.2,1.1),plaster)
box('window_glass',(1.0,-1.82,1.68),(.90,.04,.66),iron)
for x in (.52,1.48): box('window_frame',(x,-1.96,1.68),(.09,.10,.85),wood)
for z in (1.27,2.09): box('window_frame',(1,-1.96,z),(1.05,.10,.09),wood)
box('window_cross_v',(1,-1.98,1.68),(.045,.1,.75),wood)
box('window_cross_h',(1,-1.98,1.68),(.95,.1,.045),wood)
for x in (-1.16,.56): box('door_frame',(x,-2.02,1.5),(.12,.16,2.2),wood)
box('door_header',(-.30,-2.02,2.56),(1.85,.16,.13),wood)
for x in (-1.85,1.85):
 for y in (-2.02,2.02): box('corner_timber',(x,y,1.8),(.16,.16,2.8),wood)
# Closed triangular gable solids extruded in Y, normals recalculated.
def gable(name,y):
 verts=[(-2,y-.08,3.2),(2,y-.08,3.2),(0,y-.08,4.45),(-2,y+.08,3.2),(2,y+.08,3.2),(0,y+.08,4.45)]
 faces=[(2,1,0),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)]
 me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update(); ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob); ob.data.materials.append(wood)
 import bmesh
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));
 if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
 bm.to_mesh(me);bm.free()
gable('gable_front',-1.9); gable('gable_back',1.9)
# thick roof slabs meet ridge; slope created by Y-axis rotations.
for side,s in [('left',-1),('right',1)]:
 o=box('roof_'+side,(s*1.07,0,3.84),(2.54,4.55,.16),tile); o.rotation_euler.y=s*math.atan(1.25/2)
 box('gutter_'+side,(s*2.15,0,3.18),(.12,4.65,.12),iron)
box('ridge_flashing',(0,0,4.49),(.18,4.65,.10),iron)
# Wheel plane is YZ; separated rims and spokes with true open sectors.
cy=0; cz=1.55; radius=1.28
def rim_segment(name,x,a,b):
 # Mitered closed annulus sectors butt instead of overlapping square beams.
 inner=radius-.07/math.cos(math.pi/12); outer=radius+.07/math.cos(math.pi/12)
 verts=[(xx,cy+r*math.cos(t),cz+r*math.sin(t)) for xx in (x-.07,x+.07) for r,t in ((inner,a),(outer,a),(outer,b),(inner,b))]
 faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
 ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob);ob.data.materials.append(wood)
 import bmesh
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 assert bm.calc_volume(signed=True)>0
 bm.to_mesh(me);bm.free()
for side,x in [('left',-2.95),('right',-2.47)]:
 for i in range(12):
  a=2*math.pi*i/12; b=2*math.pi*(i+1)/12
  rim_segment('wheel_rim_'+side+'_'+str(i),x,a,b)
 for i in range(8):
  a=2*math.pi*i/8
  # Separate at the hub and inset from the rim's exterior axial faces.
  # The short outer lap is inside the rim, not coplanar with its exterior.
  delta=(a%(math.pi/6))-math.pi/12
  end=(radius*math.cos(math.pi/12)-.07)/math.cos(delta)+.025
  beam('wheel_spoke_'+side+'_'+str(i),(x,cy+.123*math.cos(a),cz+.123*math.sin(a)),(x,cy+end*math.cos(a),cz+end*math.sin(a)),.10,wood)
for i in range(12):
 a=2*math.pi*i/12; y=cy+(radius+.04)*math.cos(a); z=cz+(radius+.04)*math.sin(a)
 o=box('wheel_blade_'+str(i),(-2.71,y,z),(.63,.14,.12),wood);o.rotation_euler.x=a
# Axle horizontal through wheel, on raised timber bearings.
def cylinder(name,loc,radius,depth,material):
 bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=radius,depth=depth,location=loc,rotation=(0,math.pi/2,0));o=bpy.context.object;o.name=name;o.data.materials.append(material)
cylinder('axle',(-2.69,0,1.55),.13,2.0,wood)
for name,x in [('inner',-2.02),('outer',-3.48)]:
 box('bearing_'+name,(x,0,1.42),(.28,.34,.25),iron)
 box('bearing_pedestal_'+name,(x,0,.8075),(.32,.38,.975),wood)
 box('bearing_foot_'+name,(x,0,.16),(.55,.65,.32),stone)
# Short open dry trough above wheel, on two uprights.
box('trough_bottom',(-2.70,.54,3.03),(.62,2.1,.12),wood)
for x in (-3.02,-2.38): box('trough_side',(x,.54,3.20),(.10,2.1,.36),wood)
for y in (.95,1.45):
 box('trough_post',(-3.12,y,1.50),(.14,.14,3.0),wood)
 box('trough_cross',(-2.72,y,2.96),(.90,.16,.14),wood)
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
