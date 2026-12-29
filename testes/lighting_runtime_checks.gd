extends SceneTree
## Lighting-resource/integration checks, not a claim of visual or gameplay quality.
var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func check(value: bool, message: String) -> void:
	print(("PASS " if value else "FAIL ") + message)
	(passed if value else failed).append(message)

func _run() -> void:
	create_timer(90).timeout.connect(func(): push_error("LIGHTING CHECKS TIMEOUT"); quit(1))
	var game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = false
	game.automatic_persistence = false
	game.seed_override = 17321
	root.add_child(game)
	await physics_frame
	game.paused = true
	var env: Environment = null
	for child: Node in game.get_children():
		if child is WorldEnvironment:
			env = child.environment
	check(env != null, "configured campaign has a real WorldEnvironment")
	if env != null:
		check(env.ambient_light_source == Environment.AMBIENT_SOURCE_SKY, "daylight ambient illumination comes from the sky, not a flat grey fill")
		var sun: DirectionalLight3D = game.get_node("LateAfternoonSun")
		check(sun.shadow_enabled and sun.light_angular_distance > 0.1, "daylight has contact-hardening soft directional shadows")
		check(env.ssao_enabled and env.ssil_enabled, "3D scene enables contact occlusion and screen-space indirect light")
		game.campaign.minute = 840.0
		game._physics_process(0.0)
		var daylight_energy: float = sun.light_energy
		var daylight_rotation: Vector3 = sun.rotation
		game.campaign.minute = 0.0
		var state_before: String = var_to_str(game.campaign.to_dict())
		game._physics_process(0.0)
		check(sun.light_energy < daylight_energy * 0.05 and sun.rotation != daylight_rotation, "campaign midnight removes direct sunlight instead of tinting a daylight render")
		check(game.dark_overlay.color.a == 0.0, "night illumination does not use a fullscreen dark overlay")
		check(var_to_str(game.campaign.to_dict()) == state_before, "lighting leaves authoritative campaign state and progression unchanged")
		var moon: DirectionalLight3D = game.get_node_or_null("Moonlight")
		check(moon != null and moon.light_energy > 0 and moon.shadow_enabled, "night retains directional moonlight and real shadows")
		var rig = game.scene_lighting
		var sky: Sky = env.sky
		var worst := 0.0
		var minimum := INF
		var prior := Vector2.ZERO
		for minute in 1441:
			rig.set_time(minute, 0.0, true)
			var light := Vector2(sun.light_energy, moon.light_energy)
			minimum = minf(minimum, light.x + light.y)
			if minute > 0:
				worst = maxf(worst, prior.distance_to(light))
			prior = light
		print("LIGHT ", minimum, " ", worst)
		check(minimum > 0.15 and worst < 0.10, "solo light stays continuous across sunrise, sunset and midnight")
		check(moon.shadow_enabled and is_equal_approx(moon.shadow_opacity, 0.10), "solo softens real moon shadows")
		rig.set_time(0.0)
		check(is_equal_approx(moon.shadow_opacity, 1.0), "same minute restores normal shadows outside solo")
		rig.set_time(360.0)
		check(is_zero_approx(moon.light_energy), "preview keeps the published lunar arc")
		rig.set_time(360.0, 0.0, true)
		check(moon.visible and moon.light_energy > 0.15 and moon.rotation_degrees.x < -10.0, "solo dawn fill reaches horizontal ground")
		rig.set_time(720.0, 0.0, true)
		var dry := Vector2(sun.light_energy, env.background_energy_multiplier)
		var cloud: float = rig.weather_cloudiness
		rig.set_time(720.0, 1.0, true)
		check(sun.light_energy < dry.x and env.background_energy_multiplier < dry.y and is_equal_approx(rig.weather_cloudiness, 1.0), "rain closes cloud cover and reduces direct and sky light at fixed time")
		rig.set_time(720.0, 0.0, true)
		check(dry.is_equal_approx(Vector2(sun.light_energy, env.background_energy_multiplier)) and is_equal_approx(cloud, rig.weather_cloudiness), "clear weather recovers the original front and energy")
		check(env.sky == sky and var_to_str(game.campaign.to_dict()) == state_before, "same sky and unchanged simulation throughout the cycle")
	game.free()
	await process_frame
	print("RESULT " + JSON.stringify({"passed": passed, "failed": failed}))
	quit(1 if not failed.is_empty() else 0)
