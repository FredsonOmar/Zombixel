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
	m.build(Rect2(0,0,.16,.16),Vector2i(4,4),func(_p):return .04,func(a: Vector2,b: Vector2):return .25 if a.x<.08 and b.x>=.08 else 1.0)
	m.foam_enabled = true
	m.foam.retention_enabled = true
	var index: int = m.indices[Vector2i(1,1)]
	m.foam.seed(index,.2)
	m.foam.mass[index] = .08
	m.foam.retained[index] = .12
	var bands := Visual.prepare_bands(m,Vector2.ZERO)
	check("interior partial gate creates two blocked-side bands",bands.count==2)
	var safe := true
	for i in range(bands.count):
		var line: Vector4 = bands.lines[i]
		var w: float = bands.weights[i].x
		safe = safe and absf(line.x-.08+w)<.000001 and absf(line.z-.08+w)<.000001
		safe = safe and (maxf(line.y,line.w)<=.055001 or minf(line.y,line.w)>=.064999)
	check("bands stay inside wet cell and do not cover aperture",safe)
	var a: int = m.indices[Vector2i(0,0)]
	var b: int = m.indices[Vector2i(1,0)]
	m.foam.seed(a,.1)
	m.foam.seed(b,.1)
	m.foam.mass[a]=0
	m.foam.mass[b]=0
	m.foam.retained[a]=.1
	m.foam.retained[b]=.1
	bands = Visual.prepare_bands(m,Vector2.ZERO)
	var upper := []
	for i in range(bands.count):
		var line: Vector4 = bands.lines[i]
		if absf(line.y-.0048)<.000001 and absf(line.w-.0048)<.000001:
			upper.append(line)
	var joined := upper.size()==2 and absf(maxf(upper[0].x,upper[0].z)-minf(upper[1].x,upper[1].z))<.000001
	if upper.size()==2:
		joined = joined or absf(maxf(upper[1].x,upper[1].z)-minf(upper[0].x,upper[0].z))<.000001
	check("adjacent bank strips meet without gap",joined)
	check("fragmentation responds monotonically to current",Visual.fragmentation(0.0)==0.0 and Visual.fragmentation(.07)>0.0 and Visual.fragmentation(.07)<1.0 and Visual.fragmentation(.2)==1.0)
	for e in m.edges:
		e.q = .2*.04/float(e.inertance)
	var origin := m.bounds.get_center()
	var field := Visual.prepare(m,origin)
	check("retained fraction reduces fragmentation",field.fragments[0]>.39 and field.fragments[0]<.41)
	var material := Wave.make_material([])
	material.set_shader_parameter("compartment_active",true)
	var energy := m.energy()
	Visual.update(material,m,origin)
	check("bands and fragments uploaded without changing physics",material.get_shader_parameter("foam_bank_count")==bands.count and m.energy()==energy and m.foam.total==.4)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var world := Node3D.new()
		root.add_child(world)
		var camera := Camera3D.new()
		world.add_child(camera)
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = .20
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
		check("bank bands rendered in Forward+",active.save_png(args[0].path_join("ripple_foam_bands_v101.png"))==OK)
		material.set_shader_parameter("foam_bank_count",0)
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
		check("bank band changes pixels independently of mobile foam",changed>10)
		print("RIPPLE_BANK_PIXELS=",changed)
		world.queue_free()
		await process_frame
	Visual.clear(material)
	check("clear removes all foam bands",material.get_shader_parameter("foam_bank_count")==0)
	m.foam.retention_enabled = false
	check("disabled retention produces no bank bands",Visual.prepare_bands(m,origin).count==0)
	print("RIPPLE_BANK_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(10 if args.size()==1 else 8) else 1)
