extends SceneTree
const State = preload("res://assets/3d/mapas/colecao_vila_ripple_resonance_2d.gd")
const Adapter = preload("res://assets/3d/mapas/colecao_vila_ripple_resonance_2d_material.gd")
const Wave = preload("res://assets/3d/mapas/colecao_vila_ripple_interference.gd")
var checks := 0
var failures := 0
func _initialize() -> void:
	call_deferred("_run")
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _run() -> void:
	var size := Vector2(.32,.24)
	var walls := ["concrete","concrete","concrete","concrete"]
	var wet := func(_p: Vector2):return .04
	var basin := State.certify(Vector2.ZERO,Vector2.RIGHT,size,.04,walls,wet)
	var state := State.new()
	check("certified basin includes eight nonzero modes",state.reset(basin) and basin.samples<=State.MAX_SAMPLES and basin.modes.size()==8)
	if basin.is_empty():
		quit(1)
		return
	check("different dimensions create different fundamental frequencies",basin.modes[0].z<basin.modes[1].z)
	var soft := walls.duplicate()
	soft[3] = "earth"
	check("soft wall cannot certify closed resonant basin",State.certify(Vector2.ZERO,Vector2.RIGHT,size,.04,soft,wet).is_empty())
	check("dry stripe or varying depth rejects uniform basin",State.certify(Vector2.ZERO,Vector2.RIGHT,size,.04,walls,func(p: Vector2):return 0.0 if p.x>.1 and p.x<.15 else .04).is_empty() and State.certify(Vector2.ZERO,Vector2.RIGHT,size,.04,walls,func(p: Vector2):return .025 if p.y>.1 else .04).is_empty())
	state.impact(Vector2(.035,.04),.08)
	state.advance(.12)
	check("off-centre impact excites both axes and mixed modes",absf(state.states[0].x)>0.00001 and absf(state.states[1].x)>0.00001 and absf(state.states[2].x)>0.00001)
	var normal_error := 0.0
	var net := 0.0
	var slope_error := 0.0
	var eps := .0001
	for i in range(32):
		for j in range(24):
			var p := Vector2(i+.5,j+.5)*.01
			var h := state.evaluate(p)
			net += h.x
			var dx := (state.evaluate(p+Vector2(eps,0)).x-state.evaluate(p-Vector2(eps,0)).x)/(2.0*eps)
			var dy := (state.evaluate(p+Vector2(0,eps)).x-state.evaluate(p-Vector2(0,eps)).x)/(2.0*eps)
			slope_error = maxf(slope_error,Vector2(dx,dy).distance_to(Vector2(h.y,h.z)))
		normal_error = maxf(normal_error,absf(state.evaluate(Vector2(float(i)*.01,0)).z))
		normal_error = maxf(normal_error,absf(state.evaluate(Vector2(float(i)*.01,size.y)).z))
	for j in range(24):
		normal_error = maxf(normal_error,absf(state.evaluate(Vector2(0,float(j)*.01)).y))
		normal_error = maxf(normal_error,absf(state.evaluate(Vector2(size.x,float(j)*.01)).y))
	check("all four rigid wall normal slopes vanish",normal_error<.000001)
	check("nonzero modes preserve zero mean height",absf(net/768.0)<.00000001)
	check("two dimensional analytic gradient matches finite differences",slope_error<.0001)
	check("outside geometry receives no modal displacement",state.evaluate(Vector2(-.01,.1))==Vector3.ZERO and not state.impact(Vector2(.4,.1),.1))
	var turned := State.new()
	var origin := Vector2(.12,-.08)
	var axis := Vector2.from_angle(.63)
	var tangent := Vector2(-axis.y,axis.x)
	turned.reset(State.certify(origin,axis,size,.04,walls,wet))
	turned.impact(origin+axis*.035+tangent*.04,.08)
	turned.advance(.12)
	var p := Vector2(.13,.15)
	var a := state.evaluate(p)
	var b := turned.evaluate(origin+axis*p.x+tangent*p.y)
	check("rotated basin preserves field and rotates gradient",absf(a.x-b.x)<.0000001 and Vector2(b.y,b.z).distance_to(axis*a.y+tangent*a.z)<.000001)
	var rng := RandomNumberGenerator.new()
	rng.seed = 76019
	var bounded := true
	var continuous := true
	var decays := true
	for i in range(1500):
		var before := state.amplitudes()
		state.impact(Vector2(rng.randf()*size.x,rng.randf()*size.y),rng.randf_range(-.1,.1))
		continuous = continuous and before==state.amplitudes()
		var e := state.energy()
		state.advance(.01)
		decays = decays and state.energy()<=e+.00000001
		for j in range(state.states.size()):
			var s := state.states[j]
			bounded = bounded and Vector2(s.x,s.y/float(basin.modes[j].z)).length()<=State.MODE_LIMIT+.00000001
	check("1500 successive impulses conserve height and respect modal caps",bounded and continuous and decays)
	var e := state.energy()
	state.advance(8.0)
	check("free oscillation dissipates energy",state.energy()<e*.01)
	var material := Wave.make_material([])
	check("bidirectional shader inactive for uncertified state",not Adapter.update(material,State.new(),Vector2.ZERO) and material.get_shader_parameter("resonance_2d_active")==false)
	check("eight analytic mode uniforms published",Adapter.update(material,turned,origin+axis*size.x*.5+tangent*size.y*.5) and material.get_shader_parameter("resonance_2d_active")==true and material.get_shader_parameter("resonance_2d_modes").size()==8)
	print("RIPPLE_RESONANCE_2D_V76 modes=8 samples=",basin.samples," fundamental_x_hz=",basin.modes[0].z/TAU," fundamental_y_hz=",basin.modes[1].z/TAU," slope_error=",slope_error," wall_error=",normal_error," mean_height=",net/768.0)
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
		sun.rotation_degrees = Vector3(-45,-35,0)
		sun.light_energy = 2.0
		world.add_child(sun)
		var camera := Camera3D.new()
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = .52
		world.add_child(camera)
		camera.position = Vector3(.42,.62,.42)
		camera.look_at(Vector3.ZERO)
		camera.make_current()
		var water := MeshInstance3D.new()
		var plane := PlaneMesh.new()
		plane.size = size
		water.mesh = plane
		var base := StandardMaterial3D.new()
		base.albedo_color = Color("#39565b")
		base.roughness = .18
		water.material_override = base
		world.add_child(water)
		var layer := MeshInstance3D.new()
		layer.mesh = plane
		layer.material_override = material
		layer.position.y = .004
		world.add_child(layer)
		for edge in range(4):
			var node := MeshInstance3D.new()
			var box := BoxMesh.new()
			box.size = Vector3(.012,.035,size.y+.024) if edge<2 else Vector3(size.x,.035,.012)
			node.mesh = box
			world.add_child(node)
			node.position = Vector3((-1.0 if edge==0 else 1.0)*(size.x*.5+.006),.012,0) if edge<2 else Vector3(0,.012,(-1.0 if edge==2 else 1.0)*(size.y*.5+.006))
		state.reset(basin)
		state.impact(Vector2(.035,.04),.1)
		state.advance(.12)
		state.impact(Vector2(.25,.07),.08)
		state.advance(.06)
		Adapter.update(material,state,size*.5)
		for i in range(8):
			await process_frame
		await RenderingServer.frame_post_draw
		var active := root.get_texture().get_image()
		check("bidirectional modes rendered",active.save_png(args[0].path_join("cart_spill_resonance_2d_v76.png"))==OK)
		Adapter.clear(material)
		for i in range(8):
			await process_frame
		await RenderingServer.frame_post_draw
		var inactive := root.get_texture().get_image()
		active.resize(256,192,Image.INTERPOLATE_BILINEAR)
		inactive.resize(256,192,Image.INTERPOLATE_BILINEAR)
		var changed := 0
		for x in range(256):
			for y in range(192):
				if absf(active.get_pixel(x,y).r-inactive.get_pixel(x,y).r)>.008:
					changed += 1
		check("shader activation changes visible pixels",changed>30)
		print("RIPPLE_RESONANCE_2D_PIXELS changed=",changed)
		world.queue_free()
		await process_frame
	Adapter.clear(material)
	check("clearing adapter disables modal layer",material.get_shader_parameter("resonance_2d_active")==false)
	print("RIPPLE_RESONANCE_2D_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(17 if args.size()==1 else 15) else 1)
