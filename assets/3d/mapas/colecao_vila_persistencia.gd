extends RefCounted
## Versioned, demo-only save. Inventory is derived from claimed containers.
const Interactions = preload("res://assets/3d/mapas/colecao_vila_interacoes.gd")
const VERSION := 1
const MAX_BYTES := 16384

static func snapshot(demo: Interactions) -> Dictionary:
	var containers := {}
	for id in demo.states:
		var s: Dictionary = demo.states[id]
		containers[id] = {"fraction":s["fraction"],"target":s["target"],"claimed":s["claimed"]}
	var pos := demo.cart.position
	return {"version":VERSION,"containers":containers,"cart":{
		"x":pos.x,"z":pos.z,"yaw":wrapf(demo.cart.rotation.y,-PI,PI),
		"wheel_angles":Array(demo.wheel_angles),"wheel_phase":demo.wheel_phase}}

static func number(v: Variant, low: float, high: float) -> bool:
	return (v is float or v is int) and is_finite(float(v)) and float(v)>=low and float(v)<=high

static func valid(data: Variant) -> bool:
	if not data is Dictionary or data.get("version") != VERSION:
		return false
	var containers: Variant = data.get("containers")
	var cart: Variant = data.get("cart")
	if not containers is Dictionary or containers.size()!=3 or not cart is Dictionary:
		return false
	for id in ["Armario","Caixa","Contentor"]:
		var s: Variant = containers.get(id)
		if not s is Dictionary or not number(s.get("fraction"),0,1) or not number(s.get("target"),0,1):
			return false
		if float(s["target"]) not in [0.0,1.0] or not s.get("claimed") is bool:
			return false
		if id=="Contentor" and s["claimed"]:
			return false
	if not number(cart.get("x"),-1000,1000) or not number(cart.get("z"),-1000,1000) or not number(cart.get("yaw"),-PI-.000001,PI+.000001):
		return false
	if not number(cart.get("wheel_phase"),0,1):
		return false
	var wheels: Variant = cart.get("wheel_angles")
	if not wheels is Array or wheels.size()!=4:
		return false
	for angle in wheels:
		if not number(angle,0,TAU+.000001):
			return false
	return true

static func apply(demo: Interactions, data: Dictionary) -> void:
	demo.inventory.clear()
	for id in demo.states:
		var state: Dictionary = demo.states[id]
		var saved: Dictionary = data["containers"][id]
		for key in ["fraction","target","claimed"]:
			state[key] = saved[key]
		var player: AnimationPlayer = state["player"]
		player.seek(float(state["pose"])*float(state["fraction"]),true)
		demo.blocked[id] = false
		if demo.loot_meshes.has(id):
			for mesh: MeshInstance3D in demo.loot_meshes[id]:
				mesh.visible = not state["claimed"]
			if state["claimed"]:
				for item in Interactions.LOOT[id]:
					demo.inventory[item] = int(demo.inventory.get(item,0))+int(Interactions.LOOT[id][item])
	var saved_cart: Dictionary = data["cart"]
	demo.cart.position = Vector3(saved_cart["x"],0,saved_cart["z"])
	demo.cart.rotation.y = saved_cart["yaw"]
	demo.cart_speed = 0.0 # No unexpected rolling after load.
	demo.cart_blocked = false
	demo.wheel_phase = saved_cart["wheel_phase"]
	for i in range(4):
		demo.wheel_angles[i] = saved_cart["wheel_angles"][i]
		demo.wheel_nodes[i].rotation.x = demo.wheel_angles[i]

static func restore(demo: Interactions, data: Variant) -> Error:
	if not valid(data):
		return ERR_INVALID_DATA
	var old := snapshot(demo)
	var old_speed := demo.cart_speed
	apply(demo,data)
	# Reject destination poses overlapping the current actor or scenery.
	var occupied := demo.cart_pose_blocked(demo.cart.global_transform)
	for id in demo.states:
		occupied = occupied or demo.overlaps_actor(id)
	if occupied:
		apply(demo,old)
		demo.cart_speed = old_speed
		return ERR_BUSY
	return OK

static func save_file(demo: Interactions, path: String) -> Error:
	var data := snapshot(demo)
	if not valid(data):
		return ERR_INVALID_DATA
	var absolute := ProjectSettings.globalize_path(path)
	var err := DirAccess.make_dir_recursive_absolute(absolute.get_base_dir())
	if err != OK:
		return err
	var temp := absolute+".tmp"
	var file := FileAccess.open(temp,FileAccess.WRITE)
	if file == null:
		return FileAccess.get_open_error()
	file.store_string(JSON.stringify(data,"  ",true,true))
	file.flush()
	err = file.get_error()
	file.close()
	if err != OK:
		DirAccess.remove_absolute(temp)
		return err
	# Rename over existing file only after the complete temporary write.
	err = DirAccess.rename_absolute(temp,absolute)
	if err != OK:
		DirAccess.remove_absolute(temp)
	return err

static func load_file(demo: Interactions, path: String) -> Error:
	var file := FileAccess.open(path,FileAccess.READ)
	if file == null:
		return FileAccess.get_open_error()
	if file.get_length()>MAX_BYTES:
		file.close()
		return ERR_INVALID_DATA
	var parser := JSON.new()
	var err := parser.parse(file.get_as_text())
	file.close()
	if err != OK:
		return ERR_PARSE_ERROR
	return restore(demo,parser.data)
