extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Shore = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_shore.gd")
const Wave = preload("res://assets/3d/mapas/colecao_vila_ripple_interference.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func bounded(a: Vector2,b: Vector2,t: float,dt: float) -> float:
	var d := b.x-a.x
	if absf(d)<1e-10:
		return lerpf(a.x,b.x,t)
	var u := clampf(a.y*dt/d,0.0,3.0)
	var v := clampf(b.y*dt/d,0.0,3.0)
	var scale := minf(1.0,3.0/maxf(u+v,.00001))
	var p := t*t
	var q := p*t
	return clampf(a.x+d*((-2.0*q+3.0*p)+(q-2.0*p+t)*u*scale+(q-p)*v*scale),minf(a.x,b.x),maxf(a.x,b.x))
func _initialize() -> void:
	call_deferred("_run")
func capture() -> Image:
	for i in range(4):
		await process_frame
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()
func _run() -> void:
	var m := Model.new()
	m.build(Rect2(0,0,.6,.6),Vector2i(15,15),func(p: Vector2):return 0.0 if p.x>.4 and p.y>.4 else .025+.02*p.x)
	var edge := m.edges[0]
	edge.q = .000016
	var rates := m.height_rates()
	var net := 0.0
	for rate in rates:
		net += rate
	check("continuity signs and area correct",absf(rates[edge.a]+.01)<1e-8 and absf(rates[edge.b]-.01)<1e-8)
	check("net height rate zero",absf(net)<1e-8)
	edge.q = 0.0
	var rng := RandomNumberGenerator.new()
	rng.seed = 122
	var monotone := true
	for i in range(1000):
		var a := Vector2(rng.randf_range(-.002,.002),rng.randf_range(-1,1))
		var b := Vector2(rng.randf_range(-.002,.002),rng.randf_range(-1,1))
		var last := a.x
		for j in range(1,33):
			var h := bounded(a,b,float(j)/32.0,.033333333)
			monotone = monotone and h>=minf(a.x,b.x)-1e-10 and h<=maxf(a.x,b.x)+1e-10 and (h>=last-1e-10 if b.x>=a.x else h<=last+1e-10)
			last = h
		monotone = monotone and absf(last-b.x)<1e-10
	check("32000 sampled intervals are bounded and monotone",monotone)
	check("constant and reversed slopes handled",bounded(Vector2(.001,20),Vector2(.001,-20),.5,.04)==Vector2(.001,0).x and absf(bounded(Vector2(0,-1),Vector2(.001,-1),.5,.04)-.0005)<1e-9)
	var s := Shore.new()
	s.gpu_cell_field_enabled = true
	s.gpu_temporal_enabled = true
	s.gpu_cubic_enabled = true
	s.setup(m)
	var mat := Wave.make_material([])
	mat.set_shader_parameter("compartment_active",true)
	mat.set_shader_parameter("compartment_shore_active",true)
	if DisplayServer.get_name()=="headless":
		check("headless avoids cubic allocation",s.update_gpu_mesh(mat)==null)
		print("RIPPLE_CUBIC_CHECKS=",checks," FAILURES=",failures)
		quit(0 if checks==5 and failures==0 else 1)
		return
	for cell in m.cells:
		cell.h = .0015*sin(float(cell.id.x)*.7)*cos(float(cell.id.y)*.5)
	var mesh := s.update_gpu_mesh(mat)
	var first := s.gpu_field
	check("cubic snapshot includes rate in RG32F",first.get_image().get_format()==Image.FORMAT_RGF and s.gpu_payload_bytes==2048)
	m.advance(4.0*Model.STEP)
	var volume := m.volume()
	var energy := m.energy()
	var expected_rates := m.height_rates()
	s.update_gpu_mesh(mat)
	var second := s.gpu_field
	check("cubic uses elapsed physical substeps",s.gpu_cubic_blends==1 and mat.get_shader_parameter("compartment_gpu_cubic") and absf(float(mat.get_shader_parameter("compartment_gpu_sample_dt"))-4.0*Model.STEP)<1e-8)
	var aimage := first.get_image()
	var bimage := second.get_image()
	var values := PackedFloat32Array()
	var original := PackedFloat32Array()
	var valid := true
	var nonlinear := false
	for i in range(m.cells.size()):
		var a := aimage.get_pixel(i,0)
		var b := bimage.get_pixel(i,0)
		valid = valid and absf(b.g-expected_rates[i])<1e-8 and absf(b.r-float(m.cells[i].h))<1e-9
		var h := bounded(Vector2(a.r,a.g),Vector2(b.r,b.g),.5,4.0*Model.STEP)
		nonlinear = nonlinear or absf(h-lerpf(a.r,b.r,.5))>1e-8
		values.append(h)
		original.append(float(m.cells[i].h))
	check("uploaded rates match physical divergence",valid)
	check("midpoint differs from linear and preserves solver state",nonlinear and m.energy()==energy and m.volume()==volume)
	s.advance_gpu_temporal(1.0/60.0,mat)
	var world := Node3D.new()
	root.add_child(world)
	var camera := Camera3D.new()
	world.add_child(camera)
	camera.position = Vector3(.35,.8,.5)
	camera.look_at(Vector3.ZERO)
	camera.make_current()
	var light := DirectionalLight3D.new()
	world.add_child(light)
	light.rotation_degrees = Vector3(-55,-30,0)
	var base := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(.6,.6)
	base.mesh = plane
	var ground := StandardMaterial3D.new()
	ground.albedo_color = Color("#42656e")
	base.material_override = ground
	world.add_child(base)
	var node := MeshInstance3D.new()
	node.position.y = .0045
	node.material_override = mat
	node.mesh = mesh
	world.add_child(node)
	var gpu := await capture()
	var ref := Shore.new()
	ref.setup(m)
	for i in range(m.cells.size()):
		m.cells[i].h = values[i]
	mat.set_shader_parameter("compartment_gpu_active",false)
	node.mesh = ref.update_mesh()
	var cpu := await capture()
	var ga := gpu.get_data()
	var ca := cpu.get_data()
	var total := 0.0
	var large := 0
	for i in range(ga.size()):
		var diff := absi(int(ga[i])-int(ca[i]))
		total += diff
		large += int(diff>8)
	print("CUBIC_RENDER_MEAN_ERROR=",total/ga.size()," LARGE_CHANNELS=",large)
	check("rendered cubic midpoint matches CPU reference",total/ga.size()<1.0 and large<ga.size()*.01)
	for i in range(m.cells.size()):
		m.cells[i].h = original[i]
	s.advance_gpu_temporal(1.0/60.0,mat)
	s.update_gpu_mesh(mat)
	check("same physical step uses linear fallback",not mat.get_shader_parameter("compartment_gpu_cubic") and s.gpu_temporal_alpha==0.0)
	s.advance_gpu_temporal(1.0/30.0,mat)
	m.advance(4.0*Model.STEP)
	s.update_gpu_mesh(mat)
	check("valid next sample reuses RG textures",s.gpu_cubic_blends==2 and s.gpu_field.get_image().get_format()==Image.FORMAT_RGF)
	check("previous and current textures remain distinct",s.gpu_field!=s.gpu_temporal_previous and s.gpu_temporal_previous.get_image().get_format()==Image.FORMAT_RGF)
	s.gpu_cubic_enabled = false
	s.advance_gpu_temporal(.001,mat)
	check("disabling cubic cancels active blend",s.gpu_temporal_alpha==1.0 and not mat.get_shader_parameter("compartment_gpu_cubic"))
	s.update_gpu_mesh(mat)
	check("linear mode restores compact RF texture",s.gpu_payload_bytes==1024 and s.gpu_field.get_image().get_format()==Image.FORMAT_RF)
	world.queue_free()
	await process_frame
	print("RIPPLE_CUBIC_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==14 and failures==0 else 1)
