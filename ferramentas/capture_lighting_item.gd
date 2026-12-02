extends SceneTree
## Presentation-only verification of the existing approved 3D prop under game lighting.
## No changes to the asset, gameplay, or the catalog. No extra studio fill lights.
var stage: Node3D
var lighting: RefCounted
var model: Node3D
var folder := "res://output/validation/lighting/item"
var checks: int = 0

func _initialize() -> void:
	call_deferred("_run")

func require(ok: bool, message: String) -> bool:
	if not ok:
		push_error("LIGHTING ITEM FAILED " + message)
		quit(1)
		return false
	checks += 1
	print("PASS " + message)
	return true

func _run() -> void:
	create_timer(90).timeout.connect(func(): push_error("LIGHTING ITEM TIMEOUT"); quit(1))
	root.set_flag(Window.FLAG_NO_FOCUS, true)
	root.mouse_passthrough = true
	DirAccess.make_dir_recursive_absolute(folder)
	stage = Node3D.new()
	root.add_child(stage)
	current_scene = stage
	lighting = load("res://codigo/apresentacao/iluminacao/rig_iluminacao_3d.gd").new()
	lighting.setup(stage)
	for argument: String in OS.get_cmdline_user_args():
		if argument == "--diagnostic-no-sun-shadows":
			lighting.sun.shadow_enabled = false
		if argument.begins_with("--diagnostic-bias="):
			lighting.sun.shadow_bias = argument.trim_prefix("--diagnostic-bias=").to_float()
		if argument.begins_with("--diagnostic-normal-bias="):
			lighting.sun.shadow_normal_bias = argument.trim_prefix("--diagnostic-normal-bias=").to_float()
		if argument.begins_with("--label="):
			folder = "res://output/validation/lighting/" + argument.trim_prefix("--label=")
	DirAccess.make_dir_recursive_absolute(folder)
	var scene: PackedScene = load("res://assets/weapons/over_under_reference.glb")
	if not require(scene != null, "existing approved GLB imports in actual Godot"): return
	model = scene.instantiate()
	stage.add_child(model)
	var bounds := AABB()
	var first := true
	var meshes: int = 0
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh: MeshInstance3D = node
		if not mesh.is_visible_in_tree(): continue
		var box: AABB = mesh.global_transform * mesh.get_aabb()
		bounds = box if first else bounds.merge(box)
		first = false
		meshes += 1
	if not require(meshes > 100 and bounds.size.length() > 0.5, "actual imported mesh geometry and material volumes are present"): return
	model.position.y = -bounds.position.y + 0.015
	var floor_mesh := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(12.0, 12.0)
	floor_mesh.mesh = plane
	var matte := StandardMaterial3D.new()
	matte.albedo_color = Color("8c9396")
	matte.roughness = 0.92
	floor_mesh.material_override = matte
	stage.add_child(floor_mesh)
	var camera := Camera3D.new()
	stage.add_child(camera)
	var target: Vector3 = bounds.get_center() + Vector3(0, model.position.y, 0)
	camera.position = target + Vector3(0.35, 0.34, 1.6)
	camera.look_at(target)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.keep_aspect = Camera3D.KEEP_WIDTH
	camera.size = 1.3
	camera.near = 0.01
	camera.far = 30.0
	camera.current = true
	for shot: Dictionary in [{"name": "3d-item-day", "minute": 840.0}, {"name": "3d-item-dusk", "minute": 1050.0}, {"name": "3d-item-night", "minute": 0.0}]:
		lighting.set_time(shot.minute)
		for frame in range(35):
			await process_frame
			RenderingServer.force_draw()
		var image: Image = root.get_texture().get_image()
		if not require(image.get_width() >= 1280 and image.get_height() >= 720, "native graphical rendering " + shot.name): return
		if not require(image.save_png(folder.path_join(shot.name + ".png")) == OK, "fresh actual 3D capture " + shot.name): return
		if shot.name == "3d-item-dusk":
			var delta: float = 0.0
			var samples: int = 0
			# This empty matte-floor patch has no model, shadow silhouette or texture.
			# A smooth lighting gradient must not contain repeated dark stripes.
			for y in range(50, 180, 2):
				for x in range(100, 499, 2):
					delta += absf(image.get_pixel(x, y).get_luminance() - image.get_pixel(x + 1, y).get_luminance()) * 255.0
					samples += 1
			print("MATTE FLOOR ADJACENT DELTA ", delta / samples)
			if not require(delta / samples < 0.1, "grazing sunlight keeps a smooth floor free of shadow-acne stripes"): return
	print("LIGHTING ITEM COMPLETE ", checks, " resource/capture checks; same production rig, unchanged approved model")
	quit(0)
