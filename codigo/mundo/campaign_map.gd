extends RefCounted
## Individual map knowledge. No actors, world-state polling or filesystem access.

signal waypoints_changed
signal preferences_changed

const CELL_SIZE: float = 16.0
const POI_RADIUS: float = 32.0
const FLOOR_HEIGHT: float = 3.2
const OBSERVATION_FRESH_MINUTES: float = 60.0
const MAX_WAYPOINTS: int = 10
const TRACE_SIZE: float = 2.0

var layout: RefCounted
var visited: Dictionary = {}
var discovered: Dictionary = {}
var rooms: Dictionary = {}
var containers: Dictionary = {}
var observations: Dictionary = {}
var waypoints: Array[Vector2] = []
var active_destination: int = -1
var _minimap_rotates: bool = false
var minimap_rotates: bool:
	get: return _minimap_rotates
	set(value):
		if _minimap_rotates != value:
			_minimap_rotates = value
			preferences_changed.emit()
var _buildings: Dictionary = {}
var _nearby: Dictionary = {}
var _room_records: Dictionary = {}
var _regions: Dictionary = {}
var _building_containers: Dictionary = {}
var _roads: Array = []
var _street_cells: Dictionary = {}
var _street_geometry: Array = []
var _street_geometry_dirty: bool = true
var _interior_cells: Dictionary = {}
var _interior_geometry: Dictionary = {}
var _faded_buildings: Dictionary = {}

func configure(world_layout: RefCounted) -> void:
	layout = world_layout
	visited = {}
	discovered = {}
	rooms = {}
	containers = {}
	observations = {}
	waypoints = []
	active_destination = -1
	_minimap_rotates = false
	_buildings = {}
	_nearby = {}
	_room_records = {}
	_regions = {}
	_building_containers = {}
	_roads = []
	_street_cells = {}
	_street_geometry.clear()
	_street_geometry_dirty = true
	_interior_cells = {}
	_interior_geometry.clear()
	_faded_buildings = {}
	if layout == null:
		return
	var definitions: Variant = layout.get("road_segments")
	if definitions is Array:
		_roads = definitions.duplicate(true)
	for region: Dictionary in layout.regions:
		_regions[region.id] = region
	for building: Dictionary in layout.buildings:
		_buildings[building.id] = building
		var origin: Vector2 = Vector2(building.position.x, building.position.z)
		var extent: Vector2 = _building_size(building) / 2.0 + Vector2.ONE * POI_RADIUS
		var first: Vector2i = Vector2i(((origin - extent) / 128.0).floor())
		var last: Vector2i = Vector2i(((origin + extent) / 128.0).floor())
		for x: int in range(first.x, last.x + 1):
			for z: int in range(first.y, last.y + 1):
				var key: Vector2i = Vector2i(x, z)
				if not _nearby.has(key):
					_nearby[key] = []
				_nearby[key].append(building.id)
		for room: Dictionary in building.rooms:
			_room_records[_room_key(str(building.id), room)] = {"building": building.id, "room": room}
	for id: String in layout.containers:
		var building_id: String = str(layout.containers[id].get("building", ""))
		if not _building_containers.has(building_id):
			_building_containers[building_id] = []
		_building_containers[building_id].append(id)

func get_known_regions() -> Dictionary:
	return {} # No preknown geography, even when layout definitions are available.

## Pure physical-location queries also serve progression without granting map
## knowledge. Keeping the proximity rule here avoids a second exploration map.
func exploration_cell(position: Vector3) -> String:
	var point: Vector2 = Vector2(position.x, position.z)
	return _cell_key(point) if position.is_finite() and _inside(point) else ""

func nearby_poi_ids(position: Vector3) -> Array[String]:
	var result: Array[String] = []
	var point: Vector2 = Vector2(position.x, position.z)
	if not position.is_finite() or not _inside(point):
		return result
	for id: String in _nearby.get(Vector2i((point / 128.0).floor()), []):
		var building: Dictionary = _buildings[id]
		var origin: Vector2 = Vector2(building.position.x, building.position.z)
		var footprint: Rect2 = Rect2(origin - _building_size(building) / 2.0, _building_size(building))
		var nearest: Vector2 = point.clamp(footprint.position, footprint.end)
		if point.distance_to(nearest) > POI_RADIUS:
			continue
		result.append(id)
	return result

