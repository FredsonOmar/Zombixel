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
	if "--streaming-only" in OS.get_cmdline_user_args():
		await _streaming_prefetch_checks()
		print("RESULT " + JSON.stringify({"passed": passed, "failed": failed}))
		quit(1 if not failed.is_empty() else 0)
		return
	_terrain_sampling_checks()
	if "--terrain-only" in OS.get_cmdline_user_args():
		print("RESULT " + JSON.stringify({"passed": passed, "failed": failed}))
		quit(1 if not failed.is_empty() else 0)
		return
	await _streaming_prefetch_checks()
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

func _streaming_prefetch_checks() -> void:
	var layout = load("res://codigo/mundo/world_layout.gd").new()
	layout.generate(17321, 1)
	var stream = load("res://codigo/sistema/streamed_environment.gd").new()
	stream.layout = layout
	root.add_child(stream)
	var at := Vector3(120, 0, 64)
	stream.refresh(at, true)
	var target := Vector2i(2, 0)
	check(stream.chunks.size() == 9 and stream._terrain_prefetch.size() == 16 and not stream.chunks.has(target), "prefetch schedules only the extra ring without creating resident nodes")
	check(not stream._terrain_queue.is_empty() and stream._terrain_queue[0] == target, "nearest upcoming chunk has first prefetch priority")
	var slices: int = 0
	var peak_us: int = 0
	while not stream._terrain_queue.is_empty() and slices < 200:
		stream._process(0.0)
		peak_us = maxi(peak_us, stream.terrain_prefetch_last_us)
		slices += 1
	check(stream._terrain_queue.is_empty() and stream.terrain_prefetch_rows == 16 * 9 and stream.chunks.size() == 9, "bounded row slices complete the extra ring without changing physical residency")
	var start: int = Time.get_ticks_usec()
	stream.refresh(Vector3(136, 0, 64))
	var warm_us: int = Time.get_ticks_usec() - start
	var mesh: MeshInstance3D = stream.chunks[target].get_node("Terrain")
	var warm_arrays: Array = mesh.mesh.surface_get_arrays(0)
	check(stream.chunks.size() == 9 and stream.terrain_prefetch_hits == 3, "crossing a chunk boundary consumes the three prepared terrain grids")
	await physics_frame
	await physics_frame
	var p := Vector3(320, 0, 64)
	var ray := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 20, p - Vector3.UP * 20, 1)
	check(not stream.get_world_3d().direct_space_state.intersect_ray(ray).is_empty(), "prefetched terrain has physical collision after crossing")
	stream.refresh(at, true)
	start = Time.get_ticks_usec()
	stream.refresh(Vector3(136, 0, 64))
	var cold_us: int = Time.get_ticks_usec() - start
	mesh = stream.chunks[target].get_node("Terrain")
	check(stream.terrain_prefetch_hits == 0 and mesh.mesh.surface_get_arrays(0) == warm_arrays, "cold synchronous fallback creates identical terrain without waiting for prefetch")
	print("STREAM PREFETCH BENCHMARK slices=%d peak_slice_us=%d warm_cross_us=%d cold_cross_us=%d" % [slices, peak_us, warm_us, cold_us])
	var points: Array[Vector3] = [at, Vector3(136, 0, 64)]
	stream.refresh_many(points)
	var queue: Array = stream._terrain_queue.duplicate()
	var ids: Array = stream.chunks.values().duplicate()
	points.reverse()
	stream.refresh_many(points)
	check(stream._terrain_queue == queue and stream.chunks.values() == ids and stream.focus == points[0], "reordering survivor interests retains queue and resident nodes while updating local focus")
	var old: WeakRef = weakref(stream.chunks[target])
	layout.generate(17321, 2)
	stream.refresh_many(points)
	check(old.get_ref() == null and stream.terrain_prefetch_hits == 0 and stream.terrain_prefetch_rows == 0, "generation change on the same layout invalidates prepared samples and resident nodes")
	var partial_key: Vector2i = stream._terrain_queue[0]
	var partial_rect := Rect2(Vector2(partial_key) * 128, Vector2.ONE * 128)
	stream._sample_terrain_row(stream._terrain_prefetch[partial_key], partial_rect.position)
	var partial: Dictionary = stream._take_terrain_samples(partial_rect)
	var fresh: Dictionary = stream._take_terrain_samples(partial_rect)
	check(partial.vertices == fresh.vertices and partial.colors == fresh.colors and partial.colors.size() == 81 and stream.terrain_prefetch_hits == 1, "partially prepared colored terrain completes with exactly the same samples as cold generation")
	var empty: Array[Vector3] = []
	stream.refresh_many(empty, true)
	check(stream.chunks.is_empty() and stream._terrain_queue.is_empty() and stream._terrain_prefetch.is_empty() and not stream.is_processing(), "empty reset releases resident and speculative terrain work")
	# Exercise the bounded planner with all possible focus slots, without constructing 360 chunks.
	var centers: Dictionary = {}
	var wanted: Dictionary = {}
	points.clear()
	for x in range(-28, 29, 8):
		for z in range(-28, 29, 14):
			var key := Vector2i(x, z)
			centers[key] = true
			points.append(Vector3(x * 128 + 64, 0, z * 128 + 64))
			for dx in range(-1, 2):
				for dz in range(-1, 2):
					wanted[key + Vector2i(dx, dz)] = true
	stream._schedule_terrain_prefetch(points, centers, wanted)
	var valid: bool = true
	for key: Vector2i in stream._terrain_prefetch:
		valid = valid and not wanted.has(key) and layout.bounds.has_point(Vector2(key) * 128 + Vector2.ONE)
	check(valid and stream._terrain_prefetch.size() == stream.TERRAIN_PREFETCH_LIMIT and stream.chunks.is_empty(), "dispersed interests cap speculative work and exclude active and out-of-bounds chunks")
	# Each centered focus has four equally near candidates. Coordinate order breaks ties.
	var nearest: Array[Vector2i] = []
	for center: Vector2i in centers:
		for direction: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			nearest.append(center + direction * 2)
	nearest.sort()
	nearest.resize(stream.TERRAIN_PREFETCH_LIMIT)
	check(stream._terrain_queue == nearest, "dispersed interests select the nearest 32 grids in stable coordinate order")
	points.reverse()
	points.append(Vector3(NAN, 0, 0))
	points.append(Vector3(100000, 0, 0))
	stream._schedule_terrain_prefetch(points, centers, wanted)
	check(stream._terrain_queue == nearest, "invalid or reordered positions leave terrain priorities unchanged")
	stream.free()

