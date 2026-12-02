"""Original three-bay structure; Mixar Python, staging only."""
import bpy, math, json, hashlib, os
from pathlib import Path
R=Path(__file__).resolve().parents[2]; H=Path(__file__).resolve().parent
c=json.loads((H/'ownership.json').read_text()); p=json.loads((H/'production.json').read_text())
assert c['owner']=='fuel-market-urban-industrial-follow-on' and c['status'] in ('reserved','visual_resource_delivered_human_engine_integration_pending') and hashlib.sha256(c['token'].encode()).hexdigest()=='00ad8b3d645d16de086cb476a602cd80608be3d7826430e79c9829926aa8b30a' and p['owner']==c['owner']
out=Path(os.environ['BULK_STAGE']); assert out.parent.resolve()==(R/'output/bulk-material-storage-bays/staging').resolve()
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def material(name,base,metal=0):
 m=bpy.data.materials.new(name); m.diffuse_color=(*base,1); m.use_nodes=True; bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*base,1); bs.inputs['Roughness'].default_value=.88; bs.inputs['Metallic'].default_value=metal
 return m
provenance=json.loads((R/'assets/residential_quality/textures/dirty_concrete/PROVENANCE.json').read_text(encoding='utf8'))
source_hashes={row['path']:row['sha256'] for row in provenance['files']}
for name,digest in source_hashes.items(): assert hashlib.sha256((R/name).read_bytes()).hexdigest()==digest
con=material('Concreto PBR',(.7,.7,.7)); nodes=con.node_tree.nodes; links=con.node_tree.links; bs=nodes.get('Principled BSDF')
for suffix,slot in [('diff','Base Color'),('rough','Roughness'),('nor_gl','Normal')]:
 path=R/f'assets/residential_quality/textures/dirty_concrete/dirty_concrete_{suffix}_1k.jpg'; im=bpy.data.images.load(str(path),check_existing=True); tex=nodes.new('ShaderNodeTexImage'); tex.image=im
 if suffix!='diff': im.colorspace_settings.name='Non-Color'
 if suffix=='nor_gl':
  n=nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value=.38; links.new(tex.outputs['Color'],n.inputs['Color']); links.new(n.outputs['Normal'],bs.inputs[slot])
 else: links.new(tex.outputs['Color'],bs.inputs[slot])
metal=material('Aco escuro analitico',(.12,.14,.14),.75)
def finish(obj,mat):
 obj.data.materials.append(mat); bpy.context.view_layer.objects.active=obj; obj.select_set(True); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.uv.cube_project(cube_size=2); bpy.ops.object.mode_set(mode='OBJECT'); obj.select_set(False)
def box(name,loc,scale,mat):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale; finish(o,mat); return o
box('Piso', (0,0,-.11),(12,7,.22),con)
box('Parede posterior',(0,3.35,1.4),(12,.3,2.8),con)
# Each independent divider is a closed extruded profile. Back stops against wall.
def divider(x,index):
 y0,y1=-3.2,3.2; t=.32; poly=[(y0,0),(y1,0),(y1,2.8),(-2.1,2.8),(y0,1.35)]; n=len(poly)
 verts=[(x+sx*t/2,y,z) for sx in (-1,1) for y,z in poly]; faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 mesh=bpy.data.meshes.new('perfil'); mesh.from_pydata(verts,[],faces); mesh.update(); obj=bpy.data.objects.new('Divisoria_%d'%index,mesh); bpy.context.collection.objects.link(obj); finish(obj,con)
for i,x in enumerate((-5.84,-2,2,5.84)): divider(x,i)
# coping has narrow separation from rear wall and follows the level stretch only
for i,x in enumerate((-5.84,-2,2,5.84)): box('Capeamento_%d'%i,(x,.5,2.825),(.32,3.0,.05),con)
# embedded cosmetic surface grate on floor's front strip: dark narrow bars above concrete
for i in range(45): box('Dreno_%02d'%i,(-5.55+i*.25,-3.37,.009),(.15,.14,.018),metal)
bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
print('STAGED',out)
