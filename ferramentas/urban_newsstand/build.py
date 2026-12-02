"""Original closed newsstand, Mixar/bpy. Writes only a requested staging GLB."""
import bpy, os, json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2]
c=json.loads((R/'ferramentas/urban_newsstand/ownership.json').read_text())
assert c['asset_id']=='urban_newsstand' and c['owner']=='fuel-market-continuous-urban-industrial' and c['token']=='43e7fee8e5c546f3a22b56e87151756e'
O=Path(os.environ['NEWSSTAND_STAGE']);assert O.resolve().is_relative_to((R/'output/urban-newsstand').resolve());O.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def mat(n,c,r=.7,m=0):
 a=bpy.data.materials.new(n);a.diffuse_color=(*c,1);a.use_nodes=True;p=a.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=m;return a
wall=mat('Painted sheet warm grey',(.30,.32,.29),.75,.35); dark=mat('Dark steel frame',(.075,.085,.08),.6,.65); shutter=mat('Closed shutter zinc',(.32,.34,.32),.58,.65); roof=mat('Roof painted sheet',(.20,.235,.21),.7,.45); floor=mat('Concrete plinth',(.31,.30,.27),.9)
def box(n,p,s,m):
 bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.name=n;o.dimensions=s;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);return o
box('Plinth',(0,0,.09),(3.2,2.35,.18),floor)
# Shell: front at y=-1.10, divided around true two display openings.
box('Rear wall',(0,1.04,1.36),(3.0,.12,2.36),wall)
box('Left wall',(-1.44,0,1.36),(.12,2.0,2.36),wall)
# side door is a flush closed panel on right wall, frame on exterior
box('Right wall',(1.44,0,1.36),(.12,2.0,2.36),wall)
box('Side door',(1.508,.12,1.18),(.025,.79,1.96),shutter)
for y in (-.29,.53):box('Door jamb',(1.53,y,1.18),(.05,.045,2.02),dark)
box('Door head',(1.53,.12,2.20),(.05,.86,.05),dark)
box('Door handle',(1.56,-.14,1.16),(.055,.04,.16),dark)
box('Front lower',(0,-1.04,.40),(3.0,.12,.44),wall)
box('Front lintel',(0,-1.04,2.37),(3.0,.12,.34),wall)
for x in (-1.39,0,1.39):box('Front pier',(x,-1.04,1.41),(.22,.12,1.58),wall)
# Recess depth .20m; solid shutter behind actual opening; empty shelves behind plane.
for i,x in enumerate((-.70,.70)):
 box('Recess_%d_back'%i,(x,-.82,1.41),(1.16,.04,1.58),shutter)
 for z in (.72,1.05,1.38,1.71,2.04):box('Recess_%d_shelf'%i,(x,-.93,z),(1.13,.20,.035),dark)
 for z in [0.68+j*.105 for j in range(14)]:box('Shutter_%d_joint'%i,(x,-.848,z),(1.14,.016,.012),dark)
 for side in (-1,1):box('Recess_%d_return'%i,(x+side*.58,-.93,1.41),(.035,.20,1.58),wall)
box('Roof deck',(0,0,2.60),(3.55,2.65,.12),roof)
for x in (-1.70,1.70):box('Roof edge',(x,0,2.68),(.08,2.65,.08),dark)
for y in (-1.29,1.29):box('Roof flashing',(0,y,2.68),(3.32,.07,.08),dark)
box('Gutter',(0,1.34,2.51),(3.50,.18,.08),dark)
box('Downpipe',(1.40,1.34,1.34),(.10,.10,2.26),dark)
for o in [a for a in bpy.context.scene.objects if a.type=='MESH']:
 bpy.context.view_layer.objects.active=o;tri=o.modifiers.new('tri','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=tri.name)
 uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
 for poly in o.data.polygons:
  n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
  for li in poly.loop_indices:
   p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co
   uv.data[li].uv=((p.x,p.y) if axis==2 else ((p.x,p.z) if axis==1 else (p.y,p.z)))
bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(O),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];pts=[o.matrix_world@Vector(c) for o in objs for c in o.bound_box]
meta={'asset_id':'urban_newsstand','method':'original script-authored geometry, Mixar/bpy','sources':[],'materials':'Locally authored analytic PBR painted sheet, zinc, steel and concrete; no external textures or scans','meshes':len(objs),'triangles':sum(len(o.data.polygons) for o in objs),'dimensions_m_z_up':[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)],'scope':'artistic approximation, static closed exterior; no gameplay, collision or structural certification'}
O.with_suffix('.asset.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf8')