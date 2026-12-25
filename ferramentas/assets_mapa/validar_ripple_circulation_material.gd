extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Visual = preload("res://assets/3d/mapas/colecao_vila_ripple_circulation_material.gd")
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
	var origin := m.bounds.get_center()
	var material := Wave.make_material([])
	material.set_shader_parameter("compartment_active",true)
	check("resting water publishes no circulation",Visual.update(material,m,origin)==0)
	var loop: Dictionary = m.circulation.loops[4]
	for i in range(4):
		m.edges[loop.refs[i]].q = Model.Circulation.SIGNS[i]*.00001
	var energy := m.energy()
	var volume := m.volume()
	var field := Visual.prepare(m,origin)
	check("signed strongest circulation published in local coordinates",field.count>0 and field.count<=4 and Vector2(field.loops[0].x,field.loops[0].y).distance_to(Vector2(loop.center)-origin)<.000001 and field.loops[0].w>0)
	check("visual support bounded within complete loop",field.loops[0].z<.02 and absf(field.loops[0].w)<=1.0)
	check("material upload leaves physical state unchanged",Visual.update(material,m,origin)==field.count and m.energy()==energy and m.volume()==volume)
	for edge in m.edges:
		edge.q = -float(edge.q)
	var reversed := Visual.prepare(m,origin)
	check("reversed circulation reverses signed visual direction",reversed.loops[0].w==-field.loops[0].w)
	var blocked := Model.new()
	blocked.build(Rect2(0,0,.08,.08),Vector2i(2,2),func(_p):return .04,func(a: Vector2,b: Vector2):return not (a.x<.04 and b.x>=.04))
	check("closed walls cannot create visual vortex",Visual.prepare(blocked,Vector2.ZERO).count==0)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		Visual.update(material,m,origin)
		var world := Node3D.new()
		root.add_child(world)
		var camera := Camera3D.new()
		world.add_child(camera)
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = .20
		camera.position = Vector3(.15,.24,.15)
		camera.look_at(Vector3.ZERO)
		camera.make_current()
		var light := DirectionalLight3D.new()
		world.add_child(light)
		light.rotation_degrees = Vector3(-50,-35,0)
		light.light_energy = 2.0
		var base := MeshInstance3D.new()
		var plane := PlaneMesh.new()
		plane.size = m.bounds.size
		base.mesh = plane
		var base_mat := StandardMaterial3D.new()
		base_mat.albedo_color = Color("#42656e")
		base.material_override = base_mat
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
		check("circulation rendered in Forward+",active.save_png(args[0].path_join("ripple_circulation_v93.png"))==OK)
		Visual.clear(material)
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
		check("circulation changes rendered pixels",changed>10)
		print("RIPPLE_CIRCULATION_PIXELS=",changed)
		world.queue_free()
		await process_frame
	Visual.clear(material)
	check("clear disables effect",material.get_shader_parameter("circulation_count")==0)
	print("RIPPLE_CIRCULATION_MATERIAL_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(9 if args.size()==1 else 7) else 1)
