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
	return m
func flow(m: Model,v: Vector2) -> void:
	for e in m.edges:
		var d := Vector2(m.cells[e.b].id-m.cells[e.a].id)
		e.q = d.dot(v)*.04/float(e.inertance)
func tick(m: Model,dt: float) -> void:
	m.foam.advance_deformation(m.cells,m.edges,m.spacing,dt)
func _run() -> void:
	var m := field()
	var index: int = m.indices[Vector2i(1,1)]
	m.foam_enabled = true
	m.foam.seed(index,.12)
	flow(m,Vector2(.2,0))
	tick(m,1.0)
	check("deformation disabled by default",m.foam.deformation[index]==Vector2.ZERO)
	m.foam.deformation_enabled = true
	var energy := m.energy()
	tick(m,.1)
	var first: Vector2 = m.foam.deformation[index]
	check("deformation grows gradually along current",first.x>.1 and first.x<.35 and absf(first.y)<1e-6 and m.energy()==energy and m.foam.total==.12)
	tick(m,1.0)
	var settled: Vector2 = m.foam.deformation[index]
	check("deformation bounded at saturation",settled.length()<=.350001 and settled.x>.34)
	flow(m,Vector2(-.2,0))
	tick(m,.1)
	check("flow reversal preserves ellipse orientation",m.foam.deformation[index].x>.34)
	flow(m,Vector2.ZERO)
	tick(m,.25)
	var relaxed: Vector2 = m.foam.deformation[index]
	check("surface tension proxy relaxes exponentially",absf(relaxed.x/settled.x-exp(-1.0))<.001)
	flow(m,Vector2(0,.2))
	tick(m,1.0)
	check("perpendicular current rotates ellipse",m.foam.deformation[index].x<-.33)
	var next := field()
	check("topology remap resets strain and retains option",Transfer.transfer(m,next) and next.foam.deformation[index]==Vector2.ZERO and next.foam.deformation_enabled)
	flow(m,Vector2(.2,0))
	tick(m,2.0)
	var material := Wave.make_material([])
	material.set_shader_parameter("compartment_active",true)
	Visual.update(material,m,m.bounds.get_center())
	Visual.update_bubbles(material,m,true)
	Visual.update_curvature(material,true)
	check("material receives bounded strain",material.get_shader_parameter("foam_strains")[0].x>.34)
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
		check("deformation renders in Forward+",active.save_png(args[0].path_join("ripple_foam_deformation_v106.png"))==OK)
		m.foam.deformation_enabled = false
		Visual.update(material,m,m.bounds.get_center())
		var inactive := await capture()
		active.resize(480,360,Image.INTERPOLATE_BILINEAR)
		inactive.resize(480,360,Image.INTERPOLATE_BILINEAR)
		var changed := 0
		for x in range(480):
			for y in range(360):
				if absf(active.get_pixel(x,y).r-inactive.get_pixel(x,y).r)>.002:
					changed += 1
		check("deformation changes rendered pixels",changed>10)
		print("RIPPLE_DEFORMATION_PIXELS=",changed)
		world.queue_free()
		await process_frame
	m.foam.deformation_enabled = false
	tick(m,.01)
	check("disabling clears strain state",m.foam.deformation[index]==Vector2.ZERO and Visual.prepare(m,m.bounds.get_center()).strains[0]==Vector2.ZERO)
	print("RIPPLE_DEFORMATION_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(11 if args.size()==1 else 9) else 1)
func capture() -> Image:
	for i in range(8):
		await process_frame
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()
