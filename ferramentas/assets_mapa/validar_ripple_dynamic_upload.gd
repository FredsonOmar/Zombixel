extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Smooth = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_smooth.gd")
const Shore = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_shore.gd")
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
func compare(a: ArrayMesh,b: ArrayMesh) -> bool:
	var aa := a.surface_get_arrays(0)
	var bb := b.surface_get_arrays(0)
	var err := 0.0
	var tangent_err := 0.0
	for i in range(aa[Mesh.ARRAY_NORMAL].size()):
		err = maxf(err,aa[Mesh.ARRAY_NORMAL][i].distance_to(bb[Mesh.ARRAY_NORMAL][i]))
	for i in range(aa[Mesh.ARRAY_TANGENT].size()):
		tangent_err = maxf(tangent_err,absf(aa[Mesh.ARRAY_TANGENT][i]-bb[Mesh.ARRAY_TANGENT][i]))
	print("NORMAL_ERROR=",err," TANGENT_ERROR=",tangent_err)
	return aa[Mesh.ARRAY_VERTEX]==bb[Mesh.ARRAY_VERTEX] and aa[Mesh.ARRAY_INDEX]==bb[Mesh.ARRAY_INDEX] and aa[Mesh.ARRAY_TEX_UV]==bb[Mesh.ARRAY_TEX_UV] and err<.00015 and tangent_err<.00015
func _initialize() -> void:
	call_deferred("_run")
func _run() -> void:
	var m := Model.new()
	m.build(Rect2(0,0,.6,.6),Vector2i(15,15),depth,opening)
	m.impact(Vector2i(6,7),.002)
	var graphical := DisplayServer.get_name()!="headless"
	for shore in [false,true]:
		var a: Smooth = Shore.new() if shore else Smooth.new()
		var b: Smooth = Shore.new() if shore else Smooth.new()
		a.dynamic_upload_enabled = true
		a.setup(m)
		b.setup(m)
		var resource := a.update_mesh()
		b.update_mesh()
		m.advance(.025)
		a.update_mesh()
		b.update_mesh()
		check("positions normals tangents and attributes match native rebuild "+str(shore),compare(a.mesh,b.mesh))
		check("correct upload path selected "+str(shore),a.dynamic_uploads==1 and a.surface_rebuilds==1 if graphical else a.dynamic_uploads==0 and a.surface_rebuilds==2)
		check("resource reused "+str(shore),a.mesh==resource)
		gate = 0.0
		m.refresh_faces(depth,opening)
		a.refresh_topology(m)
		b.refresh_topology(m)
		a.update_mesh(.01)
		b.update_mesh(.01)
		check("closed gate mesh and UV match rebuild "+str(shore),compare(a.mesh,b.mesh))
		check("UV changes uploaded only where needed "+str(shore),a.attribute_uploads==(1 if shore and graphical else 0))
		check("culling bounds cover displaced positions "+str(shore),not graphical or a.mesh.custom_aabb.has_point(Vector3(0,.02,0)))
		gate = 1.0
		m.refresh_faces(depth,opening)
		a.refresh_topology(m)
		b.refresh_topology(m)
		a.update_mesh()
		b.update_mesh()
		check("reopening matches native rebuild "+str(shore),compare(a.mesh,b.mesh))
		a.dynamic_upload_enabled = false
		a.update_mesh()
		check("native fallback selectable "+str(shore),a.surface_rebuilds==(2 if graphical else 5))
		if graphical and shore:
			var instance := MeshInstance3D.new()
			instance.mesh = resource
			root.add_child(instance)
			var camera := Camera3D.new()
			camera.position = Vector3(.5,.8,.6)
			root.add_child(camera)
			camera.look_at(Vector3.ZERO)
			camera.make_current()
			var light := DirectionalLight3D.new()
			light.rotation_degrees = Vector3(-45,-30,0)
			root.add_child(light)
			a.dynamic_upload_enabled = true
			a.update_mesh()
			m.impact(Vector2i(6,7),.001)
			m.advance(.025)
			a.update_mesh()
			await process_frame
			await RenderingServer.frame_post_draw
			var args := OS.get_cmdline_user_args()
			if args.size()==1:
				check("directly updated mesh rendered",root.get_texture().get_image().save_png(args[0].path_join("ripple_dynamic_upload_v116.png"))==OK)
			instance.queue_free()
			camera.queue_free()
			light.queue_free()
	if graphical:
		var timings := {"native":[],"dynamic":[]}
		for mode in ["native","dynamic","dynamic","native"]:
			for trial in range(5):
				var s := Shore.new()
				s.dynamic_upload_enabled = mode=="dynamic"
				s.setup(m)
				s.update_mesh()
				var elapsed := 0
				for i in range(30):
					for cell in m.cells:
						cell.h = .001*sin(float(i)*.2+float(cell.id.x)*.4)*cos(float(cell.id.y)*.3)
					var start := Time.get_ticks_usec()
					s.update_mesh()
					elapsed += Time.get_ticks_usec()-start
				timings[mode].append(float(elapsed)/30.0)
		for mode in ["native","dynamic"]:
			var values: Array = timings[mode]
			values.sort()
			print("UPLOAD_MODE=",mode," MEDIAN_US=",(values[4]+values[5])*.5)
	print("RIPPLE_DYNAMIC_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(17 if graphical and OS.get_cmdline_user_args().size()==1 else 16) else 1)
