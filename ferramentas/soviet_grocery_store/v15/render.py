"""Reimport storefront derivative; fixed-camera A/B under declared sky."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;SOURCE=HERE.parent/'v3/render.py';text=SOURCE.read_text(encoding='utf-8')
for a,b in {"BASE=ROOT/'output/soviet-grocery-store/v3-reference-study'":"BASE=ROOT/'output/soviet-grocery-store/v15-storefront'","BASE/'model-r3/soviet_grocery_store_v3.glb'":"BASE/'candidate-a/soviet_grocery_store_v15.glb'","BASE/'renders-final'":"BASE/'renders-after'"}.items():
 if text.count(a)!=1:raise ValueError(a)
 text=text.replace(a,b)
start=text.index("if os.environ.get('GROCERY_FIXED_ONLY')");end=text.index("report={'model':")
shots="""sky=scene.world.node_tree.nodes.new('ShaderNodeTexSky');sky.sky_type='MULTIPLE_SCATTERING';sky.sun_disc=False;sky.sun_elevation=.65;sky.sun_rotation=1.2;sky.air_density=1.;sky.aerosol_density=3.;sky.ozone_density=1.
neutral=scene.world.node_tree.nodes.new('ShaderNodeRGBToBW');scene.world.node_tree.links.new(sky.outputs['Color'],neutral.inputs['Color']);background=scene.world.node_tree.nodes['Background'];scene.world.node_tree.links.new(neutral.outputs['Val'],background.inputs[0]);background.inputs[1].default_value=.18
materials=[];seen=set()
for obj in meshes:
 for slot in obj.material_slots:
  mat=slot.material
  if not mat or mat.name in seen:continue
  if mat.name.startswith('V15') or mat.name=='V9 Entrance clear optical glass':
   bs=mat.node_tree.nodes.get('Principled BSDF');materials.append({'name':mat.name,'color':list(bs.inputs['Base Color'].default_value),'metallic':float(bs.inputs['Metallic'].default_value),'roughness':float(bs.inputs['Roughness'].default_value),'transmission':float(bs.inputs['Transmission Weight'].default_value)});seen.add(mat.name)
(DEST/'imported-materials.json').write_text(json.dumps(materials,indent=2)+'\\n',encoding='utf-8')
scene.render.resolution_x=1100;scene.render.resolution_y=760
capture('storefront-front',(2.74,-12,2.85),(2.74,-3.4,2.35),40,auto=False)
capture('frame-close',(-.02,-6.8,2.45),(.47,-3.43,2.43),57,auto=False)
capture('exterior-context',(-12.5,-15,1.0),(0,-.8,2.15),55)
capture('storefront-inside',(2.74,2.9,2.65),(2.74,-3.4,2.4),23,auto=False)
(DEST/'presentation.json').write_text(json.dumps({'world':'Multiple-scattering sky -> RGBToBW -> Background','world_strength':.18,'sun_disc':False,'keys':'same three original area lights','model_light_nodes_added':False,'glass_material_changed':False,'purpose':'Disclosed neutral inspection environment, not recovered reference lighting. Compare old/new under this same environment; old-world studies retained separately.'},indent=2)+'\\n',encoding='utf-8')
"""
text=text[:start]+shots+text[end:]
# Only fixed project source and checked literal replacement bodies execute.
exec(compile(text,str(SOURCE),'exec'),globals())
