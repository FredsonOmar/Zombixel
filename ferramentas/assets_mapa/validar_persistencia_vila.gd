extends SceneTree
const Interactions = preload("res://assets/3d/mapas/colecao_vila_interacoes.gd")
const Save = preload("res://assets/3d/mapas/colecao_vila_persistencia.gd")
var checks := 0
var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func check(label: String, ok: bool) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("PASS " if ok else "FAIL ",label)

func spawn(optimized: bool) -> Interactions:
	var demo := Interactions.new()
	root.add_child(demo)
	if not demo.build(optimized):
		return null
	demo.set_physics_process(false)
	return demo

func _run() -> void:
	var path := "user://test_vila_"+str(Time.get_ticks_usec())+".json"
	for optimized in [false,true]:
		var demo := spawn(optimized)
		if demo == null:
			quit(1)
			return
		await physics_frame
		await physics_frame
		var arm: Vector3 = demo.preview.get_node("Armario").global_position
		demo.toggle("Armario",arm)
		demo.step_doors(1)
		demo.collect("Armario",arm)
		demo.toggle("Caixa",demo.preview.get_node("Caixa").global_position)
		demo.step_doors(.3)
		demo.cart.global_position = Vector3(4,0,1)
		demo.cart.rotation.y = .6
		demo.cart_speed = .7
		demo.push_cart(demo.cart.global_position,1,.1,.5)
		await physics_frame
		var snapshot := Save.snapshot(demo)
		check("write initial",Save.save_file(demo,path)==OK)
		check("overwrite save",Save.save_file(demo,path)==OK)
		demo.queue_free()
		await process_frame
		await physics_frame
		demo = spawn(not optimized)
		if demo == null:
			quit(1)
			return
		await physics_frame
		await physics_frame
		check("load fresh cross-variant",Save.load_file(demo,path)==OK)
		var after := Save.snapshot(demo)
		check("cart transform",absf(after.cart.x-snapshot.cart.x)<.0001 and absf(after.cart.z-snapshot.cart.z)<.0001 and absf(after.cart.yaw-snapshot.cart.yaw)<.0001)
		var wheels_ok := true
		for i in range(4):
			wheels_ok = wheels_ok and absf(demo.wheel_angles[i]-float(snapshot.cart.wheel_angles[i]))<.0001
		check("wheel angles",wheels_ok)
		check("safe speed reset",is_zero_approx(demo.cart_speed))
		check("open and partial door restored",is_equal_approx(float(after.containers.Armario.fraction),1.0) and absf(after.containers.Caixa.fraction-.45)<.001 and after.containers.Caixa.target==1.0)
		check("inventory reconstructed",demo.inventory=={"bandagem":2,"kit_medico":1})
		var hidden := true
		for mesh: MeshInstance3D in demo.loot_meshes["Armario"]:
			hidden = hidden and not mesh.visible
		check("loot hidden",hidden)
		check("no duplicate",demo.collect("Armario",demo.preview.get_node("Armario").global_position).is_empty())
		demo.step_doors(1)
		check("pending movement resumed",is_equal_approx(float(demo.states["Caixa"]["fraction"]),1.0))
		var before_invalid := Save.snapshot(demo)
		var bad := before_invalid.duplicate(true)
		bad.version = 999
		check("unknown version rejected",Save.restore(demo,bad)==ERR_INVALID_DATA)
		bad = before_invalid.duplicate(true)
		bad.cart.wheel_angles = [0,0]
		check("bad wheel count rejected",Save.restore(demo,bad)==ERR_INVALID_DATA)
		bad = before_invalid.duplicate(true)
		bad.containers.Armario.fraction = 2.0
		check("bad door fraction rejected",Save.restore(demo,bad)==ERR_INVALID_DATA)
		bad = before_invalid.duplicate(true)
		bad.containers.Contentor.claimed = true
		check("invalid claim rejected",Save.restore(demo,bad)==ERR_INVALID_DATA)
		bad = before_invalid.duplicate(true)
		bad.cart.x = NAN
		check("nonfinite rejected",Save.restore(demo,bad)==ERR_INVALID_DATA)
		bad = before_invalid.duplicate(true)
		bad.cart.x = 0
		bad.cart.z = -2.8
		check("occupied cart pose rejected",Save.restore(demo,bad)==ERR_BUSY)
		check("rejected loads unchanged",Save.snapshot(demo)==before_invalid)
		var file := FileAccess.open(path,FileAccess.WRITE)
		file.store_string("{broken")
		file.close()
		check("corrupt JSON rejected",Save.load_file(demo,path)==ERR_PARSE_ERROR)
		check("corruption unchanged",Save.snapshot(demo)==before_invalid)
		demo.queue_free()
		await process_frame
		await physics_frame
	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
	print("SAVE_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==40 else 1)
