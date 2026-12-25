extends SceneTree
const Wave = preload("res://assets/3d/mapas/colecao_vila_ripple_interference.gd")
const Mask = preload("res://assets/3d/mapas/colecao_vila_ripple_diffraction_mask.gd")
var checks := 0
var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)

func _run() -> void:
	var center := Vector2(-.10,0)
	var wall := {"a":Vector2(0,-.08),"b":Vector2(0,.08),"material":"wood"}
	var mask := Mask.new()
	var wet := func(_p: Vector2):return true
	check("two edge masks built within sampled budget",mask.build(center,wall,wet) and mask.samples<=Mask.MAX_SAMPLES and mask.limits.size()==32)
	var full := mask.limits.duplicate()
	var target := Vector2(.12,0)
	var radius := center.distance_to(wall.a)+target.distance_to(wall.a)
	var caps := PackedFloat32Array()
	caps.resize(16)
	caps.fill(.45)
	var raw := {"center":Vector3(center.x,0,center.y),"radius":radius,"strength":1.0,"age":0.0,"lifetime":.8,"sectors":caps,"wall":wall,"diffraction_enabled":true,"edge_limits":full}
	var prepared := Wave.prepare_sources(Vector3.ZERO,[raw])
	var h := Wave.evaluate(target,prepared)
	check("signed composite adds delayed edge crest behind wall",h.x>.0005 and h.x<.002)
	var empty := raw.duplicate(true)
	empty.edge_limits = PackedFloat32Array()
	check("uncertified edge paths stay dark",Wave.evaluate(target,Wave.prepare_sources(Vector3.ZERO,[empty])).length()<.000001)
	var blocked := Mask.new()
	blocked.build(center,wall,func(p: Vector2):return not (p.x<.02 and p.x>-.06 and p.y<-.035))
	var half := raw.duplicate(true)
	half.edge_limits = blocked.limits
	check("dry incoming path suppresses one diffracted contribution",is_equal_approx(Wave.evaluate(target,Wave.prepare_sources(Vector3.ZERO,[half])).x,h.x*.5))
	var direct := raw.duplicate(true)
	direct.radius = center.distance_to(target)
	check("shadow blocks direct crest before diffracted arrival",absf(Wave.evaluate(target,Wave.prepare_sources(Vector3.ZERO,[direct])).x)<.00001)
	var gradient_error := 0.0
	var count := 0
	var eps := .0001
	for x in range(6,19):
		for y in range(-7,8):
			var p := Vector2(x,y)*.01
			var v := Wave.evaluate(p,prepared)
			if Vector2(v.y,v.z).length()>=Wave.MAX_SLOPE-.01:
				continue
			var dx := (Wave.evaluate(p+Vector2(eps,0),prepared).x-Wave.evaluate(p-Vector2(eps,0),prepared).x)/(2.0*eps)
			var dy := (Wave.evaluate(p+Vector2(0,eps),prepared).x-Wave.evaluate(p-Vector2(0,eps),prepared).x)/(2.0*eps)
			gradient_error = maxf(gradient_error,Vector2(dx,dy).distance_to(Vector2(v.y,v.z)))
			count += 1
	check("diffracted slopes match finite differences in shadow",count>150 and gradient_error<.006)
	var angular := PackedVector2Array()
	for i in range(16):
		angular.append(Vector2(radius*(.9+.1*cos(TAU*float(i)/16.0)),.85))
	raw.angular = angular
	raw.flow = Vector2(.3,0)
	prepared = Wave.prepare_sources(Vector3.ZERO,[raw])
	check("refraction flow reflection and diffraction coexist",not prepared[0].reflection.is_empty() and not prepared[0].diffraction.is_empty() and prepared[0].flow.z>0.0 and prepared[0].angular==angular and Wave.evaluate(target,prepared).is_finite())
	var material := Wave.make_material(prepared)
	check("bounded shader data for four sources and two tips each",material.get_shader_parameter("diffraction_active")==PackedInt32Array([1,0,0,0]) and material.get_shader_parameter("diffraction_limits").size()==128)
	var max_height := [0.0,0.0]
	var max_slope := [0.0,0.0]
	var total := 0
	var active := [0,0]
	for x in range(101):
		for y in range(101):
			var p := Vector2(x,y)*.01-Vector2(.5,.5)
			var reference := Wave.evaluate(p,prepared)
			var d: Vector2 = p-prepared[0].offset
			var r := Wave.flow_metric(d,prepared[0].flow).x
			var front := Wave.angular_sample(d,prepared[0].angular)
			for i in range(2):
				var cutoff := 5.0-float(i)
				var v := Wave.evaluate(p,prepared,cutoff)
				max_height[i] = maxf(max_height[i],absf(v.x-reference.x))
				max_slope[i] = maxf(max_slope[i],Vector2(v.y-reference.y,v.z-reference.z).length())
				active[i] += int(absf((r-front.x)/.014)<cutoff)+int(absf((r-front.x+.027)/.019)<cutoff)
			total += 2
	check("near cutoff preserves reference height and slope",max_height[0]<.00000001 and max_slope[0]<.00001)
	check("far cutoff preserves reference height and slope",max_height[1]<.000001 and max_slope[1]<.001)
	check("finite Gaussian support removes majority of direct exponential evaluations",active[0]<total*.5 and active[1]<active[0])
	var derivative_ok := true
	for cutoff in [4.0,4.5,5.0]:
		for i in range(-60,61):
			var v := float(i)*.1
			var sample := Wave.windowed_gaussian(v,cutoff)
			var numeric := (Wave.windowed_gaussian(v+.0001,cutoff).x-Wave.windowed_gaussian(v-.0001,cutoff).x)/.0002
			derivative_ok = derivative_ok and absf(numeric-sample.y)<.001
	check("Gaussian taper derivatives are continuous and correct",derivative_ok)
	check("distance policy blends without abrupt changes",Wave.detail_cutoff(0)==5.0 and Wave.detail_cutoff(16)==4.5 and Wave.detail_cutoff(30)==4.0 and Wave.detail_cutoff(INF)==5.0)
	print("RIPPLE_LOD_V71 total=",total," active_near=",active[0]," active_far=",active[1]," height_error=",max_height," slope_error=",max_slope)
	var times := []
	for trial in range(8):
		var started := Time.get_ticks_usec()
		for x in range(32):
			for y in range(32):
				Wave.evaluate(Vector2(x,y)*.02-Vector2(.32,.32),prepared)
		if trial>0:
			times.append(Time.get_ticks_usec()-started)
	times.sort()
	print("RIPPLE_COMPOSITE_V70 edge_samples=",mask.samples," height=",h.x," gradient_error=",gradient_error," gradient_points=",count," cpu_1024_median_us=",times[3])
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var world := Node3D.new()
		root.add_child(world)
		var env := WorldEnvironment.new()
		env.environment = Environment.new()
		env.environment.background_mode = Environment.BG_COLOR
		env.environment.background_color = Color("#202827")
		env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		env.environment.ambient_light_color = Color("#d4e4ed")
		env.environment.ambient_light_energy = .65
		world.add_child(env)
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees = Vector3(-55,-35,0)
		sun.light_energy = 1.5
		world.add_child(sun)
		var camera := Camera3D.new()
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = 1.1
		world.add_child(camera)
		camera.position = Vector3(.65,1.4,1.0)
		camera.look_at(Vector3.ZERO)
		camera.make_current()
		var water := MeshInstance3D.new()
		var plane := PlaneMesh.new()
		plane.size = Vector2(1.0,1.0)
		water.mesh = plane
		var base := StandardMaterial3D.new()
		base.albedo_color = Color("#39565b")
		base.roughness = .17
		water.material_override = base
		world.add_child(water)
		var layer := MeshInstance3D.new()
		layer.mesh = plane
		layer.material_override = material
		layer.position.y = .004
		world.add_child(layer)
		var barrier := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = Vector3(.014,.07,.16)
		barrier.mesh = box
		var wood := StandardMaterial3D.new()
		wood.albedo_color = Color("#80644a")
		wood.roughness = .8
		barrier.material_override = wood
		world.add_child(barrier)
		barrier.position.y = .035
		for i in range(5):
			await process_frame
		await RenderingServer.frame_post_draw
		check("unified shader rendered on diagnostic water",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_lod_v71.png"))==OK)
		var viewport := root.get_viewport_rid()
		RenderingServer.viewport_set_measure_render_time(viewport,true)
		var frames := {}
		var images := {}
		for cutoff in [0.0,5.0,4.0]:
			material.set_shader_parameter("packet_cutoff",cutoff)
			for i in range(8):
				await RenderingServer.frame_post_draw
			var timings := []
			for i in range(24):
				await RenderingServer.frame_post_draw
				timings.append(RenderingServer.viewport_get_measured_render_time_gpu(viewport))
			timings.sort()
			frames[str(cutoff)] = timings[12]
			var capture := root.get_texture().get_image()
			capture.resize(256,144,Image.INTERPOLATE_BILINEAR)
			images[str(cutoff)] = capture
		var error := [0.0,0.0]
		for i in range(2):
			var reference: Image = images["0.0"]
			var candidate: Image = images[str(5.0-float(i))]
			for x in range(256):
				for y in range(144):
					var a := reference.get_pixel(x,y)
					var b := candidate.get_pixel(x,y)
					error[i] = maxf(error[i],maxf(absf(a.r-b.r),maxf(absf(a.g-b.g),absf(a.b-b.b))))
		check("rendered near and far fields match reference pixels",error[0]<.025 and error[1]<.025)
		print("RIPPLE_GPU_V71 viewport_median_ms=",frames," pixel_max_error=",error)
		world.queue_free()
		await process_frame
	print("RIPPLE_COMPOSITE_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(15 if args.size()==1 else 13) else 1)
