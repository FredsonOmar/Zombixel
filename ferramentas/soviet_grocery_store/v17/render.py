"""Fresh reimport, scoped concrete close-ups under the unchanged v16 light recipe."""
from pathlib import Path
import ast
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];SOURCE=HERE.parent/'v3/render.py';text=SOURCE.read_text(encoding='utf-8')
for a,b in [("BASE=ROOT/'output/soviet-grocery-store/v3-reference-study'","BASE=ROOT/'output/soviet-grocery-store/v17-concrete'"),("BASE/'model-r3/soviet_grocery_store_v3.glb'","BASE/'candidate-c/soviet_grocery_store_v17.glb'"),("BASE/'renders-final'","BASE/'renders-after-c'")]:
 if text.count(a)!=1:raise ValueError(a)
 text=text.replace(a,b)
previous=ast.parse((HERE.parent/'v15/render.py').read_text(encoding='utf-8'));shots=next(n.value.value for n in previous.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='shots' for t in n.targets));sky=shots[:shots.index('materials=[]')]
shots=sky+"""scene.render.resolution_x=1100;scene.render.resolution_y=760
materials=[]
for mat in bpy.data.materials:
 if mat.name.startswith('V17 Concrete '):
  bs=mat.node_tree.nodes.get('Principled BSDF');materials.append({'name':mat.name,'metallic':float(bs.inputs['Metallic'].default_value),'roughness':float(bs.inputs['Roughness'].default_value)})
(DEST/'imported-materials.json').write_text(json.dumps(materials,indent=2)+'\\n',encoding='utf-8')
capture('exterior-context',(-12.5,-15,1.0),(0,-.8,2.15),55)
capture('entrance-concrete',(-5.5,-14,2.5),(-2.7,-3.95,2.0),54,auto=False)
capture('canopy-close',(-5.4,-8.8,4.2),(-2.7,-4.0,3.69),32,auto=False)
capture('steps-close',(-5.3,-9.4,2.3),(-2.7,-4.65,.45),43,auto=False)
capture('plinth-close',(2.6,-8.5,1.10),(2.6,-3.45,.40),48,auto=False)
(DEST/'presentation.json').write_text(json.dumps({'same_as':'v16 sky/three original area lights, AgX, 32 samples','model_lights_added':False,'concrete_geometry_changed':False,'material_change':'Selected base-colour atlases only, original normal/roughness/UV retained','scope':'Unmatched reference camera; old and new captures use identical declared camera/light.'},indent=2)+'\\n',encoding='utf-8')
"""
start=text.index("if os.environ.get('GROCERY_FIXED_ONLY')");end=text.index("report={'model':");text=text[:start]+shots+text[end:]
# Only fixed project source and checked literal replacements execute.
exec(compile(text,str(SOURCE),'exec'),globals())
