extends SceneTree
## Presentation only: frozen five-variant collection and accepted canopy.
var instance: Node3D
var output := OS.get_environment("COLLECTION_OUTPUT")
var started := 0
var images: Array[String] = []
var selected_seeds: Array[int] = []
var selections: Array = []
var checks := 0

func _initialize() -> void:
	started = Time.get_ticks_msec()
	call_deferred("run")

func _process(_delta: float) -> bool:
	if Time.get_ticks_msec() - started > 90000:
		push_error("Collection presentation watchdog")
		quit(1)
	return false

func check(ok: bool, label: String) -> void:
	if not ok:
		push_error("FAIL " + label)
		quit(1)
		assert(false, label)
	checks += 1

func signature(node: Node) -> Dictionary:
	var result := {}
	for child in node.find_children("*", "MeshInstance3D", true, false):
		result[str(node.get_path_to(child))] = {"transform":child.global_transform,"mesh":child.mesh}
	return result

func fit(camera: Camera3D) -> void:
	var safe := Rect2(Vector2(30, 100), root.get_visible_rect().size - Vector2(60, 175))
	for attempt in range(64):
		var fits := true
		for parent in [instance.get_node("ModeloCorrigido"),instance.get_node("SacadasVariaveis")]:
			for mesh in parent.find_children("*", "MeshInstance3D", true, false):
				var box: AABB = mesh.get_aabb()
				for i in range(8):
					var point: Vector3 = mesh.to_global(box.get_endpoint(i))
					if camera.is_position_behind(point) or not safe.has_point(camera.unproject_position(point)):
						fits = false
		if fits:
			check(true, "complete model fits clear viewport area")
			return
		camera.size *= 1.04
	check(false,"model fit failed")

func capture(label: String) -> void:
	for frame in range(16):
		await process_frame
	RenderingServer.force_draw()
	await RenderingServer.frame_post_draw
	var path := output.path_join(label + ".png")
	check(root.get_texture().get_image().save_png(path) == OK,"saved " + label)
	images.append(path)

func run() -> void:
	instance = (load("res://inspection.tscn") as PackedScene).instantiate()
	root.add_child(instance)
	await process_frame
	var fixed := signature(instance.get_node("ModeloCorrigido"))
	check(not fixed.is_empty(),"shell imported")
	# Choose two documented examples that actually contain all five types.
	# This selection is presentation-only, not a new distribution rule.
	for seed_value in range(128):
		instance.call("generate",seed_value)
		var selection: Array = instance.get("selection").duplicate()
		var kinds := {}
		for id in selection:
			kinds[id] = true
		if kinds.size() == 5:
			selected_seeds.append(seed_value)
			selections.append(selection)
			if selected_seeds.size() == 2:
				break
	check(selected_seeds.size() == 2,"two examples include all five types")
	var camera: Camera3D = instance.get_node("Camera3D")
	for index in range(selected_seeds.size()):
		instance.call("generate",selected_seeds[index])
		check(instance.get("selection") == selections[index],"seed reproduces documented example")
		instance.call("show_building")
		instance.set_process(false)
		for view in ["frente","obliqua"]:
			instance.set("yaw",0.0 if view == "frente" else 0.38)
			instance.set("pitch",0.0 if view == "frente" else 0.15)
			camera.size = 24.0
			instance.call("update_camera")
			fit(camera)
			await capture("semente-%d-%s" % [selected_seeds[index],view])
	check(signature(instance.get_node("ModeloCorrigido")) == fixed,"shell transforms and mesh resources unchanged")
	var report := {"passed":true,"checks":checks,"images":images,"seeds":selected_seeds,"selections":selections,"scope":"New full-building presentation of existing five variants only; selected examples are not a distribution guarantee or new model","human_approval":false,"campaign_integration":false}
	var file := FileAccess.open(output.path_join("presentation-validation.json"),FileAccess.WRITE)
	file.store_string(JSON.stringify(report,"  "))
	file.close()
	print("COLLECTION_PRESENTATION_RESULT ",JSON.stringify(report))
	quit(0)
