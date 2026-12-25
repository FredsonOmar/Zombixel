extends SceneTree
const Interactions = preload("res://assets/3d/mapas/colecao_vila_interacoes.gd")
var checks := 0
var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func check(label: String, ok: bool) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("PASS " if ok else "FAIL ",label)

func obstacle(pos: Vector3, size: Vector3, layer: int) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.collision_layer = layer
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	body.add_child(shape)
	root.add_child(body)
	body.global_position = pos
	return body

func _run() -> void:
	for optimized in [false,true]:
		var demo := Interactions.new()
		root.add_child(demo)
		if not demo.build(optimized):
			quit(1)
			return
		demo.set_physics_process(false)
		demo.cart.global_position = Vector3(20,0,20)
		demo.cart.rotation.y = 0.0
		await physics_frame
		await physics_frame
		check("four pivots",demo.wheel_nodes.size()==4)
		demo.push_cart(demo.cart.global_position,1,.1)
		check("progressive acceleration",absf(demo.cart_speed-.22)<.001)
		for i in range(9):
			demo.push_cart(demo.cart.global_position,1,.1)
			await physics_frame
		check("speed capped",absf(demo.cart_speed-1.4)<.001)
		var before := demo.cart.global_position
		var coast: float = demo.push_cart(demo.cart.global_position,0,.1)
		check("coasting",coast>0 and demo.cart.global_position.distance_to(before)>.01 and absf(demo.cart_speed-1.29)<.001)
		for i in range(15):
			demo.push_cart(demo.cart.global_position,0,.1)
			await physics_frame
		check("friction stops",is_zero_approx(demo.cart_speed))
		var backwards: float = demo.push_cart(demo.cart.global_position,-1,.1)
		check("reverse",backwards<0 and demo.cart_speed<0)
		var old_speed: float = demo.cart_speed
		demo.push_cart(demo.cart.global_position,1,.05)
		check("braking before reverse",demo.cart_speed>old_speed and demo.cart_speed<0)
		demo.cart_speed = 1.4
		var yaw: float = demo.cart.rotation.y
		var previous: Array[float] = demo.wheel_angles.duplicate()
		var distance: float = demo.push_cart(demo.cart.global_position,1,.1,1)
		var turn: float = demo.cart.rotation.y-yaw
		check("steering",turn>.1 and distance>.1)
		var left: float = fposmod(demo.wheel_angles[0]-previous[0],TAU)
		var right: float = fposmod(demo.wheel_angles[2]-previous[2],TAU)
		check("differential rolling",left>right and absf((left-right)-turn*.49/.065)<.001)
		check("actual wheel orientation",absf(angle_difference(demo.wheel_nodes[0].rotation.x,demo.wheel_angles[0]))<.001)
		# An obstacle at the new yaw's front corner, outside the original box.
		demo.cart.global_position = Vector3(20,0,20)
		demo.cart.rotation.y = 0.0
		demo.cart_speed = 1.4
		await physics_frame
		await physics_frame
		var wall := obstacle(Vector3(20.31,.5,20.39),Vector3(.02,1,.02),1)
		await physics_frame
		await physics_frame
		demo.push_cart(demo.cart.global_position,1,.1,1)
		check("turn obstacle limits yaw",demo.cart_blocked and absf(demo.cart.rotation.y)<.125)
		wall.queue_free()
		await process_frame
		demo.cart.global_position = Vector3(20,0,20)
		demo.cart.rotation.y = 0.0
		demo.cart_speed = 1.4
		await physics_frame
		await physics_frame
		var actor := obstacle(Vector3(20,.5,20.54),Vector3(.35,1,.20),2)
		await physics_frame
		await physics_frame
		var stop: float = demo.push_cart(demo.cart.global_position,1,.1)
		check("actor stops motion",demo.cart_blocked and stop<.14 and stop>=0 and is_zero_approx(demo.cart_speed))
		actor.queue_free()
		demo.queue_free()
		await process_frame
		await physics_frame
	print("CART_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==24 else 1)
