extends Node3D
## Prototype only: separate from campaign inventory and save files.
const Preview = preload("res://assets/3d/mapas/colecao_vila_preview.gd")
const REACH := 1.8
const DOOR_SPEED := 1.5
const CART_SPEED := 1.4
const CART_ACCEL := 2.2
const CART_DRAG := 1.1
const CART_BRAKE := 3.8
const CART_TURN := 1.25
const WHEEL_RADIUS := .065
const LOOT := {"Armario":{"bandagem":2,"kit_medico":1},"Caixa":{"agua":2,"alimento":2,"bandagem":1}}
var preview: Preview
var states: Dictionary = {}
var inventory: Dictionary = {}
var cart: Node3D
var cart_body: StaticBody3D
var cart_player: AnimationPlayer
var wheel_phase := 0.0
var cart_speed := 0.0
var wheel_nodes: Array[Node3D] = []
var wheel_angles: Array[float] = []
var cart_blocked := false
var loot_meshes: Dictionary = {}
var blocked: Dictionary = {}
const LOOT_PREFIXES := {
	"Armario":["Medical_case","Bandage_box","Supply_crate","Crate_band","Crate_label","Base_case","Base_latch"],
	"Caixa":["Bottle_","Medical_carton","Medical_label","Cross_","Food_","Canvas_"]
}

func build(optimized: bool = true) -> bool:
	preview = Preview.new()
	add_child(preview)
	if not preview.build(optimized):
		return false
	for entry in preview.animations:
		var id: String = entry["id"]
		var player: AnimationPlayer = entry["player"]
		player.play(entry["clip"])
		player.pause()
		player.seek(0.0,true)
		if id == "Carrinho":
			cart_player = player
			cart = preview.get_node(id)
			cart_body = cart.get_node("FixedCollision")
			cart_body.collision_mask = 3
			for side in ["L","R"]:
				for axle in ["Back","Front"]:
					var wheel := cart.find_child("Wheel_"+side+"_"+axle,true,false) as Node3D
					if wheel == null:
						return false
					wheel_nodes.append(wheel)
					wheel_angles.append(0.0)
		else:
			states[id] = {"player":player,"pose":entry["pose"],"fraction":0.0,"target":0.0,"claimed":false}
	for id in LOOT:
		var meshes: Array[MeshInstance3D] = []
		for item in preview.get_node(id).find_children("*","MeshInstance3D",true,false):
			var mesh := item as MeshInstance3D
			if optimized:
				if mesh.name.begins_with("Loot_"):
					meshes.append(mesh)
			else:
				# Only root-level contents, never decoration on the moving lid.
				if mesh.get_parent().name != "Root":
					continue
				for prefix in LOOT_PREFIXES[id]:
					if mesh.name.begins_with(prefix):
						meshes.append(mesh)
						break
		if meshes.is_empty():
			push_error("Missing loot geometry: "+id)
			return false
		loot_meshes[id] = meshes
	return states.size() == 3 and cart_body != null

func nearby(id: String, actor: Vector3) -> bool:
	if not preview.has_node(id):
		return false
	var offset: Vector3 = preview.get_node(id).global_position - actor
	offset.y = 0
	return offset.length() <= REACH

func toggle(id: String, actor: Vector3) -> bool:
	if not states.has(id) or not nearby(id,actor):
		return false
	var state: Dictionary = states[id]
	state["target"] = 0.0 if float(state["target"]) > .5 else 1.0
	return true

func collect(id: String, actor: Vector3) -> Dictionary:
	if not LOOT.has(id) or not nearby(id,actor) or not states.has(id):
		return {}
	var state: Dictionary = states[id]
	if float(state["fraction"]) < .999 or float(state["target"]) < .999 or state["claimed"]:
		return {}
	state["claimed"] = true
	for mesh: MeshInstance3D in loot_meshes[id]:
		mesh.hide()
	var contents: Dictionary = LOOT[id].duplicate()
	for item in contents:
		inventory[item] = int(inventory.get(item,0)) + int(contents[item])
	return contents

func _physics_process(delta: float) -> void:
	step_doors(delta)

