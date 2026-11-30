"""Presentation-only frozen v18 study; no material/mesh/model export or inner lights."""
from pathlib import Path
import ast
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];SOURCE=HERE.parent/'v3/render.py';text=SOURCE.read_text(encoding='utf-8')
for a,b in [("BASE=ROOT/'output/soviet-grocery-store/v3-reference-study'","BASE=ROOT/'output/soviet-grocery-store/v19-glass-presentation'"),("BASE/'model-r3/soviet_grocery_store_v3.glb'","ROOT/'output/soviet-grocery-store/v18-corner/candidate-e/soviet_grocery_store_v18.glb'"),("BASE/'renders-final'","BASE/'study-a'")]:
 if text.count(a)!=1:raise ValueError(a)
 text=text.replace(a,b)
previous=ast.parse((HERE.parent/'v15/render.py').read_text(encoding='utf-8'));oldshots=next(n.value.value for n in previous.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='shots' for t in n.targets));sky=oldshots[:oldshots.index('materials=[]')]
shots=sky+"""scene.render.resolution_x=900;scene.render.resolution_y=650;scene.cycles.samples=128;scene.cycles.seed=19001;scene.cycles.use_animated_seed=False
panes=[]
for obj in meshes:
 mats=[slot.material for slot in obj.material_slots if slot.material]
 if mats and all(m.name=='V9 Entrance clear optical glass' for m in mats):panes.append(obj)
if len(panes)!=7:raise RuntimeError('Optical inventory mismatch')
material_before={m.name:m.as_pointer() for m in bpy.data.materials}
geometry_before={o.name:{'vertices':len(o.data.vertices),'polygons':len(o.data.polygons)} for o in meshes}
position=(2.74,-12,2.85);target=(2.74,-3.4,2.35)
capture('original-128',position,target,40,auto=False)
for o in meshes:o.cycles.is_caustics_receiver=True
for o in panes:o.cycles.is_caustics_caster=True
for o in scene.objects:
 if o.type=='LIGHT':o.data.cycles.is_caustics_light=True
capture('shadow-caustics-128',position,target,40,auto=False)
# Exterior-only broad frontal illumination. Never an internal light or emissive wall.
area('Exterior frontal study',(1.,-7.5,2.5),1200,7)
fill=bpy.data.objects['Exterior frontal study'];aim(fill,(1.,2.9,2.25));fill.data.cycles.is_caustics_light=True
capture('caustics-plus-exterior-fill',position,target,40,auto=False)
for o in panes:o.hide_render=True
capture('same-fill-glass-hidden-control',position,target,40,auto=False)
for o in panes:o.hide_render=False
if material_before!={m.name:m.as_pointer() for m in bpy.data.materials}:raise RuntimeError('Unexpected material modification')
if geometry_before!={o.name:{'vertices':len(o.data.vertices),'polygons':len(o.data.polygons)} for o in meshes}:raise RuntimeError('Unexpected geometry modification')
probe={'model_sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'glass_objects':len(panes),'samples_per_view':128,'cycles_seed':19001,'lights':[],'caustics_casters':[o.name for o in panes],'material_before_after_identity':True,'geometry_before_after_counts':True,'model_exported':False,'camera_light_baseline':'Original world and three area lights as v18, original-128 vs shadow-caustics-128 changes only renderer object/light shadow-caustic flags. Extra external light appears only in last pair.','limits':'Presentation study not a glass-material/model correction or native Godot test. Last control omits original seven glass meshes only for diagnosis.'}
for o in scene.objects:
 if o.type=='LIGHT':probe['lights'].append({'name':o.name,'position':list(o.location),'energy':o.data.energy,'size':o.data.size,'shadow_caustics':o.data.cycles.is_caustics_light})
(DEST/'study-settings.json').write_text(json.dumps(probe,indent=2)+'\\n',encoding='utf-8')
"""
start=text.index("if os.environ.get('GROCERY_FIXED_ONLY')");end=text.index("report={'model':");text=text[:start]+shots+text[end:]
# Checked owned local renderer only, no untrusted executable inputs.
exec(compile(text,str(SOURCE),'exec'),globals())
