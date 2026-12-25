extends SceneTree
const R = preload("res://assets/3d/mapas/colecao_vila_ripple_resonance.gd")
const State = preload("res://assets/3d/mapas/colecao_vila_ripple_resonance_state.gd")
const Adapter = preload("res://assets/3d/mapas/colecao_vila_ripple_resonance_material.gd")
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
	var state := State.new()
	var material := Wave.make_material([])
	check("uncertified state cannot enable shader",not Adapter.update(material,state,Vector2.ZERO) and material.get_shader_parameter("resonance_active")==false)
	state.reset(R.prepare(Vector2.ZERO,Vector2.RIGHT,.32,.20,.03,"concrete","concrete",func(_p):return true))
	state.impact(Vector2(.05,0),.02)
	state.advance(.20)
	check("certified modal amplitudes bound to shader",Adapter.update(material,state,Vector2(.16,0)) and material.get_shader_parameter("resonance_active")==true and Vector3(material.get_shader_parameter("resonance_amplitudes")).is_equal_approx(state.amplitudes()))
	check("local origin and axis mapped correctly",Vector4(material.get_shader_parameter("resonance_frame")).is_equal_approx(Vector4(-.16,0,1,0)))
	check("shader uses analytic slopes and support",material.shader.code.contains("slope += axis*rx*fade+tangent*rh*dy"))
	var before := state.amplitudes()
	state.impact(Vector2(.23,0),.01)
	state.advance(.15)
	Adapter.update(material,state,Vector2(.16,0))
	check("successive impacts update same material",not state.amplitudes().is_equal_approx(before) and Vector3(material.get_shader_parameter("resonance_amplitudes")).is_equal_approx(state.amplitudes()))
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var world := Node3D.new()
		root.add_child(world)
		var camera := Camera3D.new()
		world.add_child(camera)
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = .45
		camera.position = Vector3(.35,.5,.35)
		camera.look_at(Vector3.ZERO)
		camera.make_current()
		var sun := DirectionalLight3D.new()
		world.add_child(sun)
		sun.rotation_degrees = Vector3(-50,-35,0)
		sun.light_energy = 2.0
		var plane := PlaneMesh.new()
		plane.size = Vector2(.32,.20)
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
		check("modal composite rendered",root.get_texture().get_image().save_png(args[0].path_join("ripple_resonance_v83.png"))==OK)
		world.queue_free()
		await process_frame
	Adapter.clear(material)
	check("clear removes modal contribution",material.get_shader_parameter("resonance_active")==false and material.get_shader_parameter("resonance_amplitudes")==Vector3.ZERO)
	print("RIPPLE_RESONANCE_MATERIAL_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(7 if args.size()==1 else 6) else 1)
