extends SceneTree
const GradientField = preload("res://assets/3d/mapas/colecao_vila_ripple_reflection_gradient.gd")
const Boundary = preload("res://assets/3d/mapas/colecao_vila_ripple_boundary_material.gd")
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
	var wall := Boundary.prepare(Vector2(.10,0),Vector2(0,-.075),Vector2(0,.075),"wood")
	wall.oblique_loss = .36
	var eps := .00001
	var max_error := 0.0
	var count := 0
	var edge_count := 0
	for x in range(5,20):
		for y in range(-16,17):
			var p := Vector2(x,y)*.01
			var v := GradientField.sample(p,wall,.35)
			if v.y<=.0001:
				continue
			var dx := (GradientField.sample(p+Vector2(eps,0),wall,.35).y-GradientField.sample(p-Vector2(eps,0),wall,.35).y)/(2.0*eps)
			var dy := (GradientField.sample(p+Vector2(0,eps),wall,.35).y-GradientField.sample(p-Vector2(0,eps),wall,.35).y)/(2.0*eps)
			max_error = maxf(max_error,Vector2(dx,dy).distance_to(Vector2(v.z,v.w)))
			edge_count += int(absf(v.w)>1.0)
			count += 1
	check("reflection analytic gain agrees with finite differences",count>200 and max_error<.035)
	check("finite endpoints generate tangential gain derivatives",edge_count>20)
	check("dry side and before contact produce zero gradient",GradientField.sample(Vector2(-.01,0),wall,.35)==Vector4.ZERO and GradientField.sample(Vector2(.1,0),wall,.05)==Vector4.ZERO)
	var caps := PackedFloat32Array()
	caps.resize(16)
	caps.fill(.45)
	var raw := {"center":Vector3(.1,0,0),"radius":.22,"strength":1.0,"age":0.0,"lifetime":.8,"sectors":caps,"wall":{"a":Vector2(0,-.075),"b":Vector2(0,.075),"material":"wood"}}
	var prepared := Wave.prepare_sources(Vector3.ZERO,[raw])
	var error := 0.0
	var checked := 0
	for x in range(3,22):
		for y in range(-14,15):
			var p := Vector2(x,y)*.01
			var v := Wave.evaluate(p,prepared)
			if Vector2(v.y,v.z).length()>=Wave.MAX_SLOPE-.01:
				continue
			var dx := (Wave.evaluate(p+Vector2(eps,0),prepared).x-Wave.evaluate(p-Vector2(eps,0),prepared).x)/(2.0*eps)
			var dy := (Wave.evaluate(p+Vector2(0,eps),prepared).x-Wave.evaluate(p-Vector2(0,eps),prepared).x)/(2.0*eps)
			error = maxf(error,Vector2(dx,dy).distance_to(Vector2(v.y,v.z)))
			checked += 1
	check("composite normals match height derivative in wet interior",checked>300 and error<.008)
	check("reflected shader contains analytic gain gradient",Wave.make_material(prepared).shader.code.contains("taper_gradient") and Wave.make_material(prepared).shader.code.contains("coherent_gradient"))
	print("RIPPLE_REFLECTION_GRADIENT_V68 gain_error=",max_error," gain_samples=",count," edge_samples=",edge_count," field_error=",error," field_samples=",checked)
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
		camera.size = .95
		world.add_child(camera)
		camera.position = Vector3(1.2,1.6,1.4)
		camera.look_at(Vector3(.18,0,0))
		camera.make_current()
		var water := MeshInstance3D.new()
		var plane := PlaneMesh.new()
		plane.size = Vector2(.70,1.0)
		water.mesh = plane
		var water_mat := StandardMaterial3D.new()
		water_mat.albedo_color = Color("#39565b")
		water_mat.roughness = .17
		water.material_override = water_mat
		world.add_child(water)
		water.position.x = .35
		var barrier := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = Vector3(.045,.07,.15)
		barrier.mesh = box
		var wood := StandardMaterial3D.new()
		wood.albedo_color = Color("#80644a")
		wood.roughness = .8
		barrier.material_override = wood
		world.add_child(barrier)
		barrier.position = Vector3(-.0225,.025,0)
		var layer := MeshInstance3D.new()
		var overlay := PlaneMesh.new()
		overlay.size = Vector2(1,1)
		layer.mesh = overlay
		# Diagnostic water occupies x >= 0. Match the incident bank mask
		# to that footprint, rather than using the open-water numeric fixture.
		var visual_source := raw.duplicate(true)
		var visual_caps := caps.duplicate()
		for i in range(16):
			var limit := .45
			for k in range(3):
				var axis := Vector2.from_angle(TAU*(float(i)+float(k)*.5)/16.0)
				if axis.x<-.00001:
					limit = minf(limit,.1/-axis.x)
			visual_caps[i] = limit
		visual_source.sectors = visual_caps
		layer.material_override = Wave.make_material(Wave.prepare_sources(Vector3.ZERO,[visual_source]))
		layer.position.y = .004
		world.add_child(layer)
		for i in range(5):
			await process_frame
		await RenderingServer.frame_post_draw
		check("reflection material rendered on diagnostic water",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_reflection_v68.png"))==OK)
		world.queue_free()
		await process_frame
	print("RIPPLE_REFLECTION_GRADIENT_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(6 if args.size()==1 else 5) else 1)
