extends SceneTree

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2:
		quit(1)
		return
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(args[0], state) != OK:
		quit(1)
		return
	var model := doc.generate_scene(state)
	root.add_child(model)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color("#333c43")
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color("#c5d5e3")
	env.environment.ambient_light_energy = 0.55
	root.add_child(env)
	var floor_mesh := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(12,12)
	floor_mesh.mesh = plane
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color("#737b77")
	mat.roughness = 0.93
	floor_mesh.material_override = mat
	root.add_child(floor_mesh)
	floor_mesh.position.y = -0.001
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-48,-28,0)
	light.light_energy = 1.5
	light.shadow_enabled = true
	root.add_child(light)
	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-35,135,0)
	fill.light_energy = 0.48
	root.add_child(fill)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 2.5
	root.add_child(camera)
	camera.position = Vector3(3,2.6,4.4)
	camera.look_at(Vector3(-0.15,.77,0.15))
	camera.make_current()
	var player := model.find_children("*","AnimationPlayer",true,false)[0] as AnimationPlayer
	player.play("Abrir_e_fechar")
	player.pause()
	for shot in ["fechado","aberto"]:
		player.seek(0.0 if shot == "fechado" else 1.2,true)
		await process_frame
		await process_frame
		RenderingServer.force_draw()
		var result := root.get_texture().get_image().save_png(args[1].path_join(shot+".png"))
		if result != OK:
			push_error("Capture failed")
			quit(1)
			return
	print("CAPTURE=PASS")
	quit()
