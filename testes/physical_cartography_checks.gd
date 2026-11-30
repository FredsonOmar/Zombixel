extends SceneTree
## Deterministic cartographic knowledge; the root owns physical-map possession.
const MapModel = preload("res://codigo/mundo/campaign_map.gd")
var passed: Array[String] = []
var failed: Array[String] = []

class FixtureLayout extends RefCounted:
	var seed_value: int = 42
	var bounds: Rect2 = Rect2(-256, -256, 512, 512)
	var regions: Array[Dictionary] = []
	var road_segments: Array[Dictionary] = [{"a": Vector2(-100, 0), "b": Vector2(100, 0), "width": 10.0}]
	var buildings: Array[Dictionary] = [{"id": "house", "type": "house", "title": "Casa", "position": Vector3(0, 0, 50), "size": Vector2(20, 20), "floors": 2,
		"rooms": [{"id": "front", "floor": 0, "rect": Rect2(-9, 0, 18, 8)}, {"id": "back", "floor": 0, "rect": Rect2(-9, -8, 8, 7)}, {"id": "upper", "floor": 1, "rect": Rect2(-9, 0, 18, 8)}],
		"walls": [{"floor": 0, "rect": Rect2(-9, 0, 0.3, 8)}, {"floor": 0, "rect": Rect2(-9, 8, 18, 0.3)}]}]
	var containers: Dictionary = {"a": {"building": "house", "position": Vector3(0, 0, 54), "kind": "pantry"}, "b": {"building": "house", "position": Vector3(-5, 0, 45), "kind": "pantry"}}

