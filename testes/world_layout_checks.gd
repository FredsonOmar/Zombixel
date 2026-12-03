extends SceneTree

var passed: int = 0
var failed: int = 0
var passed_names: Array[String] = []
var failed_names: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func check(value: bool, message: String) -> void:
	print(("PASS " if value else "FAIL ") + message)
	if value:
		passed += 1
		passed_names.append(message)
	else:
		failed += 1
		failed_names.append(message)

func finish() -> void:
	print("RESULT " + JSON.stringify({"passed": passed_names, "failed": failed_names}))
	quit(1 if failed else 0)

func _run() -> void:
	# Physics runs unthrottled; the graphical fixture explicitly draws a real viewport.
	RenderingServer.render_loop_enabled = false
	create_timer(70).timeout.connect(func(): push_error("WORLD LAYOUT TIMEOUT"); quit(1))
	if not ResourceLoader.exists("res://codigo/mundo/world_layout.gd"):
		check(false, "reproducible 8192m campaign layout generator exists")
		finish()
		return
	var layout: RefCounted = load("res://codigo/mundo/world_layout.gd").new()
	layout.generate(17321)
	var twin: RefCounted = load("res://codigo/mundo/world_layout.gd").new()
	twin.generate(17321)
	check(layout.SIZE == 8192.0 and layout.bounds.size == Vector2(8192, 8192), "world remains fixed at 8192 metres")
	check(var_to_str(layout.to_dict()) == var_to_str(twin.to_dict()), "same seed reproduces complete layout and initial loot")
	twin.generate(17322)
	check(var_to_str(layout.to_dict()) != var_to_str(twin.to_dict()), "different seed changes layout and loot")
	var fresh: RefCounted = load("res://codigo/mundo/world_layout.gd").new()
	fresh.generate(0)
	twin.generate(fresh.seed_value)
	check(fresh.seed_value > 0 and var_to_str(fresh.to_dict()) == var_to_str(twin.to_dict()), "automatically selected seeds are recorded and can replay their full campaign")
	var guaranteed: Array[String] = []
	for region: Dictionary in layout.regions:
		guaranteed.append(str(region.type))
	check(guaranteed.has("forest") and guaranteed.has("field") and guaranteed.has("hospital") and guaranteed.has("residential") and guaranteed.has("commercial"), "all five essential biomes and districts are guaranteed")
	check(layout.returns.size() == 8 and layout.returns[0].distance_to(layout.hospital.position) > 3500, "eight roadside returns and a genuinely distant hospital")
	check(layout.hospital.floors >= 2 and layout.hospital.stairs.size() >= 1, "authored hospital has several wards and connected floors")
	check(layout.has_method("route_exists") and layout.has_method("passable") and layout.has_method("valid_base"), "real navigation and base suitability queries exist")
	if not layout.has_method("route_exists"):
		finish()
		return
	var start: Vector2 = Vector2(layout.returns[0].x, layout.returns[0].z)
	var destination: Vector2 = Vector2(layout.hospital.position.x, layout.hospital.position.z)
	check(layout.route_exists(start, destination), "hospital interior is reachable from the initial roadside return")
	check(not layout.route_exists(start, Vector2(9000, 9000)), "navigation rejects destinations beyond world bounds")
	check(layout.passable(destination), "accessible interior is not rejected as a solid building footprint")
	check(not layout.valid_base(destination) and not layout.valid_base(Vector2.ZERO), "bases cannot occupy buildings or roads")
	check(layout.valid_base(start + Vector2(0, 30)), "a clear roadside field is a valid base location")
	_data_checks(layout)
	_optional_checks(layout)
	await _stream_checks(layout)
	finish()

