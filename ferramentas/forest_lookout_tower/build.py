"""Original exterior tower; staged GLB only. Run with Mixar --python build.py -- OUTPUT.glb."""
from pathlib import Path
import bpy, math, json, hashlib, sys, struct, importlib.util
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
assert json.loads((ROOT/'ferramentas/forest_lookout_tower/ownership.json').read_text(encoding='utf8'))['owner']=='fountain-follow-on-forest-lookout'
args=sys.argv[sys.argv.index('--')+1:]; assert len(args)==1
OUT=Path(args[0]).resolve(); assert OUT.parent== (ROOT/'output/forest-lookout-tower').resolve(); OUT.parent.mkdir(exist_ok=True,parents=True)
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
def mat(name,color,metal=0,rough=.6):
 m=bpy.data.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough; return m
wood=textured('wood_planks'); concrete=textured('concrete_floor_worn_001'); roof=mat('weathered green painted metal',(.13,.22,.19),.65,.48); glass=mat('blue-grey glazing',(.16,.29,.31),.2,.22); trim=mat('dark stained timber trim',(.12,.085,.05),0,.72)
def box(name,loc,dim,m):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=dim; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m); return o
def beam(name,a,b,width,m):
 a,b=Vector(a),Vector(b); o=box(name,(a+b)/2,(width,width,(b-a).length),m); o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler(); return o
for i,(x,y) in enumerate([(x,y) for x in (-1.5,1.5) for y in (-1.5,1.5)]):
 box('Footing_%d'%i,(x,y,.15),(.48,.48,.3),concrete); box('Leg_%d'%i,(x,y,1.55),(.24,.24,2.5),wood)
for y in (-1.5,1.5):
 for k in (-1,1): beam('CrossBrace',(k*1.5,y,.43),(-k*1.5,y,2.75),.13,wood)
for x in (-1.5,1.5):
 for k in (-1,1): beam('CrossBrace',(x,k*1.5,.43),(x,-k*1.5,2.75),.13,wood)
box('Deck',(0,0,2.9),(3.6,3.6,.2),wood)
# Solid walls in segments, genuine apertures. Cabin shell from 3.0 to 5.05.
for side in (-1,1):
 y=side*.94
 for z,h in ((3.4,.8),(4.93,.24)): box('CabinWall_Y',(0,y,z),(1.9,.12,h),wood)
 for x in (-.72,.72): box('CabinWall_Y',(x,y,4.26),(.46,.12,.92),wood)
 box('Glass_Y_%s'%side,(0,y,4.26),(.96,.035,.92),glass)
 # Side windows, except front side contains actual door at negative Y.
 x=side*.94
 for z,h in ((3.4,.8),(4.93,.24)): box('CabinWall_X',(x,0,z),(.12,1.9,h),wood)
 for y2 in (-.72,.72): box('CabinWall_X',(x,y2,4.26),(.12,.46,.92),wood)
 box('Glass_X_%s'%side,(x,0,4.26),(.035,.96,.92),glass)
# Door on front: replace front wall assembly to create a genuine door opening.
for ob in list(bpy.context.scene.objects):
 if ob.name.startswith(('CabinWall_Y','Glass_Y_')) and ob.location.y<0: bpy.data.objects.remove(ob,do_unlink=True)
for x in (-.72,.72): box('CabinWall_front',(x,-.94,3.92),(.46,.12,1.84),wood)
box('CabinWall_front',(0,-.94,4.95),(1.9,.12,.2),wood)
box('Door',(0,-.94,3.92),(.95,.065,1.84),trim)
box('DoorHandle',(.32,-1.0,3.95),(.055,.04,.10),roof)
# roof is a thick four-hip pyramid, with pronounced eaves and hip edge caps
v=[(-1.17,-1.17,5.05),(1.17,-1.17,5.05),(1.17,1.17,5.05),(-1.17,1.17,5.05),(0,0,5.9),(-1.17,-1.17,5.15),(1.17,-1.17,5.15),(1.17,1.17,5.15),(-1.17,1.17,5.15),(0,0,6.0)]
f=[(3,2,1,0)]
for i in range(4):
 j=(i+1)%4; f.extend([(5+i,5+j,9),(i,j,5+j,5+i)])
mesh=bpy.data.meshes.new('hip roof solid'); mesh.from_pydata(v,[],f); mesh.update(); o=bpy.data.objects.new('Roof_Solid',mesh); bpy.context.collection.objects.link(o); o.data.materials.append(roof)
for i in range(4):
 a=v[5+i]; b=v[5+(i+1)%4]; beam('Roof_Edge',a,b,.055,trim); beam('Roof_Hip',a,v[9],.045,roof)
# Deck railing: gap on front, aligned with stairs.
for x in (-1.65,-.62,.62,1.65): box('DeckPost_front',(x,-1.68,3.48),(.10,.10,.96),trim)
for y in (-1.65,0,1.65):
 for x in (-1.68,1.68): box('DeckPost_side',(x,y,3.48),(.10,.10,.96),trim)
for x in (-.82,0,.82): box('DeckPost_back',(x,1.68,3.48),(.10,.10,.96),trim)
for z in (3.45,3.94):
 for x in (-1.13,1.13): box('Guardrail_front',(x,-1.68,z),(1.12,.075,.075),trim)
 for x in (-1.68,1.68): box('Guardrail_side',(x,0,z),(.075,3.4,.075),trim)
 box('Guardrail_back',(0,1.68,z),(3.4,.075,.075),trim)
# Sawtooth solid side stringers with horizontal seats for each tread, grounded at foot.
for side,x in [('L',-.48),('R',.48)]:
 profile=[(-5.0,0),(-4.8,0),(-1.8,2.72)]
 for i in reversed(range(16)):
  z=(i+1)*.1875-.07; ya=-4.8+i*.2; yb=ya-.2; profile.extend([(ya,z),(yb,z)])
 vs=[(xx,y,z) for xx in (x-.09,x+.09) for y,z in profile]; n=len(profile); fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 me=bpy.data.meshes.new('sawtooth stringer'); me.from_pydata(vs,[],fs); me.update(); ob=bpy.data.objects.new('StairStringer_'+side,me); bpy.context.collection.objects.link(ob); ob.data.materials.append(wood)
for i in range(16):
 y=-4.9+i*.2; z=(i+1)*.1875; box('Tread_%02d'%i,(0,y,z-.035),(1.16,.2,.07),wood)
for side,x in [('L',-.54),('R',.54)]:
 for i in (0,5,10,15):
  y=-4.9+i*.2; z=(i+1)*.1875; box('StairPost_'+side,(x,y,z+.45),(.075,.075,.9),trim)
 for h in (.45,.9): beam('StairHandrail_'+side,(x,-4.9,.1875+h),(x,-1.9,3+h),.075,trim)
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
print('STAGED',OUT,hashlib.sha256(OUT.read_bytes()).hexdigest())
