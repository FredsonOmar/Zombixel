extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Shore = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_shore.gd")
const Wave = preload("res://assets/3d/mapas/colecao_vila_ripple_interference.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	call_deferred("_run")
func _run() -> void:
	if DisplayServer.get_name()=="headless":
		push_error("Graphical renderer required")
		quit(1)
		return
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var m := Model.new()
	m.build(Rect2(0,0,.6,.6),Vector2i(15,15),func(p):return 0.0 if p.x>.4 and p.y>.4 else .025+.02*p.x)
	var world := Node3D.new()
	root.add_child(world)
	var camera := Camera3D.new()
	world.add_child(camera)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = .8
	camera.position = Vector3(.3,1,.3)
	camera.look_at(Vector3.ZERO)
	camera.make_current()
	var light := DirectionalLight3D.new()
	world.add_child(light)
	light.rotation_degrees = Vector3(-60,-35,0)
	var base := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(.6,.6)
	base.mesh = plane
	var ground := StandardMaterial3D.new()
	ground.albedo_color = Color("#42656e")
	base.material_override = ground
	world.add_child(base)
	var mat := Wave.make_material([])
	mat.set_shader_parameter("compartment_active",true)
	mat.set_shader_parameter("compartment_shore_active",true)
	var node := MeshInstance3D.new()
	node.material_override = mat
	node.position.y = .0045
	world.add_child(node)
	var rid := root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid,true)
	var results := {}
	for mode in [0,1,2,3,3,2,1,0]:
		var s := Shore.new()
		s.gpu_gradients_enabled = mode==2
		s.gpu_cell_field_enabled = mode==3
		s.setup(m)
		for i in range(48):
			for cell in m.cells:
				cell.h = .001*sin(float(i)*.2+float(cell.id.x)*.4)*cos(float(cell.id.y)*.3)
			var start := Time.get_ticks_usec()
			if mode==0:
				mat.set_shader_parameter("compartment_gpu_active",false)
				node.mesh = s.update_mesh()
			else:
				node.mesh = s.update_gpu_mesh(mat)
			var elapsed := float(Time.get_ticks_usec()-start)/1000.0
			await RenderingServer.frame_post_draw
			if i>=16:
				if not results.has(mode):
					results[mode] = {"cpu":[],"gpu":[]}
				results[mode].cpu.append(elapsed)
				results[mode].gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
		check("mode renders requested path "+str(mode),node.mesh!=null and (s.gpu_uploads==48 if mode>0 else s.surface_rebuilds==48))
	var valid := true
	for mode in range(4):
		var cpu: Array = results[mode].cpu
		var gpu: Array = results[mode].gpu
		cpu.sort()
		gpu.sort()
		var cpu_med: float = (cpu[31]+cpu[32])*.5
		var gpu_med: float = (gpu[31]+gpu[32])*.5
		valid = valid and cpu.size()==64 and gpu.size()==64 and is_finite(gpu_med) and gpu_med>0.0
		print("RENDER_MODE=",mode," CPU_MEDIAN_MS=",cpu_med," GPU_MEDIAN_MS=",gpu_med," GPU_P95_MS=",gpu[60]," SAMPLES=",gpu.size())
	check("all four modes have valid viewport timings",valid)
	world.queue_free()
	await process_frame
	print("RIPPLE_SURFACE_RENDER_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==9 and failures==0 else 1)
