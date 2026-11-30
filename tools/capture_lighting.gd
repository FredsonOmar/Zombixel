extends SceneTree
## Real campaign renderer, controlled clock/staging, no user data or AI traversal.
var game
var label: String = "candidate"
var folder: String
var records: Array[Dictionary] = []

func _initialize() -> void:
	for argument: String in OS.get_cmdline_user_args():
		if argument.begins_with("--label="): label = argument.trim_prefix("--label=")
	call_deferred("_run")

func settle(count: int = 20) -> void:
	for i in range(count):
		await process_frame
		RenderingServer.force_draw()

func capture(name: String) -> void:
	await settle()
	var image: Image = root.get_texture().get_image()
	var path: String = folder.path_join(name + ".png")
	if image.save_png(path) != OK:
		push_error("LIGHTING CAPTURE SAVE FAILED " + path)
		quit(1)
	var env: Environment
	for child: Node in game.get_children():
		if child is WorldEnvironment: env = child.environment
	var sun: DirectionalLight3D = game.get_node("LateAfternoonSun")
	records.append({"file": name + ".png", "minute": game.campaign.minute,
		"width": image.get_width(), "height": image.get_height(),
		"sun_energy": sun.light_energy, "ambient_energy": env.ambient_light_energy,
		"renderer": RenderingServer.get_current_rendering_method(),
		"camera": str(game.camera.global_transform), "player": str(game.player.position)})

func stage(at: Vector3, minute: float) -> void:
	game.player.position = at
	game.player.velocity = Vector3.ZERO
	game.campaign.set_position(game.local_identity, at)
	game.campaign.minute = minute
	game.refresh_stream(true)
	for enemy in game.enemies: enemy.set_physics_process(false)
	game._follow_camera(0.0)
	game._physics_process(0.0)

func _run() -> void:
	create_timer(180).timeout.connect(func(): push_error("LIGHTING CAPTURE TIMEOUT"); quit(1))
	root.set_flag(Window.FLAG_NO_FOCUS, true)
	root.mouse_passthrough = true
	folder = "res://output/validation/lighting/" + label
	DirAccess.make_dir_recursive_absolute(folder)
	game = load(ProjectSettings.get_setting("application/run/main_scene")).instantiate()
	game.start_in_developer_mode = false
	game.automatic_persistence = false
	game.seed_override = 17321
	root.add_child(game)
	current_scene = game
	await physics_frame
	game.paused = true
	game.player.controlled_locally = false
	game.hud.visible = false
	var home: Vector3 = game.player.position
	stage(home, 840.0)
	await capture("01-day-gameplay")
	var hospital: Dictionary = game.campaign.layout.hospital
	stage(hospital.entrance + Vector3(0, 0.1, 5), 840.0)
	await capture("02-hospital-exterior")
	stage(hospital.entrance + Vector3(0, 0.1, -5), 840.0)
	await capture("03-hospital-interior")
	stage(home, 1050.0)
	await capture("04-dusk-gameplay")
	stage(home, 0.0)
	await capture("05-night-gameplay")
	game.hud.visible = true
	stage(home, 840.0)
	await capture("06-day-hud")
	game.hud.visible = false
	stage(hospital.entrance + Vector3(0, 0.1, -5), 1050.0)
	await capture("07-hospital-dusk")
	stage(hospital.entrance + Vector3(0, 0.1, -5), 0.0)
	await capture("08-hospital-night")
	var file := FileAccess.open(folder.path_join("manifest.json"), FileAccess.WRITE)
	if file == null:
		push_error("LIGHTING MANIFEST FAILED")
		quit(1)
		return
	file.store_string(JSON.stringify({"label": label, "views": records,
		"limits": "real configured scene and unchanged gameplay camera; fixed seed, clock/staging, AI frozen, persistence disabled; not an FPS benchmark or human approval"}, "\t"))
	file.close()
	print("LIGHTING CAPTURE COMPLETE ", records.size(), " views ", folder)
	quit(0)