## Resolve the nearest physical floor only within the recording tolerance.
## Mid-stair/airborne positions do not select a floor.
static func floor_at_height(relative_height: float) -> int:
	if not is_finite(relative_height):
		return -1
	var index: int = roundi(relative_height / FLOOR_HEIGHT)
	return index if index >= 0 and absf(relative_height - index * FLOOR_HEIGHT) <= 0.75 else -1

func visit(position: Vector3) -> int:
	var key: String = exploration_cell(position)
	if key.is_empty():
		return 0
	_record_street(position)
	for id: String in nearby_poi_ids(position):
		var building: Dictionary = _buildings[id]
		var origin: Vector2 = Vector2(building.position.x, building.position.z)
		var point: Vector2 = Vector2(position.x, position.z)
		var floor_index: int = floor_at_height(position.y - float(building.position.y))
		if floor_index < 0:
			continue
		for room: Dictionary in building.rooms:
			if int(room.floor) == floor_index and room.rect.has_point(point - origin):
				discovered[id] = true
				var room_key: String = _room_key(id, room)
				rooms[room_key] = true
				if not _interior_cells.has(room_key):
					_interior_cells[room_key] = {}
				var cell: Vector2i = Vector2i(((point - origin - room.rect.position) / TRACE_SIZE).floor())
				var cell_key: String = "%d,%d" % [cell.x, cell.y]
				if not _interior_cells[room_key].has(cell_key):
					_interior_cells[room_key][cell_key] = true
					_interior_geometry.erase(room_key)
	if visited.has(key):
		return 0
	visited[key] = true
	return 1

func terrain_visited(point: Vector2) -> bool:
	# Historical occupied-cell receipts remain persisted, never drawn as terrain.
	return false

func _record_street(position: Vector3) -> void:
	var point: Vector2 = Vector2(position.x, position.z)
	var ground: float = float(layout.height_at(point)) if layout.has_method("height_at") else 0.0
	if absf(position.y - ground) > 0.75:
		return
	for index: int in range(_roads.size()):
		var road: Dictionary = _roads[index]
		var delta: Vector2 = road.b - road.a
		var length: float = delta.length()
		if length <= 0.0:
			continue
		var along: Vector2 = delta / length
		var distance: float = (point - road.a).dot(along)
		if distance < 0.0 or distance > length:
			continue
		var nearest: Vector2 = road.a + along * distance
		if point.distance_to(nearest) > float(road.width) * 0.5:
			continue
		var key: String = str(index)
		if not _street_cells.has(key):
			_street_cells[key] = {}
		var cell: String = str(mini(floori(distance / TRACE_SIZE), ceili(length / TRACE_SIZE) - 1))
		if not _street_cells[key].has(cell):
			_street_cells[key][cell] = true
			_street_geometry_dirty = true

## World-space curb polylines, clipped to individually occupied 2m sections.
## Never interpolate gaps between samples (teleports, carry loss or snapshots).
func get_recorded_streets() -> Array:
	if not _street_geometry_dirty:
		return _street_geometry.duplicate(true)
	var result: Array = []
	for key: String in _street_cells:
		var road: Dictionary = _roads[int(key)]
		var delta: Vector2 = road.b - road.a
		var length: float = delta.length()
		var along: Vector2 = delta / length
		var side: Vector2 = Vector2(-along.y, along.x) * float(road.width) * 0.5
		var indices: Array[int] = []
		for cell: String in _street_cells[key]:
			indices.append(int(cell))
		indices.sort()
		var cursor: int = 0
		while cursor < indices.size():
			var first: int = indices[cursor]
			var last: int = first
			cursor += 1
			while cursor < indices.size() and indices[cursor] == last + 1:
				last = indices[cursor]
				cursor += 1
			var a: Vector2 = road.a + along * (first * TRACE_SIZE)
			var b: Vector2 = road.a + along * minf((last + 1) * TRACE_SIZE, length)
			result.append(PackedVector2Array([a + side, b + side]))
			result.append(PackedVector2Array([a - side, b - side]))
	_street_geometry = result
	_street_geometry_dirty = false
	return _street_geometry.duplicate(true)

