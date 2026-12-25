extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Shore = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_shore.gd")
const Wave = preload("res://assets/3d/mapas/colecao_vila_ripple_interference.gd")
var checks := 0
var failures := 0
var gate := 1.0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func opening(a: Vector2,b: Vector2) -> float:
	return gate if a.x<.28 and b.x>=.28 else 1.0
func _initialize() -> void:
	call_deferred("_run")
func field(m: Model,phase: float) -> PackedFloat32Array:
	var values := PackedFloat32Array()
	for cell in m.cells:
		cell.h = .0015*sin(float(cell.id.x)*.7+phase)*cos(float(cell.id.y)*.5)
		values.append(cell.h)
	return values
func capture() -> Image:
	for i in range(4):
		await process_frame
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()
func _run() -> void:
	var m := Model.new()
	var depth := func(p: Vector2):return 0.0 if p.x>.4 and p.y>.4 else .025+.02*p.x
	m.build(Rect2(0,0,.6,.6),Vector2i(15,15),depth,opening)
	var s := Shore.new()
	s.gpu_cell_field_enabled = true
	s.gpu_temporal_enabled = true
	s.gpu_temporal_period = 1.0/30.0
	s.setup(m)
	var mat := Wave.make_material([])
	mat.set_shader_parameter("compartment_active",true)
	mat.set_shader_parameter("compartment_shore_active",true)
	if DisplayServer.get_name()=="headless":
		check("headless does not allocate temporal textures",s.update_gpu_mesh(mat)==null and s.gpu_temporal_previous==null)
		print("RIPPLE_TEMPORAL_CHECKS=",checks," FAILURES=",failures)
		quit(failures)
		return
	var a := field(m,0.0)
	var mesh := s.update_gpu_mesh(mat)
	var first := s.gpu_field
	check("first sample snaps without previous texture",mesh!=null and not mat.get_shader_parameter("compartment_gpu_temporal") and s.gpu_temporal_alpha==1.0)
	var b := field(m,1.4)
	var energy := m.energy()
	s.update_gpu_mesh(mat)
	var second := s.gpu_field
	check("second publication begins at previous snapshot",s.gpu_temporal_previous==first and second!=first and s.gpu_temporal_alpha==0.0 and mat.get_shader_parameter("compartment_gpu_temporal"))
	var before := s.gpu_uploads
	s.advance_gpu_temporal(1.0/60.0,mat)
	check("half-period blend updates uniform only",is_equal_approx(s.gpu_temporal_alpha,.5) and s.gpu_uploads==before and m.energy()==energy and s.gpu_payload_bytes==1024)
	var old := first.get_image()
	var now := second.get_image()
	var valid := true
	for i in range(m.cells.size()):
		valid = valid and old.get_pixel(i,0).r==a[i] and now.get_pixel(i,0).r==b[i]
	check("two textures contain independent physical snapshots",valid)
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
		m.cells[i].h = lerpf(a[i],b[i],.5)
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
	print("MIDPOINT_RENDER_MEAN_ERROR=",total/ga.size()," LARGE_CHANNELS=",large)
	check("rendered midpoint agrees with CPU midpoint",total/ga.size()<1.0 and large<ga.size()*.01)
	for i in range(m.cells.size()):
		m.cells[i].h = b[i]
	node.mesh = mesh
	mat.set_shader_parameter("compartment_gpu_active",true)
	s.advance_gpu_temporal(1.0/60.0,mat)
	check("target reached exactly without another upload",s.gpu_temporal_alpha==1.0 and not mat.get_shader_parameter("compartment_gpu_temporal") and s.gpu_uploads==before)
	field(m,2.1)
	s.update_gpu_mesh(mat)
	check("alternating textures reused",s.gpu_field==first and s.gpu_temporal_previous==second and s.gpu_temporal_alpha==0.0)
	field(m,2.8)
	s.update_gpu_mesh(mat)
	check("interrupted blend safely snaps",s.gpu_temporal_alpha==1.0 and not mat.get_shader_parameter("compartment_gpu_temporal"))
	field(m,3.1)
	s.update_gpu_mesh(mat)
	s.advance_gpu_temporal(-1.0,mat)
	s.advance_gpu_temporal(NAN,mat)
	check("invalid time does not advance blend",s.gpu_temporal_alpha==0.0)
	gate = 0.0
	m.refresh_faces(depth,opening)
	s.refresh_topology(m)
	s.update_gpu_mesh(mat)
	check("changed topology cannot blend incompatible states",s.gpu_temporal_alpha==1.0 and not mat.get_shader_parameter("compartment_gpu_temporal") and s.gpu_geometry_builds==2)
	field(m,3.4)
	s.update_gpu_mesh(mat)
	s.gpu_temporal_enabled = false
	s.advance_gpu_temporal(.001,mat)
	check("disabling immediately restores target",s.gpu_temporal_alpha==1.0 and not mat.get_shader_parameter("compartment_gpu_temporal"))
	s.gpu_temporal_enabled = true
	s.update_gpu_mesh(mat)
	check("reenabling starts with a new baseline",s.gpu_temporal_alpha==1.0)
	s.gpu_cell_field_enabled = false
	s.gpu_gradients_enabled = true
	s.update_gpu_mesh(mat)
	check("other GPU modes disable temporal sampling",not mat.get_shader_parameter("compartment_gpu_temporal"))
	world.queue_free()
	await process_frame
	print("RIPPLE_TEMPORAL_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==13 and failures==0 else 1)
