"""Original shelter props; run in Mixar background. No shared outputs."""
import bpy, math, json, hashlib, sys, os
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[4]
DEST=ROOT/'assets/environment_3d/structure_completion_batch/shelter/furniture'
OUT=ROOT/'output/structure-completion-batch/shelter/furniture'
DEST.mkdir(parents=True,exist_ok=True); OUT.mkdir(parents=True,exist_ok=True)
assert json.loads((ROOT/'ferramentas/structure_completion_batch/ownership.json').read_text())['owner']=='hospital-entrance-nursing-treatment-sequence'

def mat(n,c,metal=0,rough=.8):
 m=bpy.data.materials.new(n); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough; return m
wood=mat('Wood artistic untextured',(.26,.14,.065)); darkwood=mat('Dark wood untextured',(.13,.067,.027)); cloth=mat('Canvas untextured',(.29,.29,.22)); blanket=mat('Blanket untextured',(.17,.21,.15)); iron=mat('Iron untextured',(.12,.13,.12),.65,.62)
maps=ROOT/'assets/residential_quality/textures/wood_planks'
for material in (wood,darkwood):
 material.name='Wood PBR' if material==wood else 'Dark wood PBR'
 nodes=material.node_tree.nodes; links=material.node_tree.links; shader=nodes.get('Principled BSDF')
 for suffix,slot in (('diff','Base Color'),('rough','Roughness'),('nor_gl','Normal')):
  tex=nodes.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(str(maps/('wood_planks_'+suffix+'_1k.jpg')),check_existing=True); tex.image.pack()
  if suffix!='diff': tex.image.colorspace_settings.name='Non-Color'
  if suffix=='nor_gl':
   normal=nodes.new('ShaderNodeNormalMap'); normal.inputs['Strength'].default_value=.65; links.new(tex.outputs['Color'],normal.inputs['Color']); links.new(normal.outputs['Normal'],shader.inputs[slot])
  else: links.new(tex.outputs['Color'],shader.inputs[slot])
wear=mat('Exposed scuffed wood',(.075,.035,.014),rough=.96)
def box(n,p,s,m):
 bpy.ops.mesh.primitive_cube_add(size=1,location=p); o=bpy.context.object; o.name=n; o.dimensions=s; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m); return o
def rod(n,a,b,r,m):
 a,b=Vector(a),Vector(b); v=b-a; bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=r,depth=v.length,location=(a+b)*.5); o=bpy.context.object; o.name=n; o.rotation_euler=v.to_track_quat('Z','Y').to_euler(); o.data.materials.append(m)
def bed():
 for x in (-.89,.89):
  for y in (-.36,.36): box('foot', (x,y,.22),(.10,.10,.44),darkwood)
 for y in (-.36,.36): box('side rail',(0,y,.37),(1.78,.08,.16),wood)
 for x in (-.89,.89): box('end rail',(x,0,.37),(.10,.62,.16),wood)
 for x in (-.72,-.48,-.24,0,.24,.48,.72): box('slat',(x,0,.45),(.12,.68,.04),wood)
 box('mattress',(0,0,.535),(1.75,.68,.13),cloth); box('blanket',(.29,0,.615),(1.1,.68,.03),blanket); box('pillow',(-.65,0,.63),(.35,.53,.06),cloth)
 for y in (-.36,.36): box('head upright',(-.99,y,.60),(.10,.10,1.2),darkwood)
 for z in (.70,.94): box('head board',(-.99,0,z),(.065,.62,.15),wood)
def bench(abandoned):
 for x in (-.75,.75):
  for y in (-.30,.30): box('foot',(x,y,.41),(.11,.11,.82),darkwood)
 for y in (-.30,.30): box('long stretcher',(0,y,.23),(1.5,.07,.10),wood)
 for x in (-.75,.75): box('cross stretcher',(x,0,.23),(.07,.60,.10),wood)
 for y in (-.24,0,.24): box('top plank',(0,y,.86),(1.75,.23,.08),wood)
 for x in (-.75,.75): box('back upright',(x,.33,1.13),(.07,.07,.50),darkwood)
 box('back rail',(0,.33,1.31),(1.43,.07,.10),wood)
 if abandoned:
  # Thin, non-coplanar, irregularly placed exposed scratches on the plank tops.
  for i,(x,y,length,angle) in enumerate([(-.53,-.19,.27,.08),(-.22,-.24,.34,-.04),(.18,-.18,.25,.14),(.46,.03,.30,-.08),(-.40,.05,.21,.10),(.05,.24,.34,.02),(.60,.21,.19,-.11),(-.65,.24,.17,.06)]):
   scratch=box('weathered scrape %02d'%i,(x,y,.904),(length,.018,.006),wear); scratch.rotation_euler.z=angle
 if not abandoned:
  box('tool tray',(.48,.18,.93),(.34,.19,.06),darkwood)
  rod('vise fixed post',(-.54,-.29,.89),(-.54,-.29,1.02),.04,iron)
  box('vise jaws',(-.54,-.29,1.03),(.20,.12,.06),iron)
