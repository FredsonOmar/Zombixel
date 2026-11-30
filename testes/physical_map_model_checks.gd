extends SceneTree

const MapModel = preload("res://codigo/mundo/campaign_map.gd")
var passed: Array[String] = []
var failed: Array[String] = []

class FixtureLayout extends RefCounted:
	var seed_value: int = 42
	var bounds: Rect2 = Rect2(-256, -256, 512, 512)
	var regions: Array[Dictionary] = [{"id": "hospital", "type": "hospital", "title": "Hospital", "position": Vector2.ZERO, "radius": 50.0, "danger": 2, "resources": ["medicine"]}]
	var buildings: Array[Dictionary] = [{"id": "house", "type": "house", "title": "Casa da praça", "position": Vector3.ZERO, "size": Vector2(20, 20), "floors": 1, "rooms": [{"id": "room", "floor": 0, "rect": Rect2(-10, -10, 20, 20)}]}]
	var containers: Dictionary = {
		"a": {"building": "house", "position": Vector3(1, 0, 1), "kind": "food", "contents": {}},
		"b": {"building": "house", "position": Vector3(-1, 0, -1), "kind": "food", "contents": {}}}

func _initialize() -> void:
	call_deferred("_run")

func check(value: bool, message: String) -> void:
	(passed if value else failed).append(message)
	print(("PASS " if value else "FAIL ") + message)

func _run() -> void:
	create_timer(30).timeout.connect(func(): push_error("PHYSICAL MAP TIMEOUT"); quit(1))
	var model: RefCounted = MapModel.new()
	model.configure(FixtureLayout.new())
	check(model.get_known_regions().is_empty() and model.visited.is_empty() and model.get_discovered_pois().is_empty(), "new physical map is entirely blank without preknown regions")
	model.visit(Vector3(42.01, 0, 0))
	check(model.discovered.is_empty(), "seeing a distant building beyond the 32m footprint boundary never discovers it")
	model.visit(Vector3(42, 0, 0))
	check(model.discovered.is_empty() and model.visited.size() == 1 and not model.terrain_visited(Vector2.ZERO), "32m proximity grants no consultable POI or terrain revelation")
	model.visit(Vector3.ZERO)
	var poi: Dictionary = model.get_discovered_pois().house
	check(poi.title == "Casa da praça" and poi.footprint == Rect2(-10, -10, 20, 20) and not poi.has("floors") and not poi.has("rooms") and poi.get("looted", true) == false, "first interior visit exposes simple named exterior footprint without floor plan")
	model.observe_container("a", true, 1.0)
	check(model.get_discovered_pois().house.get("looted", true) == false, "one observed empty container does not mark the whole building looted")
	model.observe_container("b", true, 2.0)
	check(model.get_discovered_pois().house.get("looted", false), "every building container must individually be observed looted")
	model.layout.containers.b.contents = {"food": 99}
	check(model.get_discovered_pois().house.get("looted", false), "global world loot changes cannot update individual POI knowledge")
	var observer: RefCounted = MapModel.new()
	observer.configure(model.layout)
	check(observer.discovered.is_empty() and observer.containers.is_empty(), "another observer receives no ally loot or discovery knowledge")
	if model.has_method("container_refilled"):
		var before: Dictionary = model.to_dict()
		model.container_refilled("unknown")
		check(model.to_dict() == before, "unknown refill does not create discovery or observations")
		model.container_refilled("a")
		check(not model.containers.a.looted and model.containers.a.minute == 1.0 and model.get_discovered_pois().house.looted, "partial refill preserves faded building and original observation time")
		model.container_refilled("b")
		check(not model.get_discovered_pois().house.looted, "complete associated refill restores the named building")
		observer.container_refilled("a")
		check(observer.discovered.is_empty() and observer.containers.is_empty(), "refill cannot reveal an unknown container or building")
	else:
		check(false, "recorded-only container_refilled API exists")
	model.configure(FixtureLayout.new())
	check(model.get_known_regions().is_empty() and model.containers.is_empty() and model.visited.is_empty(), "restart clears all physical map knowledge")
	_navigation_checks()
	print("RESULT " + JSON.stringify({"passed": passed, "failed": failed}))
	quit(1 if not failed.is_empty() else 0)

