"""Frozen-v14 presentation experiment: world only, never a model-light edit."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;SOURCE=HERE.parent/'v3/render.py';text=SOURCE.read_text(encoding='utf-8')
for a,b in {"BASE=ROOT/'output/soviet-grocery-store/v3-reference-study'":"BASE=ROOT/'output/soviet-grocery-store/v15-storefront'","BASE/'model-r3/soviet_grocery_store_v3.glb'":"ROOT/'output/soviet-grocery-store/v14-no-conduit-lamp/candidate/soviet_grocery_store_v14.glb'","BASE/'renders-final'":"BASE/'presentation-test-a'"}.items():
 if text.count(a)!=1:raise ValueError(a)
 text=text.replace(a,b)
start=text.index("if os.environ.get('GROCERY_FIXED_ONLY')");end=text.index("report={'model':")
shots="""scene.render.resolution_x=1000;scene.render.resolution_y=700
panes=[obj for obj in meshes if obj.material_slots and all(slot.material and slot.material.name=='V9 Entrance clear optical glass' for slot in obj.material_slots)]
if len(panes)!=7:raise RuntimeError('Glass user drift')
for obj in panes:
 bs=obj.material_slots[0].material.node_tree.nodes.get('Principled BSDF')
 if bs.inputs['Transmission Weight'].default_value<.999:raise RuntimeError('Not physical glass')
capture('original-world',(2.74,-12,2.85),(2.74,-3.4,2.35),40,auto=False)
background=scene.world.node_tree.nodes['Background'];background.inputs[0].default_value=(.55,.55,.55,1);background.inputs[1].default_value=.85
capture('neutral-overcast-world',(2.74,-12,2.85),(2.74,-3.4,2.35),40,auto=False)
for obj in panes:obj.hide_render=True
capture('neutral-overcast-no-glass',(2.74,-12,2.85),(2.74,-3.4,2.35),40,auto=False)
for obj in panes:obj.hide_render=False
(DEST/'presentation-control.json').write_text(json.dumps({'model_sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'changed':'Only world RGB and strength; last diagnostic hides the same seven glass mesh objects. All key lights, camera, geometry/materials/exposure untouched.','original_world':{'rgb':[.17,.18,.20],'strength':.35},'neutral_world':{'rgb':[.55,.55,.55],'strength':.85},'no_new_model_or_lights':True},indent=2)+'\\n',encoding='utf-8')
"""
text=text[:start]+shots+text[end:]
# Execute only fixed project source with checked literal boundaries.
exec(compile(text,str(SOURCE),'exec'),globals())
