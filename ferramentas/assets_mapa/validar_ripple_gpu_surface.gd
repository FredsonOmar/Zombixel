extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Smooth = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_smooth.gd")
const Shore = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_shore.gd")
const Interference = preload("res://assets/3d/mapas/colecao_vila_ripple_interference.gd")
var checks := 0
var failures := 0
var gate := 1.0

func depth(p: Vector2) -> float:
	return 0.0 if p.x>.4 and p.y>.4 else .025+.02*p.x

func opening(a: Vector2,b: Vector2) -> float:
	return gate if a.x<.28 and b.x>=.28 else 1.0

func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)

func compare(s: Smooth,reference: Smooth) -> bool:
	var arr := reference.update_mesh().surface_get_arrays(0)
	var flat := s.gpu_mesh.surface_get_arrays(0)
	var field := s.gpu_field.get_image()
	var stencil: Image = s.gpu_cell_stencil_texture.get_image() if s.gpu_cell_field_enabled else (s.gpu_stencil_texture.get_image() if s.gpu_gradients_enabled else null)
	var height_error := 0.0
	var normal_error := 0.0
	var footprint_ok := true
	for i in range(flat[Mesh.ARRAY_VERTEX].size()):
		var v: Vector3 = flat[Mesh.ARRAY_VERTEX][i]
		var target: Vector3 = arr[Mesh.ARRAY_VERTEX][i]
		var value := Color()
		if s.gpu_cell_field_enabled:
			var id := roundi(flat[Mesh.ARRAY_TEX_UV2][i].x)
			var terms := roundi(stencil.get_pixel(0,id).r)
			value = Color(0,0,0,1)
			for j in range(1,terms+1):
				var term := stencil.get_pixel(j,id)
				var cell := roundi(term.r)
				var h := field.get_pixel(cell%256,cell/256).r
				value.r += h*term.g
				value.g += h*term.b
				value.b += h*term.a
		elif s.gpu_gradients_enabled:
			var id := roundi(flat[Mesh.ARRAY_TEX_UV2][i].x)
			value = field.get_pixel(id%256,id/256)
			value.g = 0.0
			value.b = 0.0
			var terms := roundi(stencil.get_pixel(0,id).r)
			for j in range(1,terms+1):
				var term := stencil.get_pixel(j,id)
				var neighbor := roundi(term.r)
				var h := field.get_pixel(neighbor%256,neighbor/256).r
				value.g += h*term.g
				value.b += h*term.b
		else:
			value = field.get_pixel(i%256,i/256)
		height_error = maxf(height_error,absf(value.r-target.y))
		normal_error = maxf(normal_error,Vector3(-value.g,1,-value.b).normalized().distance_to(arr[Mesh.ARRAY_NORMAL][i]))
		footprint_ok = footprint_ok and v.y==0.0 and v.x==target.x and v.z==target.z
	print("HEIGHT_ERROR=",height_error," NORMAL_ERROR=",normal_error)
	return footprint_ok and height_error<.0000001 and normal_error<.00015 and flat[Mesh.ARRAY_INDEX]==arr[Mesh.ARRAY_INDEX] and flat[Mesh.ARRAY_TEX_UV]==arr[Mesh.ARRAY_TEX_UV]

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var m := Model.new()
	m.build(Rect2(0,0,.6,.6),Vector2i(15,15),depth,opening)
	m.impact(Vector2i(6,7),.002)
	var material := Interference.make_material([])
	material.set_shader_parameter("compartment_active",true)
	var graphical := DisplayServer.get_name()!="headless"
	var compact := OS.get_cmdline_user_args().has("compact")
	var cells := OS.get_cmdline_user_args().has("cells")
	if not graphical:
		var s := Shore.new()
		s.setup(m)
		check("headless selects CPU fallback",s.update_gpu_mesh(material)==null and s.update_mesh()!=null)
		print("RIPPLE_GPU_SURFACE_CHECKS=",checks," FAILURES=",failures)
		quit(failures)
		return
	for shore in [false,true]:
		var s: Smooth = Shore.new() if shore else Smooth.new()
		var reference: Smooth = Shore.new() if shore else Smooth.new()
		s.gpu_gradients_enabled = compact
		s.gpu_cell_field_enabled = cells
		s.setup(m)
		reference.setup(m)
		var mesh := s.update_gpu_mesh(material)
		var texture := s.gpu_field
		var stencil_texture := s.gpu_cell_stencil_texture if cells else s.gpu_stencil_texture
		check("cell field contains original cell heights only "+str(shore),not cells or (s.gpu_payload_bytes==1024 and texture.get_image().get_format()==Image.FORMAT_RF and stencil_texture!=null))
		check("compact field has correct scalar format and bounded payload "+str(shore),not compact or (texture.get_image().get_format()==Image.FORMAT_RF and s.gpu_payload_bytes<=4096 and stencil_texture!=null))
		check("static geometry and field match CPU "+str(shore),mesh!=null and compare(s,reference))
		m.advance(.025)
		check("animated field matches CPU and reuses resources "+str(shore),s.update_gpu_mesh(material)==mesh and s.gpu_field==texture and (s.gpu_cell_stencil_texture if cells else s.gpu_stencil_texture)==stencil_texture and s.gpu_geometry_builds==1 and compare(s,reference))
		gate = .25
		m.refresh_faces(depth,opening)
		s.refresh_topology(m)
		reference.refresh_topology(m)
		check("fractional aperture does not rebuild GPU mesh "+str(shore),s.update_gpu_mesh(material)==mesh and s.gpu_geometry_builds==1)
		gate = 0.0
		m.refresh_faces(depth,opening)
		s.refresh_topology(m)
		reference.refresh_topology(m)
		check("closed wall field and shoreline UV match CPU "+str(shore),s.update_gpu_mesh(material)==mesh and s.gpu_geometry_builds==2 and compare(s,reference))
		gate = 1.0
		m.refresh_faces(depth,opening)
		s.refresh_topology(m)
		reference.refresh_topology(m)
		check("reopened wall field matches CPU "+str(shore),s.update_gpu_mesh(material)==mesh and compare(s,reference))
		if shore:
			for cell in m.cells:
				cell.h = .0015*sin(float(cell.id.x)*.7)*cos(float(cell.id.y)*.5)
			s.update_gpu_mesh(material)
			material.set_shader_parameter("compartment_shore_active",true)
			var instance := MeshInstance3D.new()
			instance.mesh = mesh
			instance.material_override = material
			root.add_child(instance)
			var camera := Camera3D.new()
			camera.position = Vector3(.5,.8,.6)
			root.add_child(camera)
			camera.look_at(Vector3.ZERO)
			camera.make_current()
			var light := DirectionalLight3D.new()
			light.rotation_degrees = Vector3(-45,-30,0)
			root.add_child(light)
			await process_frame
			await RenderingServer.frame_post_draw
			var gpu_image := root.get_texture().get_image()
			material.set_shader_parameter("compartment_gpu_active",false)
			instance.mesh = reference.update_mesh()
			await process_frame
			await RenderingServer.frame_post_draw
			var cpu_image := root.get_texture().get_image()
			var gpu_data := gpu_image.get_data()
			var cpu_data := cpu_image.get_data()
			var difference := 0.0
			var large := 0
			for i in range(gpu_data.size()):
				var delta := absi(int(gpu_data[i])-int(cpu_data[i]))
				difference += delta
				large += int(delta>8)
			var mean := difference/float(gpu_data.size())
			print("RENDER_MEAN_BYTE_ERROR=",mean," LARGE_CHANNELS=",large," / ",gpu_data.size())
			check("actual shared shader renders equivalent CPU and GPU image",mean<1.0 and large<float(gpu_data.size())*.01)
			var args := OS.get_cmdline_user_args()
			if args.size()>=1:
				var tag := "v119" if cells else ("v118" if compact else "v117")
				check("render evidence saved",gpu_image.save_png(args[0].path_join("ripple_gpu_surface_"+tag+".png"))==OK and cpu_image.save_png(args[0].path_join("ripple_cpu_surface_"+tag+".png"))==OK)
			instance.queue_free()
			camera.queue_free()
			light.queue_free()
	var timings := {"cpu":[],"gpu":[],"compact":[],"cells":[]}
	var payloads := {}
	for mode in ["cpu","gpu","compact","cells","cells","compact","gpu","cpu"]:
		for trial in range(5):
			var s := Shore.new()
			s.gpu_gradients_enabled = mode=="compact"
			s.gpu_cell_field_enabled = mode=="cells"
			s.setup(m)
			if mode!="cpu":
				s.update_gpu_mesh(material)
			else:
				s.update_mesh()
			var elapsed := 0
			for i in range(30):
				for cell in m.cells:
					cell.h = .001*sin(float(i)*.2+float(cell.id.x)*.4)*cos(float(cell.id.y)*.3)
				var start := Time.get_ticks_usec()
				if mode!="cpu":
					s.update_gpu_mesh(material)
				else:
					s.update_mesh()
				elapsed += Time.get_ticks_usec()-start
			timings[mode].append(float(elapsed)/30.0)
			payloads[mode] = s.gpu_payload_bytes
	for mode in ["cpu","gpu","compact","cells"]:
		var values: Array = timings[mode]
		values.sort()
		print("FIELD_MODE=",mode," MEDIAN_US=",(values[4]+values[5])*.5," SAMPLES=",values.size()," PAYLOAD_BYTES=",payloads[mode])
	print("RIPPLE_GPU_SURFACE_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(16 if OS.get_cmdline_user_args().size()>=1 else 15) else 1)
