"""Local analytic-material gabion module; outputs a single requested staged GLB."""
import bpy, bmesh, random, sys, math, json
from pathlib import Path
from mathutils import Vector
OUT=Path(sys.argv[sys.argv.index('--')+1]).resolve()
ROOT=Path(__file__).resolve().parents[2]
claim=json.loads((ROOT/'ferramentas/gabion_retaining_wall/ownership.json').read_text(encoding='utf8'))
assert claim['id']=='gabion_retaining_wall' and claim['owner']=='fountain-follow-on-gabion-wall'
assert OUT.parent==ROOT/'output/gabion-retaining-wall' and OUT.name in ('wall_a.glb','wall_b.glb')
random.seed(54931)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def mat(name,color,metal=0,rough=.8):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
metal=mat('Galvanized wire - analytic',(.34,.37,.36),.7,.48)
base=mat('Metal base - analytic',(.25,.27,.26),.6,.63)
stones=[mat('Mineral approximation %02d'%i,c,0,.93) for i,c in enumerate([(.32,.30,.27),(.40,.38,.34),(.47,.43,.38),(.36,.35,.32),(.50,.47,.42),(.38,.36,.33)])]
def box(name,loc,size,material):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material);return o
def rod(name,a,b,r=.008):
 a,b=Vector(a),Vector(b);d=b-a;bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=r,depth=d.length,location=(a+b)/2);o=bpy.context.object;o.name=name;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(metal)
box('base', (0,0,.025),(3.26,.76,.05),base)
# Irregular convex stones with small opposed seating caps, not constant prisms.
# Column heights vary; the caps keep the static pile seated without simulation.
for cell in range(3):
 for col in range(4):
  for depth in range(2):
   cx=-1.6+(cell+(col+.5)/4)*(3.2/3);cy=(-.16 if depth==0 else .16)
   weights=[random.uniform(.75,1.25) for _ in range(4)];height=random.uniform(.89,.94)
   z0=.05
   for row in range(4):
    z1=z0+height*weights[row]/sum(weights);points=[]
    for z,scale in ((z0,.43),(z0+(z1-z0)*.30,1),(z0+(z1-z0)*.69,.98),(z1,.43)):
     rotation=random.uniform(-.35,.35)
     for k in range(7):
      angle=2*math.pi*k/7+rotation;variance=random.uniform(.84,1)
      points.append((cx+.124*math.cos(angle)*scale*variance,cy+.148*math.sin(angle)*scale*variance,z))
    bm=bmesh.new()
    for p in points:bm.verts.new(p)
    bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));assert bm.calc_volume(signed=True)>0
    mesh=bpy.data.meshes.new('stone');bm.to_mesh(mesh);bm.free();mesh.update()
    o=bpy.data.objects.new('stone_c%d_x%d_d%d_r%d'%(cell,col,depth,row),mesh);bpy.context.collection.objects.link(o);o.data.materials.append(random.choice(stones));z0=z1
# Perimeter and separator frames, plus a real open lattice on every exposed face.
for i,x in enumerate([-1.6,-1.6+3.2/3,-1.6+6.4/3,1.6]):
 for y in (-.35,.35):rod('frame_vertical_%d'%i,(x,y,.05),(x,y,1.03),.012)
 for z in (.05,1.03):rod('frame_depth_%d'%i,(x,-.35,z),(x,.35,z),.013)
for y in (-.35,.35):
 for z in (.05,1.03):rod('frame_long',( -1.6,y,z),(1.6,y,z),.014)
 for j in range(1,24):
  if j in (8,16):continue
  x=-1.6+j*3.2/24;rod('frontback_vertical',(x,y,.06),(x,y,1.02))
 for j in range(1,8):
  z=.05+j*.98/8;rod('frontback_horizontal',(-1.59,y,z),(1.59,y,z),.0065)
for x in (-1.6,-1.6+3.2/3,-1.6+6.4/3,1.6):
 for j in range(1,5):
  y=-.35+j*.7/5;rod('end_vertical',(x,y,.06),(x,y,1.02))
 for j in range(1,8):
  z=.05+j*.98/8;rod('end_horizontal',(x,-.34,z),(x,.34,z),.0065)
for j in range(1,24):
 if j in (8,16):continue
 x=-1.6+j*3.2/24;rod('top_cross',(x,-.34,1.03),(x,.34,1.03))
for j in range(1,5):
 y=-.35+j*.7/5;rod('top_long',(-1.59,y,1.03),(1.59,y,1.03),.0065)
bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(OUT),export_format='GLB',export_yup=True,export_apply=True,export_tangents=False)
print('STAGED',OUT)