func get_discovered_pois() -> Dictionary:
	var result: Dictionary = {}
	for id: String in discovered:
		var building: Dictionary = _buildings[id]
		result[id] = {"id": id, "title": building.get("title", id), "type": building.type,
			"position": building.position, "footprint": Rect2(Vector2(building.position.x, building.position.z) - _building_size(building) * 0.5, _building_size(building)), "looted": _building_looted(id)}
	return result

func _building_looted(id: String) -> bool:
	return _faded_buildings.has(id)

func _all_container_states(id: String, looted: bool) -> bool:
	return _container_states_match(containers, id, looted)

func _container_states_match(records: Dictionary, id: String, looted: bool) -> bool:
	var ids: Array = _building_containers.get(id, [])
	if ids.is_empty():
		return false
	for container_id: String in ids:
		if not records.has(container_id) or records[container_id].looted != looted:
			return false
	return true

func _update_building_fade(id: String) -> void:
	if _all_container_states(id, true):
		_faded_buildings[id] = true
	elif _all_container_states(id, false):
		_faded_buildings.erase(id)

## Explicit world-refill notification invalidates only knowledge already recorded.
## It neither discovers a container nor fabricates a new observation timestamp.
func container_refilled(id: String) -> void:
	if containers.has(id):
		containers[id].looted = false
		_update_building_fade(str(layout.containers[id].get("building", "")))

func get_discovered_rooms(building_id: String, floor_index: int) -> Dictionary:
	var result: Dictionary = {}
	for record: Dictionary in get_recorded_interiors(building_id, floor_index):
		result[record.room] = record
	return result

## Only occupied room patches and nearby portions of actual authored solid walls.
## No full room rectangle, doorway, entrance or unknown neighbouring room data.
func get_recorded_interiors(building_id: String, floor_index: int) -> Array:
	var result: Array = []
	if not _buildings.has(building_id):
		return result
	var building: Dictionary = _buildings[building_id]
	var origin: Vector2 = Vector2(building.position.x, building.position.z)
	for key: String in _interior_cells:
		var definition: Dictionary = _room_records[key]
		var room: Dictionary = definition.room
		if definition.building != building_id or int(room.floor) != floor_index:
			continue
		if _interior_geometry.has(key):
			var cached: Dictionary = _interior_geometry[key].duplicate(true)
			cached.looted = _building_looted(building_id)
			result.append(cached)
			continue
		var areas: Array[Rect2] = []
		var walls: Array[PackedVector2Array] = []
		for cell_key: String in _interior_cells[key]:
			var parts: PackedStringArray = cell_key.split(",")
			var cell: Vector2 = Vector2(int(parts[0]), int(parts[1]))
			var patch: Rect2 = Rect2(room.rect.position + cell * TRACE_SIZE, Vector2.ONE * TRACE_SIZE).intersection(room.rect)
			areas.append(Rect2(patch.position + origin, patch.size))
			for wall: Dictionary in building.get("walls", []):
				if int(wall.floor) != floor_index:
					continue
				var solid: Rect2 = wall.rect
				var a: Vector2 = solid.get_center()
				var b: Vector2 = a
				if solid.size.x >= solid.size.y:
					a.x = solid.position.x
					b.x = solid.end.x
				else:
					a.y = solid.position.y
					b.y = solid.end.y
				# Authored room areas stop short of adjacent physical partitions.
				# Reach one trace-width normally, but never expand along a wall:
				# that would disclose unwalked ends/openings beyond this patch.
				var wall_patch: Rect2 = patch
				if solid.size.x >= solid.size.y:
					wall_patch.position.y -= TRACE_SIZE
					wall_patch.size.y += TRACE_SIZE * 2.0
				else:
					wall_patch.position.x -= TRACE_SIZE
					wall_patch.size.x += TRACE_SIZE * 2.0
				var clipped: PackedVector2Array = _clip_axis_line(a, b, wall_patch)
				if clipped.size() == 2:
					walls.append(PackedVector2Array([clipped[0] + origin, clipped[1] + origin]))
		var record: Dictionary = {"room": str(room.id), "floor": floor_index, "areas": areas, "walls": walls, "looted": _building_looted(building_id)}
		_interior_geometry[key] = record
		result.append(record.duplicate(true))
	return result

