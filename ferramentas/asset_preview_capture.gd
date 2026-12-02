extends SceneTree

const MAIN_SCENE := "res://cenas/prototipos/survival_prototype.tscn"
const MODEL_TURN_FRAMES := 12
const MODEL_FRAME_SIZE := 320

func _initialize() -> void:
	call_deferred("_capture")

func _render_capture_frame() -> void:
	# Automatic presentation pauses when the owned window is minimized. A
	# process tick plus an explicit real GPU draw also updates SubViewports;
	# waiting only for frame_post_draw could otherwise never resume.
	await process_frame
	RenderingServer.force_draw()

func _capture() -> void:
	var packed := load(str(ProjectSettings.get_setting("application/run/main_scene"))) as PackedScene
	if packed == null:
		push_error("Could not load configured survival main scene")
		quit(1)
		return
	var world := packed.instantiate()
	if "automatic_persistence" in world:
		world.automatic_persistence = false
		world.seed_override = 17321
	root.add_child(world)
	if world.has_method("start_outing"):
		world.start_outing()
	elif not "campaign" in world:
		push_error("Unsupported configured main scene for catalog capture")
		quit(1)
		return
	await create_timer(1.0).timeout
	await _render_capture_frame()
	var image := root.get_viewport().get_texture().get_image()
	var path := OS.get_environment("ASSET_PREVIEW_CAPTURE_PATH")
	if path.is_empty():
		path = "user://asset_preview_3d.png"
	var result := image.save_png(path)
	print("ASSET_PREVIEW_CAPTURE path=", path, " size=", image.get_size(), " result=", result)
	var campaign_ok := true
	if "campaign" in world:
		var output_dir := OS.get_environment("ASSET_PREVIEW_MODEL_DIR")
		if output_dir.is_empty():
			push_error("ASSET_PREVIEW_MODEL_DIR is required")
			quit(1)
			return
		DirAccess.make_dir_recursive_absolute(output_dir)
		campaign_ok = await load("res://ferramentas/asset_preview_campaign.gd").export_and_capture(self, world, output_dir)
	var residential_ok := await _capture_residential_scene(OS.get_environment("ASSET_PREVIEW_MODEL_DIR"))
	# Retain every accepted legacy prop/turntable even after the main changes.
	world.queue_free()
	await process_frame
	var legacy := load(MAIN_SCENE).instantiate() as Node3D
	root.add_child(legacy)
	await process_frame
	var models_ok := await _capture_model_turntables(legacy)
	legacy.queue_free()
	await process_frame
	await _render_capture_frame()
	quit(0 if result == OK and models_ok and campaign_ok and residential_ok else 1)


func _capture_residential_scene(output_dir: String) -> bool:
	var scene_path := "res://cenas/prototipos/residential_quality.tscn"
	if not FileAccess.file_exists(scene_path): return true
	if output_dir.is_empty():
		push_error("Residential capture requires ASSET_PREVIEW_MODEL_DIR")
		return false
	var packed := load(scene_path) as PackedScene
	if packed == null:
		push_error("Could not load actual residential quality scene")
		return false
	var viewport := SubViewport.new()
	viewport.name = "ResidentialCatalogCapture"
	viewport.size = Vector2i(int(ProjectSettings.get_setting("display/window/size/viewport_width", 640)), int(ProjectSettings.get_setting("display/window/size/viewport_height", 360)))
	viewport.own_world_3d = true
	viewport.msaa_3d = root.msaa_3d
	viewport.screen_space_aa = root.screen_space_aa
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	var residence := packed.instantiate()
	viewport.add_child(residence)
	# The authored scene supplies its own camera, daylight and GI profile.
	# Hide only its inspection instructions, never the game's camera or HUD.
	var controls := residence.get_node_or_null("InspectionControls") as CanvasLayer
	if controls != null: controls.visible = false
	# Let SDFGI converge over actual rendered frames, not a headless force_draw.
	for frame in range(120):
		await _render_capture_frame()
	var image := viewport.get_texture().get_image()
	var error: Error = image.save_png(output_dir.path_join("residential-quality.png"))
	print("RESIDENTIAL_SCENE_CAPTURE source=", scene_path, " path=", output_dir.path_join("residential-quality.png"), " size=", image.get_size(), " camera=", residence.camera.transform, " sdfgi=", residence.lighting.environment.sdfgi_enabled, " settled_frames=120 result=", error)
	viewport.free()
	return error == OK

