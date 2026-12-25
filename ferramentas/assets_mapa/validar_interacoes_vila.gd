extends SceneTree
const Interactions = preload("res://assets/3d/mapas/colecao_vila_interacoes.gd")
var failures := 0
var checks := 0

func _initialize() -> void:
	call_deferred("_run")

func check(label: String, ok: bool) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("PASS " if ok else "FAIL ",label)

func _run() -> void:
	for optimized in [false,true]:
		var demo := Interactions.new()
		root.add_child(demo)
		if not demo.build(optimized):
			quit(1)
			return
		demo.set_physics_process(false)
		await physics_frame
		await physics_frame
		var arm: Vector3 = demo.preview.get_node("Armario").global_position
		var crate: Vector3 = demo.preview.get_node("Caixa").global_position
		var bin: Vector3 = demo.preview.get_node("Contentor").global_position
		var far := Vector3(100,0,100)
		check("distance gate",not demo.toggle("Armario",far))
		check("closed loot",demo.collect("Armario",arm).is_empty())
		check("open request",demo.toggle("Armario",arm))
		demo.step_doors(.3)
		check("mid opening loot blocked",demo.collect("Armario",arm).is_empty())
		demo.step_doors(.5)
		check("far loot blocked",demo.collect("Armario",far).is_empty())
		check("arm loot",demo.collect("Armario",arm).get("bandagem",0)==2)
		check("duplicate blocked",demo.collect("Armario",arm).is_empty())
		check("close request",demo.toggle("Armario",arm))
		demo.step_doors(1)
		check("closed",is_zero_approx(float(demo.states["Armario"]["fraction"])))
		demo.toggle("Armario",arm)
		demo.step_doors(1)
		check("reopen no duplicate",demo.collect("Armario",arm).is_empty())
		demo.toggle("Caixa",crate)
		demo.step_doors(1)
		check("crate loot",demo.collect("Caixa",crate).get("agua",0)==2)
		check("inventory totals",demo.inventory=={"bandagem":3,"kit_medico":1,"agua":2,"alimento":2})
		demo.toggle("Contentor",bin)
		demo.step_doors(1)
		check("empty bin",demo.collect("Contentor",bin).is_empty())
		var start: Vector3 = demo.cart.global_position
		var axis: Vector3 = demo.cart.global_basis.z.normalized()
		check("far cart blocked",is_zero_approx(demo.push_cart(far,1,.1)))
		var moved: float = demo.push_cart(start,1,.1)
		check("cart motion",absf(moved-.022)<.002 and demo.cart.global_position.distance_to(start+axis*.022)<.002)
		check("wheel sync",absf(demo.wheel_phase-fposmod(moved/(TAU*.065),1.0))<.001)
		await physics_frame
		await physics_frame
		var wall := StaticBody3D.new()
		var shape := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = Vector3(1.4,1.5,.1)
		shape.shape = box
		wall.add_child(shape)
		root.add_child(wall)
		wall.global_position = demo.cart.global_position+axis*.50+Vector3.UP*.5
		wall.global_rotation = demo.cart.global_rotation
		await physics_frame
		await physics_frame
		var blocked: float = demo.push_cart(demo.cart.global_position,1,.1)
		check("wall stops cart",demo.cart_blocked and blocked < .044 and blocked >= 0.0)
		wall.queue_free()
		demo.queue_free()
		await process_frame
		await physics_frame
	print("INTERACTION_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==34 else 1)