func _clip_axis_line(a: Vector2, b: Vector2, rect: Rect2) -> PackedVector2Array:
	if is_equal_approx(a.y, b.y) and a.y >= rect.position.y and a.y <= rect.end.y:
		a.x = maxf(a.x, rect.position.x)
		b.x = minf(b.x, rect.end.x)
		if b.x > a.x:
			return PackedVector2Array([a, b])
	elif is_equal_approx(a.x, b.x) and a.x >= rect.position.x and a.x <= rect.end.x:
		a.y = maxf(a.y, rect.position.y)
		b.y = minf(b.y, rect.end.y)
		if b.y > a.y:
			return PackedVector2Array([a, b])
	return PackedVector2Array()

func add_waypoint(point: Vector2) -> bool:
	if not _inside(point) or waypoints.size() >= MAX_WAYPOINTS:
		return false
	waypoints.append(point)
	active_destination = waypoints.size() - 1
	waypoints_changed.emit()
	return true

func replace_waypoint(index: int, point: Vector2) -> bool:
	if index < 0 or index >= waypoints.size() or not _inside(point):
		return false
	if waypoints[index] != point or active_destination != index:
		waypoints[index] = point
		active_destination = index
		waypoints_changed.emit()
	return true

func set_active_destination(index: int) -> bool:
	if index < -1 or index >= waypoints.size():
		return false
	if active_destination != index:
		active_destination = index
		waypoints_changed.emit()
	return true

func has_active_destination() -> bool:
	return active_destination >= 0 and active_destination < waypoints.size()

func destination_direction(position: Vector3) -> Vector2:
	if not has_active_destination() or not position.is_finite():
		return Vector2.ZERO
	return (waypoints[active_destination] - Vector2(position.x, position.z)).normalized()

func remove_waypoint(index: int) -> void:
	if index >= 0 and index < waypoints.size():
		waypoints.remove_at(index)
		if active_destination == index:
			active_destination = -1
		elif active_destination > index:
			active_destination -= 1
		waypoints_changed.emit()

## The authority calls this only for the individual looter carrying a map.
## Never infer current loot or activity by polling the mutable layout/world.
func observe_container(id: String, looted: bool, minute: float) -> bool:
	if layout == null or not layout.containers.has(id) or not _time(minute):
		return false
	if containers.has(id) and minute < float(containers[id].minute):
		return false
	containers[id] = {"looted": looted, "minute": minute}
	_update_building_fade(str(layout.containers[id].get("building", "")))
	return true

func observe_region(id: String, activity: String, minute: float) -> bool:
	if not _regions.has(id) or not _time(minute) or activity.length() > 140:
		return false
	if observations.has(id) and minute < float(observations[id].minute):
		return false
	observations[id] = {"activity": activity, "minute": minute}
	return true

func get_container_observations(minute: float) -> Dictionary:
	var result: Dictionary = {}
	for id: String in containers:
		var definition: Dictionary = layout.containers[id]
		var record: Dictionary = containers[id].duplicate(true)
		record["position"] = definition.position
		record["kind"] = definition.kind
		record["building"] = definition.get("building", "")
		record["room"] = definition.get("room", "")
		record["stale"] = minute > float(record.minute) + OBSERVATION_FRESH_MINUTES
		result[id] = record
	return result

func get_region_observations(minute: float) -> Dictionary:
	var result: Dictionary = {}
	for id: String in observations:
		var record: Dictionary = observations[id].duplicate(true)
		record["stale"] = minute > float(record.minute) + OBSERVATION_FRESH_MINUTES
		result[id] = record
	return result

## Detached JSON primitives only. configure(layout) is required before restore.
func to_dict() -> Dictionary:
	var targets: Array = []
	for point: Vector2 in waypoints:
		targets.append([point.x, point.y])
	return {"model": "campaign_map", "version": 3, "layout": _layout_identity(), "state": {
		"visited": visited.duplicate(true), "discovered": discovered.duplicate(true),
		"rooms": rooms.duplicate(true), "containers": containers.duplicate(true),
		"observations": observations.duplicate(true), "waypoints": targets, "active_destination": active_destination,
		"street_cells": _street_cells.duplicate(true), "interior_cells": _interior_cells.duplicate(true),
		"faded_buildings": _faded_buildings.duplicate(true), "minimap_rotates": _minimap_rotates}}

