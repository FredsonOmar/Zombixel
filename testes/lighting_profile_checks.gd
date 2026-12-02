extends SceneTree
## O perfil e dado de apresentacao; o rig continua dono da aplicacao e do relogio.

const Perfil = preload("res://codigo/apresentacao/iluminacao/perfil_iluminacao.gd")

var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func check(value: bool, message: String) -> void:
	print(("PASS " if value else "FAIL ") + message)
	(passed if value else failed).append(message)

func _run() -> void:
	create_timer(60.0).timeout.connect(func(): push_error("LIGHTING PROFILE TIMEOUT"); quit(1))
	var resource: Perfil = load("res://dados/iluminacao/campanha.tres")
	check(resource != null, "perfil de iluminacao da campanha existe como recurso")
	if resource != null:
		check(resource.get_script() != null, "perfil possui schema tipado")
		check(resource.get("ssao_enabled") == true and resource.get("ssil_enabled") == true, "perfil preserva oclusao e luz indireta atuais")
		check(is_equal_approx(float(resource.get("exposure_day")), 1.0) and is_equal_approx(float(resource.get("exposure_night")), 3.1), "perfil preserva exposicao diurna e clareia a noite")
		check(resource.sun_shadow_mode == DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS and resource.sun_shadow_blend_splits, "perfil campanha usa duas divisoes de sombra com blend")
		var rig: Variant = load("res://codigo/apresentacao/iluminacao/rig_iluminacao_3d.gd").new()
		check(rig != null, "rig compartilhado reside na camada de apresentacao")
		if rig != null:
			var world := Node3D.new()
			root.add_child(world)
			rig.setup(world)
			rig.apply_profile(resource)
			check(rig.sun.name == "LateAfternoonSun" and rig.moon.name == "Moonlight", "perfil preserva os nomes publicos dos nos de luz")
			check(rig.environment.ssao_enabled and rig.environment.ssil_enabled, "rig aplica efeitos do perfil ao Environment")
			check(rig.environment.sky.sky_material == rig.sky_material, "ceu renderizado usa o material ativo do perfil")
			rig.set_time(840.0)
			check(rig.environment.sky.sky_material.sky_top_color.is_equal_approx(resource.sky_day_top), "cores do perfil chegam ao material do ceu renderizado")
			var day: Dictionary = _snapshot(rig)
			rig.set_time(0.0)
			var night: Dictionary = _snapshot(rig)
			check(day.energy > 0.0 and night.energy == 0.0 and night.exposure > day.exposure, "aplicacao do perfil mantem ciclo dia e noite")
			world.free()
		var residential: Perfil = load("res://dados/iluminacao/residencial.tres")
		check(residential != null, "perfil residencial de inspecao existe como recurso")
		if residential != null:
			check(residential.sdfgi_enabled and residential.sun_shadow_mode == DirectionalLight3D.SHADOW_ORTHOGONAL, "perfil residencial declara SDFGI e sombras ortogonais")
			check(is_equal_approx(residential.ambient_energy_day, 0.72) and is_equal_approx(residential.fog_density, 0.0008), "perfil residencial preserva calibracao de ambiente e nevoa")
			check(is_equal_approx(residential.sun_elevation_max, 48.0 / sin(510.0 / 720.0 * PI)) and is_equal_approx(residential.sun_yaw_offset, 27.5), "perfil residencial concentra orientacao solar antes espalhada no script")
	print("RESULT " + JSON.stringify({"passed": passed, "failed": failed}))
	quit(1 if not failed.is_empty() else 0)

func _snapshot(rig: Variant) -> Dictionary:
	return {"energy": rig.sun.light_energy, "exposure": rig.environment.tonemap_exposure}
