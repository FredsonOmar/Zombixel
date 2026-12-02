"""Script-authored shop interior; run in Mixar background, no side effects on import."""
from pathlib import Path
import bpy, json, hashlib
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/environment_3d/neighborhood_shop_interior'

def mat(name,color,rough=.7,metal=0):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metal
 return m

def box(name,loc,dim,material):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=dim
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(material); return o

def main():
 OUT.mkdir(parents=True,exist_ok=True); bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
 floor=mat('Piso concreto',(.47,.45,.41)); wall=mat('Parede clara',(.72,.70,.64)); metal=mat('Metal pintado',(.42,.45,.43),.55,.2); dark=mat('Metal escuro',(.10,.12,.12),.65,.2); wood=mat('Balcao laminado',(.39,.27,.18)); cream=mat('Embalagem creme',(.69,.61,.43)); green=mat('Embalagem verde',(.24,.37,.28)); red=mat('Embalagem terracota',(.52,.28,.21))
 # Reuse original provenance-verified diffuse map for floor.
 prov=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))
 rec=next(a for a in prov['assets'] if a['asset_id']=='concrete_floor_worn_001')['maps']['diffuse']; p=ROOT/rec['path']; assert hashlib.sha256(p.read_bytes()).hexdigest()==rec['sha256']
 tex=floor.node_tree.nodes.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(str(p)); floor.node_tree.links.new(tex.outputs['Color'],floor.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
 box('Piso',(0,0,-.09),(8,6,.18),floor); box('Parede traseira',(0,2.91,1.5),(8,.18,3),wall); box('Parede lateral',(-3.91,-.09,1.5),(.18,5.82,3),wall)
 box('Rodape traseiro',(0,2.795,.08),(7.82,.05,.16),dark); box('Rodape lateral',(-3.795,0,.08),(.05,5.58,.16),dark)
 # Gondolas parallel to Y; bottom plates support vertical center and shelves.
 for k,x in enumerate((-1.75,.35),1):
  box(f'Gondola{k}_base',(x,.10,.09),(.92,2.65,.18),metal)
  box(f'Gondola{k}_central',(x,.10,.78),(.08,2.55,1.20),metal)
  for z in (.42,.78,1.14):
   for side in (-1,1): box(f'Gondola{k}_prateleira_{z}_{side}',(x+side*.245,.10,z),(.41,2.55,.055),metal)
  for j,y in enumerate((-.75,.05,.85)):
   for side in (-1,1):
    box(f'Produto{k}_{j}_{side}',(x+side*.24,y,.565),(.22,.25,.245),[cream,green,red][(j+k)%3])
 # Wall shelving supported by side uprights and back plane.
 box('Estante_fundo',(-2.0,2.69,1.05),(2.65,.12,2.10),metal)
 for x in (-3.27,-.73): box('Estante_montante',(x,2.50,1.05),(.10,.42,2.1),metal)
 for z in (.30,.72,1.14,1.56,1.98): box('Estante_prateleira',(-2,2.50,z),(2.44,.38,.06),metal)
 for j,x in enumerate((-2.95,-2.48,-2.01,-1.54,-1.07)):
  box('Produto_parede',(x,2.48,.875),(.28,.24,.25),[cream,green,red][j%3])
 # Checkout at front right, accessible around it.
 box('Caixa_base',(2.45,-1.25,.45),(1.9,.75,.90),wood)
 box('Caixa_rodape',(2.45,-1.632,.065),(1.82,.014,.13),dark)
 for x in (1.84,2.45,3.06): box('Caixa_painel',(x,-1.632,.51),(.57,.014,.62),wall)
 for x in (2.145,2.755): box('Caixa_montante',(x,-1.645,.51),(.025,.012,.62),dark)
 box('Caixa_tampo',(2.45,-1.25,.94),(2.02,.86,.08),dark)
 box('Terminal_base',(2.65,-1.25,1.005),(.38,.28,.05),metal)
 box('Terminal_pedestal',(2.65,-1.19,1.10),(.08,.08,.18),dark)
 box('Terminal_tela_apagada',(2.65,-1.19,1.25),(.38,.06,.25),dark)
 # Conservative plan-level checks, metres, not accessibility certification.
 assert abs((-0.09+.18/2))<1e-9
 assert (0.35-.46)-(-1.75+.46)>=1.18-1e-9
 assert (-1.25+.75/2)<(-.10) # checkout remains ahead of main gondola length midpoint
 assert (2.45-1.9/2)-(.35+.46)>=.69-1e-9
 assert abs((.09-.18/2))<1e-9 and abs((.45-.90/2))<1e-9
 bpy.ops.object.select_all(action='SELECT')
 bpy.ops.export_scene.gltf(filepath=str(OUT/'neighborhood_shop_interior.glb'),export_format='GLB',export_tangents=True,export_apply=True)
 # Mixar 4.3.5 glTF exporter flips V but leaves bitangent handedness in
 # Blender's UV convention. Correct the serialized w to glTF UV convention.
 import struct, importlib.util
 glb=OUT/'neighborhood_shop_interior.glb'; raw=bytearray(glb.read_bytes()); json_len=struct.unpack_from('<I',raw,12)[0]; doc=json.loads(bytes(raw[20:20+json_len])); bin_start=20+json_len+8
 tangent_ids={p['attributes']['TANGENT'] for m in doc['meshes'] for p in m['primitives']}
 for i in tangent_ids:
  a=doc['accessors'][i]; v=doc['bufferViews'][a['bufferView']]; assert a['componentType']==5126 and a['type']=='VEC4'
  base=bin_start+v.get('byteOffset',0)+a.get('byteOffset',0); stride=v.get('byteStride',16)
  for n in range(a['count']):
   off=base+n*stride+12; value=struct.unpack_from('<f',raw,off)[0]; struct.pack_into('<f',raw,off,-value)
 glb.write_bytes(raw)
 from mathutils import Vector
 objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
 points=[o.matrix_world @ Vector(corner) for o in objects for corner in o.bound_box]
 lo=[min(v[i] for v in points) for i in range(3)]; hi=[max(v[i] for v in points) for i in range(3)]
 meta={'id':'neighborhood_shop_interior','label':'Loja de bairro — interior','sha256':hashlib.sha256(glb.read_bytes()).hexdigest(),'meshes':len(doc['meshes']),'triangles':sum(doc['accessors'][p['indices']]['count']//3 for m in doc['meshes'] for p in m['primitives']),'materials':len(doc.get('materials',[])),'dimensions_m':{'xyz_blender_z_up':[round(hi[i]-lo[i],6) for i in range(3)],'min_xyz':[round(v,6) for v in lo],'max_xyz':[round(v,6) for v in hi]},'method':'local script-authored Mixar bpy geometry','units':'metres (proposed)','floor_m':[8,6], 'gondolas':2,'wall_shelf':1,'checkout':1,'textures':[{'source':rec['path'],'sha256':rec['sha256'],'license':'CC0-1.0','provider':'Poly Haven'}], 'limitations':['No Godot import, collision, LOD, accessibility certification or exterior fit verified'], 'clearances_m':{'between_gondola_bases':1.18,'gondola_to_checkout_x':.69}}
 (OUT/'neighborhood_shop_interior.asset.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
if __name__=='__main__': main()
