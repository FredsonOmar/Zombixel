"""Original culvert study. Staging only; invoke inside Mixar with CULVERT_STAGE."""
import bpy, os, json, hashlib
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2]
c=json.loads((R/'ferramentas/concrete_box_culvert/ownership.json').read_text())
assert (c['asset_id'],c['owner'],c['token'],c['status'])==('concrete_box_culvert','fuel-market-continuous-urban-industrial','ada17c90498d4649b03b0e45f3e2d843','reserved')
O=Path(os.environ['CULVERT_STAGE']).resolve()
assert O.is_relative_to((R/'output/concrete-box-culvert').resolve())
O.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
records={x['asset_id']:x for x in json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']}
rec=records['concrete_floor_worn_001']; sources=[]
m=bpy.data.materials.new('Concrete PBR');m.use_nodes=True
nodes=m.node_tree.nodes;links=m.node_tree.links;p=nodes.get('Principled BSDF')
for role,slot,space in [('diffuse','Base Color','sRGB'),('roughness','Roughness','Non-Color'),('normal_opengl',None,'Non-Color')]:
 r=rec['maps'][role]; path=R/r['path']; h=hashlib.sha256(path.read_bytes()).hexdigest();assert h==r['sha256']
 tex=nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(path),check_existing=True);tex.image.colorspace_settings.name=space
 if slot:links.new(tex.outputs['Color'],p.inputs[slot])
 else:
  nm=nodes.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.3;links.new(tex.outputs['Color'],nm.inputs['Color']);links.new(nm.outputs['Normal'],p.inputs['Normal'])
 sources.append({'path':r['path'],'sha256':h,'license':rec['license'],'source':rec['asset_page']})
def box(name,loc,size):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);return o
# longitudinal tunnel runs Y; four separate closed concrete solids leave clear aperture
box('Invert',(0,0,.15),(3.8,5.0,.30))
for s in (-1,1):box('Barrel wall', (s*1.75,0,1.30),(.30,5.0,2.0))
box('Deck',(0,0,2.45),(3.8,5.0,.30))
for t in (-1,1):
 # Transverse headwall frame around, never across, the clear opening.
 for s in (-1,1):
  box('Headwall pier', (s*2.07,t*2.62,1.30),(.34,.24,2.0))
  box('Headwall footing', (s*2.07,t*2.62,.15),(.34,.24,.30))
 box('Headwall lintel',(0,t*2.62,2.45),(4.48,.24,.30))
 # Short supported apron extends the invert to each mouth.
 box('Transition apron',(0,t*2.80,.15),(3.8,.60,.30))
for s in (-1,1):
 box('Parapet',(s*1.70,0,2.92),(.4,5.0,.64))
 for t in (-1,1):
  # Wing wall is an angled solid with its near end seated against the barrel.
  a=Vector((s*1.80,t*2.45,0));b=Vector((s*2.75,t*3.60,0));v=b-a
  o=box('Wingwall',((a.x+b.x)/2,(a.y+b.y)/2,.85),(.32,v.length,1.7));o.rotation_euler.z=-__import__('math').atan2(v.x,v.y)
  box('Wing footing',((a.x+b.x)/2,(a.y+b.y)/2,.15),(.65,v.length,.30)).rotation_euler.z=o.rotation_euler.z
for o in [x for x in bpy.context.scene.objects if x.type=='MESH']:
 bpy.context.view_layer.objects.active=o;tri=o.modifiers.new('tri','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=tri.name)
 uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
 for poly in o.data.polygons:
  n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
  for li in poly.loop_indices:
   q=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co
   uv.data[li].uv=((q.x,q.y) if axis==2 else ((q.x,q.z) if axis==1 else (q.y,q.z)))
bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(O),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
O.with_suffix('.asset.json').write_text(json.dumps({'asset_id':'concrete_box_culvert','status':'STAGING UNVALIDATED','method':'original script-authored Mixar geometry','sources':sources,'scope':'artistic approximation; no terrain, water, roads, gameplay or structural certification'},indent=2)+'\n',encoding='utf8')
