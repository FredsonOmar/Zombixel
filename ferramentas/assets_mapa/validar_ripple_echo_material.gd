extends SceneTree
const Echo = preload("res://assets/3d/mapas/colecao_vila_ripple_echo_field.gd")
const Adapter = preload("res://assets/3d/mapas/colecao_vila_ripple_echo_material.gd")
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
	var walls := [{"a":Vector2(0,-.3),"b":Vector2(0,.3),"material":"concrete"},{"a":Vector2(.16,-.3),"b":Vector2(.16,.3),"material":"concrete"}]
	var field := Echo.new()
	var adapter := Adapter.new()
	var material := Wave.make_material([])
	field.begin(Vector2(.06,0),Rect2(.02,-.1,.12,.2),Vector2i(7,11),walls,func(p: Vector2):return p.x>=-.00001 and p.x<=.16001)
	check("incomplete cache cannot enable shader",not adapter.update(material,field,Vector2(.08,0),.30) and material.get_shader_parameter("echo_active")==false)
	while not field.complete:
		field.advance()
	check("complete cache binds signed field",adapter.update(material,field,Vector2(.08,0),.30) and material.get_shader_parameter("echo_active")==true)
	check("world bounds transformed to composite coordinates",Vector4(material.get_shader_parameter("echo_bounds")).is_equal_approx(Vector4(-.06,-.1,.12,.2)))
	var original := adapter.texture
	check("animation reuses texture",adapter.update(material,field,Vector2(.08,0),.32) and adapter.texture==original and adapter.uploads==2)
	check("texture dimensions and float data format correct",original.get_size()==Vector2(7,11) and original.get_format()==Image.FORMAT_RGBAF)
	check("shader derives slope from same signed heights",material.shader.code.contains("texelFetch(echo_field") and material.shader.code.contains("slope += es"))
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		adapter.update(material,field,Vector2(.08,0),.30)
		var world := Node3D.new()
		root.add_child(world)
		var camera := Camera3D.new()
		world.add_child(camera)
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = .26
		camera.position = Vector3(.18,.4,.2)
		camera.look_at(Vector3.ZERO)
		camera.make_current()
		var sun := DirectionalLight3D.new()
		world.add_child(sun)
		sun.rotation_degrees = Vector3(-50,-35,0)
		sun.light_energy = 2.0
		var plane := PlaneMesh.new()
		plane.size = Vector2(.12,.2)
		var water := MeshInstance3D.new()
		water.mesh = plane
		var base := StandardMaterial3D.new()
		base.albedo_color = Color("#365c69")
		water.material_override = base
		world.add_child(water)
		var layer := MeshInstance3D.new()
		layer.mesh = plane
		layer.material_override = material
		layer.position.y = .004
		world.add_child(layer)
		for i in range(5):
			await process_frame
		await RenderingServer.frame_post_draw
		var image := root.get_texture().get_image()
		check("echo composite rendered",image.save_png(args[0].path_join("ripple_echo_v80.png"))==OK)
		world.queue_free()
		await process_frame
	adapter.clear(material)
	check("clear disables optional contribution",material.get_shader_parameter("echo_active")==false)
	print("RIPPLE_ECHO_MATERIAL_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(8 if args.size()==1 else 7) else 1)