func apply_dict(data: Dictionary) -> Error:
	if not _valid_document(data):
		return ERR_INVALID_DATA
	var state: Dictionary = data.state
	var targets: Array[Vector2] = []
	for point: Array in state.waypoints:
		targets.append(Vector2(float(point[0]), float(point[1])))
	visited = state.visited.duplicate(true)
	discovered = state.discovered.duplicate(true)
	rooms = state.rooms.duplicate(true)
	containers = state.containers.duplicate(true)
	observations = state.observations.duplicate(true)
	waypoints = targets
	active_destination = int(state.get("active_destination", -1))
	var restored_streets: Dictionary = state.get("street_cells", {})
	if _street_cells != restored_streets:
		_street_cells = restored_streets.duplicate(true)
		_street_geometry_dirty = true
	var restored_interiors: Dictionary = state.get("interior_cells", {})
	if _interior_cells != restored_interiors:
		for key: String in _interior_geometry.keys():
			if _interior_cells.get(key, {}) != restored_interiors.get(key, {}):
				_interior_geometry.erase(key)
		_interior_cells = restored_interiors.duplicate(true)
	_minimap_rotates = state.get("minimap_rotates", false)
	_faded_buildings = state.get("faded_buildings", {}).duplicate(true)
	if data.version < 3:
		for id: String in _building_containers:
			_update_building_fade(id)
	return OK

func _layout_identity() -> Dictionary:
	if layout == null:
		return {}
	var bounds: Rect2 = layout.bounds
	return {"seed": layout.seed_value, "bounds": [bounds.position.x, bounds.position.y, bounds.size.x, bounds.size.y]}

func _valid_document(data: Dictionary) -> bool:
	if layout == null or data.size() != 4 or data.get("model") != "campaign_map" \
			or not _number(data.get("version")) or (data.version != 1 and data.version != 2 and data.version != 3):
		return false
	var identity: Variant = data.get("layout")
	if not identity is Dictionary or identity.size() != 2 or not _number(identity.get("seed")) \
			or identity.seed != layout.seed_value or not identity.get("bounds") is Array or identity.bounds.size() != 4:
		return false
	var expected: Array = _layout_identity().bounds
	for i: int in range(4):
		if not _number(identity.bounds[i]) or identity.bounds[i] != expected[i]:
			return false
	var state: Variant = data.get("state")
	if not state is Dictionary or state.size() != (11 if data.version == 3 else 7 if data.version == 2 else 6) or not state.get("waypoints") is Array:
		return false
	# MAX_WAYPOINTS limits new additions, not historical data. Version one
	# legitimately allowed more points: retain them all, including on v3 reload.
	if data.version >= 2:
		var active: Variant = state.get("active_destination")
		if not _number(active) or float(active) != floorf(float(active)) or active < -1 or active >= state.waypoints.size():
			return false
	elif state.has("active_destination"):
		return false
	for field: String in ["visited", "discovered", "rooms", "containers", "observations"]:
		if not state.get(field) is Dictionary:
			return false
	for key: Variant in state.visited:
		if not _valid_cell(key) or not state.visited[key] is bool or not state.visited[key]:
			return false
	for id: Variant in state.discovered:
		if not id is String or not _buildings.has(id) or not state.discovered[id] is bool or not state.discovered[id]:
			return false
	for key: Variant in state.rooms:
		if not key is String or not _room_records.has(key) or not state.rooms[key] is bool or not state.rooms[key]:
			return false
		if not state.discovered.has(_room_records[key].building):
			return false
	for id: Variant in state.containers:
		if not id is String or not layout.containers.has(id):
			return false
		var record: Variant = state.containers[id]
		if not record is Dictionary or record.size() != 2 or not record.get("looted") is bool or not _time(record.get("minute")):
			return false
		var parent: String = str(layout.containers[id].get("building", ""))
		if data.version < 3 and _buildings.has(parent) and not state.discovered.has(parent):
			return false
	for id: Variant in state.observations:
		if not id is String or not _regions.has(id):
			return false
		var record: Variant = state.observations[id]
		if not record is Dictionary or record.size() != 2 or not record.get("activity") is String \
				or record.activity.length() > 140 or not _time(record.get("minute")):
			return false
	for point: Variant in state.waypoints:
		if not point is Array or point.size() != 2 or not _number(point[0]) or not _number(point[1]):
			return false
		if not _inside(Vector2(float(point[0]), float(point[1]))):
			return false
	if data.version == 3 and not _valid_cartography(state):
		return false
	return true

