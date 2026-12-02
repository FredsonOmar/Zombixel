"""Original waiting room assembly. Import-safe; run with Mixar in background."""
from pathlib import Path
import hashlib, json
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets/environment_3d/hospital_waiting_room/hospital_waiting_room.glb'

def main():
 import bpy
 from mathutils import Vector
 OUT.parent.mkdir(parents=True, exist_ok=True)
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
 records={x['asset_id']:x for x in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']}
 sources=[]
 def material(name,color,rough=.7,metal=0,source=None):
  m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
  n=m.node_tree.nodes; links=m.node_tree.links; b=n.get('Principled BSDF'); b.inputs['Base Color'].default_value=(*color,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
  if source:
   for role,slot,space in [('diffuse','Base Color','sRGB'),('normal_opengl',None,'Non-Color'),('roughness','Roughness','Non-Color')]:
    rec=records[source]['maps'][role]; p=ROOT/rec['path']; h=hashlib.sha256(p.read_bytes()).hexdigest()
    if h!=rec['sha256']: raise ValueError('PBR hash mismatch: '+str(p))
    sources.append({'path':rec['path'],'sha256':h,'role':role,'license':'CC0-1.0 Poly Haven'})
    t=n.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(str(p),check_existing=True); t.image.colorspace_settings.name=space
    if slot: links.new(t.outputs['Color'],b.inputs[slot])
    else:
     normal=n.new('ShaderNodeNormalMap'); normal.inputs['Strength'].default_value=.35; links.new(t.outputs['Color'],normal.inputs['Color']); links.new(normal.outputs['Normal'],b.inputs['Normal'])
  return m
 floor=material('Piso mineral',(1,1,1),source='concrete_floor_worn_001'); wall=material('Reboco',(1,1,1),source='white_plaster_02'); wood=material('Mesa madeira',(1,1,1),source='wood_planks')
 metal=material('Metal pintado grafite',(.10,.13,.14),.53,.45); seat=material('Estofado lavavel',(.12,.23,.24),.83); black=material('Polimero',(.035,.045,.045),.78); guard=material('Protecao',(.48,.52,.49),.75)
 def box(name,loc,size,mat,bevel=0):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(mat)
  if bevel:
   mod=o.modifiers.new('Cantos','BEVEL'); mod.width=min(bevel,min(size)*.4); mod.segments=3; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier=mod.name)
  return o
 box('Piso',(0,0,-.10),(8,6,.2),floor)
 box('Parede traseira',(0,2.91,1.5),(8,.18,3),wall)
 box('Parede lateral corte',(-3.91,1.35,1.5),(.18,2.94,3),wall)
 box('Rodape traseiro',(0,2.81,.09),(7.8,.02,.18),metal)
 box('Rodape lateral',(-3.81,1.35,.09),(.02,2.92,.18),metal)
 box('Protecao traseira',(0,2.78,.95),(7.75,.06,.12),guard,.01)
 box('Protecao lateral',(-3.78,1.35,.95),(.06,2.90,.12),guard,.01)
 # Two rows face the open front; each row has three distinct cushions on shared frame.
 def bench(tag,cx,cy,count):
  width=count*.62
  box(tag+'_viga',(cx,cy,.32),(width+.16,.10,.10),metal,.015)
  for k in range(count):
   x=cx+(k-(count-1)/2)*.62
   box(tag+'_assento_'+str(k+1),(x,cy-.02,.48),(.56,.56,.12),seat,.045)
   box(tag+'_encosto_'+str(k+1),(x,cy+.245,.79),(.56,.12,.60),seat,.045)
   for yy in (cy-.21,cy+.21):
    box(tag+'_pe_%d_%s'%(k+1,'frente' if yy<cy else 'tras'),(x,yy,.215),(.045,.045,.43),metal,.01)
    box(tag+'_sapata_%d_%s'%(k+1,'frente' if yy<cy else 'tras'),(x,yy,.015),(.09,.09,.03),black,.006)
  for dx in (-width/2-.025,width/2+.025):
   box(tag+'_braco_suporte',(cx+dx,cy,.56),(.045,.045,.43),metal,.008)
   box(tag+'_braco',(cx+dx,cy-.015,.775),(.07,.48,.05),black,.015)
 bench('fileira_A',-.65,1.70,3)
 bench('fileira_B',-.65,-.05,3)
 bench('individual',2.55,1.55,1)
 box('mesa_tampo',(2.55,.05,.57),(.78,.70,.08),wood,.025)
 for x in (2.25,2.85):
  for y in (-.20,.30): box('mesa_pe',(x,y,.265),(.055,.055,.53),metal,.01)
 # Empty magazine rack: back, bottom and low retaining lip, no inserted paper.
 box('suporte_costas',(3.30,2.72,.90),(.52,.07,.55),metal,.01)
 box('suporte_base',(3.30,2.58,.65),(.52,.27,.04),metal,.01)
 box('suporte_frente',(3.30,2.46,.73),(.52,.035,.18),metal,.008)
 for x in (3.06,3.54): box('suporte_lado',(x,2.58,.74),(.035,.25,.18),metal,.006)
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
 for o in objs:
  bpy.context.view_layer.objects.active=o; tri=o.modifiers.new('Triangulate','TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=tri.name)
  uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap'); tile=3 if o.active_material==floor else 1.5 if o.active_material==wood else 1
  for poly in o.data.polygons:
   n=(o.matrix_world.to_3x3()@poly.normal).normalized(); axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co
    uv.data[li].uv=((p.x/tile,p.y/tile) if axis==2 else ((p.x/tile,p.z/tile) if axis==1 else (p.y/tile,p.z/tile)))
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=str(OUT),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 # Mixar's exporter flips V but leaves tangent handedness in the old convention.
 # Invert only W in exported FLOAT VEC4 accessors; verify against UV derivatives in tests.
 import struct
 data=bytearray(OUT.read_bytes()); json_len=struct.unpack_from('<I',data,12)[0]; doc=json.loads(data[20:20+json_len]); bin_start=20+json_len+8
 ids={p['attributes']['TANGENT'] for mesh in doc['meshes'] for p in mesh['primitives'] if 'TANGENT' in p['attributes']}
 for i in ids:
  a=doc['accessors'][i]; v=doc['bufferViews'][a['bufferView']]
  if a['componentType']!=5126 or a['type']!='VEC4' or a.get('sparse'): raise ValueError('Unexpected tangent accessor')
  start=bin_start+v.get('byteOffset',0)+a.get('byteOffset',0); stride=v.get('byteStride',16)
  for j in range(a['count']):
   off=start+j*stride+12; value=struct.unpack_from('<f',data,off)[0]; struct.pack_into('<f',data,off,-value)
 OUT.write_bytes(data)
 pts=[o.matrix_world@Vector(c) for o in objs for c in o.bound_box]; dims=[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
 meta={'label':'Sala de espera hospitalar','sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),'meshes':len(objs),'triangles':sum(len(o.data.polygons) for o in objs),'dimensions_m_mixar_xyz':dims,'sources':sources,'method':'geometria original por script Mixar/bpy; UV mundo','scope':'sala em corte, sem recepcao; dimensoes artisticas, acessibilidade nao certificada'}
 OUT.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8'); print('META',json.dumps(meta))

if __name__ == '__main__':
 main()