func _data_checks(layout: RefCounted) -> void:
	var complete: bool = layout.has_method("building_at") and layout.has_method("refill_contents")
	check(complete, "authored collision plans and deterministic repeated district loot API exist")
	if not complete:
		return
	var all_guarantees: bool = true
	var return_valid: bool = true
	var walls_valid: bool = true
	var crossing_valid: bool = true
	var rooms_reachable: bool = true
	var cure_wings: Dictionary = {}
	var optional: Dictionary = {}
	for seed_id: int in [1, 2, 3, 7, 11, 13, 14, 15, 16, 17, 18, 17321]:
		layout.generate(seed_id)
		var types: Array = []
		for region: Dictionary in layout.regions:
			types.append(region.type)
			optional[region.type] = true
		for required: String in ["forest", "field", "hospital", "residential", "commercial"]:
			all_guarantees = all_guarantees and types.has(required)
		var seen: Dictionary = {}
		for point: Vector3 in layout.returns:
			var p: Vector2 = Vector2(point.x, point.z)
			return_valid = return_valid and not seen.has(p) and not layout.city.has_point(p) and layout.passable(p)
			seen[p] = true
			var near_road: bool = false
			for road: Dictionary in layout.road_segments:
				near_road = near_road or p.distance_to(Geometry2D.get_closest_point_to_segment(p, road.a, road.b)) <= 30.0
			return_valid = return_valid and near_road
		cure_wings[layout.hospital.cure_room] = true
		var hp: Vector2 = Vector2(layout.hospital.position.x, layout.hospital.position.z)
		var entrance: Vector2 = Vector2(layout.hospital.entrance.x, layout.hospital.entrance.z)
		walls_valid = walls_valid and not layout.passable(hp + Vector2(24, 0)) and layout.passable(entrance)
		for room: Dictionary in layout.hospital.rooms:
			if int(room.floor) != 0:
				continue
			var rp: Vector3 = layout.room_position(layout.hospital, room)
			rooms_reachable = rooms_reachable and layout.route_exists(entrance, Vector2(rp.x, rp.z))
		for body: Dictionary in layout.water:
			if body.type == "river":
				var rx: float = body.rect.get_center().x
				crossing_valid = crossing_valid and not layout.passable(Vector2(rx, 512)) and layout.passable(Vector2(rx, 0))
				crossing_valid = crossing_valid and layout.route_exists(Vector2(rx - 60, 512), Vector2(rx + 60, 512))
		var resources: Dictionary = {}
		for item: Dictionary in layout.containers.values():
			for resource: String in item.contents:
				resources[resource] = true
			all_guarantees = all_guarantees and float(item.interval) > 0.0
		for resource: String in ["food", "water", "scrap", "cure"]:
			all_guarantees = all_guarantees and resources.has(resource)
	check(all_guarantees, "all sampled seeds guarantee districts, survival resources and positive individual intervals")
	check(return_valid, "all eight return points are distinct, outside the city and on clear roadside ground")
	check(cure_wings.size() > 1, "cure moves among upper medical wings without a key gate")
	check(walls_valid, "navigation rejects real perimeter walls but admits hospital doors")
	check(rooms_reachable, "doorways and cross halls connect every ground-floor hospital ward")
	check(crossing_valid, "deep water blocks while bridges and alternative road routes connect both banks")
	check(optional.has("river") and optional.has("coast") and optional.has("transport"), "optional geography and districts actually vary across seeds")
	layout.generate(17321)
	var cure: Dictionary = layout.containers.hospital_cure
	var first: Dictionary = layout.refill_contents("hospital_cure", 1)
	var later: Dictionary = layout.refill_contents("hospital_cure", 5)
	check(first.has("cure") and later.has("cure") and first == layout.refill_contents("hospital_cure", 1), "medical cure restocks repeatedly with deterministic cycle loot")
	check(layout.refill_contents("hospital_cure", 0) == cure.contents, "cycle zero reproduces the immutable initial contents")
	check(layout.height_at(Vector2(3000, 1000)) > 0.0 and layout.height_at(Vector2.ZERO) == 0.0, "gentle peripheral hills preserve flat city and arterial surfaces")
	var hp: Vector2 = Vector2(layout.hospital.position.x, layout.hospital.position.z)
	var path: PackedVector2Array = layout.local_route(hp + Vector2(-5.8, -17), hp + Vector2(-3.8, -17))
	var avoids_wall: bool = path.size() > 2
	for i in range(path.size() - 1):
		var steps: int = maxi(1, ceili(path[i].distance_to(path[i + 1]) / 0.2))
		for j in range(steps + 1):
			avoids_wall = avoids_wall and layout.passable(path[i].lerp(path[i + 1], float(j) / steps))
	check(avoids_wall, "fine route legs cannot tunnel through a thin authored ward partition")
	if not layout.has_method("vegetation_data"):
		check(false, "deterministic vegetation shares collision clearance with navigation and base placement")
	else:
		var trees: Array = layout.vegetation_data(Vector2i(-22, -15))
		var collision_matches: bool = not trees.is_empty()
		for tree: Vector3 in trees:
			var p: Vector2 = Vector2(tree.x, tree.z)
			collision_matches = collision_matches and not layout.passable(p) and not layout.valid_base(p)
		check(collision_matches, "deterministic vegetation shares collision clearance with navigation and base placement")