func _valid_cartography(state: Dictionary) -> bool:
	if not state.get("street_cells") is Dictionary or not state.get("interior_cells") is Dictionary \
			or not state.get("faded_buildings") is Dictionary or not state.get("minimap_rotates") is bool:
		return false
	for key: Variant in state.street_cells:
		if not _canonical_index(key, _roads.size()):
			return false
		var cells: Variant = state.street_cells[key]
		var road: Dictionary = _roads[int(key)]
		if not cells is Dictionary or cells.is_empty():
			return false
		var count: int = ceili(road.a.distance_to(road.b) / TRACE_SIZE)
		for cell: Variant in cells:
			if not _canonical_index(cell, count) or not cells[cell] is bool or not cells[cell]:
				return false
	for key: Variant in state.interior_cells:
		if not key is String or not _room_records.has(key) or not state.rooms.has(key):
			return false
		var cells: Variant = state.interior_cells[key]
		if not cells is Dictionary or cells.is_empty():
			return false
		var room: Dictionary = _room_records[key].room
		for cell: Variant in cells:
			if not cell is String or not cells[cell] is bool or not cells[cell]:
				return false
			var parts: PackedStringArray = cell.split(",")
			if parts.size() != 2 or not _canonical_index(parts[0], ceili(room.rect.size.x / TRACE_SIZE)) \
					or not _canonical_index(parts[1], ceili(room.rect.size.y / TRACE_SIZE)):
				return false
	for id: Variant in state.faded_buildings:
		if not id is String or not _buildings.has(id) or not state.faded_buildings[id] is bool or not state.faded_buildings[id]:
			return false
		# A fade is latched only after every container was known; it cannot
		# survive a complete refill or belong to a building without containers.
		var ids: Array = _building_containers.get(id, [])
		if ids.is_empty() or _container_states_match(state.containers, id, false):
			return false
		for container_id: String in ids:
			if not state.containers.has(container_id):
				return false
	for id: String in _building_containers:
		if _container_states_match(state.containers, id, true) and not state.faded_buildings.has(id):
			return false
	return true

func _canonical_index(value: Variant, limit: int) -> bool:
	return value is String and value.is_valid_int() and str(int(value)) == value and int(value) >= 0 and int(value) < limit

func _number(value: Variant) -> bool:
	return (value is int or value is float) and is_finite(float(value))

func _time(value: Variant) -> bool:
	return _number(value) and float(value) >= 0.0

func _valid_cell(key: Variant) -> bool:
	if not key is String:
		return false
	var parts: PackedStringArray = key.split(",")
	if parts.size() != 2 or not parts[0].is_valid_int() or not parts[1].is_valid_int():
		return false
	var x: int = int(parts[0])
	var z: int = int(parts[1])
	return key == "%d,%d" % [x, z] and x >= 0 and z >= 0 \
		and x < ceili(layout.bounds.size.x / CELL_SIZE) and z < ceili(layout.bounds.size.y / CELL_SIZE)

func _room_key(building_id: String, room: Dictionary) -> String:
	return "%s:%d:%s" % [building_id, int(room.floor), str(room.id)]

func _building_size(building: Dictionary) -> Vector2:
	if building.has("size"):
		return building.size
	var rect: Rect2 = Rect2()
	for room: Dictionary in building.rooms:
		rect = rect.merge(room.rect)
	return Vector2(maxf(absf(rect.position.x), absf(rect.end.x)), maxf(absf(rect.position.y), absf(rect.end.y))) * 2.0

func _inside(point: Vector2) -> bool:
	return layout != null and point.is_finite() and layout.bounds.has_point(point)

func _cell_key(point: Vector2) -> String:
	var cell: Vector2i = Vector2i(((point - layout.bounds.position) / CELL_SIZE).floor())
	return "%d,%d" % [cell.x, cell.y]
