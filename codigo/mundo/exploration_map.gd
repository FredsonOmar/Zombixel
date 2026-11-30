extends RefCounted
## Persistent exploration knowledge, independent of world actors and filesystem IO.

const BOUNDS := Rect2(-17.0, -14.0, 34.0, 30.0)
const POIS := {
	"shelter": {"title": "Abrigo", "position": Vector2(-8.0, 5.0), "radius": 2.6},
	"residential": {"title": "Residencial", "position": Vector2(-5.0, 1.0), "radius": 2.6},
	"clinic": {"title": "Clínica", "position": Vector2(3.0, -3.5), "radius": 2.6},
	"industrial": {"title": "Industrial", "position": Vector2(11.0, 1.0), "radius": 2.6},
}

var cell_size: float = 1.0
var visited: Dictionary = {}
var discovered: Dictionary = {}
var waypoint: Vector2 = Vector2.ZERO
var has_waypoint: bool = false

## Returns newly walked cells only; neither travel paths nor a radar are revealed.
func visit(position: Vector3) -> int:
	var point := Vector2(position.x, position.z)
	if not _inside(point):
		return 0
	for id in POIS:
		if point.distance_to(POIS[id].position) <= POIS[id].radius:
			discovered[id] = true
	var key := _cell_key(point)
	if visited.has(key):
		return 0
	visited[key] = true
	return 1

func terrain_visited(point: Vector2) -> bool:
	return _inside(point) and visited.has(_cell_key(point))

func set_waypoint(point: Vector2) -> bool:
	if not _inside(point):
		return false
	waypoint = point
	has_waypoint = true
	return true

func clear_waypoint() -> void:
	has_waypoint = false
	waypoint = Vector2.ZERO

## Only this filtered, detached dictionary is for map presentation.
func get_discovered_pois() -> Dictionary:
	var result: Dictionary = {}
	for id in POIS:
		if discovered.get(id, false) == true:
			result[id] = POIS[id].duplicate(true)
	return result

## JSON-compatible, detached checkpoint. POI definitions are never serialized.
func to_dict() -> Dictionary:
	return {"model": "exploration_map", "version": 2, "state": {
		"visited": visited.duplicate(true), "discovered": discovered.duplicate(true),
		"waypoint": [waypoint.x, waypoint.y], "has_waypoint": has_waypoint,
	}}

## Validate the entire document before replacing any live field; no filesystem IO.
func apply_dict(data: Dictionary) -> Error:
	if not _valid_document(data):
		return ERR_INVALID_DATA
	var state: Dictionary = data.state
	visited = state.visited.duplicate(true)
	if data.version == 1:
		visited.clear()
		for key in state.visited:
			var parts: PackedStringArray = key.split(",")
			visited["%d,%d" % [int(parts[0]) + 2, int(parts[1]) + 9]] = true
	discovered = state.discovered.duplicate(true)
	waypoint = Vector2(float(state.waypoint[0]), float(state.waypoint[1]))
	has_waypoint = state.has_waypoint
	return OK

func _valid_document(data: Dictionary) -> bool:
	if data.size() != 3 or data.get("model") != "exploration_map":
		return false
	if not _number(data.get("version")) or (data.version != 1 and data.version != 2):
		return false
	if not data.get("state") is Dictionary:
		return false
	var state: Dictionary = data.state
	if state.size() != 4 or not state.get("visited") is Dictionary \
			or not state.get("discovered") is Dictionary or not state.get("has_waypoint") is bool:
		return false
	for key in state.visited:
		if not _valid_cell_key(key, int(data.version)) or not state.visited[key] is bool or state.visited[key] != true:
			return false
	for id in state.discovered:
		if not id is String or not POIS.has(id) \
				or not state.discovered[id] is bool or state.discovered[id] != true:
			return false
	var target = state.get("waypoint")
	if not target is Array or target.size() != 2:
		return false
	if not _number(target[0]) or not _number(target[1]):
		return false
	var limits := Rect2(-15, -5, 30, 19) if data.version == 1 else BOUNDS
	return limits.has_point(Vector2(float(target[0]), float(target[1])))

func _number(value: Variant) -> bool:
	return (value is int or value is float) and is_finite(float(value))

func _valid_cell_key(key: Variant, version: int = 2) -> bool:
	if not key is String:
		return false
	var parts: PackedStringArray = key.split(",")
	if parts.size() != 2 or not parts[0].is_valid_int() or not parts[1].is_valid_int():
		return false
	var x := int(parts[0])
	var z := int(parts[1])
	var width := 30 if version == 1 else int(BOUNDS.size.x)
	var height := 19 if version == 1 else int(BOUNDS.size.y)
	return x >= 0 and x < width and z >= 0 and z < height and key == "%d,%d" % [x, z]

func _inside(point: Vector2) -> bool:
	return point.is_finite() and BOUNDS.has_point(point)

func _cell_key(point: Vector2) -> String:
	var cell := Vector2i(((point - BOUNDS.position) / cell_size).floor())
	return "%d,%d" % [cell.x, cell.y]
