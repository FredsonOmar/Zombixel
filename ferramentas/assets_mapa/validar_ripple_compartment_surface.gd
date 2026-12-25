extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Surface = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_surface.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	call_deferred("_run")
func _run() -> void:
	var model := Model.new()
	var area := Rect2(0,0,.24,.24)
	var wet := func(p: Vector2):return .04 if p.x<.12 or p.y<.12 else 0.0
	model.build(area,Vector2i(6,6),wet,func(p: Vector2,q: Vector2):return not (p.x<.08 and q.x>=.08))
	var surface := Surface.new()
	check("wet topology reconstructed",surface.setup(model) and model.cells.size()==27)
	model.impact(Vector2i(0,1),.002)
	for i in range(8):
		model.advance(Model.STEP)
	var mesh := surface.update_mesh()
	var arrays := mesh.surface_get_arrays(0)
	var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var ids: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	check("one quad per wet cell only",verts.size()==108 and ids.size()==162)
	var dry := true
	var blocked := true
	var finite := true
	var peak := 0.0
	for i in range(model.cells.size()):
		var cell: Dictionary = model.cells[i]
		for j in range(4):
			var v := verts[4*i+j]
			var p := Vector2(v.x,v.z)+area.get_center()
			dry = dry and not (p.x>.12001 and p.y>.12001)
			if cell.id.x>=2:
				blocked = blocked and absf(v.y)<.00000001
			finite = finite and v.is_finite() and normals[4*i+j].is_finite() and absf(normals[4*i+j].length()-1.0)<.00001
			peak = maxf(peak,absf(v.y))
	check("no geometry extends across dry quadrant",dry)
	check("closed partition prevents visual height leakage",blocked and peak>.00001)
	check("all normals finite and normalized",finite)
	var shared := absf(surface.corner(Vector2i(0,1),Vector2i(1,1))-surface.corner(Vector2i(1,1),Vector2i(-1,1)))
	check("connected interior shares corner height",shared<.00000001)
	var junction := Model.new()
	junction.build(Rect2(0,0,.08,.08),Vector2i(2,2),func(p: Vector2):return .04 if p.x<.04 or p.y<.04 else 0.0)
	junction.cells[junction.indices[Vector2i(0,0)]].h = .001
	junction.cells[junction.indices[Vector2i(1,0)]].h = -.0003
	junction.cells[junction.indices[Vector2i(0,1)]].h = -.0007
	var join_surface := Surface.new()
	join_surface.setup(junction)
	var h0 := join_surface.corner(Vector2i(0,0),Vector2i(1,1))
	var h1 := join_surface.corner(Vector2i(1,0),Vector2i(-1,1))
	var h2 := join_surface.corner(Vector2i(0,1),Vector2i(1,-1))
	check("asymmetric junction shares one exact corner height",h0==h1 and h1==h2 and absf(h0)<.000000001)
	var samples := model.samples
	var energy := model.energy()
	check("same mesh resource reused",surface.update_mesh()==mesh and mesh.get_surface_count()==1)
	check("reconstruction never changes water state or queries",model.samples==samples and model.energy()==energy)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var world := Node3D.new()
		root.add_child(world)
		var node := MeshInstance3D.new()
		node.mesh = mesh
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color("#527d89")
		mat.roughness = .12
		mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		node.material_override = mat
		world.add_child(node)
		var cam := Camera3D.new()
		world.add_child(cam)
		cam.projection = Camera3D.PROJECTION_ORTHOGONAL
		cam.size = .38
		cam.position = Vector3(.25,.42,.22)
		cam.look_at(Vector3.ZERO)
		cam.make_current()
		var sun := DirectionalLight3D.new()
		world.add_child(sun)
		sun.rotation_degrees = Vector3(-50,-35,0)
		sun.light_energy = 2.0
		for i in range(6):
			await process_frame
		await RenderingServer.frame_post_draw
		check("topology aware surface rendered",root.get_texture().get_image().save_png(args[0].path_join("ripple_compartment_surface_v87.png"))==OK)
		world.queue_free()
		await process_frame
	print("RIPPLE_COMPARTMENT_SURFACE_CHECKS=",checks," FAILURES=",failures," peak_height=",peak)
	quit(0 if checks==(10 if args.size()==1 else 9) and failures==0 else 1)
