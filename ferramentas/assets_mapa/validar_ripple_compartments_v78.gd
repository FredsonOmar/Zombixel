extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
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
	var domain := Rect2(0,0,.48,.48)
	var size := Vector2i(12,12)
	var wet := func(p: Vector2):return (.06 if p.y<.24 else .025) if p.x<.24 or p.y<.24 else 0.0
	check("L-shaped wet domain built",m.build(domain,size,wet) and m.cells.size()==108 and m.edges.size()==192)
	check("different depths certified on connected cells",m.cells[m.indices[Vector2i(1,1)]].depth>m.cells[m.indices[Vector2i(1,10)]].depth)
	check("dry cells never receive impulse",not m.impact(Vector2i(10,10),.002) and m.height_at(Vector2i(10,10))==0.0)
	check("impulse redistributes volume without creating water",m.impact(Vector2i(1,2),.002) and absf(m.volume())<.000000000001 and m.energy()>0.0)
	var initial := m.energy()
	var conservative := true
	var peak_far := 0.0
	var max_volume := 0.0
	var prior := initial
	for i in range(240):
		m.advance(Model.STEP)
		var e := m.energy()
		conservative = conservative and e<=prior+1e-15
		prior = e
		peak_far = maxf(peak_far,absf(m.height_at(Vector2i(2,9))))
		max_volume = maxf(max_volume,absf(m.volume()))
	check("connected arm receives propagating disturbance",peak_far>.000001)
	check("free evolution dissipates energy without volume drift",conservative and m.energy()<initial and max_volume<1e-12)
	var closed := Model.new()
	closed.build(domain,size,wet,func(p: Vector2,q: Vector2):return not (p.y<.24 and q.y>=.24))
	closed.impact(Vector2i(1,2),.002)
	for i in range(240):
		closed.advance(Model.STEP)
	check("closed partition prevents transmission",closed.height_at(Vector2i(2,9))==0.0)
	var dry := Model.new()
	dry.build(Rect2(0,0,.12,.08),Vector2i(3,2),func(p: Vector2):return 0.0 if absf(p.x-.04)<.002 else .04)
	check("dry face midpoint disconnects otherwise wet cells",dry.edges.size()==5)
	var a := Model.new()
	var b := Model.new()
	a.build(domain,size,wet)
	b.build(domain,size,wet)
	a.impact(Vector2i(2,2),.002)
	b.impact(Vector2i(2,2),.002)
	for i in range(12):
		a.advance(1.0/60.0)
		b.advance(1.0/120.0)
		b.advance(1.0/120.0)
	check("fixed substeps deterministic across frame rates",a.cells==b.cells and a.edges==b.edges and a.steps==b.steps)
	check("large elapsed time bounded",a.advance(10.0)==Model.MAX_STEPS)
	var rng := RandomNumberGenerator.new()
	rng.seed = 78031
	var bounded := true
	var peak := 0.0
	var sample_before := m.samples
	for i in range(600):
		var cell: Dictionary = m.cells[rng.randi_range(0,m.cells.size()-1)]
		m.impact(cell.id,rng.randf_range(-.002,.002))
		m.advance(Model.STEP)
		for c in m.cells:
			peak = maxf(peak,absf(float(c.h)))
			bounded = bounded and is_finite(float(c.h)) and absf(float(c.h))<=Model.MAX_FIELD_HEIGHT+.00000001
	check("600 signed impacts bounded by field energy",bounded and absf(m.volume())<1e-12)
	check("simulation uses no new depth queries",m.samples==sample_before)
	check("invalid geometry rejected",not Model.new().build(domain,Vector2i(99,99),wet))
	print("RIPPLE_COMPARTMENTS_V78 cells=",m.cells.size()," edges=",m.edges.size()," samples=",m.samples," peak_transmitted=",peak_far," max_volume_error=",max_volume," peak_height=",peak," residual_energy_ratio=",prior/initial)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		await _render_reference(domain,size,wet,args[0])
	print("RIPPLE_COMPARTMENTS_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==(14 if args.size()==1 else 13) and failures==0 else 1)

# Diagnostic height heatmap, not the live water material. The color range
# is deliberately amplified to make the millimetre-scale perturbations visible.
func _render_reference(domain: Rect2,size: Vector2i,wet: Callable,output: String) -> void:
	var model := Model.new()
	model.build(domain,size,wet)
	model.impact(Vector2i(2,4),.002)
	for i in range(32):
		model.advance(Model.STEP)
	var world := Node3D.new()
	root.add_child(world)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color("#242725")
	world.add_child(env)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = .67
	world.add_child(camera)
	camera.position = Vector3(.24,1.2,.24)
	camera.look_at(Vector3(.24,0,.24),Vector3.FORWARD)
	camera.make_current()
	var tile := PlaneMesh.new()
	tile.size = model.spacing*.98
	for cell in model.cells:
		var node := MeshInstance3D.new()
		node.mesh = tile
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		var h := clampf(float(cell.h)/.00015,-1.0,1.0)
		mat.albedo_color = Color("#344e57").lerp(Color("#e1be79") if h>=0.0 else Color("#80c8e8"),absf(h))
		node.material_override = mat
		world.add_child(node)
		node.position = Vector3(cell.point.x,float(cell.h),cell.point.y)
	for i in range(5):
		await process_frame
	await RenderingServer.frame_post_draw
	check("irregular wet grid reference rendered",root.get_texture().get_image().save_png(output.path_join("cart_spill_compartments_v78.png"))==OK)
	world.queue_free()
	await process_frame
