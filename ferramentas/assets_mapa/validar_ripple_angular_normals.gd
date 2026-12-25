extends SceneTree
const Wave = preload("res://assets/3d/mapas/colecao_vila_ripple_interference.gd")
const Depth = preload("res://assets/3d/mapas/colecao_vila_ripple_depth_profile.gd")
var checks := 0
var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)

func _run() -> void:
	var caps := PackedFloat32Array()
	caps.resize(16)
	caps.fill(.45)
	var depth := Depth.new()
	check("depth profile builds across a shallow to deep gradient",depth.build(Vector2.ZERO,caps,.08,func(p: Vector2):return lerpf(.015,.08,smoothstep(-.15,.15,p.x))))
	var samples := PackedVector2Array()
	for i in range(16):
		samples.append(depth.sector_at(i,.2))
	check("opposite sectors differ in radius and attenuation",samples[0].x>samples[8].x and samples[0].y>samples[8].y)
	var raw := {"center":Vector3.ZERO,"radius":.2,"strength":.7,"age":0.0,"lifetime":.8,"sectors":caps,"angular":samples}
	var prepared := Wave.prepare_sources(Vector3.ZERO,[raw])
	var eps := .0001
	var seam_a := Wave.angular_gradient(Vector2.from_angle(-eps),samples)
	var seam_b := Wave.angular_gradient(Vector2.from_angle(TAU-eps),samples)
	check("periodic angular interpolation and derivative match across seam",seam_a.is_equal_approx(seam_b))
	var continuous := true
	for i in range(16):
		var angle := TAU*(float(i)+.5)/16.0
		var left := Wave.angular_gradient(Vector2.from_angle(angle-eps),samples)
		var right := Wave.angular_gradient(Vector2.from_angle(angle+eps),samples)
		continuous = continuous and absf(left.z-right.z)<.001 and absf(left.w-right.w)<.001
	check("all sector centres have continuous angular derivatives",continuous)
	var angle := PI*.43
	var axis := Vector2.from_angle(angle)
	var sample := Wave.angular_gradient(axis,samples)
	var before := Wave.angular_sample(Vector2.from_angle(angle-eps),samples)
	var after := Wave.angular_sample(Vector2.from_angle(angle+eps),samples)
	var numerical := (after-before)/(2.0*eps)
	check("angular radius and damping derivatives match numerical differences",Vector2(sample.z,sample.w).distance_to(numerical)<.001)
	var max_error := 0.0
	var count := 0
	var tangential := false
	for i in range(64):
		var axis_i := Vector2.from_angle(TAU*float(i)/64.0)
		var crest := Wave.angular_sample(axis_i,samples)
		var p := axis_i*(crest.x+.006)
		var v := Wave.evaluate(p,prepared)
		if Vector2(v.y,v.z).length()>=Wave.MAX_SLOPE-.01:
			continue
		var dx := (Wave.evaluate(p+Vector2(eps,0),prepared).x-Wave.evaluate(p-Vector2(eps,0),prepared).x)/(2.0*eps)
		var dz := (Wave.evaluate(p+Vector2(0,eps),prepared).x-Wave.evaluate(p-Vector2(0,eps),prepared).x)/(2.0*eps)
		max_error = maxf(max_error,Vector2(dx,dz).distance_to(Vector2(v.y,v.z)))
		tangential = tangential or absf(Vector2(v.y,v.z).dot(Vector2(-axis_i.y,axis_i.x)))>.015
		count += 1
	check("interior wave normals match finite differences",count>=32 and max_error<.006)
	check("variable depth introduces a tangential normal component",tangential)
	var circular := Wave.angular_profile(null,.2)
	var flat := Wave.angular_gradient(Vector2(.2,.1),circular)
	check("uniform angular profile reduces to radial shader",flat.is_equal_approx(Vector4(.2,1,0,0)))
	var material := Wave.make_material(prepared)
	check("shader receives sixteen depth samples and zeroes unused slots",material.get_shader_parameter("angular_profiles").size()==64 and material.get_shader_parameter("angular_profiles")[16]==Vector2.ZERO)
	print("RIPPLE_ANGULAR_NORMALS_V66 shallow_radius=",samples[8].x," deep_radius=",samples[0].x," max_gradient_error=",max_error," samples=",count)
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
		env.environment.ambient_light_energy = .6
		world.add_child(env)
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees = Vector3(-55,-35,0)
		sun.light_energy = 1.5
		world.add_child(sun)
		var camera := Camera3D.new()
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = 1.15
		world.add_child(camera)
		camera.position = Vector3(1.4,1.8,1.4)
		camera.look_at(Vector3.ZERO)
		camera.make_current()
		var water := MeshInstance3D.new()
		var plane := PlaneMesh.new()
		plane.size = Vector2(1,1)
		water.mesh = plane
		var water_mat := StandardMaterial3D.new()
		water_mat.albedo_color = Color("#39565b")
		water_mat.roughness = .17
		water.material_override = water_mat
		world.add_child(water)
		var layer := MeshInstance3D.new()
		layer.mesh = plane
		layer.material_override = material
		layer.position.y = .004
		world.add_child(layer)
		for i in range(5):
			await process_frame
		await RenderingServer.frame_post_draw
		check("rendered depth-gradient wave",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_depth_normals_v66.png"))==OK)
		world.queue_free()
		await process_frame
	print("RIPPLE_ANGULAR_NORMAL_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(10 if args.size()==1 else 9) else 1)
