extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func check(value: bool, message: String) -> void:
	print(("PASS " if value else "FAIL ") + message)
	(passed if value else failed).append(message)

func _run() -> void:
	RenderingServer.render_loop_enabled = false
	create_timer(90).timeout.connect(func(): push_error("PROCEDURAL REFINEMENT TIMEOUT"); quit(1))
	var layout = load("res://codigo/mundo/world_layout.gd").new()
	layout.generate(17321)
	var offsets: Dictionary = {}
	for building: Dictionary in layout.buildings:
		if str(building.id).begins_with("b_"):
			var p: Vector2 = Vector2(building.position.x, building.position.z) - layout.city.position
			offsets[Vector2(fposmod(p.x, 128.0), fposmod(p.y, 128.0))] = true
	check(offsets.size() > 12, "new campaigns vary parcel setbacks instead of repeating four exact positions")
	var twin = load("res://codigo/mundo/world_layout.gd").new()
	twin.generate(17321)
	check(var_to_str(layout.to_dict()) == var_to_str(twin.to_dict()), "refined geometry and loot replay exactly from the same seed")
	var access: bool = true
	for building: Dictionary in layout.buildings:
		if layout.city.has_point(Vector2(building.position.x, building.position.z)):
			continue
		var entrance: Vector2 = Vector2(building.entrance.x, building.entrance.z)
		var found: bool = false
		for path: Dictionary in layout.paths:
			found = found or (path.get("building", "") == building.id and path.a.distance_to(entrance) < 0.01)
		access = access and found
	check(access, "every peripheral supply building has a generated access path starting at its real door")
	_persistence_checks()
	_parcel_checks()
	_network_geometry_checks()
	await _physical_checks()
	print("RESULT " + JSON.stringify({"passed": passed, "failed": failed}))
	quit(1 if not failed.is_empty() else 0)

func _persistence_checks() -> void:
	var model: GDScript = load("res://codigo/sistema/campaign_state.gd")
	for version: int in [1, 2, 3, 4, 5, 6]:
		var campaign = model.new()
		campaign.setup(17321, version)
		campaign.add_player("survivor")
		var document: Dictionary = campaign.to_dict()
		var restored = model.new()
		var parser := JSON.new()
		parser.parse(JSON.stringify(document, "", true, true))
		check(restored.apply_dict(parser.data) == OK and restored.layout.generation_version == version and var_to_str(restored.layout.to_dict()) == var_to_str(campaign.layout.to_dict()), "JSON campaign reload preserves exact world generation v%d" % version)
		var before: String = var_to_str(restored.to_dict())
		for invalid: Variant in [0, 7, 1.5, true, "2"]:
			var malformed: Dictionary = document.duplicate(true)
			malformed.layout["generation_version"] = invalid
			check(restored.apply_dict(malformed) == ERR_INVALID_DATA and var_to_str(restored.to_dict()) == before, "invalid generation is rejected atomically v%d value %s" % [version, str(invalid)])

func _parcel_checks() -> void:
	var layout = load("res://codigo/mundo/world_layout.gd").new()
	var legacy = load("res://codigo/mundo/world_layout.gd").new()
	for seed_id: int in [1, 7, 812, 17321, 20261024]:
		layout.generate(seed_id)
		legacy.generate(seed_id, 1)
		var clearance: bool = true
		var loot_matches: bool = layout.containers.size() == legacy.containers.size()
		var room_matches: bool = true
		for building: Dictionary in layout.buildings:
			if str(building.id).begins_with("b_"):
				var p: Vector2 = Vector2(building.position.x, building.position.z)
				clearance = clearance and layout._parcel_clear(Rect2(p - building.size * 0.5, building.size), str(building.id))
			for room: Dictionary in building.rooms:
				var id: String = str(building.id) + "_" + str(room.id)
				if layout.containers.has(id):
					room_matches = room_matches and layout.containers[id].position == layout.room_position(building, room)
		for id: String in layout.containers:
			loot_matches = loot_matches and layout.containers[id].contents == legacy.containers[id].contents and layout.containers[id].interval == legacy.containers[id].interval
		check(clearance, "refined parcels preserve road alley and neighbour clearances seed %d" % seed_id)
		check(room_matches and loot_matches, "moved rooms retain their actual loot positions and unchanged supply rolls seed %d" % seed_id)
		var trail_clear: bool = true
		for path: Dictionary in layout.paths:
			if not path.has("building"):
				continue
			var steps: int = maxi(1, ceili(path.a.distance_to(path.b) / 2.0))
			for i in range(steps + 1):
				trail_clear = trail_clear and layout.passable(path.a.lerp(path.b, float(i) / steps))
		check(trail_clear, "supply access remains passable after deterministic vegetation placement seed %d" % seed_id)