func _optional_checks(layout: RefCounted) -> void:
	var present: Dictionary = {}
	var missing: Dictionary = {}
	var repeated: Dictionary = {}
	var coherent: bool = true
	var fields_loot: bool = false
	var connected: bool = true
	for seed_id: int in range(501, 525):
		layout.generate(seed_id)
		connected = connected and _roads_connected(layout)
		var counts: Dictionary = {}
		for region: Dictionary in layout.regions:
			counts[region.type] = int(counts.get(region.type, 0)) + 1
			if int(counts[region.type]) > 1:
				repeated[region.type] = true
		for type: String in ["public", "rural", "transport", "security", "lake"]:
			if counts.has(type):
				present[type] = true
			else:
				missing[type] = true
		for building: Dictionary in layout.buildings:
			var district_found: bool = false
			for region: Dictionary in layout.regions:
				district_found = district_found or region.id == building.district
			coherent = coherent and district_found
		for item: Dictionary in layout.containers.values():
			if item.district == "field" and item.contents.has("food"):
				fields_loot = true
	check(present.has("public") and present.has("rural") and present.has("transport") and present.has("security") and present.has("lake"), "public services, farming, transport, rare security and lakes can all be generated")
	check(missing.size() == 5, "all five optional region types are genuinely optional across campaign seeds")
	check(repeated.has("public") and repeated.has("rural") and repeated.has("transport"), "campaigns can contain repeated coherent optional districts rather than one fixed region per type")
	check(coherent and fields_loot, "every building references a real district and peripheral farm food is guaranteed")
	check(connected, "every arterial node belongs to one connected network across all sampled layouts")
	layout.generate(17321)
	var routes: bool = true
	for point: Vector3 in layout.returns:
		routes = routes and layout.route_exists(Vector2(point.x, point.z), Vector2(layout.hospital.position.x, layout.hospital.position.z))
	check(routes, "all eight initial survivor locations have an obstacle-aware road route to the hospital")

func _roads_connected(layout: RefCounted) -> bool:
	var adjacency: Dictionary = {}
	for road: Dictionary in layout.road_segments:
		for point: Vector2 in [road.a, road.b]:
			if not adjacency.has(point):
				adjacency[point] = []
		adjacency[road.a].append(road.b)
		adjacency[road.b].append(road.a)
	var seen: Dictionary = {layout.roads[0]: true}
	var queue: Array[Vector2] = [layout.roads[0]]
	var cursor: int = 0
	while cursor < queue.size():
		var at: Vector2 = queue[cursor]
		cursor += 1
		for next: Vector2 in adjacency[at]:
			if not seen.has(next):
				seen[next] = true
				queue.append(next)
	return seen.size() == layout.roads.size()