def post():
 box('buried-base foot',(0,0,.06),(.55,.55,.12),darkwood)
 box('vertical post',(0,0,.78),(.17,.17,1.45),wood)
 for z in (.70,1.15):
  # ring in plane XZ, front of post
  R=.105
  for i in range(24):
   a=2*math.pi*i/24; b=2*math.pi*(i+1)/24
   rod('tie ring',(R*math.cos(a),-.115,z+R*math.sin(a)),(R*math.cos(b),-.115,z+R*math.sin(b)),.012,iron)
  rod('ring fixing',(0,-.08,z+.105),(0,-.125,z+.105),.025,iron)

def run(id,state,fn):
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False); fn()
 objects=list(bpy.context.scene.objects)
 for o in objects:
  bpy.context.view_layer.objects.active=o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
  mod=o.modifiers.new('triangulate','TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=mod.name)
  uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for f in o.data.polygons:
   normal=(o.matrix_world.to_3x3()@f.normal).normalized(); axis=max(range(3),key=lambda k:abs(normal[k]))
   for li in f.loop_indices:
    p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co
    uv.data[li].uv=(p.x,p.y) if axis==2 else ((p.x,p.z) if axis==1 else (p.y,p.z))
 bpy.ops.object.select_all(action='SELECT'); path=DEST/(id+'_'+state+'.glb')
 bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_yup=True,export_apply=True,export_tangents=True)
 # The independent triangle/UV audit measured reversed handedness on every corner.
 # Correct only this export's W, before reimport and render; direction XYZ is unchanged.
 import struct
 raw=bytearray(path.read_bytes()); jlen=struct.unpack_from('<I',raw,12)[0]; doc=json.loads(raw[20:20+jlen]); binary=20+jlen+8; seen=set()
 for mesh in doc['meshes']:
  for prim in mesh['primitives']:
   idx=prim['attributes']['TANGENT']
   if idx in seen: continue
   seen.add(idx); a=doc['accessors'][idx]; view=doc['bufferViews'][a['bufferView']]; assert a['componentType']==5126 and a['type']=='VEC4'; offset=binary+view.get('byteOffset',0)+a.get('byteOffset',0); stride=view.get('byteStride',16)
   for i in range(a['count']):
    at=offset+i*stride+12; w=struct.unpack_from('<f',raw,at)[0]; assert abs(abs(w)-1)<1e-6; struct.pack_into('<f',raw,at,-w)
 path.write_bytes(raw)
 if os.environ.get('STRUCTURE_SKIP_RENDER')=='1':
  print('EXPORTED',path,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True);return
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False); bpy.ops.import_scene.gltf(filepath=str(path))
 meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']; points=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]; lo=Vector([min(p[i] for p in points) for i in range(3)]); hi=Vector([max(p[i] for p in points) for i in range(3)]); center=(lo+hi)*.5; span=max(hi-lo)
 feet=[o for o in meshes if o.name.startswith('foot') or o.name.startswith('buried-base foot')]; foot_bounds=[]
 for o in feet:
  pts=[o.matrix_world@Vector(c) for c in o.bound_box]; foot_bounds.append({'name':o.name,'min_z':min(v.z for v in pts)})
 bpy.ops.object.camera_add(location=center+Vector((1.8,-2.6,1.8))*span); cam=bpy.context.object; cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.type='ORTHO'; cam.data.ortho_scale=span*1.65; bpy.context.scene.camera=cam
 bpy.ops.object.light_add(type='AREA',location=center+Vector((0,-2,3))*span); lamp=bpy.context.object; lamp.data.energy=500*span*span; lamp.data.shape='DISK'; lamp.data.size=4*span; lamp.rotation_euler=(center-lamp.location).to_track_quat('-Z','Y').to_euler()
 scene=bpy.context.scene; scene.render.engine='CYCLES'; scene.cycles.samples=16; scene.world.color=(.32,.32,.32); scene.render.resolution_x=900; scene.render.resolution_y=720; scene.render.resolution_percentage=100; scene.render.image_settings.file_format='PNG'; image=OUT/(id+'_'+state+'.png'); scene.render.filepath=str(image); bpy.ops.render.render(write_still=True)
 rec={'id':id,'state':state,'glb':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'render':str(image.relative_to(ROOT)),'render_sha256':hashlib.sha256(image.read_bytes()).hexdigest(),'reimported_meshes':len(meshes),'bounds_mixar_z_up_m':[list(lo),list(hi)],'feet_bounds':foot_bounds,'source':'Original script-authored bpy geometry; reuses existing local wood albedo, OpenGL normal and roughness maps.','limits':['artistic dimensions','cloth and metal use scalar materials','Godot import, collisions, LOD, gameplay and aesthetic approval pending']}
 (OUT/(id+'_'+state+'.json')).write_text(json.dumps(rec,indent=2),encoding='utf8'); print('FINISHED',id,state,flush=True)

jobs=[('shelter_bed','intact',bed),('shelter_workbench','installed',lambda:bench(False)),('shelter_workbench','abandoned',lambda:bench(True)),('walker_tie_post','intact',post)]
import sys
selected=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for id,state,fn in jobs:
 if not selected or id+'_'+state in selected: run(id,state,fn)
