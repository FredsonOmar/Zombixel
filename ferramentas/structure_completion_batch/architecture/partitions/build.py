from pathlib import Path
import bpy, json, hashlib
from mathutils import Vector
R=Path('C:/Projects/jogo godot 2')
A=R/'assets/environment_3d/structure_completion_batch/architecture/partitions'
O=R/'output/structure-completion-batch/architecture/partitions'
A.mkdir(parents=True,exist_ok=True); O.mkdir(parents=True,exist_ok=True)
ids=['hospital_partition_straight','hospital_partition_corner','hospital_partition_doorway','hospital_partition_observation']
assert json.loads((R/'ferramentas/structure_completion_batch/ownership.json').read_text())['owner']=='hospital-entrance-nursing-treatment-sequence'
manifest=json.loads((R/'ferramentas/structure_completion_batch/manifest.json').read_text())
assert all(next(x for x in manifest['items'] if x['id']==i)['states']==['intact'] for i in ids)
p=json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text()); rec=next(x for x in p['assets'] if x['asset_id']=='white_plaster_02'); sources={}
for role in ('diffuse','normal_opengl','roughness'):
 r=rec['maps'][role]; h=hashlib.sha256((R/r['path']).read_bytes()).hexdigest(); assert h==r['sha256']; sources[role]={'path':r['path'],'sha256':h}

def clear():
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
 for block in list(bpy.data.materials): bpy.data.materials.remove(block)
 for block in list(bpy.data.images): bpy.data.images.remove(block)
def material(name,color,rough=.7,metal=0,pbr=False):
 m=bpy.data.materials.new(name); m.use_nodes=True; m.diffuse_color=(*color,1); bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*color,1); bs.inputs['Roughness'].default_value=rough; bs.inputs['Metallic'].default_value=metal
 if pbr:
  for role in sources:
   t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(str(R/sources[role]['path']),check_existing=True); t.image.colorspace_settings.name='sRGB' if role=='diffuse' else 'Non-Color'
   if role=='normal_opengl':
    n=m.node_tree.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value=.25; m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']); m.node_tree.links.new(n.outputs['Normal'],bs.inputs['Normal'])
   else: m.node_tree.links.new(t.outputs['Color'],bs.inputs['Base Color' if role=='diffuse' else 'Roughness'])
 return m
def box(name,loc,size,mat):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(mat)
 uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
 for face in o.data.polygons:
  axis=max(range(3),key=lambda i:abs(face.normal[i])); axes=[i for i in range(3) if i!=axis]
  for li in face.loop_indices:
   v=o.data.vertices[o.data.loops[li].vertex_index].co; uv.data[li].uv=(v[axes[0]]+loc[axes[0]],v[axes[1]]+loc[axes[1]])
 return o

def build(i):
 clear(); plaster=material('PBR mineral plaster',(1,1,1),pbr=True); trim=material('Satin painted frame',(.37,.42,.40),.55,.15); sk=material('Impact skirting',(.18,.25,.24),.8); glass=material('Observation pane translucent blue-grey',(.23,.37,.38),.24,.05); glass.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value=.22; glass.diffuse_color=(.23,.37,.38,.22); glass.surface_render_method='DITHERED'
 def wall(x0,x1,z0,z1): box('Structural wall',((x0+x1)/2,0,(z0+z1)/2),(x1-x0,.16,z1-z0),plaster)
 def base(x0,x1):
  for y in (-.087,.087): box('Skirting',((x0+x1)/2,y,.065),(x1-x0,.014,.13),sk)
 if i=='hospital_partition_straight': wall(-1.2,1.2,0,2.8); base(-1.2,1.2)
 if i=='hospital_partition_corner':
  wall(-1.2,1.2,0,2.8); base(-1.2,1.2)
  box('Perpendicular wall',(1.12,.64,1.4),(.16,1.12,2.8),plaster)
  for x in (1.033,1.207): box('Return skirting',(x,.64,.065),(.014,1.12,.13),sk)
 if i=='hospital_partition_doorway':
  wall(-1.2,-.5,0,2.8); wall(.5,1.2,0,2.8); wall(-.5,.5,2.2,2.8); base(-1.2,-.5); base(.5,1.2)
  for x in (-.485,.485): box('Door jamb',(x,0,1.1),(.03,.19,2.2),trim)
  box('Door header',(0,0,2.185),(.94,.19,.03),trim)
 if i=='hospital_partition_observation':
  wall(-1.2,1.2,0,1.05); wall(-1.2,1.2,2.25,2.8); wall(-1.2,-.8,1.05,2.25); wall(.8,1.2,1.05,2.25); base(-1.2,1.2)
  for x in (-.785,.785): box('Observation jamb',(x,0,1.65),(.03,.19,1.2),trim)
  for z in (1.065,2.235): box('Observation frame',(0,0,z),(1.54,.19,.03),trim)
  box('Observation pane',(0,0,1.65),(1.54,.018,1.14),glass)
for ident in ids:
 build(ident)
 for dest in (A/(ident+'__intact.glb'),O/(ident+'__second.glb')):
  assert 'FINISHED' in bpy.ops.export_scene.gltf(filepath=str(dest),export_format='GLB',export_tangents=True,export_yup=True)
 (O/(ident+'__sources.json')).write_text(json.dumps(sources,indent=2),encoding='utf-8')
print('BUILDS_COMPLETE',flush=True)
