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
	m.foam.generation_enabled = true
	m.foam.seed(m.indices[Vector2i(1,1)],.12)
	for edge in m.edges:
		edge.q = .2*.04/float(edge.inertance)
	var material := Wave.make_material([])
	material.set_shader_parameter("compartment_active",true)
	Visual.update(material,m,m.bounds.get_center())
	var energy := m.energy()
	var mass := m.foam.total
	check("microstructure disabled by default",material.get_shader_parameter("foam_bubbles_enabled")!=true)
	Visual.update_bubbles(material,m,true)
	check("microstructure enabled without physical changes",material.get_shader_parameter("foam_bubbles_enabled")==true and m.energy()==energy and m.foam.total==mass)
	m.steps = 30
	Visual.update_bubbles(material,m,true)
	var phase: float = material.get_shader_parameter("foam_bubble_phase")
	check("phase follows fixed simulation steps",absf(phase-2.0)<.00001)
	Visual.update_bubbles(material,m,true)
	check("paused simulation retains phase",material.get_shader_parameter("foam_bubble_phase")==phase)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var world := Node3D.new()
		root.add_child(world)
		var camera := Camera3D.new()
		world.add_child(camera)
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = .12
		camera.position = Vector3(.08,.25,.08)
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
		var active := await capture()
		check("bubble material renders in Forward+",active.save_png(args[0].path_join("ripple_foam_bubbles_v102.png"))==OK)
		Visual.update_bubbles(material,m,false)
		var inactive := await capture()
		var changed := difference(active,inactive)
		check("microstructure modifies visible foam",changed>10)
		m.steps += 45
		Visual.update_bubbles(material,m,true)
		var rotated := await capture()
		var rupture := difference(active,rotated)
		check("staggered rupture changes foam with phase",rupture>10)
		print("RIPPLE_BUBBLE_PIXELS=",changed," rupture=",rupture)
		world.queue_free()
		await process_frame
	Visual.clear(material)
	check("clearing material disables microstructure",material.get_shader_parameter("foam_bubbles_enabled")==false)
	print("RIPPLE_BUBBLE_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(8 if args.size()==1 else 5) else 1)
func capture() -> Image:
	for i in range(8):
		await process_frame
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()
func difference(a: Image,b: Image) -> int:
	a = a.duplicate()
	b = b.duplicate()
	a.resize(480,360,Image.INTERPOLATE_BILINEAR)
	b.resize(480,360,Image.INTERPOLATE_BILINEAR)
	var changed := 0
	for x in range(480):
		for y in range(360):
			if absf(a.get_pixel(x,y).r-b.get_pixel(x,y).r)>.004:
				changed += 1
	return changed