func _stream_checks(layout: RefCounted) -> void:
	if not ResourceLoader.exists("res://codigo/sistema/streamed_environment.gd"):
		check(false, "bounded multi-survivor streamed physical environment exists")
		return
	var stream: Node3D = load("res://codigo/sistema/streamed_environment.gd").new()
	stream.layout = layout
	root.add_child(stream)
	stream.refresh(layout.hospital.position, true)
	await physics_frame
	await physics_frame
	check(stream.chunks.size() == 9 and stream.find_children("*", "", true, false).size() < 14000, "hospital focus loads only nine bounded chunks, never the entire 8192m world")
	var ids: Array = []
	for chunk: Node3D in stream.chunks.values():
		ids.append(chunk.get_instance_id())
	stream.refresh(layout.hospital.position)
	var unchanged: bool = true
	for chunk: Node3D in stream.chunks.values():
		unchanged = unchanged and ids.has(chunk.get_instance_id())
	check(unchanged, "idle refresh reuses existing chunk nodes")
	var condition_colors: Dictionary = {}
	for plan: Dictionary in layout.buildings:
		if plan.type != "shop" or not stream.building_nodes.has(plan.id):
			continue
		var walls: Array[Node] = stream.building_nodes[plan.id].find_children("Wall*", "MeshInstance3D", true, false)
		if not walls.is_empty():
			condition_colors[plan.state] = walls[0].material_override.albedo_color
	var colors: Dictionary = {}
	for color: Color in condition_colors.values():
		colors[color] = true
	check(condition_colors.size() >= 2 and colors.size() >= 2, "authored building condition variants affect actual local-texture materials")
	var origin: Vector3 = layout.hospital.position
	var body: CharacterBody3D = CharacterBody3D.new()
	body.name = "PhysicalWalkingSurvivor"
	body.floor_snap_length = 0.4
	var collider: CollisionShape3D = CollisionShape3D.new()
	var capsule: CapsuleShape3D = CapsuleShape3D.new()
	capsule.radius = 0.3
	capsule.height = 1.7
	collider.shape = capsule
	collider.position.y = 0.85
	body.add_child(collider)
	root.add_child(body)
	body.position = origin + Vector3(0, 0.1, 29)
	var entered: bool = await _walk_to(body, origin + Vector3(0, 0, 21))
	entered = entered and await _walk_to(body, origin + Vector3(0, 0, -21))
	entered = entered and await _walk_to(body, origin + Vector3(-21, 0, -21))
	entered = entered and await _walk_to(body, origin + Vector3(-21, 0, -17))
	check(entered, "real capsule enters the hospital door and walks through cross halls to the stairwell")
	var climbed: bool = entered
	for floor: int in range(2):
		climbed = climbed and await _walk_to(body, origin + Vector3(-21, (floor + 1) * layout.FLOOR_HEIGHT, 19))
		if floor == 0:
			for p: Vector3 in [Vector3(0, 3.2, 21), Vector3(0, 3.2, -21), Vector3(-21, 3.2, -21), Vector3(-21, 3.2, -17)]:
				climbed = climbed and await _walk_to(body, origin + p)
	check(climbed and body.position.y > 6.2, "physical movement climbs both stair flights without teleporting or changing player height")
	var cure: Dictionary = layout.containers.hospital_cure
	var cure_floor: int = roundi(cure.position.y / layout.FLOOR_HEIGHT)
	if cure_floor == 1:
		climbed = climbed and await _walk_to(body, origin + Vector3(-21, 3.2, -18))
		climbed = climbed and await _walk_to(body, origin + Vector3(-21, 3.2, -21))
		climbed = climbed and await _walk_to(body, origin + Vector3(0, 3.2, -21))
	else:
		climbed = climbed and await _walk_to(body, origin + Vector3(-21, 6.4, 21))
		climbed = climbed and await _walk_to(body, origin + Vector3(0, 6.4, 21))
	climbed = climbed and await _walk_to(body, Vector3(origin.x, cure.position.y, cure.position.z))
	climbed = climbed and await _walk_to(body, cure.position)
	check(climbed and body.position.distance_to(cure.position) < 0.5, "the actual variable cure wing is reachable through physical stairs and room doorways")
	print("WORLD PHYSICAL CURE seed=%d room=%s feet=%s target=%s" % [layout.seed_value, layout.hospital.cure_room, body.position, cure.position])
	stream.refresh(body.position)
	var building_node: Node3D = stream.building_nodes.hospital
	check(not building_node.get_node("Roof").visible, "oblique camera cutaway removes hospital roof near the interior")
	# Walls remain solid even while the roof and upper visuals are cut away.
	var query: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(origin + Vector3(22, 1, 0), origin + Vector3(26, 1, 0), 1)
	check(not body.get_world_3d().direct_space_state.intersect_ray(query).is_empty(), "hospital facade retains real collision with cutaway enabled")
	await _capture_world(stream)
	stream.refresh(origin + Vector3(0, 0, 30))
	check(stream.building_nodes.hospital == building_node and building_node.get_node("Roof").visible,
		"leaving the interior restores the roof on the same resident building without disabling collision")
	body.free()
	var hospital_key: Vector2i = layout.chunk_key(Vector2(origin.x, origin.z))
	var terrain: MeshInstance3D = stream.chunks[hospital_key].get_node("Terrain")
	var terrain_arrays: Array = terrain.mesh.surface_get_arrays(0)
	var positions: Array[Vector3] = layout.returns.duplicate()
	stream.refresh_many(positions, true)
	await physics_frame
	await physics_frame
	var supported: bool = true
	for at: Vector3 in positions:
		var ray: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(at + Vector3(0, 10, 0), at - Vector3(0, 10, 0), 1)
		supported = supported and not stream.get_world_3d().direct_space_state.intersect_ray(ray).is_empty()
	check(stream.chunks.size() == 72 and supported, "eight distant survivors including disconnected ones simultaneously retain nine chunks and solid ground each")
	print("WORLD STREAM eight_survivors chunks=%d nodes=%d" % [stream.chunks.size(), stream.find_children("*", "", true, false).size()])
	stream.refresh(layout.hospital.position)
	await physics_frame
	await physics_frame
	check(stream.chunks.size() == 9 and stream.building_nodes.has("hospital"), "returning focus unloads remote chunks and reconstructs the hospital")
	var previous_chunk: WeakRef = weakref(stream.chunks[hospital_key])
	stream.refresh(layout.hospital.position, true)
	terrain = stream.chunks[hospital_key].get_node("Terrain")
	check(previous_chunk.get_ref() == null and terrain.mesh.surface_get_arrays(0) == terrain_arrays,
		"forcing a restart in the same chunk frees the old node and rebuilds identical terrain")
	await _water_physics_checks(layout, stream)
	var empty_positions: Array[Vector3] = []
	stream.refresh_many(empty_positions, true)
	check(stream.chunks.is_empty() and stream.building_nodes.is_empty(), "empty survivor set releases all streamed nodes on campaign reset")
	stream.free()

