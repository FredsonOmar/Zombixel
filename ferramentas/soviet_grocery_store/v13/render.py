"""Fresh glTF reimport and fixed-presentation exterior finish A/B captures."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;SOURCE=HERE.parent/'v3/render.py'
text=SOURCE.read_text(encoding='utf-8')
for a,b in {
 "BASE=ROOT/'output/soviet-grocery-store/v3-reference-study'":"BASE=ROOT/'output/soviet-grocery-store/v13-exterior-finish'",
 "BASE/'model-r3/soviet_grocery_store_v3.glb'":"BASE/'candidate-b/soviet_grocery_store_v13.glb'",
 "BASE/'renders-final'":"BASE/'renders-after-b-focus'",
}.items():
 if text.count(a)!=1:raise ValueError('Renderer anchor drift: '+a)
 text=text.replace(a,b)
start=text.index("if os.environ.get('GROCERY_FIXED_ONLY')");end=text.index("report={'model':")
shots="""native=[]
def ancestors(socket):
 pending=[link.from_node for link in socket.links];seen=set();result=[]
 while pending:
  node=pending.pop()
  if node.as_pointer() in seen:continue
  seen.add(node.as_pointer());result.append(node)
  pending.extend(link.from_node for inp in node.inputs for link in inp.links)
 return result
checked=set()
for obj in meshes:
 for slot in obj.material_slots:
  mat=slot.material
  if mat is None or not mat.name.startswith('V13 Exterior ') or mat.name in checked:continue
  bs=mat.node_tree.nodes.get('Principled BSDF')
  if bs is None:raise RuntimeError('Missing imported exterior shader')
  colour_images=[node for node in ancestors(bs.inputs['Base Color']) if node.type=='TEX_IMAGE']
  if len(colour_images)!=1:raise RuntimeError('Exterior base-colour image connection missing')
  image=colour_images[0];uvs=[node.uv_map for node in ancestors(image.inputs['Vector']) if node.type=='UVMAP']
  if len(uvs)!=1 or obj.data.uv_layers.find(uvs[0])!=1:raise RuntimeError('New base colour did not import on UV1')
  if image.image.colorspace_settings.name!='sRGB':raise RuntimeError('Base-colour image colour-space mismatch')
  native.append({'material':mat.name,'object':obj.name,'image':image.image.name,'size':list(image.image.size),'uv_layer':uvs[0],'uv_index':1,'colour_space':image.image.colorspace_settings.name});checked.add(mat.name)
if MODEL.name.endswith('_v13.glb') and len(native)!=8:raise RuntimeError('Missing new exterior material category')
inside=[]
for origin,direction in [((0,0,2),(0,0,1)),((0,0,2),(0,0,-1)),((2.7,0,4),(0,-1,0)),((0,0,2),(1,0,0))]:
 hit,point,normal,face,obj,matrix=scene.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector(origin),Vector(direction))
 if not hit:raise RuntimeError('Missing protected interior surface')
 mat=obj.data.materials[obj.data.polygons[face].material_index]
 if mat.name!='Textured weathered mineral plaster':raise RuntimeError('Protected interior changed')
 inside.append({'origin':origin,'direction':direction,'material':mat.name})
(DEST/'native-material-probe.json').write_text(json.dumps({'exterior':native,'inside':inside},indent=2)+'\\n',encoding='utf-8')
scene.render.resolution_x=1100;scene.render.resolution_y=760
phase=os.environ.get('GROCERY_V13_RENDER_PHASE','focus')
if phase in ('focus','all'):
 capture('exterior-context',(-12.5,-15,1.0),(0,-.8,2.15),55)
 capture('base-close',(-5.1,-9.3,1.5),(-3.7,-3.5,1.4),45,auto=False)
if phase in ('details','all'):
 capture('front-finish',(0,-23,2.4),(0,-3.4,2.3),50)
 capture('side-finish',(-16,-.6,2.4),(-6.52,0,2.2),40,auto=False)
 capture('roof-finish',(8,-11,11),(0,0,4.1),43,auto=False)
 capture('rear-finish',(12,17,8),(0,1.0,2.2),50)
"""
text=text[:start]+shots+text[end:]
# Only the fixed local renderer source and checked literal edits are executed.
exec(compile(text,str(SOURCE),'exec'),globals())
