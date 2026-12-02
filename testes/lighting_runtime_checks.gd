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
	game.free()
	await process_frame
	print("RESULT " + JSON.stringify({"passed": passed, "failed": failed}))
	quit(1 if not failed.is_empty() else 0)