func _capture_world(stream: Node3D) -> void:
	if DisplayServer.get_name() == "headless":
		return
	var fixture: Node3D = Node3D.new()
	root.add_child(fixture)
	var environment: WorldEnvironment = WorldEnvironment.new()
	var settings: Environment = Environment.new()
	settings.background_mode = Environment.BG_COLOR
	settings.background_color = Color("939d95")
	settings.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	settings.ambient_light_color = Color("b8c1bc")
	settings.ambient_light_energy = 0.8
	environment.environment = settings
	fixture.add_child(environment)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-55, -30, 0)
	sun.light_energy = 1.2
	sun.shadow_enabled = true
	fixture.add_child(sun)
	var camera: Camera3D = Camera3D.new()
	fixture.add_child(camera)
	camera.position = stream.layout.hospital.position + Vector3(40, 55, 48)
	camera.look_at(stream.layout.hospital.position + Vector3(0, 2, 0))
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 76.0
	camera.far = 220
	camera.current = true
	for i in range(4):
		await process_frame
	RenderingServer.force_draw(false)
	var image: Image = root.get_texture().get_image()
	var path: String = "res://output/validation/world-layout-hospital.png"
	if image.is_empty() or image.save_png(path) != OK:
		push_error("Could not capture the actual streamed hospital viewport")
		quit(1)
	print("WORLD CAPTURE " + ProjectSettings.globalize_path(path))
	fixture.free()

