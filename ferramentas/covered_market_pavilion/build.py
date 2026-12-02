"""Original pavilion geometry; Mixar/bpy; writes only designated staging path."""
import bpy, bmesh, os, json, hashlib
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2]
claim=json.loads((R/'ferramentas/covered_market_pavilion/ownership.json').read_text())
assert claim['token']=='df2f164c14a94e6f9e8c65ccaac36b71' and claim['asset_id']=='covered_market_pavilion'
O=Path(os.environ['PAVILION_STAGE']); assert O.resolve().is_relative_to((R/'output/covered-market-pavilion').resolve()); O.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def mat(n,c,rough=.8,metal=0):
 m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;return m
records={row['asset_id']:row for row in json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']}
sources=[]
def mapped(name,source):
 m=mat(name,(1,1,1));nodes=m.node_tree.nodes;links=m.node_tree.links;b=nodes.get('Principled BSDF')
 for role,slot,space in [('diffuse','Base Color','sRGB'),('roughness','Roughness','Non-Color'),('normal_opengl',None,'Non-Color')]:
  record=records[source]['maps'][role];p=R/record['path'];digest=hashlib.sha256(p.read_bytes()).hexdigest();assert digest==record['sha256']
  texture=nodes.new('ShaderNodeTexImage');texture.image=bpy.data.images.load(str(p),check_existing=True);texture.image.colorspace_settings.name=space
  if slot:links.new(texture.outputs['Color'],b.inputs[slot])
  else:
   normal=nodes.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=.30;links.new(texture.outputs['Color'],normal.inputs['Color']);links.new(normal.outputs['Normal'],b.inputs['Normal'])
  sources.append({'path':record['path'],'sha256':digest,'license':records[source]['license'],'source':records[source]['asset_page']})
 return m
concrete=mapped('Concrete','concrete_floor_worn_001');wood=mapped('Timber','wood_planks')
roof=mat('Roof painted metal',(.20,.25,.22),.7,.45);iron=mat('Iron',(.09,.11,.105),.65,.6)
def box(n,p,s,m):
 bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.name=n;o.dimensions=s;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);return o
def beam(n,a,b,w,d,m):
 v=Vector(b)-Vector(a);o=box(n,(Vector(a)+Vector(b))/2,(w,d,v.length),m);o.rotation_euler=v.to_track_quat('Z','Y').to_euler();return o
box('Floor',(0,0,.10),(8,5,.20),concrete)
for i,x in enumerate((-3.5,0,3.5)):
 for j,y in enumerate((-2.1,2.1)):
  k=i*2+j;box('Foot_%d'%k,(x,y,.25),(.38,.38,.10),iron);box('Pillar_%d'%k,(x,y,1.75),(.20,.20,2.90),wood)
for y in (-2.1,2.1):box('Longitudinal beam',(0,y,3.22),(7.4,.20,.18),wood)
for i,x in enumerate((-3.5,0,3.5)):
 box('Tie_%d'%i,(x,0,3.22),(.16,4.3,.18),wood)
 for j,y in enumerate((-2.1,2.1)):beam('Rafter_%d_%d'%(i,j),(x,y,3.25),(x,0,4.04),.14,.14,wood)
 box('Kingpost_%d'%i,(x,0,3.64),(.13,.13,.78),wood)
# three independent counters on the positive Y side; negative side is aisle
for i,x in enumerate((-2.55,0,2.55)):
 for j,dx in enumerate((-.75,.75)):
  for k,y in enumerate((.45,1.55)):
   box('Stall_%d_leg_%d_%d'%(i,j,k),(x+dx,y,.60),(.10,.10,.80),wood)
 for j in range(4):box('Stall_%d_plank_%d'%(i,j),(x,.48+j*.36,1.035),(1.85,.345,.07),wood)
 box('Stall_%d_crossbar'%i,(x,1,.58),(1.6,.08,.10),wood)
# closed, thick pitched roof extruded from a six-sided cross-section
section=[(-2.55,3.30),(0,4.26),(2.55,3.30),(2.55,3.14),(0,4.10),(-2.55,3.14)]
verts=[(x,y,z) for x in (-4.15,4.15) for y,z in section]
faces=[tuple(range(5,-1,-1)),tuple(range(6,12))]+[(i,(i+1)%6,(i+1)%6+6,i+6) for i in range(6)]
me=bpy.data.meshes.new('Roof solid');me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new('Roof solid',me);bpy.context.collection.objects.link(o);me.materials.append(roof)
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
box('Ridge cap',(0,0,4.27),(8.4,.16,.08),iron)
# Raised standing joints on each roof pitch, supported by the upper roof face.
for side,sign in enumerate((-1,1)):
 for j,x in enumerate((-3.6,-2.4,-1.2,0,1.2,2.4,3.6)):
  beam('RoofSeam_%d_%d'%(side,j),(x,sign*2.52,3.30+.96*.03/2.55+.012),(x,0,4.272),.025,.035,roof)
for x in (-4.16,4.16):
 for sign in (-1,1):beam('End flashing',(x,sign*2.54,3.304),(x,0,4.26),.045,.055,iron)
for side,y in enumerate((-2.58,2.58)):
 box('Gutter_%d'%side,(0,y,3.12),(8.4,.25,.08),iron)
 for dy in (-.105,.105):box('Gutter lip',(0,y+dy,3.17),(8.4,.035,.10),iron)
 box('Downpipe_%d'%side,(3.9,y,1.64),(.13,.13,2.88),iron)
for o in [a for a in bpy.context.scene.objects if a.type=='MESH']:
 bpy.context.view_layer.objects.active=o;tri=o.modifiers.new('tri','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=tri.name)
 uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
 for poly in o.data.polygons:
  n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
  for li in poly.loop_indices:
   p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co
   coords=((p.x,p.y) if axis==2 else ((p.x,p.z) if axis==1 else (p.y,p.z)))
   if o.active_material==wood:
    # Sample one board interior instead of projecting photograph joints over
    # actual geometric board joints. Grain extends along each timber's long axis.
    local=o.data.vertices[o.data.loops[li].vertex_index].co;length=max(range(3),key=lambda k:o.dimensions[k])
    normal_axis=max(range(3),key=lambda k:abs(poly.normal[k]))
    if normal_axis==length:
     axes=[k for k in range(3) if k!=length];coords=(local[axes[0]]/2+.37,local[axes[1]]*.08+.08)
    else:
     transverse=next(k for k in range(3) if k not in (length,normal_axis));coords=(local[length]/2+.37,local[transverse]*.08+.08)
   elif o.active_material==concrete:coords=(coords[0]/2,coords[1]/2)
   uv.data[li].uv=coords
bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(O),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];pts=[o.matrix_world@Vector(c) for o in objs for c in o.bound_box]
meta={'asset_id':'covered_market_pavilion','method':'original geometry authored using local Mixar/bpy script','sources':list({row['path']:row for row in sources}.values()),'materials':'Existing verified wood-plank and concrete PBR maps; analytic painted roof and iron. Wood planks used as timber grain approximation, not a beam scan.','meshes':len(objs),'triangles':sum(len(o.data.polygons) for o in objs),'dimensions_m_z_up':[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)],'scope':'artistic approximation; no collision, gameplay or structural certification'}
O.with_suffix('.asset.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf8')
