"""Original static weighbridge, authored with Mixar bpy; staging only."""
import bpy, hashlib, json, os
from pathlib import Path
R=Path(__file__).resolve().parents[2]; H=Path(__file__).resolve().parent

def guard():
 c=json.loads((H/'ownership.json').read_text(encoding='utf8')); p=json.loads((H/'production.json').read_text(encoding='utf8'))
 assert c['asset_id']=='truck_weighbridge' and c['owner']=='fuel-market-urban-industrial-follow-on' and c['status'] in ('reserved','visual_resource_delivered_human_engine_integration_pending') and hashlib.sha256(c['token'].encode()).hexdigest()=='b5e7dcae7d9aa9bcb19278edafb7cd25de3d3d756e77e227c90669b24d429b20' and p['asset_id']==c['asset_id'] and p['owner']==c['owner'] and p['claim']=='ferramentas/truck_weighbridge/ownership.json'

guard()
out=Path(os.environ['WEIGHBRIDGE_STAGE']); assert out.parent.resolve()==(R/'output/truck-weighbridge/staging').resolve() and out.name in ('raw-a.glb','raw-b.glb')
provenance=json.loads((R/'assets/residential_quality/textures/dirty_concrete/PROVENANCE.json').read_text(encoding='utf8'))
assert provenance['license']=='CC0-1.0' and provenance['asset_page']=='https://polyhaven.com/a/dirty_concrete'
for row in provenance['files']: assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def material(name,color,metal=0,rough=.8):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True; bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*color,1); bs.inputs['Roughness'].default_value=rough; bs.inputs['Metallic'].default_value=metal; return m
con=material('Concreto PBR',(.7,.7,.7)); nodes=con.node_tree.nodes; links=con.node_tree.links; bs=nodes.get('Principled BSDF')
for suffix,slot in [('diff','Base Color'),('rough','Roughness'),('nor_gl','Normal')]:
 path=R/f'assets/residential_quality/textures/dirty_concrete/dirty_concrete_{suffix}_1k.jpg'; im=bpy.data.images.load(str(path),check_existing=True); tex=nodes.new('ShaderNodeTexImage'); tex.image=im
 if suffix!='diff': im.colorspace_settings.name='Non-Color'
 if suffix=='nor_gl':
  n=nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value=.38; links.new(tex.outputs['Color'],n.inputs['Color']); links.new(n.outputs['Normal'],bs.inputs[slot])
 else: links.new(tex.outputs['Color'],bs.inputs[slot])
steel=material('Aco pintado grafite',(.105,.12,.13),.65,.67); edge=material('Metal guia escuro',(.075,.085,.09),.72,.65)
def finish(o,mat):
 o.data.materials.append(mat); bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.uv.cube_project(cube_size=2); bpy.ops.object.mode_set(mode='OBJECT'); o.select_set(False)
def box(name,loc,size,mat):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=size; finish(o,mat); return o
# Z is up; X follows travel. Plinths touch the base and the deck undersurface.
for i,y in enumerate((-1.16,1.16)): box('Apoio_concreto_%d'%i,(0,y,.18),(10.8,.38,.36),con)
for i,y in enumerate((-1.16,1.16)): box('Viga_longitudinal_%d'%i,(0,y,.415),(10.8,.30,.11),steel)
# Four supported steel deck plates with narrow expansion joints.
for i in range(4):
 center=(-4.05375,-1.35,1.35,4.05375)[i]; width=2.6925 if i in (0,3) else 2.685
 box('Placa_pesagem_%02d'%i,(center,0,.55),(width,3.31,.16),steel)
# Closed solid wedges: top meets deck; lower edge lands at grade.
def ramp(sign):
 x0,x1=(5.4,8.0) if sign>0 else (-8.0,-5.4); z0,z1=(.63,0) if sign>0 else (0,.63); y0,y1=-1.625,1.625
 v=[(x0,y0,0),(x1,y0,0),(x1,y1,0),(x0,y1,0),(x0,y0,z0),(x1,y0,z1),(x1,y1,z1),(x0,y1,z0)]
 # Remove zero-height duplicated vertices by using a triangular prism instead.
 hi,lo=(x0,x1) if sign>0 else (x1,x0)
 v=[(hi,y0,0),(hi,y1,0),(lo,y0,0),(lo,y1,0),(hi,y0,.63),(hi,y1,.63)]
 f=[(1,3,2,0),(4,5,1,0),(2,4,0),(5,3,1),(3,5,4,2)] if sign>0 else [(0,2,3,1),(0,1,5,4),(0,4,2),(1,3,5),(2,4,5,3)]
 mesh=bpy.data.meshes.new('Rampa_solida'); mesh.from_pydata(v,[],f); mesh.update(); o=bpy.data.objects.new('Rampa_%s'%('direita' if sign>0 else 'esquerda'),mesh); bpy.context.collection.objects.link(o); finish(o,con)
ramp(-1); ramp(1)
# Outside the 3.25 m lane, low guides, not tall barriers.
for i,y in enumerate((-1.72,1.72)): box('Guia_lateral_%d'%i,(0,y,.72),(10.8,.16,.18),edge)
# Blank instrument pedestal outside the lane, separate from rails.
box('Base_pedestal',(0,-2.52,.10),(.7,.7,.2),con)
box('Coluna_pedestal',(0,-2.52,.645),(.22,.22,.89),steel)
box('Caixa_indicador_lisa',(0,-2.52,1.23),(.58,.25,.28),steel)
guard(); bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
print('STAGED',out)