func _water_physics_checks(layout: RefCounted, stream: Node3D) -> void:
	var river: Dictionary = {}
	for seed_id: int in range(1, 20):
		layout.generate(seed_id)
		for water: Dictionary in layout.water:
			if water.type == "river":
				river = water
		if not river.is_empty():
			break
	check(not river.is_empty(), "physical crossing fixture selects an actual procedurally generated river")
	if river.is_empty():
		return
	var rx: float = river.rect.get_center().x
	var body: CharacterBody3D = CharacterBody3D.new()
	body.floor_snap_length = 0.4
	var shape: CollisionShape3D = CollisionShape3D.new()
	var capsule: CapsuleShape3D = CapsuleShape3D.new()
	capsule.radius = 0.3
	capsule.height = 1.7
	shape.shape = capsule
	shape.position.y = 0.85
	body.add_child(shape)
	root.add_child(body)
	for z: float in [0.0, 1536.0]:
		stream.refresh(Vector3(rx, 0, z), true)
		await physics_frame
		await physics_frame
		body.position = Vector3(rx - 42, 0.1, z)
		body.velocity = Vector3.ZERO
		check(await _walk_to(body, Vector3(rx + 42, 0, z)), "capsule physically crosses the %s without water-wall or terrain seams" % ("bridge" if z == 0 else "shallow ford"))
	stream.refresh(Vector3(rx, 0, 512), true)
	await physics_frame
	await physics_frame
	body.position = Vector3(rx - 42, 0.1, 512)
	body.velocity = Vector3.ZERO
	for i in range(180):
		await physics_frame
		body.velocity.x = 8.0
		body.velocity.z = 0.0
		body.velocity.y -= 18.0 / 60.0
		body.move_and_slide()
	check(body.position.x > rx - 37 and body.position.x < rx - 28 and body.position.y > -0.1, "deep river water physically stops a moving survivor while retaining shore support")
	body.free()
	var hill: Vector2 = Vector2(3000.3, 1000.7)
	stream.refresh(Vector3(hill.x, layout.height_at(hill), hill.y), true)
	await physics_frame
	await physics_frame
	var ray: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(Vector3(hill.x, 20, hill.y), Vector3(hill.x, -10, hill.y), 1)
	var hit: Dictionary = stream.get_world_3d().direct_space_state.intersect_ray(ray)
	check(not hit.is_empty() and absf(hit.position.y - layout.height_at(hill)) < 0.02, "off-grid hill height queries match real streamed triangle collision")

func _walk_to(body: CharacterBody3D, target: Vector3) -> bool:
	for i in range(650):
		await physics_frame
		var delta: Vector3 = target - body.position
		delta.y = 0.0
		if delta.length() < 0.18 and absf(body.position.y - target.y) < 0.25:
			body.velocity = Vector3.ZERO
			return true
		var desired: Vector3 = delta.normalized() * minf(8.0, delta.length() * 8.0)
		body.velocity.x = desired.x
		body.velocity.z = desired.z
		body.velocity.y -= 18.0 / 60.0
		body.move_and_slide()
	print("WALK BLOCKED feet=%s target=%s" % [body.position, target])
	return false