func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)
func run() -> void:
	var map: RefCounted = MapModel.new()
	map.configure(FixtureLayout.new())
	check(map.has_method("get_recorded_streets"), "physical model exposes recorded street outlines")
	if map.has_method("get_recorded_streets"):
		_streets(map)
	_interiors(map)
	_navigation_and_preferences(map)
	_loot_latch(map)
	_persistence(map)
	_generated_geometry()
	_authored_hall_wall()
	_authored_house_partition()
	_physics_step_streets()
	print("RESULT " + JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _streets(map: RefCounted) -> void:
	check(map.get_recorded_streets().is_empty(), "new map has no road geometry from layout alone")
	map.visit(Vector3(0, 0, 15))
	check(map.get_recorded_streets().is_empty() and not map.terrain_visited(Vector2(0, 15)), "walking non-road ground reveals neither streets nor terrain grid")
	map.visit(Vector3(-80, 0, 0))
	var first: Array = map.get_recorded_streets()
	check(first.size() == 2, "walking a road records only its two curb outlines")
	var local_only: bool = true
	for line: PackedVector2Array in first:
		for point: Vector2 in line:
			local_only = local_only and point.x >= -82 and point.x <= -78 and absf(point.y) == 5.0
	check(local_only, "curbs stay on actual road edges and only the occupied short segment")
	var before: Dictionary = map.to_dict()
	map.visit(Vector3(-80, 0, 0))
	check(map.to_dict() == before, "repeated sample does not duplicate cartographic geometry")
	map.visit(Vector3(-78, 0, 0))
	var extent: float = 0.0
	for line: PackedVector2Array in map.get_recorded_streets():
		extent += line[0].distance_to(line[line.size() - 1])
	check(extent > 4.0 and extent <= 8.0, "adjacent walking extends the recorded road progressively")
	map.visit(Vector3(80, 0, 0))
	var no_bridge: bool = true
	for line: PackedVector2Array in map.get_recorded_streets():
		no_bridge = no_bridge and line[0].distance_to(line[line.size() - 1]) <= 4.0
	check(no_bridge, "discontinuous travel never fills the unwalked intervening road")
	var snapshot: Array = map.get_recorded_streets()
	snapshot.clear()
	check(not map.get_recorded_streets().is_empty(), "street query returns detached geometry")
	var grounded: Array = map.get_recorded_streets()
	map.visit(Vector3(-60, 3.2, 0))
	check(map.get_recorded_streets() == grounded, "upper floor or airborne sample cannot draw a street below")

func _interiors(map: RefCounted) -> void:
	map.configure(FixtureLayout.new())
	map.visit(Vector3(0, 0, 25))
	check(map.get_discovered_pois().is_empty(), "proximity alone cannot reveal a building footprint or title")
	check(map.has_method("get_recorded_interiors"), "physical model exposes progressive room geometry")
	if not map.has_method("get_recorded_interiors"):
		return
	map.observe_container("a", true, 1.0)
	check(map.get_discovered_pois().is_empty(), "container observation cannot discover a building without room traversal")
	map.visit(Vector3(0, 0, 54))
	var pois: Dictionary = map.get_discovered_pois()
	check(pois.has("house") and pois.house.get("footprint") == Rect2(-10, 40, 20, 20) and pois.house.title == "Casa" and not pois.house.has("rooms"), "first interior traversal records only simple exterior footprint and title for world map")
	var records: Array = map.get_recorded_interiors("house", 0)
	check(records.size() == 1 and records[0].room == "front" and records[0].areas.size() == 1 and records[0].areas[0].get_area() <= 4.0, "first interior sample records only occupied patch rather than complete room")
	check(records[0].walls.is_empty() and not records[0].has("doors") and map.get_recorded_interiors("house", 1).is_empty(), "center sample exposes neither distant walls unopened doors nor another floor")
	var before: Array = map.get_recorded_interiors("house", 0)
	map.visit(Vector3(0.1, 0, 54.1))
	check(map.get_recorded_interiors("house", 0) == before, "repeated room patch samples are idempotent")
	map.visit(Vector3(-8.7, 0, 54))
	records = map.get_recorded_interiors("house", 0)
	check(records.size() == 1 and records[0].areas.size() == 2 and not records[0].walls.is_empty(), "walking beside a real wall progressively records only its local portion")
	var walls_local: bool = true
	for line: PackedVector2Array in records[0].walls:
		for point: Vector2 in line:
			walls_local = walls_local and point.y >= 53.5 and point.y <= 56.5
	check(walls_local, "recorded wall portions cannot disclose remote room extent or unopened openings")
	map.visit(Vector3(0, 3.2, 54))
	check(map.get_recorded_interiors("house", 1).size() == 1 and map.get_recorded_interiors("house", 0).size() == 1, "interior records are floor-local and preserve lower floor traversal")
	map.visit(Vector3(-5, 0, 45))
	check(map.get_recorded_interiors("house", 0).size() == 2, "back room appears only after actual traversal of that room")
	records[0].areas.clear()
	check(not map.get_recorded_interiors("house", 0)[0].areas.is_empty(), "interior snapshots cannot mutate recorded patches")
	map.configure(FixtureLayout.new())
	check(map.get_recorded_interiors("house", 0).is_empty() and map.get_discovered_pois().is_empty() and map.get_recorded_streets().is_empty(), "new-character configuration clears street exterior and room knowledge")

func _navigation_and_preferences(map: RefCounted) -> void:
	map.configure(FixtureLayout.new())
	for i: int in range(10):
		map.add_waypoint(Vector2(i, 100))
	var before: Dictionary = map.to_dict()
	check(map.waypoints.size() == 10 and not map.add_waypoint(Vector2(50, 100)) and map.to_dict() == before, "ten-point cap rejects an eleventh without silently replacing any point")
	check(map.has_method("replace_waypoint"), "full map offers explicit indexed waypoint replacement")
	if map.has_method("replace_waypoint"):
		var events: Array = []
		var capture: Callable = func(): events.append(true)
		map.waypoints_changed.connect(capture)
		check(map.replace_waypoint(3, Vector2(50, 100)) and map.waypoints.size() == 10 and map.active_destination == 3 and map.waypoints[3] == Vector2(50, 100) and events.size() == 1, "chosen replacement preserves ten slots activates only its destination and emits once")
		before = map.to_dict()
		check(not map.replace_waypoint(-1, Vector2.ZERO) and not map.replace_waypoint(10, Vector2.ZERO) and not map.replace_waypoint(0, Vector2(INF, 0)) and map.to_dict() == before and events.size() == 1, "invalid replacement rejects atomically without forwarding")
		map.waypoints_changed.disconnect(capture)
	check(map.has_signal("preferences_changed"), "per-player minimap orientation has an explicit preference signal")
	if map.has_signal("preferences_changed"):
		check(not map.minimap_rotates, "new character minimap defaults to north up")
		var events: Array = []
		var capture: Callable = func(): events.append(map.minimap_rotates)
		map.preferences_changed.connect(capture)
		map.minimap_rotates = true
		map.minimap_rotates = true
		check(map.minimap_rotates and events == [true], "orientation preference changes once and ignores repeated assignments")
		var peer: RefCounted = MapModel.new()
		peer.configure(FixtureLayout.new())
		check(not peer.minimap_rotates, "minimap orientation is not shared with another player")
		map.configure(FixtureLayout.new())
		check(not map.minimap_rotates and events == [true], "new-character reset clears orientation without echoing a command")
		map.preferences_changed.disconnect(capture)

func _loot_latch(map: RefCounted) -> void:
	map.configure(FixtureLayout.new())
	map.visit(Vector3(0, 0, 54))
	map.observe_container("a", true, 1.0)
	check(not map.get_discovered_pois().house.looted, "partly emptied building remains normal")
	map.observe_container("b", true, 2.0)
	check(map.get_discovered_pois().house.looted and map.get_recorded_interiors("house", 0)[0].looted, "all empty personal containers latch faded exterior and recorded interior")
	map.container_refilled("a")
	check(map.get_discovered_pois().house.looted and not map.containers.a.looted and map.containers.a.minute == 1.0, "partial refill retains faded building and original observation timestamp")
	map.container_refilled("b")
	check(not map.get_discovered_pois().house.looted and not map.get_recorded_interiors("house", 0)[0].looted, "only every associated container refilled restores normal exterior and interior")
	var before: Dictionary = map.to_dict()
	map.container_refilled("unknown")
	check(map.to_dict() == before, "unknown refill neither discovers nor mutates map knowledge")

func _persistence(map: RefCounted) -> void:
	map.configure(FixtureLayout.new())
	map.visit(Vector3(-80, 0, 0))
	map.visit(Vector3(-8.7, 0, 54))
	map.add_waypoint(Vector2(40, 100))
	map.observe_container("a", true, 1.25)
	map.observe_container("b", true, 2.5)
	map.container_refilled("a")
	if map.has_signal("preferences_changed"):
		map.minimap_rotates = true
	var saved: Dictionary = map.to_dict()
	check(saved.version == 3, "physical cartography has strict version-three persistence")
	if saved.version != 3:
		return
	var file: FileAccess = FileAccess.open("res://output/validation/cartography.json", FileAccess.WRITE)
	check(file != null, "cartographic checkpoint uses isolated fixture file not original saves")
	if file == null:
		return
	file.store_string(JSON.stringify(saved, "", false, true))
	file.close()
	var restored: RefCounted = MapModel.new()
	restored.configure(FixtureLayout.new())
	var echoes: Array = []
	restored.preferences_changed.connect(func(): echoes.append(true))
	var parsed: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://output/validation/cartography.json"))
	check(restored.apply_dict(parsed) == OK and restored.to_dict() == saved and echoes.is_empty(), "real JSON roundtrip restores geometry points fade latch and orientation without command echo")
	check(restored.get_recorded_streets() == map.get_recorded_streets() and restored.get_recorded_interiors("house", 0) == map.get_recorded_interiors("house", 0) and restored.get_discovered_pois().house.looted and restored.minimap_rotates, "reloaded queries preserve progressive geometry and partially refilled faded state")
	var before: Dictionary = restored.to_dict()
	var cases: Array = [
		{"key": "street_cells", "value": {"00": {"10": true}}},
		{"key": "street_cells", "value": {"0": {"100": true}}},
		{"key": "street_cells", "value": {"0": {"1": false}}},
		{"key": "interior_cells", "value": {"house:0:front": {"99,0": true}}},
		{"key": "interior_cells", "value": {"house:0:front": {"01,0": true}}},
		{"key": "interior_cells", "value": {"house:4:missing": {"0,0": true}}},
		{"key": "faded_buildings", "value": {"missing": true}},
		{"key": "faded_buildings", "value": {"house": 1}},
		{"key": "minimap_rotates", "value": 1}]
	var rejected: bool = true
	for example: Dictionary in cases:
		var bad: Dictionary = parsed.duplicate(true)
		bad.state[example.key] = example.value
		rejected = restored.apply_dict(bad) == ERR_INVALID_DATA and restored.to_dict() == before and rejected
	check(rejected and echoes.is_empty(), "malformed geometry canonical indices types bounds room references fade and settings reject atomically")
	var legacy: Dictionary = {"model": "campaign_map", "version": 1, "layout": saved.layout.duplicate(true), "state": {
		"visited": {"11,16": true}, "discovered": {"house": true}, "rooms": {"house:0:front": true},
		"containers": {"a": {"looted": true, "minute": 1.25}, "b": {"looted": true, "minute": 2.5}}, "observations": {}, "waypoints": []}}
	for i: int in range(160):
		legacy.state.waypoints.append([i, 100])
	check(restored.apply_dict(legacy) == OK and restored.waypoints.size() == 160 and restored.active_destination == -1 and restored.visited == legacy.state.visited and restored.rooms == legacy.state.rooms and restored.discovered == legacy.state.discovered, "v1 migration retains all 160 legacy points and historical visited POI room receipts")
	check(restored.get_recorded_streets().is_empty() and restored.get_recorded_interiors("house", 0).is_empty() and not restored.minimap_rotates and restored.get_discovered_pois().house.looted, "legacy migration never fabricates traversed geometry or preference and derives historic complete-loot fade")
	check(restored.set_active_destination(159) and restored.replace_waypoint(159, Vector2(200, 100)) and not restored.add_waypoint(Vector2.ZERO), "legacy excess remains selectable replaceable removable but cannot grow")
	var upgraded: Dictionary = JSON.parse_string(JSON.stringify(restored.to_dict(), "", false, true))
	check(map.apply_dict(upgraded) == OK and map.waypoints.size() == 160 and map.active_destination == 159, "v3 resave reload preserves every legacy point and high active index")
	legacy.version = 2
	legacy.state.active_destination = 159
	check(restored.apply_dict(legacy) == OK and restored.active_destination == 159 and restored.waypoints.size() == 160, "v2 legacy migration retains active destination with excess historical points")
	var bad: Dictionary = legacy.duplicate(true)
	bad.state.minimap_rotates = true
	before = restored.to_dict()
	check(restored.apply_dict(bad) == ERR_INVALID_DATA and restored.to_dict() == before, "legacy versions reject modern extra fields instead of lossy permissive migration")

func _generated_geometry() -> void:
	var layout: RefCounted = load("res://codigo/mundo/world_layout.gd").new()
	layout.generate(17321)
	var map: RefCounted = MapModel.new()
	map.configure(layout)
	var road: Dictionary = layout.road_segments[0]
	var center: Vector2 = road.a.lerp(road.b, 0.5)
	map.visit(Vector3(center.x, layout.height_at(center), center.y))
	var lines: Array = map.get_recorded_streets()
	var local_only: bool = not lines.is_empty()
	for line: PackedVector2Array in lines:
		local_only = local_only and line.size() == 2 and line[0].distance_to(line[1]) <= 2.001
		for point: Vector2 in line:
			local_only = local_only and point.distance_to(center) < 7.0
	check(local_only and map.get_discovered_pois().is_empty(), "actual generated streets record local authored curbs without remote road or POI revelation")
	var building: Dictionary = layout.hospital
	var room: Dictionary = building.rooms[0]
	var position: Vector3 = layout.room_position(building, room)
	map.visit(position)
	var records: Array = map.get_recorded_interiors("hospital", int(room.floor))
	check(records.size() == 1 and records[0].areas.size() == 1 and records[0].areas[0].get_area() <= 4.0 and records[0].walls.is_empty() and map.get_recorded_interiors("hospital", 1).is_empty(), "actual generated hospital reveals only occupied room area not its whole walls or upper floors")
	var walking_point: Vector2 = room.rect.position + Vector2(0.6, 2.5)
	map.visit(building.position + Vector3(walking_point.x, 0, walking_point.y))
	records = map.get_recorded_interiors("hospital", 0)
	check(records.size() == 1 and records[0].areas.size() == 2 and not records[0].walls.is_empty(), "actual authored hospital wall becomes recorded only beside walked room patch")
	var peer: RefCounted = MapModel.new()
	peer.configure(layout)
	check(peer.get_discovered_pois().is_empty() and peer.get_recorded_streets().is_empty() and peer.get_recorded_interiors("hospital", 0).is_empty(), "same generated world gives no cartographic geometry to another player")
	check(peer.apply_dict(JSON.parse_string(JSON.stringify(map.to_dict(), "", false, true))) == OK and peer.get_recorded_interiors("hospital", 0) == records and peer.get_recorded_streets() == lines, "real generated geometry survives strict JSON reload without consulting mutable world loot")

func _authored_hall_wall() -> void:
	var layout: RefCounted = load("res://codigo/mundo/world_layout.gd").new()
	layout.generate(17321)
	var hospital: Dictionary = layout.hospital
	var hall: Dictionary = {}
	for room: Dictionary in hospital.rooms:
		if room.id == "hall_0":
			hall = room
	var side: Dictionary = {}
	for wall: Dictionary in hospital.walls:
		var rect: Rect2 = wall.rect
		if int(wall.floor) == 0 and rect.size.y > rect.size.x and rect.get_center().x < hall.rect.position.x and rect.get_center().x >= hall.rect.position.x - 2.0:
			side = wall
			break
	check(not hall.is_empty() and not side.is_empty(), "hospital regression fixture uses its actual hall and adjacent authored partition")
	if hall.is_empty() or side.is_empty():
		return
	var at: Vector2 = Vector2(hall.rect.position.x + 0.6, side.rect.get_center().y)
	var map: RefCounted = MapModel.new()
	map.configure(layout)
	map.visit(hospital.position + Vector3(at.x, 0, at.y))
	var records: Array = map.get_recorded_interiors(hospital.id, 0)
	check(records.size() == 1 and not records[0].walls.is_empty(), "walking actual hospital hall records adjacent ward solid despite room-to-wall margin")
	check(records.size() == 1 and records[0].areas.size() == 1 and _wall_length(records) <= MapModel.TRACE_SIZE and _solid_local_fragments(records, hospital, 0), "first hall patch draws only tangentially clipped authored solid not whole partition or room outline")
	check(map.get_recorded_interiors(hospital.id, 1).is_empty() and records.size() == 1 and records[0].room == hall.id, "hall-side wall knowledge exposes neither adjacent ward floor area nor another floor")
	# Reproduce the review's complete hall-side walk, never entering a ward.
	for z: int in range(-20, 21, 2):
		for x: float in [-3.4, 3.4]:
			map.visit(hospital.position + Vector3(x, 0, z))
	records = map.get_recorded_interiors(hospital.id, 0)
	check(records.size() == 1 and records[0].areas.size() == 42 and _wall_length(records) > 20.0, "actual forty-two-patch hospital hall traversal records progressive adjacent wall traces")
	check(_solid_local_fragments(records, hospital, 0), "all hospital hall traces lie on real same-floor solids within bounded normal margin and exact walked tangent span")
	var ward: Dictionary = hospital.rooms[0]
	var opening: Vector2 = Vector2(ward.rect.end.x, ward.rect.get_center().y)
	var opening_world: Vector2 = opening + Vector2(hospital.position.x, hospital.position.z)
	check(not _known_area_at(records, opening_world) and not _wall_at(records, opening_world) and not records[0].has("doors") and not records[0].has("openings"), "untraversed open hospital doorway stays unknown blank without opening metadata or invented closing wall")
	map.visit(hospital.position + Vector3(opening.x - 0.6, 0, opening.y))
	records = map.get_recorded_interiors(hospital.id, 0)
	check(records.size() == 2 and _known_area_at(records, opening_world + Vector2(-0.6, 0)) and not _wall_at(records, opening_world) and _solid_local_fragments(records, hospital, 0), "walking through actual ward opening reveals only destination patch and preserves the authored open gap")
	var restored: RefCounted = MapModel.new()
	restored.configure(layout)
	check(restored.apply_dict(JSON.parse_string(JSON.stringify(map.to_dict(), "", false, true))) == OK and restored.get_recorded_interiors(hospital.id, 0) == records, "adjacent hospital solids and doorway traversal survive strict JSON reload without new history fields")
	map.configure(layout)
	check(map.get_recorded_interiors(hospital.id, 0).is_empty(), "new character clears hall wall and doorway traversal knowledge")

func _authored_house_partition() -> void:
	var layout: RefCounted = load("res://codigo/mundo/world_layout.gd").new()
	layout.generate(17321)
	var house: Dictionary = {}
	for building: Dictionary in layout.buildings:
		if building.type == "house":
			house = building
			break
	check(not house.is_empty(), "house regression uses actual generated author geometry")
	if house.is_empty():
		return
	var living: Dictionary = house.rooms[0]
	var kitchen: Dictionary = house.rooms[1]
	var map: RefCounted = MapModel.new()
	map.configure(layout)
	map.visit(house.position + Vector3(living.rect.get_center().x, 0, living.rect.get_center().y))
	var records: Array = map.get_recorded_interiors(house.id, 0)
	check(records.size() == 1 and records[0].areas.size() == 1 and records[0].walls.is_empty(), "first actual living center patch never draws remote perimeter or partition")
	# Trace the same living-side partition path that returned zero walls in review.
	for x: int in range(-8, 9, 2):
		map.visit(house.position + Vector3(x, 0, living.rect.position.y + 0.6))
	records = map.get_recorded_interiors(house.id, 0)
	check(records.size() == 1 and records[0].room == living.id and _wall_length(records) > 4.0, "actual house living-side walk records kitchen and bedroom partition solids outside room margin")
	check(_solid_local_fragments(records, house, 0) and map.get_recorded_interiors(house.id, 1).is_empty(), "house trace fragments match authored solids only without fake room outline or other floor")
	var doorway: Vector2 = Vector2(kitchen.rect.get_center().x, kitchen.rect.end.y)
	var origin: Vector2 = Vector2(house.position.x, house.position.z)
	check(not _known_area_at(records, origin + doorway) and not _wall_at(records, origin + doorway) and not records[0].has("doors") and not records[0].has("openings"), "untraversed open kitchen doorway remains blank and back room is not disclosed from living-side patches")
	map.visit(house.position + Vector3(doorway.x, 0, doorway.y - 0.6))
	records = map.get_recorded_interiors(house.id, 0)
	check(records.size() == 2 and _known_area_at(records, origin + doorway + Vector2(0, -0.6)) and not _wall_at(records, origin + doorway) and _solid_local_fragments(records, house, 0), "actual kitchen crossing reveals its occupied patch without sealing or redrawing the door opening")
	# Living's area also ends short of the exterior: do not mistake its rectangle for solids.
	map.visit(house.position + Vector3(living.rect.end.x - 0.6, 0, living.rect.end.y - 0.6))
	records = map.get_recorded_interiors(house.id, 0)
	check(_wall_length(records) > 8.0 and _solid_local_fragments(records, house, 0), "walking actual living perimeter records nearby authored exterior rather than fabricated room boundary")

func _solid_local_fragments(records: Array, building: Dictionary, floor_index: int) -> bool:
	var origin: Vector2 = Vector2(building.position.x, building.position.z)
	for record: Dictionary in records:
		if int(record.floor) != floor_index or record.has("rect") or record.has("doors") or record.has("openings"):
			return false
		for line: PackedVector2Array in record.walls:
			if line.size() != 2 or line[0].is_equal_approx(line[1]):
				return false
			var a: Vector2 = line[0] - origin
			var b: Vector2 = line[1] - origin
			var authored: bool = false
			for wall: Dictionary in building.walls:
				var rect: Rect2 = wall.rect
				if int(wall.floor) != floor_index:
					continue
				if rect.grow(0.001).has_point(a) and rect.grow(0.001).has_point(b):
					var horizontal: bool = rect.size.x >= rect.size.y
					authored = authored or (absf(a.y - rect.get_center().y) <= 0.001 and absf(b.y - a.y) <= 0.001 if horizontal else absf(a.x - rect.get_center().x) <= 0.001 and absf(b.x - a.x) <= 0.001)
			if not authored:
				return false
			var local_only: bool = false
			for area: Rect2 in record.areas:
				var patch: Rect2 = Rect2(area.position - origin, area.size)
				if is_equal_approx(a.y, b.y):
					local_only = local_only or (minf(a.x, b.x) >= patch.position.x - 0.001 and maxf(a.x, b.x) <= patch.end.x + 0.001 and a.y >= patch.position.y - 2.001 and a.y <= patch.end.y + 2.001)
				else:
					local_only = local_only or (minf(a.y, b.y) >= patch.position.y - 0.001 and maxf(a.y, b.y) <= patch.end.y + 0.001 and a.x >= patch.position.x - 2.001 and a.x <= patch.end.x + 2.001)
			if not local_only:
				return false
	return true

func _wall_length(records: Array) -> float:
	var length: float = 0.0
	for record: Dictionary in records:
		for line: PackedVector2Array in record.walls:
			length += line[0].distance_to(line[1])
	return length

func _known_area_at(records: Array, point: Vector2) -> bool:
	for record: Dictionary in records:
		for area: Rect2 in record.areas:
			if area.has_point(point):
				return true
	return false

func _wall_at(records: Array, point: Vector2) -> bool:
	for record: Dictionary in records:
		for line: PackedVector2Array in record.walls:
			var nearest: Vector2 = Geometry2D.get_closest_point_to_segment(point, line[0], line[1])
			if nearest.distance_to(point) < 0.001:
				return true
	return false

func _physics_step_streets() -> void:
	var map: RefCounted = MapModel.new()
	map.configure(FixtureLayout.new())
	# Production must submit every physical step, not every XP tick (0.4s).
	var speed: float = 3.6 * 1.65
	for tick: int in range(985):
		map.visit(Vector3(-90.0 + tick * speed / 60.0, 0, 0))
	var cells: Dictionary = map.to_dict().state.street_cells["0"]
	var continuous: bool = true
	for index: int in range(5, 54):
		continuous = continuous and cells.has(str(index))
	check(continuous and map.get_recorded_streets().size() == 2, "sprint sampled every physical step records a continuous curb without model interpolation")
	map.configure(FixtureLayout.new())
	map.visit(Vector3(-80, 0, 0))
	# No samples while the map is not carried; resuming never reconstructs that path.
	map.visit(Vector3(-40, 0, 0))
	cells = map.to_dict().state.street_cells["0"]
	check(cells.size() == 2 and not cells.has("20") and map.get_recorded_streets().size() == 4, "missing carry-time samples or teleports remain separate strokes without invented connecting geometry")
