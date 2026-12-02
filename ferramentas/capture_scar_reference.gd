extends SceneTree
## External GLTFDocument import in an isolated scratch project. Cosmetic only.
## Invoke through: python ferramentas/test_scar_assets.py --capture

const CLIPS := ["idle", "fire", "reload", "rack", "inspect", "equip", "fold_stock"]
const MODULES := ["WeaponMotion", "SCAR_Reference_VisualOnly", "MagazineModule", "ChargingHandleModule", "TriggerPivot", "EjectedCasing", "StockPivot"]
var checks := 0
var failures: Array[String] = []
var start_ms := 0
var viewport: SubViewport
var camera: Camera3D
var player: AnimationPlayer
var model: Node3D
var baseline: Dictionary = {}
var modules: Dictionary = {}
var output := ""

func _initialize() -> void:
	start_ms = Time.get_ticks_msec()
	call_deferred("capture_asset")

func _process(_delta: float) -> bool:
	if Time.get_ticks_msec() - start_ms > 300000:
		push_error("SCAR studio watchdog expired; no success report")
		quit(1)
	return false

func check(condition: bool, message: String) -> void:
	checks += 1
	if not condition:
		failures.append(message)
		push_error(message)

func fail(message: String) -> void:
	push_error(message)
	quit(1)

func remember(node: Node) -> void:
	if node is Node3D:
		baseline[node] = node.transform
	for child in node.get_children():
		remember(child)

func restored(label: String) -> void:
	for node: Node3D in baseline:
		check(node.transform.is_equal_approx(baseline[node]), label + ": " + str(node.name) + " baseline restored")

func select_pose(clip: String, time: float) -> void:
	player.play(clip)
	player.pause()
	player.seek(time, true)

func save_frame(path: String) -> void:
	await process_frame
	RenderingServer.force_draw()
	await RenderingServer.frame_post_draw
	var image := viewport.get_texture().get_image()
	check(image != null and not image.is_empty(), "Real viewport image: " + path)
	if image == null or image.is_empty():
		return
	check(image.save_png(path) == OK, "PNG saved: " + path)