func _physical_checks() -> void:
	var layout = load("res://codigo/mundo/world_layout.gd").new()
	layout.generate(17321)
	var stream = load("res://codigo/sistema/streamed_environment.gd").new()
	stream.layout = layout
	root.add_child(stream)
	var body := CharacterBody3D.new()
	body.floor_snap_length = 0.4
	var collider := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.3
	capsule.height = 1.7
	collider.shape = capsule
	collider.position.y = 0.85
	body.add_child(collider)
	root.add_child(body)
	for id: String in ["maintenance_shed", "field_farmhouse"]:
		var access: Array[Dictionary] = []
		for path: Dictionary in layout.paths:
			if path.get("building", "") == id:
				access.append(path)
		var valid: bool = not access.is_empty()
		if valid:
			var end: Vector2 = access.back().b
			body.position = Vector3(end.x, 0.1, end.y)
			body.velocity = Vector3.ZERO
			stream.refresh(body.position, true)
			await physics_frame
			await physics_frame
			for i in range(access.size() - 1, -1, -1):
				var p: Vector2 = access[i].a
				valid = valid and await _walk_to(body, stream, Vector3(p.x, 0, p.y))
			var door: Vector2 = access.front().a
			valid = valid and await _walk_to(body, stream, Vector3(door.x, 0, door.y - 4.0))
		check(valid, "real capsule follows generated trail from road through supply entrance " + id)
	var moved: Dictionary = layout.buildings[0]
	var entrance: Vector3 = moved.entrance
	body.position = entrance + Vector3(0, 0.1, 6)
	body.velocity = Vector3.ZERO
	stream.refresh(body.position, true)
	await physics_frame
	await physics_frame
	check(await _walk_to(body, stream, entrance + Vector3(0, 0, -4)), "moved parcel collision and real doorway stay aligned with the room plan")
	body.free()
	stream.free()
	layout.generate(7)
	layout.generate(17321)
	var replay = load("res://codigo/mundo/world_layout.gd").new()
	replay.generate(17321)
	check(var_to_str(layout.to_dict()) == var_to_str(replay.to_dict()), "regeneration clears previous trails chunks and vegetation without accumulating geometry")

func _network_geometry_checks() -> void:
	var layout = load("res://codigo/mundo/world_layout.gd").new()
	layout.generate(17)
	var exact: bool = true
	for point: Vector2 in layout.roads:
		exact = exact and point == point.snapped(Vector2.ONE * layout.CHUNK)
	check(exact, "street intersections share exact grid nodes instead of submillimetre duplicates with long detours")
	var unique: bool = true
	var connected: bool = true
	for seed_id in range(1, 21):
		layout.generate(seed_id)
		var segments: Dictionary = {}
		for path: Dictionary in layout.paths:
			if path.get("type", "") != "alley":
				continue
			var key: String = str(path.a) + ":" + str(path.b)
			unique = unique and not segments.has(key)
			segments[key] = true
			for end: Vector2 in [path.a, path.b]:
				var street: bool = false
				for road: Dictionary in layout.road_segments:
					street = street or end.distance_to(Geometry2D.get_closest_point_to_segment(end, road.a, road.b)) < 0.01
				connected = connected and street
	check(unique, "alley generation removes coincident duplicate strips")
	check(connected, "urban cut-through alleys actually connect streets at both ends")

func _walk_to(body: CharacterBody3D, stream: Node3D, target: Vector3) -> bool:
	var budget: int = ceili(body.position.distance_to(target) * 60.0 / 8.0) + 180
	for i in range(budget):
		await physics_frame
		stream.refresh(body.position)
		var delta: Vector3 = target - body.position
		delta.y = 0
		if delta.length() < 0.18 and absf(body.position.y - target.y) < 0.25:
			body.velocity = Vector3.ZERO
			return true
		var desired: Vector3 = delta.normalized() * minf(8.0, delta.length() * 8.0)
		body.velocity.x = desired.x
		body.velocity.z = desired.z
		body.velocity.y -= 18.0 / 60.0
		body.move_and_slide()
	print("REFINED WALK BLOCKED feet=%s target=%s" % [body.position, target])
	return false
