extends SceneTree
const Wave = preload("res://assets/3d/mapas/colecao_vila_ripple_interference.gd")
var checks := 0
var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func check(label: String,ok: bool) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("PASS " if ok else "FAIL ",label)

func source(center: Vector3,radius: float,strength: float = 1.0,age: float = 0.0) -> Dictionary:
	var caps := PackedFloat32Array()
	caps.resize(16)
	caps.fill(.45)
	return {"center":center,"radius":radius,"strength":strength,"age":age,"lifetime":.8,"sectors":caps}

func _run() -> void:
	var origin := Vector3.ZERO
	var point := Vector2(.20,0)
	var a := source(origin,.20)
	var one := Wave.prepare_sources(origin,[a])
	var two := Wave.prepare_sources(origin,[a,a])
	var h := Wave.evaluate(point,one)
	var combined := Wave.evaluate(point,two)
	check("constructive interference adds signed heights",h.x>0.0 and is_equal_approx(combined.x,h.x*2.0))
	var opposite := source(origin,.227)
	var cancellation := Wave.evaluate(point,Wave.prepare_sources(origin,[a,opposite]))
	check("crest and trough partially cancel",absf(cancellation.x)<absf(h.x))
	var trough := Wave.packet(.173,.20,1.0)
	check("trough is negative and crest positive",trough.x<0.0 and Wave.packet(.2,.2,1.0).x>0.0)
	var four := Wave.prepare_sources(origin,[a,a,a,a,a,a])
	var limited := Wave.evaluate(point,four)
	check("bounded source count and height",four.size()==4 and absf(limited.x)<=Wave.MAX_HEIGHT+.000001)
	var bounded := true
	for ix in range(-30,31):
		for iz in range(-30,31):
			var v := Wave.evaluate(Vector2(ix,iz)*.01,four)
			bounded = bounded and v.is_finite() and absf(v.x)<=Wave.MAX_HEIGHT+.000001 and Vector2(v.y,v.z).length()<=Wave.MAX_SLOPE+.000001
	check("3721 field samples stay inside amplitude and slope bounds",bounded)
	var early := Wave.prepare_sources(origin,[a])
	var late := Wave.prepare_sources(origin,[source(origin,.20,1.0,.60)])
	check("older impacts dissipate",absf(Wave.evaluate(point,late).x)<absf(Wave.evaluate(point,early).x))
	check("expired and different level sources are rejected",Wave.prepare_sources(origin,[source(origin,.20,1.0,.8),source(Vector3.UP,.20)]).is_empty())
	var blocked := a.duplicate(true)
	blocked.sectors[0] = .1
	blocked.sectors[15] = .1
	var clipped := Wave.prepare_sources(origin,[blocked])
	check("dry side suppressed while wet side retains crest",Wave.evaluate(point,clipped).length()<.00001 and Wave.evaluate(-point,clipped).x>0.0)
	var crowded := Wave.prepare_sources(origin,[source(origin,.20,.1),source(origin,.21),source(origin,.22),source(origin,.23),source(origin,.24),source(origin,.25)])
	check("strongest sources selected in stable order",crowded.size()==4 and is_equal_approx(float(crowded[0].radius),.21) and is_equal_approx(float(crowded[3].radius),.24))
	var material := Wave.make_material(two)
	check("one material uploads all bounded sources",material.get_shader_parameter("source_count")==2 and material.get_shader_parameter("waves").size()==4 and material.get_shader_parameter("banks").size()==64)
	Wave.update_material(material,one)
	check("update clears unused source slots",material.get_shader_parameter("source_count")==1 and material.get_shader_parameter("waves")[1]==Vector4.ZERO)
	var flowing := a.duplicate(true)
	flowing.flow = Vector2(.65,0)
	var stretched := Wave.prepare_sources(origin,[flowing])
	var stretch := Wave.flow_parameters(flowing.flow)
	check("flow deformation bounded to 22 percent",is_equal_approx(stretch.z,.22) and is_equal_approx(Wave.flow_parameters(Vector2(999,0)).z,.22))
	check("flow metric stretches longitudinal crest only",is_equal_approx(Wave.flow_metric(Vector2(.244,0),stretch).x,.20) and is_equal_approx(Wave.flow_metric(Vector2(0,.20),stretch).x,.20))
	check("flow crest follows stretched radius",is_equal_approx(Wave.evaluate(Vector2(.244,0),stretched).x,h.x) and is_equal_approx(Wave.evaluate(Vector2(0,.20),stretched).x,h.x))
	var zero_flow := Wave.flow_parameters(Vector2.INF)
	check("invalid velocity gives circular metric",zero_flow==Vector3(1,0,0) and is_equal_approx(Wave.flow_metric(point,zero_flow).x,point.length()))
	var clipped_flow := blocked.duplicate(true)
	clipped_flow.flow = Vector2(.65,0)
	check("flow cannot stretch dry bank mask",Wave.evaluate(Vector2(.244,0),Wave.prepare_sources(origin,[clipped_flow])).length()<.00001)
	var direction := Vector2(.3,.4).normalized()
	var test_metric := Wave.flow_metric(direction*.2,Wave.flow_parameters(Vector2(.3,.4)))
	var eps := .0001
	var f := Wave.flow_parameters(Vector2(.3,.4))
	var derivative := (Wave.flow_metric(direction*.2+Vector2(eps,0),f).x-Wave.flow_metric(direction*.2-Vector2(eps,0),f).x)/(2.0*eps)
	check("flow analytic gradient matches finite difference",absf(test_metric.y-derivative)<.001)
	Wave.update_material(material,stretched)
	check("flow uniforms uploaded and unused slots reset",material.get_shader_parameter("flows")[0].is_equal_approx(stretch) and material.get_shader_parameter("flows")[1]==Vector3(1,0,0))
	print("SPILL_INTERFERENCE_V63 single_height=",h.x," constructive=",combined.x," cancellation=",cancellation.x," cap=",limited.x)
	print("SPILL_FLOW_V65 still_radius=.2 stretched_radius=",.2*(1.0+stretch.z)," stretch=",stretch.z)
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
		camera.size = 1.8
		world.add_child(camera)
		camera.position = Vector3(1.4,1.8,1.4)
		camera.look_at(Vector3.ZERO)
		camera.make_current()
		var water := MeshInstance3D.new()
		var base := PlaneMesh.new()
		base.size = Vector2(1.5,1.5)
		water.mesh = base
		var water_mat := StandardMaterial3D.new()
		water_mat.albedo_color = Color("#39565b")
		water_mat.roughness = .17
		water.material_override = water_mat
		world.add_child(water)
		var layer := MeshInstance3D.new()
		layer.mesh = base
		layer.material_override = material
		layer.position.y = .004
		world.add_child(layer)
		var left := source(Vector3(-.14,0,0),.24,.9)
		var right := source(Vector3(.14,0,0),.24,.9)
		left.flow = Vector2(.65,0)
		right.flow = Vector2(.65,0)
		Wave.update_material(material,Wave.prepare_sources(origin,[left,right]))
		for i in range(5):
			await process_frame
		await RenderingServer.frame_post_draw
		check("interference rendered diagnostic",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_flow_deformation_v65.png"))==OK)
		world.queue_free()
		await process_frame
	print("RIPPLE_INTERFERENCE_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(19 if args.size()==1 else 18) else 1)
