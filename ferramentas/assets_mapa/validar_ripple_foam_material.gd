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
func _run() -> void:
	var m := Model.new()
	var area := Rect2(0,0,.16,.16)
	var dims := Vector2i(4,4)
	var wet := func(_p):return .04
	m.build(area,dims,wet)
	var origin := area.get_center()
	var material := Wave.make_material([])
	material.set_shader_parameter("compartment_active",true)
	check("resting material has no foam",Visual.update(material,m,origin)==0)
	m.foam_enabled = true
	m.impact(Vector2i(1,1),.002)
	var before := m.energy()
	var field := Visual.prepare(m,origin)
	check("impact publishes local bounded foam patch",field.count==1 and field.patches[0].z<.02 and field.patches[0].w>0.0)
	var next := Model.new()
	next.build(area,dims,wet,func(a: Vector2,b: Vector2):return not (a.x<.08 and b.x>=.08))
	check("gate transfer retains passive tracer",Transfer.transfer(m,next) and next.foam.mass==m.foam.mass and next.foam.total==m.foam.total)
	check("material publication never changes physical energy",Visual.update(material,m,origin)==1 and m.energy()==before)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var world := Node3D.new()
		root.add_child(world)
		var camera := Camera3D.new()
		world.add_child(camera)
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = .22
		camera.position = Vector3(.15,.24,.15)
		camera.look_at(Vector3.ZERO)
		camera.make_current()
		var light := DirectionalLight3D.new()
		world.add_child(light)
		light.rotation_degrees = Vector3(-50,-35,0)
		light.light_energy = 2.0
		var base := MeshInstance3D.new()
		var plane := PlaneMesh.new()
		plane.size = area.size
		base.mesh = plane
		var base_mat := StandardMaterial3D.new()
		base_mat.albedo_color = Color("#42656e")
		base.material_override = base_mat
		world.add_child(base)
		var smooth := Smooth.new()
		smooth.setup(m)
		var node := MeshInstance3D.new()
		node.mesh = smooth.update_mesh()
		node.material_override = material
		node.position.y = .0045
		world.add_child(node)
		for i in range(8):
			await process_frame
		await RenderingServer.frame_post_draw
		var active := root.get_texture().get_image()
		check("foam shader rendered",active.save_png(args[0].path_join("ripple_foam_v94.png"))==OK)
		Visual.clear(material)
		for i in range(8):
			await process_frame
		await RenderingServer.frame_post_draw
		var inactive := root.get_texture().get_image()
		active.resize(320,240,Image.INTERPOLATE_BILINEAR)
		inactive.resize(320,240,Image.INTERPOLATE_BILINEAR)
		var changed := 0
		for x in range(320):
			for y in range(240):
				if absf(active.get_pixel(x,y).r-inactive.get_pixel(x,y).r)>.004:
					changed += 1
		check("foam changes visible pixels",changed>10)
		print("RIPPLE_FOAM_PIXELS=",changed)
		world.queue_free()
		await process_frame
	Visual.clear(material)
	check("clear disables foam",material.get_shader_parameter("foam_count")==0)
	print("RIPPLE_FOAM_MATERIAL_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(7 if args.size()==1 else 5) else 1)
