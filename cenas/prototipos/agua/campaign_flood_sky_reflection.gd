extends RefCounted
## Read only: the campaign retains ownership of the sky and weather.
var enabled:=true
var last: Dictionary={}

func sync(mat: ShaderMaterial,env: Environment,sun: DirectionalLight3D=null,moon: DirectionalLight3D=null) -> bool:
	var active:=enabled and is_instance_valid(env) and env.background_mode==Environment.BG_SKY and env.sky!=null and env.sky.sky_material is ProceduralSkyMaterial
	var values: Dictionary={"sky_reflection_enabled":active}
	if active:
		var sky: ProceduralSkyMaterial=env.sky.sky_material
		values["sky_top"]=sky.sky_top_color
		values["sky_horizon"]=sky.sky_horizon_color
		values["sky_curve"]=sky.sky_curve
		values["sky_energy"]=maxf(0.0,env.background_energy_multiplier*sky.sky_energy_multiplier)
		for entry in [{"name":"sun","light":sun},{"name":"moon","light":moon}]:
			var light: DirectionalLight3D=entry.light
			var prefix: String="sky_"+entry.name+"_"
			var valid:=is_instance_valid(light) and light.is_inside_tree() and light.is_visible_in_tree() and not light.light_negative
			values[prefix+"energy"]=clampf(light.light_energy,0.0,4.0) if valid else 0.0
			values[prefix+"direction"]=light.global_basis.z.normalized() if valid else Vector3.UP
			values[prefix+"color"]=light.light_color if valid else Color.WHITE
	for key in values:
		if not last.has(key) or last[key]!=values[key]:
			mat.set_shader_parameter(key,values[key])
	last=values
	return active