func _capture_model_turntables(world: Node) -> bool:
	var output_dir := OS.get_environment("ASSET_PREVIEW_MODEL_DIR")
	if output_dir.is_empty():
		push_error("ASSET_PREVIEW_MODEL_DIR is required for model previews")
		return false
	var dir_error := DirAccess.make_dir_recursive_absolute(output_dir)
	if dir_error != OK and dir_error != ERR_ALREADY_EXISTS:
		push_error("Could not create model preview directory: %s" % dir_error)
		return false
	var viewport := SubViewport.new()
	viewport.name = "AssetModelPreviewViewport"
	viewport.size = Vector2i(MODEL_FRAME_SIZE, MODEL_FRAME_SIZE)
	viewport.transparent_bg = true
	viewport.own_world_3d = true
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.0, 0.0, 0.0, 0.0)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("#d7e0e8")
	environment.ambient_light_energy = 0.75
	var world_environment := WorldEnvironment.new()
	world_environment.environment = environment
	viewport.add_child(world_environment)
	var stage := Node3D.new()
	stage.name = "ModelStage"
	viewport.add_child(stage)
	var key_light := DirectionalLight3D.new()
	key_light.rotation_degrees = Vector3(-42.0, -32.0, 0.0)
	key_light.light_energy = 1.5
	stage.add_child(key_light)
	var fill_light := DirectionalLight3D.new()
	fill_light.rotation_degrees = Vector3(-24.0, 142.0, 0.0)
	fill_light.light_energy = 0.7
	stage.add_child(fill_light)
	var camera := Camera3D.new()
	camera.name = "TurntableCamera"
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 6.0
	stage.add_child(camera)
	camera.current = true
	var bottle_item: Node = world.find_child("Loot_Água", true, false)
	var can_item: Node = world.find_child("Loot_Enlatado", true, false)
	var bottle_source: Node = bottle_item.find_child("Bottle", true, false) if bottle_item else null
	var can_source: Node = can_item.find_child("Supply", true, false) if can_item else null
	var models := [
		{"slug": "sedan", "source": world.find_child("AbandonedSedan", true, false), "target": Vector3(0.0, 0.85, 0.0), "size": 5.0},
		{"slug": "water-bottle", "source": bottle_source, "target": Vector3.ZERO, "size": 1.1},
		{"slug": "supply-can", "source": can_source, "target": Vector3.ZERO, "size": 1.1},
	]
	var tree_center := Vector3(-12.4, 0.0, -4.3)
	var tree_root := Node3D.new()
	tree_root.name = "TreeModel"
	for child in world.get_children():
		if child is MeshInstance3D:
			var offset: Vector3 = child.global_position - tree_center
			if Vector2(offset.x, offset.z).length() <= 1.5:
				var mesh_copy := child.duplicate() as MeshInstance3D
				mesh_copy.position = offset
				tree_root.add_child(mesh_copy)
	if tree_root.get_child_count() > 0:
		models.insert(1, {"slug": "tree", "source": tree_root, "target": Vector3(0.0, 2.2, 0.0), "size": 5.5})
	else:
		push_error("Could not find the generated tree meshes for model preview")
		return false
	for model in models:
		var source: Node3D = model["source"] as Node3D
		if source == null:
			push_error("Could not find model source: %s" % model["slug"])
			return false
		var clone := source.duplicate() as Node3D
		clone.name = "Preview_%s" % model["slug"]
		clone.position = Vector3.ZERO
		clone.rotation = Vector3.ZERO
		stage.add_child(clone)
		camera.size = float(model["size"])
		var target: Vector3 = model["target"]
		for frame in range(MODEL_TURN_FRAMES):
			var angle := TAU * float(frame) / float(MODEL_TURN_FRAMES)
			camera.position = target + Vector3(cos(angle) * 8.0, 4.1, sin(angle) * 8.0)
			camera.look_at(target, Vector3.UP)
			await _render_capture_frame()
			var model_image := viewport.get_texture().get_image()
			var frame_path := "%s/%s-%02d.png" % [output_dir, model["slug"], frame]
			var save_error := model_image.save_png(frame_path)
			if save_error != OK:
				push_error("Could not save model preview frame: %s" % frame_path)
				return false
			print("ASSET_MODEL_FRAME slug=", model["slug"], " frame=", frame, " path=", frame_path)
		clone.queue_free()
		await process_frame
	tree_root.free()
	viewport.queue_free()
	await process_frame
	await _render_capture_frame()
	return true
