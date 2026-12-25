extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Visual = preload("res://assets/3d/mapas/colecao_vila_ripple_foam_material.gd")
const Wave = preload("res://assets/3d/mapas/colecao_vila_ripple_interference.gd")
const Smooth = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_smooth.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	call_deferred("_run")
func _run() -> void:
	var m := Model.new()
	m.build(Rect2(0,0,.16,.16),Vector2i(4,4),func(_p):return .04)
	m.foam_enabled = true
	m.foam.packing_enabled = true
	m.foam.aging_enabled = true
	m.foam.retention_enabled = true
	m.foam.deformation_enabled = true
	m.foam.generation_enabled = true
	for id in [Vector2i(0,0),Vector2i(1,0),Vector2i(2,0),Vector2i(1,1),Vector2i(2,1),Vector2i(1,2),Vector2i(2,2),Vector2i(3,2)]:
		var i: int = m.indices[id]
		m.foam.seed(i,.12)
		m.foam.mass[i] = .08
		m.foam.retained[i] = .04
		m.foam.mature[i] = .04
		m.foam.mature_retained[i] = .02
		m.foam.packing[i] = .9
		m.foam.deformation[i] = Vector2(.22,.12)
	for e in m.edges:
		e.q = .12*.04/float(e.inertance)
	var mat := Wave.make_material([])
	mat.set_shader_parameter("compartment_active",true)
	Visual.update(mat,m,m.bounds.get_center())
	Visual.update_bubbles(mat,m,true)
	Visual.update_network(mat,true)
	Visual.update_curvature(mat,true)
	Visual.update_film(mat,true)
	var energy := m.energy()
	var mass := m.foam.total
	Visual.update_quality(mat,99)
	check("quality clamps upper limit",mat.get_shader_parameter("foam_quality")==2)
	Visual.update_quality(mat,-1)
	check("quality clamps lower limit",mat.get_shader_parameter("foam_quality")==0)
	Visual.update_quality(mat,1)
	check("quality does not affect physical state",mat.get_shader_parameter("foam_quality")==1 and m.energy()==energy and m.foam.total==mass)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps = 0
		var world := Node3D.new()
		root.add_child(world)
		var camera := Camera3D.new()
		world.add_child(camera)
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = .12
		camera.position = Vector3(.04,.25,.05)
		camera.look_at(Vector3.ZERO)
		camera.make_current()
		var sun := DirectionalLight3D.new()
		world.add_child(sun)
		sun.rotation_degrees = Vector3(-65,-35,0)
		sun.light_energy = 2.0
		var base := MeshInstance3D.new()
		var plane := PlaneMesh.new()
		plane.size = m.bounds.size
		base.mesh = plane
		var ground := StandardMaterial3D.new()
		ground.albedo_color = Color("#42656e")
		base.material_override = ground
		world.add_child(base)
		var smooth := Smooth.new()
		smooth.setup(m)
		var node := MeshInstance3D.new()
		node.mesh = smooth.update_mesh()
		node.material_override = mat
		node.position.y = .0045
		world.add_child(node)
		var rid := root.get_viewport_rid()
		RenderingServer.viewport_set_measure_render_time(rid,true)
		var results := {}
		# Two passes in opposite order reduce warmup/order bias.
		for q in [2,1,0,0,1,2]:
			Visual.update_quality(mat,q)
			for i in range(16):
				await RenderingServer.frame_post_draw
			var samples: Array[float] = []
			for i in range(32):
				await RenderingServer.frame_post_draw
				samples.append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
			if not results.has(q):
				results[q] = []
			results[q].append_array(samples)
		var valid := true
		for q in [2,1,0]:
			var samples: Array = results[q]
			samples.sort()
			var median: float = (samples[31]+samples[32])*.5
			print("FOAM_QUALITY=",q," GPU_MEDIAN_MS=",median," GPU_P95_MS=",samples[60]," SAMPLES=",samples.size())
			valid = valid and is_finite(median) and median>0.0 and samples.size()==64
		check("GPU timing produces valid samples",valid)
		Visual.update_quality(mat,2)
		var full := await capture()
		check("full quality screenshot saved",full.save_png(args[0].path_join("foam_quality_full_v109.png"))==OK)
		Visual.update_quality(mat,0)
		var low := await capture()
		check("low quality screenshot saved",low.save_png(args[0].path_join("foam_quality_low_v109.png"))==OK)
		check("near quality levels differ visually",difference(full,low)>100)
		camera.size = 6.0
		Visual.update_quality(mat,2)
		var far_full := await capture()
		Visual.update_quality(mat,0)
		var far_low := await capture()
		check("unresolved full and low quality converge",difference(far_full,far_low)==0)
		world.queue_free()
		await process_frame
	print("RIPPLE_QUALITY_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(8 if args.size()==1 else 3) else 1)
func capture() -> Image:
	for i in range(8):
		await process_frame
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()
func difference(a: Image,b: Image) -> int:
	a.resize(480,360,Image.INTERPOLATE_BILINEAR)
	b.resize(480,360,Image.INTERPOLATE_BILINEAR)
	var changed := 0
	for x in range(480):
		for y in range(360):
			if absf(a.get_pixel(x,y).r-b.get_pixel(x,y).r)>.002:
				changed += 1
	return changed