func capture_asset() -> void:
	var input := OS.get_environment("PROP_MODEL_PATH")
	output = OS.get_environment("PROP_CAPTURE_DIR")
	if input.is_empty() or output.is_empty():
		fail("PROP_MODEL_PATH and PROP_CAPTURE_DIR are required")
		return
	if DisplayServer.get_name() == "headless":
		fail("Graphical renderer required for SCAR captures; headless is not visual evidence")
		return
	if DirAccess.make_dir_recursive_absolute(output) != OK:
		fail("Cannot create capture directory")
		return
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	var error := document.append_from_file(input, state)
	if error != OK:
		fail("Could not parse external GLB: %s" % error)
		return
	model = document.generate_scene(state) as Node3D
	if model == null:
		fail("GLTFDocument did not generate a Node3D scene")
		return
	viewport = SubViewport.new()
	viewport.size = Vector2i(1400, 800)
	viewport.own_world_3d = true
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport.msaa_3d = Viewport.MSAA_4X
	root.add_child(viewport)
	viewport.add_child(model)
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color.WHITE
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("dce3ed")
	environment.ambient_light_energy = 0.8
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var world_environment := WorldEnvironment.new()
	world_environment.environment = environment
	viewport.add_child(world_environment)
	for settings in [[Vector3(-35,-35,0), 1.8, Color("fff0dc")], [Vector3(-25,145,0), 1.0, Color("dce8ff")], [Vector3(-70,-155,0), 0.65, Color.WHITE]]:
		var light := DirectionalLight3D.new()
		light.rotation_degrees = settings[0]
		light.light_energy = settings[1]
		light.light_color = settings[2]
		viewport.add_child(light)
	camera = Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.keep_aspect = Camera3D.KEEP_WIDTH
	viewport.add_child(camera)
	camera.current = true
	var meshes := model.find_children("*", "MeshInstance3D", true, false).size()
	check(meshes > 0, "Imported visible mesh inventory")
	var players := model.find_children("*", "AnimationPlayer", true, false)
	check(players.size() == 1, "Exactly one imported AnimationPlayer")
	if players.size() != 1:
		quit(1)
		return
	player = players[0] as AnimationPlayer
	player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	player.stop()
	for name: String in MODULES:
		var node := model if str(model.name) == name else model.find_child(name, true, false) as Node3D
		check(node != null, "Imported module: " + name)
		modules[name] = node
	for clip: String in CLIPS:
		check(player.has_animation(clip), "Imported clip: " + clip)
	if not failures.is_empty():
		quit(1)
		return
	check(modules["SCAR_Reference_VisualOnly"].get_parent() == modules["WeaponMotion"], "Visual root beneath WeaponMotion")
	remember(model)
	print("SCAR_IMPORTED_ANIMATIONS ", player.get_animation_list())
	var clip_reports: Array = []
	for clip: String in CLIPS:
		var animation := player.get_animation(clip)
		check(animation.length > 0.0 and animation.length <= 20.0, "Bounded nonzero duration: " + clip)
		if animation.length <= 0.0 or animation.length > 20.0:
			quit(1)
			return
		select_pose(clip, 0.0)
		restored(clip + " start")
		var samples: Array[float] = [0.0, animation.length]
		for index in range(1, 65):
			samples.append(animation.length * float(index) / 65.0)
		for track in range(animation.get_track_count()):
			for key in range(animation.track_get_key_count(track)):
				samples.append(animation.track_get_key_time(track, key))
		samples.sort()
		var changed := false
		var magazine_travel := 0.0
		var casing_visible := false
		var expected_changed := false
		var expected := {"rack":"ChargingHandleModule", "fold_stock":"StockPivot", "fire":"TriggerPivot", "reload":"MagazineModule"}
		for time: float in samples:
			player.seek(time, true)
			for node: Node3D in baseline:
				changed = changed or not node.transform.is_equal_approx(baseline[node])
			var magazine: Node3D = modules["MagazineModule"]
			magazine_travel = maxf(magazine_travel, baseline[magazine].origin.y - magazine.position.y)
			var casing: Node3D = modules["EjectedCasing"]
			casing_visible = casing_visible or (casing.is_visible_in_tree() and casing.scale.x > 0.5 and casing.scale.y > 0.5 and casing.scale.z > 0.5)
			if expected.has(clip):
				var articulated: Node3D = modules[expected[clip]]
				expected_changed = expected_changed or not articulated.transform.is_equal_approx(baseline[articulated])
		check(changed, "Actual imported transforms vary: " + clip)
		if expected.has(clip):
			check(expected_changed, "Named cosmetic module moves: " + clip)
		if clip == "reload":
			check(magazine_travel > 0.10, "Reload removes magazine downward")
		if clip == "fire":
			check(casing_visible, "Fire makes cosmetic casing visible")
		player.seek(animation.length, true)
		restored(clip + " end")
		var casing: Node3D = modules["EjectedCasing"]
		check(casing.scale.x > 0.0 and casing.scale.x <= 0.0001, "Casing hidden nonsingular at clip end: " + clip)
		# Real AnimationPlayer advancing playback, separate from seeked poses.
		player.play(clip)
		player.advance(0.0)
		var advanced_changed := false
		for index in range(120):
			player.advance(animation.length / 120.0)
			for node: Node3D in baseline:
				advanced_changed = advanced_changed or not node.transform.is_equal_approx(baseline[node])
		check(advanced_changed, "Advancing AnimationPlayer changes transforms: " + clip)
		player.advance(0.00001)
		player.pause()
		restored(clip + " playback completion")
		clip_reports.append({"name":clip, "seconds":animation.length, "tracks":animation.get_track_count(), "changed":changed, "advanced_changed":advanced_changed})
	# Every static view is the actual authored baseline, not a synthetic pose.
	var captures: Array = []
	var target := Vector3(-0.025, -0.055, 0)
	var shots := [
		{"name":"side", "position":Vector3(-0.025,-0.055,2), "size":1.18, "target":target},
		{"name":"hero", "position":Vector3(0.45,0.35,1.8), "size":1.22, "target":target},
		{"name":"reverse", "position":Vector3(-0.45,0.30,-1.8), "size":1.22, "target":target},
		{"name":"detail", "position":Vector3(0.10,0.16,1.8), "size":0.50, "target":Vector3(-0.08,-0.025,0)},
		{"name":"front-close", "position":Vector3(0.62,0.27,1.8), "size":0.27, "target":Vector3(0.275,0.044,0)},
		{"name":"front-reverse", "position":Vector3(0.60,0.20,-1.8), "size":0.27, "target":Vector3(0.275,0.044,0)},
		{"name":"magazine-close", "position":Vector3(0.18,0.12,1.8), "size":0.24, "target":Vector3(-0.008,-0.115,0)},
		{"name":"magazine-reverse", "position":Vector3(-0.18,-0.30,-1.8), "size":0.24, "target":Vector3(-0.008,-0.115,0)}]
	for shot in shots:
		camera.size = shot["size"]
		camera.position = shot["position"]
		camera.look_at(shot["target"])
		var path := output.path_join("model-" + shot["name"] + ".png")
		await save_frame(path)
		captures.append({"name":shot["name"], "path":path})
	var sequences: Array = []
	for pose in [{"name":"withdrawing","time":0.39},{"name":"returning","time":2.25}]:
		select_pose("reload",pose["time"])
		camera.size = 0.28
		camera.position = Vector3(0.18,-0.16,1.8)
		camera.look_at(Vector3(0.025,-0.11,0))
		await save_frame(output.path_join("magazine-"+pose["name"]+".png"))
	select_pose("reload",0.0)
	var fps := 30
	camera.size = 1.50
	camera.position = Vector3(0.28,0.24,1.8)
	camera.look_at(Vector3(-0.03,-0.14,0))
	for clip: String in ["reload", "fire", "rack", "fold_stock"]:
		var animation := player.get_animation(clip)
		var frame_dir := output.path_join(clip + "-frames")
		check(DirAccess.make_dir_recursive_absolute(frame_dir) == OK, "Frame directory: " + clip)
		var frame_count := int(ceil(animation.length * fps)) + 1
		select_pose(clip, 0.0)
		for index in range(frame_count):
			player.seek(minf(float(index) / fps, animation.length), true)
			await save_frame(frame_dir.path_join("frame-%04d.png" % index))
		restored(clip + " rendered completion")
		sequences.append({"clip":clip, "directory":frame_dir, "frames":frame_count, "fps":fps, "seconds":animation.length})
	var report := {"sha256":FileAccess.get_sha256(input), "meshes":meshes, "captures":captures, "clips":clip_reports, "checks":checks, "failures":failures, "sequences":sequences, "renderer":"Godot Compatibility isolated external GLTFDocument studio; not gameplay or human approval"}
	var file := FileAccess.open(output.path_join("godot-capture.json"), FileAccess.WRITE)
	if file == null:
		fail("Cannot write SCAR capture report")
		return
	file.store_string(JSON.stringify(report, "\t"))
	file.close()
	print("SCAR_CAPTURE_RESULT ", JSON.stringify(report))
	viewport.queue_free()
	await process_frame
	quit(0 if failures.is_empty() else 1)
