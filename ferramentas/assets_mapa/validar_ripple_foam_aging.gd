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
	m.build(Rect2(0,0,.16,.16),Vector2i(4,4),func(_p):return .04,func(a: Vector2,b: Vector2):return opening if a.x<.08 and b.x>=.08 else 1.0)
	m.foam_enabled = true
	m.foam.aging_enabled = true
	return m
func _run() -> void:
	var m := field(.25)
	var a: int = m.indices[Vector2i(1,1)]
	var b: int = m.indices[Vector2i(2,1)]
	m.foam.seed(a,.2)
	check("fresh foam begins with zero maturity",m.foam.maturity(a)==0.0)
	m.foam.advance(m.edges,.5,0.0)
	var mature: float = m.foam.maturity(a)
	check("maturity follows exponential aging",absf(mature-(1.0-exp(-.7)))<1e-12)
	m.foam.seed(a,.2)
	check("new foam dilutes old maturity",absf(m.foam.maturity(a)-mature*.5)<1e-12)
	for e in m.edges:
		e.q = .0001 if e.a==a and e.b==b else 0.0
	var energy := m.energy()
	m.foam.advance(m.edges,.1,0.0)
	check("transport carries maturity through certified opening",m.foam.mass[b]>0.0 and absf(m.foam.maturity(a)-m.foam.maturity(b))<1e-12 and m.energy()==energy)
	m.foam.retention_enabled = true
	for e in m.edges:
		e.q = .02*.04/float(e.inertance) if e.a==a and e.b==b else 0.0
	var moment: float = m.foam.mature[a]+m.foam.mature_retained[a]
	m.foam.exchange(m.cells,m.edges,m.circulation.loops,m.spacing,.2)
	check("retention exchanges maturity without changing total moment",m.foam.mature_retained[a]>0.0 and absf(m.foam.mature[a]+m.foam.mature_retained[a]-moment)<1e-12)
	var next := field(.5)
	check("topology transfer preserves maturity moments",Transfer.transfer(m,next) and next.foam.mature==m.foam.mature and next.foam.mature_retained==m.foam.mature_retained and next.foam.aging_enabled)
	var bounds_ok := true
	for i in range(300):
		m.foam.advance(m.edges,Model.STEP,0.0)
		for j in range(m.cells.size()):
			bounds_ok = bounds_ok and m.foam.mature[j]>=0.0 and m.foam.mature[j]<=m.foam.mass[j]+1e-12 and m.foam.mature_retained[j]<=m.foam.retained[j]+1e-12
	check("maturity remains bounded by each reservoir",bounds_ok)
	var v := field(1.0)
	v.foam.seed(a,.12)
	v.foam.advance(v.edges,1.0,0.0)
	var material := Wave.make_material([])
	material.set_shader_parameter("compartment_active",true)
	Visual.update(material,v,v.bounds.get_center())
	Visual.update_bubbles(material,v,true)
	check("material receives aged foam",material.get_shader_parameter("foam_ages")[0]>.7)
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
		plane.size = v.bounds.size
		base.mesh = plane
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color("#42656e")
		base.material_override = mat
		world.add_child(base)
		var smooth := Smooth.new()
		smooth.setup(v)
		var node := MeshInstance3D.new()
		node.mesh = smooth.update_mesh()
		node.material_override = material
		node.position.y = .0045
		world.add_child(node)
		var aged := await capture()
		check("aged foam rendered in Forward+",aged.save_png(args[0].path_join("ripple_foam_aging_v103.png"))==OK)
		v.foam.aging_enabled = false
		Visual.update(material,v,v.bounds.get_center())
		var fresh := await capture()
		aged.resize(480,360,Image.INTERPOLATE_BILINEAR)
		fresh.resize(480,360,Image.INTERPOLATE_BILINEAR)
		var changed := 0
		for x in range(480):
			for y in range(360):
				if absf(aged.get_pixel(x,y).r-fresh.get_pixel(x,y).r)>.004:
					changed += 1
		check("aging changes visible pixels at equal mass",changed>10 and absf(v.foam.total-.12)<1e-12)
		print("RIPPLE_AGING_PIXELS=",changed)
		world.queue_free()
		await process_frame
	m.foam.aging_enabled = false
	m.foam.advance(m.edges,.01,0.0)
	check("disabled aging clears moments",m.foam.maturity(a)==0.0 and m.foam.mature[a]==0.0 and m.foam.mature_retained[a]==0.0)
	print("RIPPLE_AGING_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(11 if args.size()==1 else 9) else 1)
func capture() -> Image:
	for i in range(8):
		await process_frame
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()
