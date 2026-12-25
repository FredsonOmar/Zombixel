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
	var index: int = m.indices[Vector2i(1,1)]
	m.foam.seed(index,.12)
	m.foam.packing[index] = 1.0
	var mat := Wave.make_material([])
	mat.set_shader_parameter("compartment_active",true)
	Visual.update(mat,m,m.bounds.get_center())
	Visual.update_bubbles(mat,m,true)
	check("irregular network disabled by default",mat.get_shader_parameter("foam_network_enabled")!=true)
	var energy := m.energy()
	Visual.update_network(mat,true)
	check("network flag preserves physical energy and tracer mass",mat.get_shader_parameter("foam_network_enabled")==true and m.energy()==energy and m.foam.total==.12)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var world := Node3D.new()
		root.add_child(world)
		var camera := Camera3D.new()
		world.add_child(camera)
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = .09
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
		var irregular := await capture()
		check("irregular network renders in Forward+",irregular.save_png(args[0].path_join("ripple_foam_network_v108.png"))==OK)
		Visual.update_network(mat,false)
		var regular := await capture()
		var changed := difference(irregular,regular)
		check("irregular shared films change rendered pixels",changed>100)
		Visual.update_network(mat,true)
		var fragments := PackedFloat32Array()
		fragments.resize(8)
		fragments[0] = 1.0
		mat.set_shader_parameter("foam_fragments",fragments)
		var rupture_a := await capture()
		mat.set_shader_parameter("foam_bubble_phase",PI)
		var rupture_b := await capture()
		var broken := difference(rupture_a,rupture_b)
		check("shared films respond to rupture phase",broken>10)
		var empty := PackedFloat32Array()
		empty.resize(8)
		mat.set_shader_parameter("foam_packing",empty)
		var unpacked := await capture()
		Visual.update_network(mat,false)
		var disabled := await capture()
		check("network has no effect on unpacked foam",difference(unpacked,disabled)==0)
		mat.set_shader_parameter("foam_packing",PackedFloat32Array([1,0,0,0,0,0,0,0]))
		camera.size = 1.8
		Visual.update_network(mat,true)
		var distant := await capture()
		Visual.update_network(mat,false)
		var distant_regular := await capture()
		check("subpixel network fades to baseline",difference(distant,distant_regular)==0)
		print("RIPPLE_NETWORK_PIXELS=",changed," rupture=",broken)
		world.queue_free()
		await process_frame
	Visual.clear(mat)
	check("material clear disables network",mat.get_shader_parameter("foam_network_enabled")==false)
	print("RIPPLE_NETWORK_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(8 if args.size()==1 else 3) else 1)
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
			if absf(a.get_pixel(x,y).r-b.get_pixel(x,y).r)>.002:
				changed += 1
	return changed
