"""Second bounded presentation trial: actual sky environment, no model change."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;SOURCE=HERE/'presentation_test.py';text=SOURCE.read_text(encoding='utf-8')
a="BASE/'presentation-test-a'";assert text.count(a)==1;text=text.replace(a,"BASE/'presentation-test-c'")
a="background=scene.world.node_tree.nodes['Background'];background.inputs[0].default_value=(.55,.55,.55,1);background.inputs[1].default_value=.85"
b="""background=scene.world.node_tree.nodes['Background']
sky=scene.world.node_tree.nodes.new('ShaderNodeTexSky')
required=('sky_type','sun_disc','sun_elevation','sun_rotation','air_density','aerosol_density','ozone_density')
if any(not hasattr(sky,field) for field in required):raise RuntimeError('Installed sky-node API differs')
sky.sky_type='MULTIPLE_SCATTERING';sky.sun_disc=False;sky.sun_elevation=.65;sky.sun_rotation=1.2;sky.air_density=1.;sky.aerosol_density=3.;sky.ozone_density=1.
neutral=scene.world.node_tree.nodes.new('ShaderNodeRGBToBW');scene.world.node_tree.links.new(sky.outputs['Color'],neutral.inputs['Color']);scene.world.node_tree.links.new(neutral.outputs['Val'],background.inputs[0]);background.inputs[1].default_value=.18"""
assert text.count(a)==1;text=text.replace(a,b)
a="'changed':'Only world RGB and strength; last diagnostic hides the same seven glass mesh objects. All key lights, camera, geometry/materials/exposure untouched.'"
b="'changed':'Only world graph changed to desaturated multiple-scattering sky (installed RNA API), sun-disc off, strength .18; same keys/camera/geometry/materials/exposure. No new lights or internal scenery. Last control hides seven glass objects.'"
assert text.count(a)==1;text=text.replace(a,b)
a="'neutral_world':{'rgb':[.55,.55,.55],'strength':.85}";assert text.count(a)==1;text=text.replace(a,"'neutral_world':{'graph':'Multiple-scattering sky -> RGBToBW -> Background','strength':.18,'sun_disc':False}")
# Fixed owned renderer and literal source replacements only.
exec(compile(text,str(SOURCE),'exec'),globals())
