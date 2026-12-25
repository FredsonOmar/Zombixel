extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Transfer = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_transfer.gd")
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
func field(opening: float) -> Model:
	var m := Model.new()
	m.build(Rect2(0,0,.16,.12),Vector2i(4,3),func(_p):return .04,func(a: Vector2,b: Vector2):return opening if a.x<.08 and b.x>=.08 else 1.0)
	m.particles_enabled = true
	return m
func _run() -> void:
	var m := field(.25)
	m.tracers.seed(Vector2i(1,1),1.0)
	var p: Dictionary = m.tracers.particles[0]
	for e in m.edges:
		e.q = .00016 if m.cells[e.a].id.y==m.cells[e.b].id.y else 0.0
	var energy := m.energy()
	for i in range(30):
		m.tracers.advance(m.edges,Model.STEP)
	check("actual movement records bounded history",p.history.size()>1 and p.history.size()<=Model.Particles.HISTORY_CAP and m.energy()==energy)
	var split := false
	var safe := true
	for i in range(p.history.size()):
		var segment: Dictionary = p.history[i]
		var center: Vector2 = m.tracers.centers[segment.id]
		for point in [Vector2(segment.a),Vector2(segment.b)]:
			var d: Vector2 = (point-center).abs()
			safe = safe and d.x<=m.spacing.x*.5+.000001 and d.y<=m.spacing.y*.5+.000001
		if i>0:
			var prior: Dictionary = p.history[i-1]
			if prior.id!=segment.id and Vector2(prior.b).distance_to(segment.a)<.000001:
				split = true
	check("open gate splits at identical certified crossing",split and p.id.x>=2)
	check("all recorded segment endpoints stay in owning wet cell",safe)
	# Add a change of direction within the wet cell, without diagonal shortcut.
	for e in m.edges:
		e.q = .00012 if m.cells[e.a].id.x==m.cells[e.b].id.x else 0.0
	for i in range(8):
		m.tracers.advance(m.edges,Model.STEP)
	var x_motion := false
	var y_motion := false
	for segment in p.history:
		var d := Vector2(segment.b)-Vector2(segment.a)
		x_motion = x_motion or absf(d.x)>.0001
		y_motion = y_motion or absf(d.y)>.0001
	check("changing flow retains bent trajectory",x_motion and y_motion)
	var test_path := [
		{"id":Vector2i.ZERO,"a":Vector2(.005,.01),"b":Vector2(.015,.01),"radius":.003,"start":.01,"end":.08},
		{"id":Vector2i.ZERO,"a":Vector2(.015,.01),"b":Vector2(.015,.02),"radius":.002,"start":.09,"end":.15},
		{"id":Vector2i(0,1),"a":Vector2(.015,.02),"b":Vector2(.015,.03),"radius":.001,"start":.16,"end":.19}]
	var original := test_path.duplicate(true)
	var rounded := Visual.smooth_history(test_path)
	check("same-cell corner rounded with bounded displacement",rounded[0].b!=test_path[0].b and Vector2(rounded[0].b).distance_to(test_path[0].b)<=.001001 and rounded[0].b==rounded[1].a)
	check("cross-cell junction pinned and shared width and age continuous",rounded[1].b==test_path[1].b and rounded[2].a==test_path[2].a and rounded[1].width_b==rounded[2].width_a and rounded[1].time_b==rounded[2].time_a and rounded[0].width_b==rounded[1].width_a)
	check("smoothing leaves original recorded path untouched",test_path==original)
	var origin := m.bounds.get_center()
	var history := Visual.prepare_history(m,origin)
	check("history publishes finite bounded segment uniforms",history.count>1 and history.count<=24 and history.lines.size()==24 and history.limits.size()==24)
	var material := Wave.make_material([])
	material.set_shader_parameter("compartment_active",true)
	Visual.update(material,m,origin)
	check("shader receives history without changing physics",material.get_shader_parameter("foam_trail_count")==history.count)
	var closed := field(0.0)
	check("topology changes clear old paths but retain particle position",Transfer.transfer(m,closed) and closed.tracers.particles[0].history.is_empty() and closed.tracers.particles[0].point==p.point)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var world := Node3D.new()
		root.add_child(world)
		var cam := Camera3D.new()
		world.add_child(cam)
		cam.projection = Camera3D.PROJECTION_ORTHOGONAL
		cam.size = .20
		cam.position = Vector3(.12,.25,.12)
		cam.look_at(Vector3.ZERO)
		cam.make_current()
		var sun := DirectionalLight3D.new()
		world.add_child(sun)
		sun.rotation_degrees = Vector3(-50,-35,0)
		sun.light_energy = 2.0
		var base := MeshInstance3D.new()
		var plane := PlaneMesh.new()
		plane.size = m.bounds.size
		base.mesh = plane
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color("#42656e")
		base.material_override = mat
		world.add_child(base)
		var smooth := Smooth.new()
		smooth.setup(m)
		var node := MeshInstance3D.new()
		node.mesh = smooth.update_mesh()
		node.material_override = material
		node.position.y = .0045
		world.add_child(node)
		for i in range(8):
			await process_frame
		await RenderingServer.frame_post_draw
		var active := root.get_texture().get_image()
		check("trajectory history rendered",active.save_png(args[0].path_join("ripple_particle_history_v97.png"))==OK)
		material.set_shader_parameter("foam_trail_count",0)
		for i in range(8):
			await process_frame
		await RenderingServer.frame_post_draw
		var inactive := root.get_texture().get_image()
		active.resize(320,240,Image.INTERPOLATE_BILINEAR)
		inactive.resize(320,240,Image.INTERPOLATE_BILINEAR)
		var changed := 0
		for x in range(320):
			for y in range(240):
				if absf(active.get_pixel(x,y).r-inactive.get_pixel(x,y).r)>.004:
					changed += 1
		check("history changes pixels independently of head",changed>10)
		print("RIPPLE_HISTORY_PIXELS=",changed)
		world.queue_free()
		await process_frame
	for e in m.edges:
		e.q = 0.0
	for i in range(50):
		m.tracers.advance(m.edges,Model.STEP)
	check("history expires while particle remains",p.history.is_empty() and m.tracers.particles.size()==1)
	Visual.clear(material)
	check("clear removes historical and head patches",material.get_shader_parameter("foam_trail_count")==0 and material.get_shader_parameter("foam_count")==0)
	print("RIPPLE_HISTORY_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(14 if args.size()==1 else 12) else 1)
