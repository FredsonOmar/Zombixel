"""Build a static illustrative crossing, locally in Mixar/Blender."""
import bpy, sys, json, hashlib, math, struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
claim=json.loads((ROOT/'ferramentas/railway_level_crossing/ownership.json').read_text())
if claim.get('asset_id')!='railway_level_crossing' or claim.get('owner')!='bus-guardhouse-dock-gantry-continuous' or claim.get('status') not in ('reserved','delivered_pending_visual_review'):
    raise RuntimeError('Crossing ownership unavailable')
args=sys.argv[sys.argv.index('--')+1:]
if len(args)!=1 or args[0] not in ('round-a','round-b'): raise RuntimeError('Expected -- round-a or round-b')
out=ROOT/'output/railway-level-crossing'/args[0]
if out.exists(): raise RuntimeError('Refusing overwrite: '+str(out))
out.mkdir(parents=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def mat(n,c,metal=0,rough=.8):
 m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough
 return m
stone=mat('Ballast - analytic',(.19,.18,.16)); wood=mat('Sleeper - analytic',(.19,.105,.06)); steel=mat('Rail steel',(.31,.33,.34),.7,.45); road=mat('Paving',(.37,.38,.37)); concrete=mat('Footing',(.48,.47,.43)); dark=mat('Signal housing',(.045,.05,.055),.15); lens=mat('Unlit lens',(.19,.025,.025)); red=mat('Boom red',(.67,.035,.025)); white=mat('Boom white',(.84,.84,.78))
def box(name,lo,hi,material):
 center=[(a+b)/2 for a,b in zip(lo,hi)]; dim=[b-a for a,b in zip(lo,hi)]
 bpy.ops.mesh.primitive_cube_add(size=1,location=center); o=bpy.context.object; o.name=name; o.dimensions=dim; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(material)
box('ballast',(-4,-4,0),(4,4,.2),stone)
for i,y in enumerate([-3.65,-3.05,-2.45,-1.85,1.85,2.45,3.05,3.65]): box('sleeper_%d'%i,(-1.25,y-.12,.2),(1.25,y+.12,.32),wood)
for s,x in [('L',-.75),('R',.75)]:
 for layer,w,z0,z1 in [('foot',.18,.32,.36),('web',.07,.36,.42),('head',.12,.42,.48)]: box('rail_%s_%s'%(s,layer),(x-w/2,-4,z0),(x+w/2,4,z1),steel)
for i,(x0,x1) in enumerate([(-3.6,-.85),(-.65,.65),(.85,3.6)]): box('deck_%d'%i,(x0,-1.5,.2),(x1,1.5,.48),road)
for side,x,y in [('A',-3,2.3),('B',3,-2.3)]:
 box('gate_%s_base'%side,(x-.35,y-.35,.2),(x+.35,y+.35,.38),concrete)
 box('gate_%s_post'%side,(x-.12,y-.12,.38),(x+.12,y+.12,1.4),dark)
 box('gate_%s_head'%side,(x-.19,y-.19,1.4),(x+.19,y+.19,1.75),dark)
 for i in range(8): box('arm_%s_segment_%d'%(side,i),(x-.065,y-.065,1.75+i*.34),(x+.065,y+.065,1.75+(i+1)*.34),red if i%2==0 else white)
 # Closed 16-sided discs sit flush on the signal's exterior face.
 sign=1 if side=='A' else -1
 ya,yb=(y-.28,y-.19) if sign==1 else (y+.19,y+.28)
 box('signal_%s_support'%side,(x-.15,ya,1.45),(x+.15,yb,1.70),dark)
 for i in range(2):
  lens_y=ya-.0125 if sign==1 else yb+.0125
  bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=.06, depth=.025, end_fill_type='NGON', location=(x-.075+i*.15,lens_y,1.575), rotation=(math.pi/2,0,0))
  o=bpy.context.object; o.name='signal_%s_lens_%d'%(side,i); o.data.materials.append(lens)
bpy.ops.export_scene.gltf(filepath=str(out/'passagem_nivel.glb'),export_format='GLB',export_apply=True)
p=out/'passagem_nivel.glb'; h=hashlib.sha256(p.read_bytes()).hexdigest(); recipe=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
raw=p.read_bytes()
magic,version,total=struct.unpack_from('<4sII',raw,0)
if magic!=b'glTF' or version!=2 or total!=len(raw): raise RuntimeError('Invalid exported GLB header')
size,kind=struct.unpack_from('<I4s',raw,12)
if kind!=b'JSON': raise RuntimeError('Missing GLB JSON chunk')
doc=json.loads(raw[20:20+size])
triangles=0
for mesh in doc.get('meshes',[]):
 for primitive in mesh['primitives']:
  if primitive.get('mode',4)!=4: raise RuntimeError('Unexpected non-triangle primitive')
  accessor=primitive.get('indices',primitive['attributes']['POSITION'])
  count=doc['accessors'][accessor]['count']
  if count%3: raise RuntimeError('Invalid triangle index count')
  triangles+=count//3
sidecar={'id':'railway_level_crossing','owner':claim['owner'],'label':'Passagem ferroviária em nível','sha256':h,'meshes':len(doc.get('meshes',[])),'triangles':triangles,'materials':len(doc.get('materials',[])),'sources':[],'recipe_sha256':recipe,'visual_approval':False,'method':'script local bpy; materiais analíticos','scope':'prop estático cosmético; sem mecânica ou certificação'}
(out/'passagem_nivel.asset.json').write_text(json.dumps(sidecar,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(sidecar,ensure_ascii=False))
