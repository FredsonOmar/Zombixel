extends SceneTree
## Synthetic render-only comparison. Same assets, positions, camera, light,
## resolution and renderer in both modes; shared mesh resources per asset.
const MANIFEST := "res://assets/3d/mapas/colecao_vila_preview.json"
const WARMUP := 20
const SAMPLES := 45

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2 or not args[0].is_valid_int() or args[1] not in ["original","batched"]:
		push_error("Usage: -- COUNT original|batched")
		quit(1)
		return
	var count := args[0].to_int()
	var optimized := args[1] == "batched"
	var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(MANIFEST))
	var templates: Array[Node3D] = []
	for entry: Dictionary in manifest["entries"]:
		var path: String = entry["optimized_model"] if optimized else entry["model"]
		var expected: String = entry["optimized_sha256"] if optimized else entry["sha256"]
		if FileAccess.get_sha256(path) != expected:
			push_error("Hash mismatch: "+path)
			quit(1)
			return
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		if doc.append_from_file(path,state) != OK:
			quit(1)
			return
		var template := doc.generate_scene(state) as Node3D
		if template == null:
			quit(1)
			return
		templates.append(template)
	var world := Node3D.new()
	root.add_child(world)
	var cols := ceili(sqrt(float(count)))
	var rows := ceili(float(count)/cols)
	var spacing := 3.4
	var mesh_count := 0
	var start := Time.get_ticks_usec()
	for i in range(count):
		var model := templates[i%templates.size()].duplicate() as Node3D
		world.add_child(model)
		model.position = Vector3((i%cols-(cols-1)*.5)*spacing,0,(i/cols-(rows-1)*.5)*spacing)
		model.rotation_degrees.y = float((i%4)*90)
		mesh_count += model.find_children("*","MeshInstance3D",true,false).size()
	for template in templates:
		template.free()
	var build_ms := (Time.get_ticks_usec()-start)/1000.0
	var floor_mesh := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(cols*spacing+4,rows*spacing+4)
	floor_mesh.mesh = plane
	world.add_child(floor_mesh)
	floor_mesh.position.y = -.01
	var environment := WorldEnvironment.new()
	environment.environment = Environment.new()
	environment.environment.background_mode = Environment.BG_COLOR
	environment.environment.background_color = Color("#343b40")
	environment.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.environment.ambient_light_color = Color("#b4c4cd")
	environment.environment.ambient_light_energy = .55
	world.add_child(environment)
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-50,-30,0)
	light.light_energy = 1.25
	light.shadow_enabled = true
	light.directional_shadow_max_distance = 200.0
	world.add_child(light)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = maxf(cols,rows)*spacing*1.4
	camera.far = 500.0
	world.add_child(camera)
	camera.position = Vector3(0,150,100)
	camera.look_at(Vector3.ZERO)
	camera.make_current()
	Engine.max_fps = 0
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	print("BENCH_START count=",count," mode=",args[1]," meshes=",mesh_count," viewport=",root.size)
	for i in range(WARMUP):
		await process_frame
		await RenderingServer.frame_post_draw
	var timings: Array[float] = []
	var draws: Array[int] = []
	var objects: Array[int] = []
	var primitives: Array[int] = []
	var last := Time.get_ticks_usec()
	for i in range(SAMPLES):
		await process_frame
		await RenderingServer.frame_post_draw
		var now := Time.get_ticks_usec()
		timings.append((now-last)/1000.0)
		last = now
		draws.append(root.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE,Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME))
		objects.append(root.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE,Viewport.RENDER_INFO_OBJECTS_IN_FRAME))
		primitives.append(root.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE,Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME))
	timings.sort()
	draws.sort()
	objects.sort()
	primitives.sort()
	var median := timings[SAMPLES/2]
	var p95 := timings[ceili(SAMPLES*.95)-1]
	if median <= 0 or draws[SAMPLES/2] <= 0 or objects[SAMPLES/2] <= 0:
		push_error("No real rendered frames")
		quit(1)
		return
	var result := {"count":count,"mode":args[1],"samples":SAMPLES,"warmup":WARMUP,"width":root.size.x,"height":root.size.y,"meshes":mesh_count,"build_ms":build_ms,"median_ms":median,"p95_ms":p95,"median_fps":1000.0/median,"visible_draws":draws[SAMPLES/2],"visible_objects":objects[SAMPLES/2],"visible_primitives":primitives[SAMPLES/2],"renderer":RenderingServer.get_current_rendering_method(),"gpu":RenderingServer.get_video_adapter_name()}
	print("BENCH_JSON "+JSON.stringify(result))
	quit(0)