## Original triangle interpolation is the reference for all save versions.
func _reference_height(layout: RefCounted, p: Vector2) -> float:
	var base: Vector2 = (p / 16.0).floor() * 16.0
	var t: Vector2 = (p - base) / 16.0
	var a: float = layout._height_sample(base)
	var b: float = layout._height_sample(base + Vector2(16, 0))
	var c: float = layout._height_sample(base + Vector2(0, 16))
	var d: float = layout._height_sample(base + Vector2(16, 16))
	if t.x + t.y <= 1.0:
		return a + (b - a) * t.x + (c - a) * t.y
	return d + (c - d) * (1.0 - t.x) + (b - d) * (1.0 - t.y)

func _terrain_sampling_checks() -> void:
	var layout: RefCounted = load("res://codigo/mundo/world_layout.gd").new()
	for version: int in [1, 2, 3, 4, 5, 6]:
		layout.generate(17321 + version, version)
		var matches: bool = true
		var continuous: bool = true
		for origin: Vector2 in [Vector2(-3072, -2048), Vector2.ZERO, Vector2(2944, 1024), Vector2(3968, 3968)]:
			for x in range(9):
				for z in range(9):
					var p: Vector2 = origin + Vector2(x, z) * 16.0
					for offset: Vector2 in [Vector2.ZERO, Vector2(2.25, 6.5), Vector2(13.75, 9.25)]:
						var q: Vector2 = p + offset
						matches = matches and layout.height_at(q) == _reference_height(layout, q)
					if x == 0 or x == 8:
						continuous = continuous and absf(layout.height_at(p - Vector2(0.01, 0)) - layout.height_at(p + Vector2(0.01, 0))) < 0.02
					if z == 0 or z == 8:
						continuous = continuous and absf(layout.height_at(p - Vector2(0, 0.01)) - layout.height_at(p + Vector2(0, 0.01))) < 0.02
		check(matches, "terrain grid and off-grid heights match original triangles v%d" % version)
		check(continuous, "terrain stays continuous across positive and negative chunk seams v%d" % version)
	var samples: Array[Vector2] = []
	for x in range(65):
		for z in range(65):
			samples.append(Vector2(2048 + x * 16, 1024 + z * 16))
	var start: int = Time.get_ticks_usec()
	var checksum: float = 0.0
	for p: Vector2 in samples:
		checksum += _reference_height(layout, p)
	var reference_us: int = Time.get_ticks_usec() - start
	start = Time.get_ticks_usec()
	var optimized_checksum: float = 0.0
	for p: Vector2 in samples:
		optimized_checksum += layout.height_at(p)
	var sampled_us: int = Time.get_ticks_usec() - start
	check(checksum == optimized_checksum and checksum > 0.0, "terrain streaming sample checksum matches over 4225 vertices")
	print("TERRAIN BENCHMARK vertices=%d reference_us=%d sampled_us=%d" % [samples.size(), reference_us, sampled_us])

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
