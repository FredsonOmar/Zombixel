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
	var spacing := Vector2(.04,.06)
	var shape := Visual.trail_shape(Vector2.ZERO,Vector2.ZERO,spacing,Vector2(.1,0))
	check("moving particle elongated along flow",shape.z>shape.w*2.0 and shape.x==1.0 and shape.y==0.0)
	var rest := Visual.trail_shape(Vector2.ZERO,Vector2.ZERO,spacing,Vector2.ZERO)
	check("resting particle circular",rest.z==rest.w)
	var safe := true
	for i in range(360):
		var a := float(i)*TAU/360.0
		var at := Vector2(.019*cos(a),.029*sin(a))
		var s := Visual.trail_shape(at,Vector2.ZERO,spacing,Vector2.from_angle(a+.8)*.2)
		var extent := Vector2(sqrt(pow(s.x*s.z,2)+pow(s.y*s.w,2)),sqrt(pow(s.y*s.z,2)+pow(s.x*s.w,2)))
		safe = safe and (at.abs()+extent).x<=spacing.x*.5+.000001 and (at.abs()+extent).y<=spacing.y*.5+.000001
	check("360 oriented shapes remain inside wet cell",safe)
	var m := Model.new()
	m.build(Rect2(0,0,.16,.16),Vector2i(4,4),func(_p):return .04)
	m.particles_enabled = true
	m.impact(Vector2i(1,1),.002)
	var p: Dictionary = m.tracers.particles[0]
	for e in m.edges:
		e.q = .0001 if m.cells[e.a].id.y==m.cells[e.b].id.y else 0.0
	var e0 := m.energy()
	m.tracers.advance(m.edges,Model.STEP)
	check("orientation uses actual displacement without physics changes",p.velocity.x>0 and p.velocity.y==0 and m.energy()==e0)
	var origin := m.bounds.get_center()
	var field := Visual.prepare(m,origin)
	check("particle shape published in shared patch budget",field.count==1 and field.shapes.size()==8 and field.shapes[0].z>field.shapes[0].w)
	m.particles_enabled = false
	m.foam.seed(m.indices[Vector2i(1,1)],.12)
	var foam := Visual.prepare(m,origin)
	check("cell foam remains circular",foam.count==1 and foam.shapes[0].z==foam.shapes[0].w)
	m.particles_enabled = true
	p.point = m.tracers.centers[p.id]
	p.velocity = Vector2(.1,0)
	var material := Wave.make_material([])
	material.set_shader_parameter("compartment_active",true)
	Visual.update(material,m,origin)
	check("shader receives elongated shape",material.get_shader_parameter("foam_shapes")[0].z>material.get_shader_parameter("foam_shapes")[0].w)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var world := Node3D.new()
		root.add_child(world)
		var camera := Camera3D.new()
		world.add_child(camera)
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = .17
		camera.position = Vector3(.12,.25,.12)
		camera.look_at(Vector3.ZERO)
		camera.make_current()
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
		check("oriented trail rendered",active.save_png(args[0].path_join("ripple_particle_trails_v96.png"))==OK)
		p.velocity = Vector2(0,.1)
		Visual.update(material,m,origin)
		for i in range(8):
			await process_frame
		await RenderingServer.frame_post_draw
		var rotated := root.get_texture().get_image()
		active.resize(320,240,Image.INTERPOLATE_BILINEAR)
		rotated.resize(320,240,Image.INTERPOLATE_BILINEAR)
		var changed := 0
		for x in range(320):
			for y in range(240):
				if absf(active.get_pixel(x,y).r-rotated.get_pixel(x,y).r)>.004:
					changed += 1
		check("changing orientation changes rendered pixels",changed>10)
		print("RIPPLE_TRAIL_PIXELS=",changed)
		world.queue_free()
		await process_frame
	print("RIPPLE_TRAIL_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(9 if args.size()==1 else 7) else 1)
