extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Shore = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_shore.gd")
const Wave = preload("res://assets/3d/mapas/colecao_vila_ripple_interference.gd")
var checks := 0
var failures := 0
var gate := 0.0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func depth(p: Vector2) -> float:
	return 0.0 if p.x>.4 and p.y>.4 else .025+.02*p.x
func opening(a: Vector2,b: Vector2) -> float:
	return gate if a.x<.28 and b.x>=.28 else 1.0
func cubic(a: float,b: float,p: float,q: float,t: float) -> float:
	return lerpf(lerpf(lerpf(a,p,t),lerpf(p,q,t),t),lerpf(lerpf(p,q,t),lerpf(q,b,t),t),t)
func _initialize() -> void:
	call_deferred("_run")
func capture() -> Image:
	for i in range(4):
		await process_frame
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()
func integral(mesh: ArrayMesh,split: float) -> Vector2:
	var arrays := mesh.surface_get_arrays(0)
	var v: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var ids: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var sum := Vector2.ZERO
	for j in range(0,ids.size(),3):
		var a := v[ids[j]]
		var b := v[ids[j+1]]
		var c := v[ids[j+2]]
		var vol := absf((b-a).cross(c-a).y)*(a.y+b.y+c.y)/6.0
		if (a.x+b.x+c.x)/3.0<split:
			sum.x += vol
		else:
			sum.y += vol
	return sum
