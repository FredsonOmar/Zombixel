"""Presentation-only A/B: same GLB/light/camera, glazing on versus hidden."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;SOURCE=HERE.parent/'v3/render.py';text=SOURCE.read_text(encoding='utf-8')
for a,b in {"BASE=ROOT/'output/soviet-grocery-store/v3-reference-study'":"BASE=ROOT/'output/soviet-grocery-store/v14-no-conduit-lamp'","BASE/'model-r3/soviet_grocery_store_v3.glb'":"BASE/'candidate/soviet_grocery_store_v14.glb'","BASE/'renders-final'":"BASE/'diagnose-dark-glass'"}.items():
 if text.count(a)!=1:raise ValueError(a)
 text=text.replace(a,b)
start=text.index("if os.environ.get('GROCERY_FIXED_ONLY')");end=text.index("report={'model':")
shots="""scene.render.resolution_x=900;scene.render.resolution_y=650
panes=[];probe=[]
for obj in meshes:
 mats=[slot.material for slot in obj.material_slots if slot.material]
 if mats and all(m.name=='V9 Entrance clear optical glass' for m in mats):
  panes.append(obj)
  bs=mats[0].node_tree.nodes.get('Principled BSDF')
  probe.append({'object':obj.name,'transmission':float(bs.inputs['Transmission Weight'].default_value),'ior':float(bs.inputs['IOR'].default_value),'base_color':list(bs.inputs['Base Color'].default_value)})
if len(panes)!=7 or any(x['transmission']<.999 for x in probe):raise RuntimeError('Unexpected actual imported glass')
capture('glass-present',(2.74,-12,2.55),(2.74,-3.4,2.35),40,auto=False)
for pane in panes:pane.hide_render=True
capture('glass-hidden',(2.74,-12,2.55),(2.74,-3.4,2.35),40,auto=False)
for pane in panes:pane.hide_render=False
(DEST/'actual-import-probe.json').write_text(json.dumps({'probe':probe,'model_unchanged':True,'control':'Seven optical mesh objects hidden only in the second render; all other geometry, camera and lighting unchanged. No GLB written.'},indent=2)+'\\n',encoding='utf-8')
"""
text=text[:start]+shots+text[end:]
# Execute only fixed inspected local rendering code; no untrusted code input.
exec(compile(text,str(SOURCE),'exec'),globals())
