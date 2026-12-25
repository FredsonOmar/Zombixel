extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Surface = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_smooth.gd")
const Wave = preload("res://assets/3d/mapas/colecao_vila_ripple_interference.gd")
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
	var area := Rect2(0,0,.48,.48)
	var wet := func(p: Vector2):return .06 if p.x<.24 or p.y<.24 else 0.0
	model.build(area,Vector2i(12,12),wet,func(p: Vector2,q: Vector2):return not (p.x<.12 and q.x>=.12))
	var surface := Surface.new()
	check("cache built for irregular wet topology",surface.setup(model) and surface.corner_groups.size()==432)
	model.impact(Vector2i(1,4),.002)
	for i in range(12):
		model.advance(Model.STEP)
	var mesh := surface.update_mesh()
	var arrays := mesh.surface_get_arrays(0)
	var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var seam := 0.0
	var count := 0
	var height_error := 0.0
	var blocked := true
	var blocked_height := 0.0
	var blocked_normal := 0.0
	var peak := 0.0
	var dry := true
	for group in surface.groups:
		var first: int = group.vertices[0]
		for index in group.vertices:
			seam = maxf(seam,normals[first].distance_to(normals[index]))
			height_error = maxf(height_error,absf(verts[first].y-verts[index].y))
			count += int(index!=first)
	for i in range(model.cells.size()):
		var cell: Dictionary = model.cells[i]
		for j in range(4):
			var v := verts[4*i+j]
			var n := normals[4*i+j]
			var p := Vector2(v.x,v.z)+area.get_center()
			dry = dry and not (p.x>.24001 and p.y>.24001)
			peak = maxf(peak,absf(v.y))
			if cell.id.x>=3:
				blocked_height = maxf(blocked_height,absf(v.y))
				blocked_normal = maxf(blocked_normal,n.distance_to(Vector3.UP))
				blocked = blocked and absf(v.y)<1e-9 and n.distance_to(Vector3.UP)<.0001
	check("all connected corner heights and normals agree exactly",count>200 and seam==0.0 and height_error==0.0)
	check("closed faces never borrow height or normal from excited region",blocked and peak>.00001)
	check("no vertices in dry quadrant",dry)
	var samples := model.samples
	var cached := surface.corner_groups.duplicate()
	model.advance(Model.STEP)
	var energy := model.energy()
	check("animation reuses topology and mesh resource",surface.update_mesh()==mesh and surface.corner_groups==cached)
	check("no additional terrain queries or simulation writes",model.samples==samples and model.energy()==energy)
	var base := Wave.make_material([])
	check("ordinary ripple shader leaves geometry contribution disabled",base.get_shader_parameter("compartment_active")!=true and base.shader.code.contains("uniform bool compartment_active = false"))
	base.set_shader_parameter("compartment_active",true)
	check("shared shader receives signed geometry field",base.get_shader_parameter("compartment_active")==true and base.shader.code.contains("float h = compartment_field.x"))
	print("RIPPLE_SMOOTH_V79 vertices=",verts.size()," corner_groups=",surface.groups.size()," shared_corners=",count," normal_seam=",seam," height_seam=",height_error," peak=",peak," blocked_height=",blocked_height," blocked_normal=",blocked_normal)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var world := Node3D.new()
		root.add_child(world)
		var env := WorldEnvironment.new()
		env.environment = Environment.new()
		env.environment.background_mode = Environment.BG_COLOR
		env.environment.background_color = Color("#242725")
		env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		env.environment.ambient_light_color = Color("#d3e7eb")
		env.environment.ambient_light_energy = .5
		world.add_child(env)
		var camera := Camera3D.new()
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = .75
		world.add_child(camera)
		camera.position = Vector3(.65,.9,.55)
		camera.look_at(Vector3.ZERO)
		camera.make_current()
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees = Vector3(-40,-35,0)
		sun.light_energy = 2.0
		world.add_child(sun)
		var water := MeshInstance3D.new()
		var flat := Surface.new()
		var flat_model := Model.new()
		flat_model.build(area,Vector2i(12,12),wet)
		flat.setup(flat_model)
		water.mesh = flat.update_mesh(-.015)
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color("#42656e")
		mat.roughness = .18
		mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		water.material_override = mat
		world.add_child(water)
		var layer := MeshInstance3D.new()
		layer.mesh = mesh
		layer.material_override = base
		world.add_child(layer)
		for i in range(6):
			await process_frame
		await RenderingServer.frame_post_draw
		var active := root.get_texture().get_image()
		check("irregular surface rendered in shared ripple shader",active.save_png(args[0].path_join("cart_spill_compartment_smooth_v79.png"))==OK)
		base.set_shader_parameter("compartment_active",false)
		for i in range(6):
			await process_frame
		await RenderingServer.frame_post_draw
		var inactive := root.get_texture().get_image()
		active.resize(256,144,Image.INTERPOLATE_BILINEAR)
		inactive.resize(256,144,Image.INTERPOLATE_BILINEAR)
		var changed := 0
		for x in range(256):
			for y in range(144):
				if absf(active.get_pixel(x,y).r-inactive.get_pixel(x,y).r)>.005:
					changed+=1
		check("signed geometry field visibly changes water shading",changed>20)
		print("RIPPLE_SMOOTH_PIXELS changed=",changed)
		world.queue_free()
		await process_frame
	print("RIPPLE_SMOOTH_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==(10 if args.size()==1 else 8) and failures==0 else 1)
