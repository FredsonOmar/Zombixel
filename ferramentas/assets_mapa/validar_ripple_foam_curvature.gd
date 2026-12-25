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
	m.foam.seed(m.indices[Vector2i(1,1)],.12)
	var material := Wave.make_material([])
	material.set_shader_parameter("compartment_active",true)
	Visual.update(material,m,m.bounds.get_center())
	Visual.update_bubbles(material,m,true)
	check("curvature disabled by default",material.get_shader_parameter("foam_curvature_enabled")!=true)
	var energy := m.energy()
	var mass := m.foam.total
	Visual.update_curvature(material,true)
	check("curvature flag preserves energy and tracer mass",material.get_shader_parameter("foam_curvature_enabled")==true and m.energy()==energy and m.foam.total==mass)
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
		check("lit curvature renders in Forward+",active.save_png(args[0].path_join("ripple_foam_curvature_v105.png"))==OK)
		Visual.update_curvature(material,false)
		var inactive := await capture()
		var changed := difference(active,inactive)
		check("curvature modifies lit surface",changed>10)
		Visual.update_bubbles(material,m,false)
		Visual.update_curvature(material,true)
		var no_bubbles := await capture()
		Visual.update_curvature(material,false)
		var no_curvature := await capture()
		check("curvature has no effect without bubbles",difference(no_bubbles,no_curvature)==0)
		Visual.update_bubbles(material,m,true)
		Visual.update_curvature(material,true)
		camera.size = 6.0
		var far_active := await capture()
		Visual.update_curvature(material,false)
		var far_inactive := await capture()
		check("subpixel curvature fades out at distance",difference(far_active,far_inactive)==0)
		print("RIPPLE_CURVATURE_PIXELS=",changed)
		world.queue_free()
		await process_frame
	Visual.update_curvature(material,true)
	Visual.clear(material)
	check("clear disables curvature and bubbles",material.get_shader_parameter("foam_curvature_enabled")==false and material.get_shader_parameter("foam_bubbles_enabled")==false)
	print("RIPPLE_CURVATURE_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(7 if args.size()==1 else 3) else 1)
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
			var p := a.get_pixel(x,y)
			var q := b.get_pixel(x,y)
			if maxf(absf(p.r-q.r),maxf(absf(p.g-q.g),absf(p.b-q.b)))>.002:
				changed += 1
	return changed
