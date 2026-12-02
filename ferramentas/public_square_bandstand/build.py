"""Build original octagonal bandstand. Mixar background; no Godot."""
import bpy, math, json, hashlib
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2]
claim=json.loads((R/'ferramentas/public_square_bandstand/ownership.json').read_text())
assert claim['token']=='3bc4ea987a1a44deae94238a6fcf104e' and claim['asset_id']=='public_square_bandstand'
O=R/'assets/environment_3d/public_square_bandstand/coreto_praca.glb'; O.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
records={a['asset_id']:a for a in json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']}; sources=[]
def mat(name,color,rough=.8,metal=0,source=None):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 n=m.node_tree.nodes;l=m.node_tree.links;b=n.get('Principled BSDF');b.inputs['Base Color'].default_value=(*color,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
 if source:
  for role,slot,cs in [('diffuse','Base Color','sRGB'),('normal_opengl',None,'Non-Color'),('roughness','Roughness','Non-Color')]:
   rec=records[source]['maps'][role];p=R/rec['path'];h=hashlib.sha256(p.read_bytes()).hexdigest();assert h==rec['sha256'];sources.append({'path':rec['path'],'sha256':h,'license':'CC0-1.0 Poly Haven','source':records[source]['asset_page']})
   tex=n.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(p),check_existing=True);tex.image.colorspace_settings.name=cs
   if slot:l.new(tex.outputs['Color'],b.inputs[slot])
   else:
    nm=n.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.25;l.new(tex.outputs['Color'],nm.inputs['Color']);l.new(nm.outputs['Normal'],b.inputs['Normal'])
 return m
stone=mat('Mineral concrete',(1,1,1),source='concrete_floor_worn_001');paint=mat('Painted structural mineral',(.57,.56,.50));metal=mat('Dark iron',(.095,.12,.115),.64,.58);roofmat=mat('Muted roof metal',(.16,.205,.19),.72,.45)
def mesh(name,verts,faces,material):
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);me.materials.append(material);return o
def box(name,loc,size,material):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material);return o
def xy(r,i):
 a=math.radians(22.5+45*i);return (r*math.cos(a),r*math.sin(a))
def prism(name,r,z0,z1,material):
 verts=[(*xy(r,i),z) for z in (z0,z1) for i in range(8)];faces=[tuple(reversed(range(8))),tuple(range(8,16))]+[(i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8)];return mesh(name,verts,faces,material)
def beam(name,a,b,width,depth,material):
 mid=(Vector(a)+Vector(b))/2;v=Vector(b)-Vector(a);o=box(name,mid,(width,depth,v.length),material);o.rotation_euler=v.to_track_quat('Z','Y').to_euler();return o
# Butt joint: the deck owns the entire visible top; the base ends below it.
prism('Base',2.8,0,.50,stone);prism('Deck edging',2.82,.50,.54,paint)
# Three solid stair volumes butt at risers and each rest on the ground.
# Nested volumes left coplanar side faces and dark flickering stair joints.
for i in range(3):
 y0=-3.62+i*.35;y1=-3.62+(i+1)*.35 if i<2 else -2.82*math.cos(math.radians(22.5));z=.18*(i+1);box('Step_%d'%(i+1),(0,(y0+y1)/2,z/2),(1.42,y1-y0,z),stone)
for i in range(8):
 x,y=xy(2.45,i);box('ColumnBase_%d'%i,(x,y,.62),(.30,.30,.16),paint);box('Column_%d'%i,(x,y,1.86),(.19,.19,2.32),paint);box('Capital_%d'%i,(x,y,3.10),(.32,.32,.16),paint);box('RoofSupport_%d'%i,(x,y,3.31),(.16,.16,.26),paint)
for i in range(8):
 x,y=xy(2.45,i);xx,yy=xy(2.45,(i+1)%8)
 beam('Ring_%d'%i,(x,y,3.26),(xx,yy,3.26),.18,.23,paint)
 # entrance is the edge centered on -Y, between vertices 5 and 6
 if i==5:continue
 for z in (.70,1.42):beam('Rail_%d'%i,(x,y,z),(xx,yy,z),.055,.055,metal)
 for j in range(1,9):
  t=j/9;px=x*(1-t)+xx*t;py=y*(1-t)+yy*t;box('Baluster_%d_%d'%(i,j),(px,py,1.06),(.035,.035,.72),metal)
# Closed octagonal hipped solid: outward upper and lower slopes plus fascia.
verts=[(*xy(3.05,i),z) for z in (3.40,3.25) for i in range(8)]+[(0,0,4.35),(0,0,4.20)]
faces=[]
for i in range(8):
 j=(i+1)%8;faces.extend([(i,j,16),(8+j,8+i,17),(i+8,j+8,j,i)])
mesh('Roof solid',verts,faces,roofmat)
# Eight visible radial rafters connect the ring to the roof underside.
for i in range(8):
 x,y=xy(2.45,i);beam('Rafter_%d'%i,(x,y,3.42),(0,0,4.18),.12,.16,paint)
for i in range(8):
 x,y=xy(3.05,i);beam('Ridge_%d'%i,(x,y,3.405),(0,0,4.355),.045,.045,metal)
for o in [a for a in bpy.context.scene.objects if a.type=='MESH']:
 bpy.context.view_layer.objects.active=o;tri=o.modifiers.new('tri','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=tri.name)
 uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
 for poly in o.data.polygons:
  n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
  for li in poly.loop_indices:
   p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co
   uv.data[li].uv=((p.x,p.y) if axis==2 else ((p.x,p.z) if axis==1 else (p.y,p.z)))
bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(O),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
# Raw export only. build_all.py audits and conditionally repairs before delivery.
objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];pts=[o.matrix_world@Vector(c) for o in objs for c in o.bound_box]
meta={'label':'Coreto octogonal de praça','sha256':hashlib.sha256(O.read_bytes()).hexdigest(),'meshes':len(objs),'triangles':sum(len(o.data.polygons) for o in objs),'dimensions_m_z_up':[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)],'sources':list({s['path']:s for s in sources}.values()),'analytic_materials':['Painted structural mineral','Dark iron','Muted roof metal'],'method':'original geometry authored by local Mixar/bpy script','scope':'artistic exterior; no collision or integration'}
O.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('META',json.dumps(meta,ensure_ascii=False))
