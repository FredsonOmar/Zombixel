extends SceneTree
## Isolated asset studio only. No gameplay, saves or main scene are loaded.

var checks := 0
var failures: Array[String] = []

func check(condition: bool, message: String) -> void:
	checks += 1
	if not condition:
		failures.append(message)
		push_error(message)

func _initialize() -> void:
	call_deferred("capture_asset")

func fail(message: String) -> void:
	push_error(message)
	quit(1)

func capture_asset() -> void:
	var input := OS.get_environment("PROP_MODEL_PATH")
	var output := OS.get_environment("PROP_CAPTURE_DIR")
	if input.is_empty() or output.is_empty():
		fail("PROP_MODEL_PATH and PROP_CAPTURE_DIR are required")
		return
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	var error := document.append_from_file(input, state)
	if error != OK:
		fail("Could not parse model: %s" % error)
		return
	# Preserve constant tracks: they restore cartridges when clips are replayed.
	var model := document.generate_scene(state, 30.0, false, false) as Node3D
	if OS.get_environment("PROP_USE_IMPORTED_RESOURCE") == "1":
		if model != null:
			model.free()
		var packed := load("res://assets/weapons/over_under_reference.glb") as PackedScene
		if packed == null:
			fail("Editor-imported PackedScene could not load")
			return
		model = packed.instantiate() as Node3D
	if model == null:
		fail("No model scene generated")
		return
	var viewport := SubViewport.new()
	viewport.size = Vector2i(1400, 650)
	viewport.own_world_3d = true
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport.msaa_3d = Viewport.MSAA_4X
	root.add_child(viewport)
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color.WHITE
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("dce3ed")
	environment.ambient_light_energy = 0.85
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var world_environment := WorldEnvironment.new()
	world_environment.environment = environment
	viewport.add_child(world_environment)
	viewport.add_child(model)
	var meshes := model.find_children("*", "MeshInstance3D", true, false).size()
	if meshes < 10:
		fail("Model mesh inventory is unexpectedly empty")
		return
	for settings in [[Vector3(-35,-35,0), 1.8, Color("fff0dc")],
			[Vector3(-25,145,0), 1.1, Color("dce8ff")],
			[Vector3(-70,-155,0), 0.65, Color.WHITE]]:
		var light := DirectionalLight3D.new()
		light.rotation_degrees = settings[0]
		light.light_energy = settings[1]
		light.light_color = settings[2]
		viewport.add_child(light)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 1.16
	camera.keep_aspect = Camera3D.KEEP_WIDTH
	viewport.add_child(camera)
	camera.current = true
	var target := Vector3(0,-0.004,0)
	var shots := [
		{"name":"side", "position":Vector3(0,0,2), "size":1.15, "target":target},
		{"name":"hero", "position":Vector3(0.55,0.46,1.8), "size":1.15, "target":target},
		{"name":"reverse", "position":Vector3(-0.48,0.30,-1.8), "size":1.15, "target":target},
		{"name":"muzzle", "position":Vector3(1.35,0.26,1.4), "size":0.55, "target":Vector3(0.34,0.06,0)}
	]
	var captures: Array = []
	for shot in shots:
		camera.size = shot["size"]
		camera.position = shot["position"]
		camera.look_at(shot["target"])
		for i in range(4):
			await process_frame
			RenderingServer.force_draw()
		var image := viewport.get_texture().get_image()
		var path := output.path_join("model-" + shot["name"] + ".png")
		var result := image.save_png(path)
		if result != OK:
			fail("Capture failed: " + path)
			return
		captures.append({"name":shot["name"],"path":path,"width":image.get_width(),"height":image.get_height()})
	var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	check(player != null, "Imported GLB must provide an AnimationPlayer")
	if player == null:
		fail("AnimationPlayer not imported")
		return
	var required := ["Open", "Eject", "Load_Two", "Close", "Reload_Full", "Reset"]
	print("PROP_IMPORTED_ANIMATIONS ", player.get_animation_list())
	for clip_name: String in required:
		check(player.has_animation(clip_name), "Missing imported clip: " + clip_name)
	if not failures.is_empty():
		quit(1)
		return
	var hinge := model.find_child("BarrelHinge", true, false) as Node3D
	var stock := model.find_child("StockModule", true, false) as Node3D
	var foreend := model.find_child("ForeendModule", true, false) as Node3D
	var fresh_upper := model.find_child("FreshUpper", true, false) as Node3D
	var fresh_lower := model.find_child("FreshLower", true, false) as Node3D
	var spent_upper := model.find_child("SpentUpper", true, false) as Node3D
	check(hinge != null and stock != null and foreend != null, "Articulated hierarchy imported")
	if hinge == null or stock == null or foreend == null:
		quit(1)
		return
	var initial_stock := stock.transform
	var initial_hinge := hinge.position
	for clip_name: String in required:
		player.play(clip_name)
		player.pause()
		var animation := player.get_animation(clip_name)
		check(animation.length > 0.0, "Nonzero imported duration: " + clip_name)
		for time: float in [0.0, animation.length * 0.5, animation.length]:
			player.seek(time, true)
			await process_frame
			check(stock.transform.is_equal_approx(initial_stock), "Stock stays fixed: " + clip_name)
			check(hinge.position.is_equal_approx(initial_hinge), "Hinge does not detach: " + clip_name)
	player.play("Reload_Full")
	player.pause()
	for time: float in [0.0, 0.74, 1.05, 1.7, 2.42, 3.0, 4.15]:
		player.seek(time, true)
		await process_frame
		if time == 0.74:
			check(absf(hinge.rotation.z) > 0.7, "Real animated barrel assembly opens")
			check(foreend.get_parent() == hinge, "Foreend follows the barrel hinge")
		elif time == 1.7:
			check(fresh_upper.scale.x > 0.9 and fresh_lower.scale.x < 0.01, "Cartridges are inserted sequentially")
		elif time == 3.0:
			check(fresh_upper.position.length() < 0.0001 and fresh_lower.position.length() < 0.0001, "Both cartridges seat")
		elif time == 4.15:
			check(absf(hinge.rotation.z) < 0.0001, "Reload finishes closed")
			check(spent_upper.scale.length() < 0.001, "Old cosmetic casing stays hidden")
	# Also exercise ordinary advancing playback, not only seeked fixture poses.
	player.play("Reset")
	player.seek(0.05,true)
	await process_frame
	player.play("Reload_Full")
	await create_timer(0.9).timeout
	check(player.current_animation_position > 0.7, "AnimationPlayer advances during runtime")
	check(absf(hinge.rotation.z) > 0.7, "Advancing runtime reaches the open pose")
	await create_timer(3.5).timeout
	check(absf(hinge.rotation.z) < 0.0001, "Advancing runtime completes closed")
	player.play("Reset")
	player.seek(0.05,true)
	await process_frame

	check(spent_upper.scale.x > 0.9 and fresh_upper.scale.x < 0.01, "Reset restores shell visibility")
	check(absf(hinge.rotation.z) < 0.0001, "Reset restores the closed hinge")
	# Capture actual imported animation frames; no synthetic image interpolation.
	camera.size = 1.38
	camera.position = Vector3(0.24,0.32,1.8)
	camera.look_at(Vector3(0,-0.11,0))
	var frame_dir := output.path_join("reload-frames")
	DirAccess.make_dir_recursive_absolute(frame_dir)
	var fps := 30
	var frame_count := 144
	player.play("Reload_Full")
	player.pause()
	for i in range(frame_count):
		player.seek(minf(float(i)/fps,4.15),true)
		await process_frame
		RenderingServer.force_draw()
		var image := viewport.get_texture().get_image()
		check(image.save_png(frame_dir.path_join("frame-%04d.png" % i)) == OK, "Animation frame saved: %s" % i)
	for shot in [{"name":"open","time":0.77}, {"name":"insert-upper","time":1.65}, {"name":"insert-lower","time":2.38}]:
		player.seek(shot["time"],true)
		await process_frame
		RenderingServer.force_draw()
		var path := output.path_join("model-"+shot["name"]+".png")
		check(viewport.get_texture().get_image().save_png(path) == OK,"Pose capture saved")
		captures.append({"name":shot["name"],"path":path})
	player.play("Reset")
	player.advance(0.1)
	viewport.size = Vector2i(1100,800)
	for shot in [
		{"name":"breech-detail","time":0.77,"camera":Vector3(-0.08,0.52,0.26),"target":Vector3(-0.045,0.045,0),"size":0.25},
		{"name":"breech-reverse","time":0.77,"camera":Vector3(-0.08,0.52,-0.26),"target":Vector3(-0.045,0.045,0),"size":0.25},
		{"name":"lever-detail","time":0.0,"camera":Vector3(-0.18,0.48,0.20),"target":Vector3(-0.15,0.075,0),"size":0.25},
		{"name":"lower-joint","time":0.77,"camera":Vector3(-0.06,0.18,0.55),"target":Vector3(-0.055,0.035,0),"size":0.18},
		{"name":"lower-joint-reverse","time":0.77,"camera":Vector3(-0.06,0.18,-0.55),"target":Vector3(-0.055,0.035,0),"size":0.18},
		{"name":"lower-joint-closed","time":0.0,"camera":Vector3(-0.06,0.18,0.55),"target":Vector3(-0.055,0.035,0),"size":0.18},
		{"name":"reference-joint","time":0.77,"camera":Vector3(-0.17,0.16,0.55),"target":Vector3(-0.05,-0.005,0),"size":0.24,"rotation":0.86},
		{"name":"reference-photo","time":0.77,"camera":Vector3(-0.27,-0.12,0.44),"target":Vector3(-0.05,-0.005,0),"size":0.24,"rotation":0.86}
	]:
		player.play("Reload_Full")
		player.pause()
		player.seek(shot["time"],true)
		model.rotation.z = shot.get("rotation",0.0)
		camera.position = shot["camera"]
		camera.size = shot["size"]
		camera.look_at(shot["target"])
		for i in range(3):
			await process_frame
			RenderingServer.force_draw()
		var path := output.path_join("model-"+shot["name"]+".png")
		check(viewport.get_texture().get_image().save_png(path) == OK,"Requested detail capture saved")
		captures.append({"name":shot["name"],"path":path})
	var report := {"meshes":meshes,"captures":captures,"renderer":"Godot Compatibility asset studio, not gameplay",
		"clips":required,"checks":checks,"failures":failures,"animation_frames":frame_count,"fps":fps}
	var file := FileAccess.open(output.path_join("godot-capture.json"),FileAccess.WRITE)
	if file == null:
		fail("Could not write capture report")
		return
	file.store_string(JSON.stringify(report,"\t"))
	file.close()
	print("PROP_CAPTURE_RESULT ", JSON.stringify(report))
	model.queue_free()
	viewport.queue_free()
	await process_frame
	quit(0 if failures.is_empty() else 1)