func _run() -> void:
	var m := Model.new()
	m.build(Rect2(0,0,.6,.6),Vector2i(15,15),depth,opening)
	var s := Shore.new()
	s.setup(m)
	s.gpu_cell_field_enabled = true
	s.gpu_temporal_enabled = true
	s.gpu_cubic_enabled = true
	s.gpu_conservative_enabled = true
	var mat := Wave.make_material([])
	mat.set_shader_parameter("compartment_active",true)
	mat.set_shader_parameter("compartment_shore_active",true)
	var prev := PackedFloat32Array([0,.03,0,0, .001,-.02,0,0, -.001,.01,0,0, .002,-.02,0,0, -.002,.1,0,0])
	var curr := PackedFloat32Array([.001,.02,0,0, .002,.01,0,0, -.003,-.03,0,0, .001,-.01,0,0, -.001,.01,0,0])
	var weights := PackedFloat64Array([.5,.8,1.0,.3,.7])
	var components := [PackedInt32Array([0,1,2]),PackedInt32Array([3,4])]
	var controls := s.conservative_controls(prev,curr,.03,weights,components)
	var bounded := true
	var conserved := true
	var nonlinear := false
	for k in range(33):
		var t := float(k)/32.0
		for comp in components:
			var error := 0.0
			var weighted := 0.0
			for i in comp:
				var a := float(prev[4*i])
				var b := float(curr[4*i])
				var h := cubic(a,b,controls[2*i],controls[2*i+1],t)
				var d := h-lerpf(a,b,t)
				error += d
				weighted += d*weights[i]
				bounded = bounded and h>=minf(a,b)-1e-9 and h<=maxf(a,b)+1e-9
				nonlinear = nonlinear or absf(d)>1e-8
			conserved = conserved and absf(error)<1e-9 and absf(weighted)<1e-9
	check("independent components preserve both integrals",conserved)
	check("controls stay within endpoints and retain nonlinearity",bounded and nonlinear)
	if DisplayServer.get_name()=="headless":
		check("headless selects CPU fallback",s.update_gpu_mesh(mat)==null)
		print("RIPPLE_CONSERVATIVE_CHECKS=",checks," FAILURES=",failures)
		quit(0 if checks==3 and failures==0 else 1)
		return
	for cell in m.cells:
		cell.h = .0015*sin(float(cell.id.x)*.7)*cos(float(cell.id.y)*.5)
	var ref := Shore.new()
	ref.setup(m)
	var vol_a := integral(ref.update_mesh(),-.02)
	var mesh := s.update_gpu_mesh(mat)
	var first := s.gpu_field
	check("closed gate produces two separate components",s._gpu_components.size()==2)
	m.advance(4.0*Model.STEP)
	var vol_b := integral(ref.update_mesh(),-.02)
	var physical := m.volume()
	var energy := m.energy()
	s.update_gpu_mesh(mat)
	check("conservative mode uses RGBA control payload",s.gpu_conservative_blends==1 and s.gpu_payload_bytes==4096 and mat.get_shader_parameter("compartment_gpu_conservative"))
	var old := first.get_image()
	var now := s.gpu_field.get_image()
	var original := PackedFloat32Array()
	for cell in m.cells:
		original.append(cell.h)
	var max_error := 0.0
	var max_mesh_error := 0.0
	var monotone := true
	var mid := PackedFloat32Array()
	mid.resize(m.cells.size())
	for k in range(33):
		var t := float(k)/32.0
		for comp in s._gpu_components:
			var sum := 0.0
			var weighted := 0.0
			for i in comp:
				var a := old.get_pixel(i,0)
				var b := now.get_pixel(i,0)
				var h := cubic(a.r,b.r,b.b,b.a,t)
				var diff := h-lerpf(a.r,b.r,t)
				sum += diff
				weighted += diff*s._gpu_volume_weights[i]
				monotone = monotone and h>=minf(a.r,b.r)-1e-9 and h<=maxf(a.r,b.r)+1e-9
				if k==16:
					mid[i] = h
			max_error = maxf(max_error,absf(sum)*m.spacing.x*m.spacing.y)
			max_mesh_error = maxf(max_mesh_error,absf(weighted)*m.spacing.x*m.spacing.y)
	print("MAX_CELL_VOLUME_ERROR=",max_error," MAX_MESH_VOLUME_ERROR=",max_mesh_error)
	check("all 33 samples preserve each component and stay bounded",monotone and max_error<1e-10 and max_mesh_error<1e-10 and m.volume()==physical and m.energy()==energy)
	for i in range(m.cells.size()):
		m.cells[i].h = mid[i]
	var midpoint_mesh := ref.update_mesh()
	var actual := integral(midpoint_mesh,-.02)
	var expected := (vol_a+vol_b)*.5
	print("TRIANGLE_INTEGRAL_ERROR=",actual.distance_to(expected))
	check("native triangle integral matches endpoint volume interpolation",actual.distance_to(expected)<1e-9)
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
	var node := MeshInstance3D.new()
	node.position.y = .0045
	node.material_override = mat
	node.mesh = mesh
	world.add_child(node)
	s.advance_gpu_temporal(1.0/60.0,mat)
	var gpu := await capture()
	mat.set_shader_parameter("compartment_gpu_active",false)
	node.mesh = midpoint_mesh
	var cpu := await capture()
	var ga := gpu.get_data()
	var ca := cpu.get_data()
	var total := 0.0
	var large := 0
	for i in range(ga.size()):
		var d := absi(int(ga[i])-int(ca[i]))
		total += d
		large += int(d>8)
	print("CONSERVATIVE_RENDER_MEAN_ERROR=",total/ga.size()," LARGE_CHANNELS=",large)
	check("GPU midpoint matches CPU rendered reference",total/ga.size()<1.0 and large<ga.size()*.01)
	for i in range(m.cells.size()):
		m.cells[i].h = original[i]
	gate = 1.0
	m.refresh_faces(depth,opening)
	s.refresh_topology(m)
	s.update_gpu_mesh(mat)
	check("opening gate rebuilds components and resets interpolation",s._gpu_components.size()==1 and not mat.get_shader_parameter("compartment_gpu_conservative") and s.gpu_temporal_alpha==1.0)
	s.gpu_conservative_enabled = false
	s.update_gpu_mesh(mat)
	check("original cubic mode restores RG format",s.gpu_payload_bytes==2048 and not mat.get_shader_parameter("compartment_gpu_conservative"))
	world.queue_free()
	await process_frame
	print("RIPPLE_CONSERVATIVE_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==9 and failures==0 else 1)
