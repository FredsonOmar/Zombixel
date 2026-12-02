extends SceneTree
## Task-owned isolated resource capture; absolute GLB path, no gameplay.
var checks := 0
var started := 0

func _initialize() -> void:
	started = Time.get_ticks_msec()
	call_deferred("run")

func _process(_delta: float) -> bool:
	if Time.get_ticks_msec() - started > 90000:
		push_error("Fabarm capture watchdog")
		quit(1)
	return false

func run() -> void:
	var input := OS.get_environment("PROP_MODEL_PATH")
	var output := OS.get_environment("PROP_CAPTURE_DIR")
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(input, state) != OK:
		push_error("GLB import failed")
		quit(1)
		return
	var model := doc.generate_scene(state) as Node3D
	if model == null:
		push_error("No imported model")
		quit(1)
		return
	var viewport := SubViewport.new()
	viewport.size = Vector2i(1600, 700)
	viewport.own_world_3d = true
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport.msaa_3d = Viewport.MSAA_4X
	root.add_child(viewport)
	viewport.add_child(model)
	var mesh_count := 0
	var triangle_count := 0
	for child in model.find_children("*", "MeshInstance3D", true, false):
		var mesh := child as MeshInstance3D
		mesh_count += 1
		for surface in range(mesh.mesh.get_surface_count()):
			var arrays := mesh.mesh.surface_get_arrays(surface)
			triangle_count += arrays[Mesh.ARRAY_INDEX].size() / 3
			checks += 1
	if mesh_count != 233 or triangle_count != 31848:
		push_error("Unexpected mesh inventory %s / %s" % [mesh_count, triangle_count])
		quit(1)
		return
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("eef0f2")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("dce3ed")
	env.ambient_light_energy = 0.7
	var world := WorldEnvironment.new()
	world.environment = env
	viewport.add_child(world)
	for settings in [[Vector3(-35,-35,0),1.6],[Vector3(-25,145,0),0.65]]:
		var light := DirectionalLight3D.new()
		light.rotation_degrees = settings[0]
		light.light_energy = settings[1]
		viewport.add_child(light)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 1.52
	viewport.add_child(camera)
	camera.current = true
	var positions := {"hero":Vector3(1.3,0.8,4),"side":Vector3(0,0,4),"reverse":Vector3(0,0,-4),"front-oblique":Vector3(2.2,0.8,2.7)}
	for label in positions:
		camera.position = positions[label]
		camera.look_at(Vector3(0,-0.02,0))
		await process_frame
		await process_frame
		RenderingServer.force_draw()
		await RenderingServer.frame_post_draw
		var image := viewport.get_texture().get_image()
		if image == null or image.save_png(output+"/godot-"+label+".png") != OK:
			push_error("Capture failed")
			quit(1)
			return
		checks += 1
	var report := {"checks":checks,"meshes":mesh_count,"triangles":triangle_count,"graphical":DisplayServer.get_name() != "headless","gameplay_integrated":false,"source":input,"views":positions.keys()}
	var file := FileAccess.open(output+"/godot-validation.json",FileAccess.WRITE)
	file.store_string(JSON.stringify(report,"  "))
	file.close()
	print("FABARM_RESOURCE_RESULT ",JSON.stringify(report))
	quit(0)
