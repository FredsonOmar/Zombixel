extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Visual = preload("res://assets/3d/mapas/colecao_vila_ripple_foam_material.gd")
const Wave = preload("res://assets/3d/mapas/colecao_vila_ripple_interference.gd")
const Smooth = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_smooth.gd")
const Transfer = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_transfer.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	call_deferred("_run")
func field() -> Model:
	var m := Model.new()
	m.build(Rect2(0,0,.16,.16),Vector2i(4,4),func(_p):return .04)
	m.foam_enabled = true
	return m
func flow(m: Model,index: int,q: float) -> void:
	for e in m.edges:
		e.q = q if e.b==index else (-q if e.a==index else 0.0)
func _run() -> void:
	var m := field()
	var index: int = m.indices[Vector2i(1,1)]
	m.foam.seed(index,.12)
	m.foam.advance_packing(m.edges,1.0)
	check("packing is optional",m.foam.packing[index]==0.0)
	m.foam.packing_enabled = true
	var energy := m.energy()
	m.foam.advance_packing(m.edges,1.0)
	var resting: float = m.foam.packing[index]
	check("crowded resting foam packs without physical change",resting>.64 and resting<.65 and m.energy()==energy and m.foam.total==.12)
	check("empty cells remain unpacked",m.foam.packing[m.indices[Vector2i.ZERO]]==0.0)
	flow(m,index,.0001)
	m.foam.advance_packing(m.edges,1.0)
	var compressed: float = m.foam.packing[index]
	check("converging flow raises packing",compressed>resting and compressed>.99 and compressed<=1.0)
	flow(m,index,-.0001)
	m.foam.advance_packing(m.edges,.5)
	check("diverging flow releases packing gradually",m.foam.packing[index]<compressed and m.foam.packing[index]>.195)
	var next := field()
	check("topology transfer preserves cosmetic packing",Transfer.transfer(m,next) and next.foam.packing_enabled and next.foam.packing==m.foam.packing)
	flow(m,index,.0001)
	m.foam.advance_packing(m.edges,2.0)
	var material := Wave.make_material([])
	material.set_shader_parameter("compartment_active",true)
	Visual.update(material,m,m.bounds.get_center())
	Visual.update_bubbles(material,m,true)
	check("packing reaches bounded shader array",material.get_shader_parameter("foam_packing")[0]>.99)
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
		var packed := await capture()
		check("packed foam renders in Forward+",packed.save_png(args[0].path_join("ripple_foam_packing_v107.png"))==OK)
		m.foam.packing_enabled = false
		Visual.update(material,m,m.bounds.get_center())
		var loose := await capture()
		packed.resize(480,360,Image.INTERPOLATE_BILINEAR)
		loose.resize(480,360,Image.INTERPOLATE_BILINEAR)
		var changed := 0
		for x in range(480):
			for y in range(360):
				if absf(packed.get_pixel(x,y).r-loose.get_pixel(x,y).r)>.002:
					changed += 1
		check("polygonal film changes pixels at equal mass",changed>10 and m.foam.total==.12)
		print("RIPPLE_PACKING_PIXELS=",changed)
		world.queue_free()
		await process_frame
	m.foam.packing_enabled = false
	m.foam.advance_packing(m.edges,.01)
	check("disabled packing resets state",m.foam.packing[index]==0.0 and Visual.prepare(m,m.bounds.get_center()).packing[0]==0.0)
	print("RIPPLE_PACKING_CHECKS=",checks," FAILURES=",failures," rest=",resting," compressed=",compressed)
	quit(0 if failures==0 and checks==(10 if args.size()==1 else 8) else 1)
func capture() -> Image:
	for i in range(8):
		await process_frame
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()