func step_doors(delta: float) -> void:
	for id in states:
		var state: Dictionary = states[id]
		var previous: float = state["fraction"]
		var goal := move_toward(previous,float(state["target"]),maxf(delta,0.0)*DOOR_SPEED)
		blocked[id] = false
		var player: AnimationPlayer = state["player"]
		# Sample the swept arc in small increments, including long physics ticks.
		while not is_equal_approx(previous,goal):
			var next := move_toward(previous,goal,.01)
			player.seek(float(state["pose"])*next,true)
			if overlaps_actor(id):
				player.seek(float(state["pose"])*previous,true)
				blocked[id] = true
				break
			state["fraction"] = next
			previous = next

func overlaps_actor(id: String) -> bool:
	var space := get_world_3d().direct_space_state
	for entry in preview.moving_colliders:
		if entry["id"] != id:
			continue
		var body: AnimatableBody3D = entry["body"]
		for node in body.get_children():
			var shape := node as CollisionShape3D
			var query := PhysicsShapeQueryParameters3D.new()
			query.shape = shape.shape
			query.transform = shape.global_transform
			query.collision_mask = 2
			query.margin = .015
			if not space.intersect_shape(query,1).is_empty():
				return true
	return false

# Kinematic cart, with deterministic acceleration and rolling resistance.
# Call once per physics tick, including when input is zero.
func push_cart(actor: Vector3, direction: float, delta: float, steer: float = 0.0) -> float:
	var dt := clampf(delta,0.0,.1)
	if dt <= 0.0:
		return 0.0
	var in_reach := nearby("Carrinho",actor)
	var input := clampf(direction,-1.0,1.0) if in_reach else 0.0
	var target := input*CART_SPEED
	var rate := CART_DRAG if is_zero_approx(input) else (CART_BRAKE if cart_speed*input < 0.0 else CART_ACCEL)
	cart_speed = move_toward(cart_speed,target,rate*dt)
	cart_blocked = false
	var yaw := clampf(steer,-1.0,1.0)*CART_TURN*dt*clampf(cart_speed/CART_SPEED,-1.0,1.0) if in_reach else 0.0
	# Turn in small steps; test each oriented box against scenery and actors.
	var accepted_yaw := 0.0
	var steps := maxi(1,ceili(absf(yaw)/.015))
	for i in range(steps):
		var step := yaw/steps
		if absf(step)<.000001:
			break
		var proposed := cart.global_transform.rotated_local(Vector3.UP,step)
		if cart_pose_blocked(proposed):
			cart_blocked = true
			break
		cart.global_transform = proposed
		accepted_yaw += step
	var forward := cart.global_basis.z.normalized()
	var motion := forward*cart_speed*dt
	var hit := KinematicCollision3D.new()
	if not motion.is_zero_approx() and cart_body.test_move(cart_body.global_transform,motion,hit,.001):
		# Keep travel along the intended axis; never apply lateral recovery.
		var travel := clampf(hit.get_travel().dot(forward)*signf(cart_speed),0.0,motion.length())
		motion = forward*travel*signf(cart_speed)
		cart_speed = 0.0
		cart_blocked = true
	cart.global_position += motion
	var distance := motion.dot(forward)
	wheel_phase = fposmod(wheel_phase + distance/(TAU*WHEEL_RADIUS),1.0)
	# Independent axle rotations account for each wheel's lateral offset.
	# This is a rolling approximation, not a caster suspension simulation.
	for i in range(wheel_nodes.size()):
		var wheel := wheel_nodes[i]
		var travel := distance-accepted_yaw*wheel.position.x
		wheel_angles[i] = fposmod(wheel_angles[i]+travel/WHEEL_RADIUS,TAU)
		wheel.rotation.x = wheel_angles[i]
	return distance

func cart_pose_blocked(pose: Transform3D) -> bool:
	var shape := cart_body.get_child(0) as CollisionShape3D
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = shape.shape
	query.transform = pose*cart_body.transform*shape.transform
	query.collision_mask = 3
	query.exclude = [cart_body.get_rid()]
	query.margin = .002
	return not get_world_3d().direct_space_state.intersect_shape(query,1).is_empty()
