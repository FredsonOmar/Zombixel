from pathlib import Path
import bpy, bmesh, json, hashlib, os
from mathutils import Vector
R=Path('C:/Projects/jogo godot 2')
A=R/'assets/environment_3d/structure_completion_batch/architecture/facades'
O=R/'output/structure-completion-batch/architecture/facades'
A.mkdir(parents=True,exist_ok=True); O.mkdir(parents=True,exist_ok=True)
ids=['hospital_facade_blank','hospital_facade_outer_corner','hospital_facade_inner_corner','hospital_facade_window']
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

def corner_prism(name, points, z0, z1, mat):
 # CCW outline; explicit caps and outward side winding produce a closed solid.
 n=len(points); verts=[(x,y,z) for z in (z0,z1) for x,y in points]
 faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
 faces += [(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
 mesh=bpy.data.meshes.new(name); mesh.from_pydata(verts,[],faces); mesh.update()
 bm=bmesh.new(); bm.from_mesh(mesh); bmesh.ops.triangulate(bm,faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); mesh.update()
 o=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(o); mesh.materials.append(mat)
 uv=mesh.uv_layers.new(name='UVMap')
 for face in mesh.polygons:
  axis=max(range(3),key=lambda k:abs(face.normal[k])); axes=[k for k in range(3) if k!=axis]
  for li in face.loop_indices:
   v=mesh.vertices[mesh.loops[li].vertex_index].co; uv.data[li].uv=(v[axes[0]],v[axes[1]])
 return o

def build(i):
 clear(); plaster=material('PBR mineral plaster',(1,1,1),pbr=True); trim=material('Satin painted frame',(.37,.42,.40),.55,.15); sk=material('Impact skirting',(.18,.25,.24),.8); glass=material('Observation pane translucent blue-grey',(.23,.37,.38),.24,.05); glass.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value=.22; glass.diffuse_color=(.23,.37,.38,.22); glass.surface_render_method='DITHERED'
 def wall(x0,x1,z0,z1): box('Structural wall',((x0+x1)/2,0,(z0+z1)/2),(x1-x0,.16,z1-z0),plaster)
 def base(x0,x1):
  for y in (-.087,.087): box('Skirting',((x0+x1)/2,y,.065),(x1-x0,.014,.13),sk)
 # Exterior composition, 2.4 x 2.8 m, artistic dimensions.
 def exterior(x0,x1):
  wall(x0,x1,0,2.8)
  box('Lower exterior plinth',((x0+x1)/2,-.095,.22),(x1-x0,.05,.44),sk)
  box('Upper horizontal coping',((x0+x1)/2,-.10,2.70),(x1-x0,.07,.12),trim)
 if i=='hospital_facade_blank': exterior(-1.2,1.2)
 if i=='hospital_facade_inner_corner':
  corner_prism('Closed inner wall',[(-1.2,-.08),(1.04,-.08),(1.04,-1.197),(1.2,-1.197),(1.2,.08),(-1.2,.08)],.001,2.8,plaster)
  corner_prism('Closed inner plinth',[(-1.2,-.12),(1.01,-.12),(1.01,-1.2),(1.23,-1.2),(1.23,-.125),(1.2,-.125),(1.2,-.07),(-1.2,-.07)],0,.44,sk)
  corner_prism('Closed inner coping',[(-1.2,-.135),(1.005,-.135),(1.005,-1.2),(1.235,-1.2),(1.235,-.125),(1.2,-.125),(1.2,-.065),(-1.2,-.065)],2.64,2.76,trim)
 if i=='hospital_facade_outer_corner':
  exterior(-1.2,1.2)
  direction=1 if i=='hospital_facade_outer_corner' else -1
  box('Perpendicular return',(1.12,direction*.64,1.4),(.16,1.12,2.8),plaster)
  box('Return plinth',(1.12,direction*.6625,.22),(.22,1.075,.44),sk)
  box('Return coping',(1.12,direction*.6625,2.70),(.23,1.075,.12),trim)
 if i=='hospital_facade_window':
  wall(-1.2,1.2,0,.9); wall(-1.2,1.2,2.25,2.8); wall(-1.2,-.8,.9,2.25); wall(.8,1.2,.9,2.25)
  box('Lower exterior plinth',(0,-.095,.22),(2.4,.05,.44),sk)
  box('Upper horizontal coping',(0,-.10,2.70),(2.4,.07,.12),trim)
  for x in (-.78,.78): box('Window jamb',(x,0,1.575),(.04,.21,1.35),trim)
  for z in (.92,2.23): box('Window frame',(0,0,z),(1.52,.21,.04),trim)
  box('Window mullion',(0,-.025,1.575),(.04,.12,1.27),trim)
  box('Window sill',(0,-.11,.88),(1.7,.23,.06),trim)
  box('Window glazing',(0,0,1.575),(1.5,.018,1.27),glass)

for ident in ([os.environ['FACADE_ONLY']] if os.environ.get('FACADE_ONLY') else ids):
 build(ident)
 for dest in (A/(ident+'__intact.glb'),O/(ident+'__second.glb')):
  assert 'FINISHED' in bpy.ops.export_scene.gltf(filepath=str(dest),export_format='GLB',export_tangents=True,export_yup=True)
 (O/(ident+'__sources.json')).write_text(json.dumps(sources,indent=2),encoding='utf-8')
print('BUILDS_COMPLETE',flush=True)
