"""Fresh native glTF reimport, inward material rays and scoped render views."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'v3/render.py'
text=SOURCE.read_text(encoding='utf-8')
for a,b in {
 "BASE=ROOT/'output/soviet-grocery-store/v3-reference-study'":"BASE=ROOT/'output/soviet-grocery-store/v12-white-interior'",
 "BASE/'model-r3/soviet_grocery_store_v3.glb'":"BASE/'candidate-a/soviet_grocery_store_v12.glb'",
 "BASE/'renders-final'":"BASE/'renders'",
}.items():
 if text.count(a)!=1:raise ValueError('Native rendering source drift: '+a)
 text=text.replace(a,b)
start=text.index("if os.environ.get('GROCERY_FIXED_ONLY')")
end=text.index("report={'model':")
shots="""probe=[]
for origin,direction in [((0,0,2),(0,0,1)),((0,0,2),(0,0,-1)),((2.7,0,4),(0,-1,0)),((0,0,2),(1,0,0))]:
 hit,point,normal,face,obj,matrix=scene.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector(origin),Vector(direction))
 if not hit:raise RuntimeError('Missing inside surface after native glTF reimport')
 material=obj.data.materials[obj.data.polygons[face].material_index]
 if material.name!='Textured weathered mineral plaster':raise RuntimeError('Native inward material mismatch: '+material.name)
 probe.append({'origin':origin,'direction':direction,'point':list(point),'material':material.name})
(DEST/'white-material-native-probe.json').write_text(json.dumps(probe,indent=2)+'\\n',encoding='utf-8')
scene.render.resolution_x=1100;scene.render.resolution_y=760
capture('interior-white',(5.1,2.6,2.15),(-1.2,-1.0,2.1),20,auto=False)
capture('interior-storefront',(2.74,2.9,2.65),(2.74,-3.4,2.4),23,auto=False)
capture('exterior-preserved',(-12.5,-15,1.0),(0,-.8,2.15),55)
"""
text=text[:start]+shots+text[end:]
# Execute only the fixed local renderer with checked literal boundaries.
exec(compile(text,str(SOURCE),'exec'),globals())
