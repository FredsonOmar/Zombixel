extends RefCounted
## Bounded local ambient volumes for the currently revealed building floor.
## Ambient-only probes do not cache changing world reflections. SSR stays global.

const FLOOR_HEIGHT := 3.2
const MAX_PROBES := 4
var _active: Dictionary = {}
var _color := Color(0.6, 0.7, 0.8)
var _energy := 0.2

func set_daylight(color: Color, energy: float) -> void:
	_color = color
	_energy = energy
	for entry: Dictionary in _active.values():
		if not is_instance_valid(entry.holder):
			continue
		for probe: Node in entry.holder.get_children():
			probe.ambient_color = _color
			probe.ambient_color_energy = _energy * float(probe.get_meta("sky_access", 1.0))

func sync(buildings: Dictionary, focus: Vector3, enabled: bool) -> void:
	var wanted: Dictionary = {}
	if enabled:
		for value: Variant in buildings.values():
			if not is_instance_valid(value):
				continue
			var building := value as Node3D
			if building == null or not building.is_inside_tree():
				continue
			var state: Vector2i = building.get_meta("cutaway", Vector2i.ZERO)
			var plan: Dictionary = building.get_meta("plan", {})
			if state.x != 1 or plan.is_empty() or state.y < 0 or state.y >= int(plan.get("floors", 0)):
				continue
			var key := building.get_instance_id()
			wanted[key] = true
			var local := building.to_local(focus)
			var cell := Vector2i(floori(local.x / 4.0), floori(local.z / 4.0))
			var entry: Dictionary = _active.get(key, {})
			if not entry.is_empty() and entry.state == state and entry.cell == cell and is_instance_valid(entry.holder):
				continue
			var rooms := _select_rooms(plan, state.y, Vector2(local.x, local.z))
			var ids: Array[String] = []
			for room: Dictionary in rooms:
				ids.append(str(room.id))
			ids.sort()
			if not entry.is_empty() and entry.state == state and entry.ids == ids and is_instance_valid(entry.holder):
				entry.cell = cell
				continue
			_release(key)
			var holder := _build(building, state.y, plan, rooms)
			_active[key] = {"state": state, "cell": cell, "ids": ids, "holder": holder}
	for key: int in _active.keys():
		if not wanted.has(key):
			_release(key)

func _select_rooms(plan: Dictionary, floor_index: int, focus: Vector2) -> Array[Dictionary]:
	var rooms: Array[Dictionary] = []
	for room: Dictionary in plan.get("rooms", []):
		var rect: Rect2 = room.rect
		if int(room.floor) == floor_index and rect.size.x > 0.8 and rect.size.y > 0.8:
			rooms.append(room)
	rooms.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		var da: float = a.rect.get_center().distance_squared_to(focus)
		var db: float = b.rect.get_center().distance_squared_to(focus)
		return str(a.id) < str(b.id) if is_equal_approx(da, db) else da < db)
	if rooms.size() > MAX_PROBES:
		rooms.resize(MAX_PROBES)
	return rooms

func _release(key: int) -> void:
	if not _active.has(key):
		return
	var holder: Variant = _active[key].holder
	if is_instance_valid(holder):
		holder.free()
	_active.erase(key)

func _build(building: Node3D, floor_index: int, plan: Dictionary, rooms: Array[Dictionary]) -> Node3D:
	var holder := Node3D.new()
	holder.name = "LightingInteriorAmbient"
	building.add_child(holder)
	var half: Vector2 = plan.size * 0.5
	for room: Dictionary in rooms:
		var rect: Rect2 = room.rect
		var center := rect.get_center()
		# Perimeter rooms receive more diffuse sky light than deep internal rooms.
		# This is a layout heuristic, not an authored window visibility calculation.
		var perimeter_distance := minf(minf(rect.position.x + half.x, half.x - rect.end.x), minf(rect.position.y + half.y, half.y - rect.end.y))
		var access := lerpf(1.0, 0.58, smoothstep(0.3, 3.0, perimeter_distance))
		var probe := ReflectionProbe.new()
		probe.name = "Ambient_" + str(room.id).validate_node_name()
		probe.position = Vector3(center.x, floor_index * FLOOR_HEIGHT + 1.5, center.y)
		# Stay inside the room, with no influence above the ceiling or across the facade.
		probe.size = Vector3(rect.size.x - 0.14, 2.98, rect.size.y - 0.14)
		probe.interior = true
		probe.ambient_mode = ReflectionProbe.AMBIENT_COLOR
		probe.ambient_color = _color
		probe.ambient_color_energy = _energy * access
		probe.set_meta("sky_access", access)
		probe.intensity = 0.0
		probe.cull_mask = 0
		probe.update_mode = ReflectionProbe.UPDATE_ONCE
		probe.enable_shadows = false
		holder.add_child(probe)
	return holder