func _navigation_checks() -> void:
	var model: RefCounted = MapModel.new()
	model.configure(FixtureLayout.new())
	if not model.has_method("set_active_destination") or not model.has_method("destination_direction") or not model.has_method("has_active_destination"):
		check(false, "physical map exposes explicit active-destination navigation APIs")
		return
	var events: Array = []
	var capture: Callable = func(): events.append([model.waypoints.duplicate(), model.active_destination])
	model.waypoints_changed.connect(capture)
	check(model.active_destination == -1 and not model.has_active_destination() and model.destination_direction(Vector3.ZERO) == Vector2.ZERO, "blank map has no invented destination or navigation direction")
	check(model.add_waypoint(Vector2(30, 40)) and model.active_destination == 0 and events.size() == 1 and events[0][1] == 0, "new waypoint activates before the existing forwarding signal")
	check(model.destination_direction(Vector3(0, 99, 0)).is_equal_approx(Vector2(0.6, 0.8)) and model.destination_direction(Vector3(30, -5, 40)) == Vector2.ZERO, "navigation is flat normalized world direction without altitude or distance")
	check(model.destination_direction(Vector3(NAN, 0, 0)) == Vector2.ZERO, "invalid navigator position cannot emit a nonfinite direction")
	model.add_waypoint(Vector2(80, 20))
	check(model.set_active_destination(0) and model.active_destination == 0 and events.size() == 3, "selecting a saved waypoint changes only its active index and emits once")
	check(model.set_active_destination(0) and not model.set_active_destination(-2) and not model.set_active_destination(2) and events.size() == 3, "unchanged selection and invalid indices never emit forwarding requests")
	check(model.set_active_destination(-1) and not model.has_active_destination() and events.size() == 4, "minus one explicitly clears the active destination")
	model.set_active_destination(1)
	model.remove_waypoint(0)
	check(model.active_destination == 0 and model.waypoints == [Vector2(80, 20)], "removing an earlier waypoint shifts the active index to the same physical destination")
	model.remove_waypoint(0)
	check(model.active_destination == -1 and not model.has_active_destination(), "removing active destination clears navigation rather than picking another point")
	for i: int in range(10):
		model.add_waypoint(Vector2(i, 10))
	var before: Dictionary = model.to_dict()
	var count: int = events.size()
	check(model.waypoints.size() == 10 and model.active_destination == 9 and not model.add_waypoint(Vector2(200, 10)) and model.to_dict() == before and events.size() == count, "ten destination cap rejects excess without mutation or signals")
	check(before.version == 3 and before.state.active_destination == 9, "version three serializes the active destination explicitly")
	var twin: RefCounted = MapModel.new()
	twin.configure(FixtureLayout.new())
	var forwarded: Array = []
	twin.waypoints_changed.connect(func(): forwarded.append(true))
	var file: FileAccess = FileAccess.open("res://output/validation/physical-map-checkpoint.json", FileAccess.WRITE)
	check(file != null, "isolated map checkpoint file opens without touching player saves")
	if file == null:
		model.waypoints_changed.disconnect(capture)
		return
	file.store_string(JSON.stringify(before, "", false, true))
	file.close()
	var restored: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://output/validation/physical-map-checkpoint.json"))
	check(twin.apply_dict(restored) == OK and twin.to_dict() == before and forwarded.is_empty(), "actual file JSON roundtrip restores all points and active index without echo")
	var legacy: Dictionary = before.duplicate(true)
	legacy.version = 1
	legacy.state.erase("active_destination")
	for field: String in ["street_cells", "interior_cells", "faded_buildings", "minimap_rotates"]:
		legacy.state.erase(field)
	check(twin.apply_dict(legacy) == OK and twin.waypoints == model.waypoints and twin.active_destination == -1 and forwarded.is_empty(), "version one points migrate with no invented active destination")
	var empty: RefCounted = MapModel.new()
	empty.configure(FixtureLayout.new())
	check(twin.apply_dict(empty.to_dict()) == OK and twin.active_destination == -1 and twin.waypoints.is_empty() and twin.get_known_regions().is_empty(), "blank isolated checkpoint restores empty unexplored map and inactive navigation")
	var unchanged: Dictionary = twin.to_dict()
	var rejected: bool = true
	for index: Variant in [-2, 128, 0.5, true, null, NAN, INF, "0"]:
		var invalid: Dictionary = before.duplicate(true)
		invalid.state.active_destination = index
		rejected = twin.apply_dict(invalid) == ERR_INVALID_DATA and twin.to_dict() == unchanged and rejected
	for points: Array in [[[INF, 1]], [[false, 0]], [[256, 0]], [[0]], [[0, 1, 2]]]:
		var invalid: Dictionary = before.duplicate(true)
		invalid.state.waypoints = points
		invalid.state.active_destination = -1
		rejected = twin.apply_dict(invalid) == ERR_INVALID_DATA and twin.to_dict() == unchanged and rejected

	var empty_active: Dictionary = unchanged.duplicate(true)
	empty_active.state.active_destination = 0
	rejected = twin.apply_dict(empty_active) == ERR_INVALID_DATA and rejected
	check(rejected and twin.to_dict() == unchanged and forwarded.is_empty(), "invalid index types counts coordinates and empty active selection reject atomically without signals")
	model.configure(FixtureLayout.new())
	check(model.active_destination == -1 and model.waypoints.is_empty() and not model.has_active_destination(), "campaign restart resets saved navigation and its active state")
	model.waypoints_changed.disconnect(capture)
