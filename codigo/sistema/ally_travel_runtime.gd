extends Node3D
## Physical adapter only; parent owns authentication, recruitment and tick scheduling.
const Actor = preload("res://codigo/jogador/ally_travel_actor.gd")
var world: Node3D
var state
var nodes: Dictionary = {}
var guardnodes: Dictionary = {}
var hostiles: Array[CharacterBody3D] = []
var motion_status: Dictionary = {}
var _bound_state
var _routes: Dictionary = {}
const FOLLOW_RETRY_SECONDS := 0.5
var _threat_memory: Dictionary = {}
const THREAT_MEMORY_SECONDS := 3.0
# Noise is uncertain, not a confirmed enemy or a new standing order.
var _sound_memory: Dictionary = {}
const SOUND_MEMORY_SECONDS := 2.0
const LOUD_NOISE_RADIUS := 10.0
const ALLY_HEARING_CAP := 12.0
# Missing = never seen, true = direct contact, false = lost contact.
var _lia_contact: Dictionary = {}
var _lia_notice_until := 0
var _blocked_notices: Dictionary = {}

func _ready() -> void: refresh()

func setup(root_world: Node3D, model) -> void:
	world = root_world
	state = model
	refresh()

func dispose() -> void:
	for actor in nodes.values() + guardnodes.values():
		if is_instance_valid(actor):
			remove_child(actor)
			actor.queue_free()
	nodes.clear()
	guardnodes.clear()
	hostiles.clear()
	motion_status.clear()
	_routes.clear()
	_lia_contact.clear()
	_lia_notice_until = 0
	_threat_memory.clear()
	_sound_memory.clear()

func refresh() -> void:
	if state != _bound_state:
		dispose()
		_bound_state = state
	if state == null or world == null: return
	for id in nodes.keys():
		if not state.records.has(id):
			nodes[id].queue_free()
			nodes.erase(id)
			_lia_contact.erase(id)
			_threat_memory.erase(id)
			_sound_memory.erase(id)
			_routes.erase(id)
			motion_status.erase(id)
	for id: String in state.records:
		var record: Dictionary = state.records[id]
		if not nodes.has(id):
			var actor := Actor.new()
			actor.name = "Ally_" + id
			actor.runtime = self
			actor.owner_identity = record.owner
			actor.set_meta("ally_id", id)
			add_child(actor)
			actor.global_position = record.position
			nodes[id] = actor
		var body = nodes[id]
		if record.has("health"): body.health = int(record.health)
		body.active = record.state != "dead"
	_refresh_guards()

func _running() -> bool:
	return world != null and state != null and world.authoritative and not world.simulation_paused() and not state.ended and not world.campaign.ended

func tick(delta: float) -> void:
	if not _running() or delta <= 0 or not is_finite(delta): return
	refresh()
	_age_threat_memory(delta)
	_age_sound_memory(delta)
	# Resolve real arrivals before rolling danger; a resident already at its
	# destination is no longer making a solo journey even in this first tick.
	var returning_lia_id := ""
	for id: String in nodes:
		var record: Dictionary = state.records[id]
		if record.state == "returning":
			var owner = world.survivors.get(record.owner)
			if is_instance_valid(owner) and owner.active:
				record.target = owner.global_position
				if (id == "lia_recruit" or record.name == "Lia") and record.owner == world.get("local_identity"):
					if world.get("network") == null or not world.network.active:
						returning_lia_id = id
		if record.state in ["returning", "to_shelter"]: state.arrive(id, nodes[id].global_position)
	state.tick(delta)
	for pending: Dictionary in state.pending_events(): _try_start_event(pending)
	refresh()
	for id: String in nodes:
		var record: Dictionary = state.records[id]
		var body = nodes[id]
		var direction := Vector3.ZERO
		var cached: Dictionary = _routes.get(id, {})
		if cached.has("retry"):
			cached.retry -= delta
			if cached.retry <= 0.0 or record.state not in ["following", "returning"]:
				_routes.erase(id)
		motion_status[id] = str(record.state)
		if record.state in ["following", "returning"]:
			var owner = world.survivors.get(record.owner)
			if is_instance_valid(owner) and owner.active:
				record.target = owner.global_position
				# Compare with the last failed goal, not the previous frame.
				if cached.has("retry") and cached.retry > 0.0 and (id == "lia_recruit" or record.name == "Lia"):
					if record.owner == world.local_identity and (world.get("network") == null or not world.network.active):
						var shift: Vector3 = record.target - cached.target
						if Vector2(shift.x, shift.z).length() >= 0.5:
							_routes.erase(id)
			else:
				motion_status[id] = "blocked_owner_unavailable"
		if record.state in ["to_shelter", "waiting"] and _shelter_point() == null:
			motion_status[id] = "blocked_shelter_missing"
			if not _blocked_notices.has(id):
				_notice("%s aguardando: abrigo ativo indisponível." % record.name)
				_blocked_notices[id] = true
		else:
			_blocked_notices.erase(id)
		if record.state in ["to_shelter", "returning", "following"] and not str(motion_status[id]).begins_with("blocked"):
			var target: Vector3 = record.target
			if body.global_position.distance_to(target) > float(state.config.arrival_tolerance):
				direction = _route_direction(id, body.global_position, target)
				if direction != Vector3.ZERO: motion_status[id] = "moving"
			if not str(motion_status[id]).begins_with("blocked"):
				direction = _avoid_infected(id, body, direction)
				if motion_status[id] == "moving":
					if record.state == "following" and _single_file(body, direction, target):
						var gap: Vector3 = target - body.global_position
						var forward: Vector3 = world.survivors[record.owner].velocity
						forward.y = 0.0
						var moving_owner := forward.length_squared() > 0.04
						var behind := gap.dot(forward.normalized() if moving_owner else direction)
						var spacing := maxf(1.8, float(state.config.arrival_tolerance))
						var room := behind - spacing
						var advance := clampf(room / (2.6 * delta), 0.0, 1.0)
						if not moving_owner and (world.get("network") == null or not world.network.active):
							# Leave a lateral route free. Brake only behind the stationary player.
							if behind <= 0.0 or absf(gap.dot(direction.cross(Vector3.UP))) >= 0.85:
								advance = 1.0
							else:
								# Keep a minimum approach speed so the last step reaches formation.
								advance = minf(advance, maxf(0.2, room / (spacing * 0.5)))
						direction *= advance
						if direction == Vector3.ZERO: motion_status[id] = "following"
					else:
						direction = _pass_allies(id, body, direction)
		body.drive(delta, direction, 3.6 if motion_status[id] == "fleeing" else 2.6)
		if record.state != "dead":
			state.update_position(id, body.global_position)
			state.arrive(id, body.global_position)
			if id == returning_lia_id and record.state == "following" and motion_status[id] != "fleeing":
				_notice("Lia: Estou com você de novo.")
	# Share fresh sightings once, after all allies have checked direct threats.
	_share_sightings()
	_tick_guards(delta)
	_sync_guards()

func _route_direction(id: String, from: Vector3, target: Vector3) -> Vector3:
	var follows_player: bool = state.records[id].state in ["following", "returning"]
	if follows_player and from.distance_to(target) <= float(state.config.arrival_tolerance):
		return Vector3.ZERO
	var cached: Dictionary = _routes.get(id, {})
	if follows_player and cached.has("retry") and cached.target.distance_to(target) <= 1.0:
		motion_status[id] = cached.reason
		return Vector3.ZERO
	if cached.is_empty() or cached.has("retry") or cached.target.distance_to(target) > 1.0:
		var path := _travel_route(from, target)
		if path.is_empty():
			var layout = world.campaign.layout
			motion_status[id] = "blocked_upper_floor" if absf(target.y - layout.height_at(Vector2(target.x, target.z))) > 1.0 or absf(from.y - layout.height_at(Vector2(from.x, from.z))) > 1.0 else "blocked_route"
			if follows_player:
				_routes[id] = {"target": target, "retry": FOLLOW_RETRY_SECONDS, "reason": motion_status[id]}
			return Vector3.ZERO
		_routes[id] = {"target": target, "path": path, "cursor": 1}
	var route: Dictionary = _routes[id]
	var points: PackedVector3Array = route.path
	while int(route.cursor) < points.size():
		var waypoint: Vector3 = points[int(route.cursor)]
		# A small arrival tolerance can be tighter than the usual waypoint radius.
		if follows_player and int(route.cursor) == points.size() - 1 and waypoint == target and Vector2(from.x - waypoint.x, from.z - waypoint.z).length() > float(state.config.arrival_tolerance): break
		if Vector2(from.x - waypoint.x, from.z - waypoint.z).length() >= 0.25 or absf(from.y - waypoint.y) > 0.45: break
		route.cursor += 1
	if int(route.cursor) >= points.size():
		if follows_player:
			# Replan once. A fresh route stores the exact target, so it cannot recurse again.
			if route.target != target:
				_routes.erase(id)
				return _route_direction(id, from, target)
			_routes[id] = {"target": target, "retry": FOLLOW_RETRY_SECONDS, "reason": "blocked_route"}
		motion_status[id] = "blocked_route"
		return Vector3.ZERO
	var next: Vector3 = points[int(route.cursor)] - from
	next.y = 0.0
	return next.normalized()

func _travel_route(from: Vector3, target: Vector3) -> PackedVector3Array:
	var layout = world.campaign.layout
	var start_building: Dictionary = layout.building_at(Vector2(from.x, from.z))
	var end_building: Dictionary = layout.building_at(Vector2(target.x, target.z))
	var start_stair := _route_stair(from, start_building)
	var end_stair := _route_stair(target, end_building)
	if not start_stair.is_empty() and start_building == end_building and start_stair == end_stair:
		return PackedVector3Array([from, target])
	if not start_stair.is_empty():
		var along: Vector3 = start_stair.end - start_stair.start
		along.y = 0
		along = along.normalized()
		var up := target.y > from.y
		var edge: Vector3 = start_stair.end if up else start_stair.start
		var landing: Vector3 = edge + along * (2.0 if up else -2.0)
		var continuation := _travel_route(landing, target)
		if continuation.is_empty(): return PackedVector3Array()
		var flight := PackedVector3Array([from, edge, landing])
		flight.append_array(continuation)
		return flight
	if not end_stair.is_empty():
		var along: Vector3 = end_stair.end - end_stair.start
		along.y = 0
		along = along.normalized()
		var up := from.y <= float(end_stair.start.y) + 0.45
		var edge: Vector3 = end_stair.start if up else end_stair.end
		var landing: Vector3 = edge + along * (-2.0 if up else 2.0)
		var approach := _travel_route(from, landing)
		if approach.is_empty(): return PackedVector3Array()
		approach.append(edge)
		approach.append(target)
		return approach
	var start_floor := _route_floor(from, start_building)
	var end_floor := _route_floor(target, end_building)
	if start_floor < 0 or end_floor < 0: return PackedVector3Array()
	var result := PackedVector3Array([from])
	if not start_building.is_empty() and start_building == end_building and not start_building.stairs.is_empty():
		return _building_route(start_building, start_floor, end_floor, from, target)
	var at := from
	if start_floor > 0:
		var exit: Vector3 = start_building.entrance + Vector3(0, 0, -1.8)
		var descent := _building_route(start_building, start_floor, 0, at, exit)
		if descent.is_empty(): return PackedVector3Array()
		result.append_array(descent)
		at = exit
	var entrance := target
	if end_floor > 0: entrance = end_building.entrance + Vector3(0, 0, -1.8)
	var ground := _ground_route(Vector2(at.x, at.z), Vector2(entrance.x, entrance.z))
	if ground.is_empty(): return PackedVector3Array()
	for p: Vector2 in ground: result.append(Vector3(p.x, layout.height_at(p), p.y))
	if end_floor > 0:
		var ascent := _building_route(end_building, 0, end_floor, entrance, target)
		if ascent.is_empty(): return PackedVector3Array()
		result.append_array(ascent)
	return result

func _route_stair(point: Vector3, building: Dictionary) -> Dictionary:
	if building.is_empty(): return {}
	for stair: Dictionary in building.stairs:
		var a: Vector2 = Vector2(stair.start.x, stair.start.z)
		var b: Vector2 = Vector2(stair.end.x, stair.end.z)
		var p := Vector2(point.x, point.z)
		var progress := (p - a).dot(b - a) / a.distance_squared_to(b)
		if progress < 0 or progress > 1: continue
		if p.distance_to(a.lerp(b, progress)) > float(stair.width) * 0.5 - 0.35: continue
		if absf(point.y - lerpf(stair.start.y, stair.end.y, progress)) < 0.4: return stair
	return {}

func _route_floor(point: Vector3, building: Dictionary) -> int:
	var layout = world.campaign.layout
	if absf(point.y - layout.height_at(Vector2(point.x, point.z))) < 0.8: return 0
	if building.is_empty(): return -1
	var floor := roundi(point.y / layout.FLOOR_HEIGHT)
	if floor < 0 or floor >= int(building.floors) or absf(point.y - floor * layout.FLOOR_HEIGHT) > 0.45: return -1
	return floor if _floor_passable(building, floor, Vector2(point.x - building.position.x, point.z - building.position.z)) else -1

func _building_route(building: Dictionary, floor: int, destination_floor: int, from: Vector3, target: Vector3) -> PackedVector3Array:
	var result := PackedVector3Array([from])
	var at := from
	while floor != destination_floor:
		var up := floor < destination_floor
		var flight: Dictionary = {}
		for stair: Dictionary in building.stairs:
			if int(stair.floor) == (floor if up else floor - 1):
				flight = stair
				break
		if flight.is_empty(): return PackedVector3Array()
		var along: Vector3 = flight.end - flight.start
		along.y = 0
		along = along.normalized()
		var entry: Vector3 = flight.start - along * 2.0 if up else flight.end + along * 2.0
		var exit: Vector3 = flight.end + along * 2.0 if up else flight.start - along * 2.0
		var walk := _floor_route(building, floor, at, entry)
		if walk.is_empty(): return PackedVector3Array()
		result.append_array(walk)
		result.append(flight.start if up else flight.end)
		result.append(flight.end if up else flight.start)
		result.append(exit)
		at = exit
		floor += 1 if up else -1
	var last := _floor_route(building, floor, at, target)
	if last.is_empty(): return PackedVector3Array()
	result.append_array(last)
	return result

func _floor_passable(building: Dictionary, floor: int, point: Vector2) -> bool:
	# Flat walking must have real slab under the capsule, not just clear walls.
	for wall: Dictionary in building.walls:
		if int(wall.floor) == floor and wall.rect.grow(0.36).has_point(point): return false
	for stair: Dictionary in building.stairs:
		var a: Vector3 = stair.start - building.position
		var b: Vector3 = stair.end - building.position
		var opening := Rect2(Vector2(a.x, a.z), Vector2.ZERO).expand(Vector2(b.x, b.z)).grow(float(stair.width) * 0.5 + 0.36)
		# Leave flights to the explicit vertical edges, including the ground flight.
		if opening.has_point(point): return false
	for offset: Vector2 in [Vector2.ZERO, Vector2(0.36, 0), Vector2(-0.36, 0), Vector2(0, 0.36), Vector2(0, -0.36)]:
		var supported := false
		for slab: Dictionary in building.slabs:
			if int(slab.floor) == floor and slab.rect.has_point(point + offset):
				supported = true
				break
		if not supported: return false
	return true

func _floor_route(building: Dictionary, floor: int, from: Vector3, target: Vector3) -> PackedVector3Array:
	# One bounded building grid; never allocate a grid over the entire world.
	var origin: Vector2 = Vector2(building.position.x, building.position.z)
	var a := Vector2(from.x, from.z) - origin
	var b := Vector2(target.x, target.z) - origin
	if not _floor_passable(building, floor, a) or not _floor_passable(building, floor, b): return PackedVector3Array()
	var half: Vector2 = building.size * 0.5
	var grid := AStarGrid2D.new()
	grid.region = Rect2i(Vector2i((-half).floor()), Vector2i(building.size.ceil()) + Vector2i.ONE)
	grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_NEVER
	grid.update()
	for x in range(grid.region.position.x, grid.region.end.x):
		for z in range(grid.region.position.y, grid.region.end.y):
			grid.set_point_solid(Vector2i(x, z), not _floor_passable(building, floor, Vector2(x, z)))
	var start := Vector2i(a.round())
	var end := Vector2i(b.round())
	if grid.is_point_solid(start) or grid.is_point_solid(end): return PackedVector3Array()
	var points := grid.get_point_path(start, end)
	if points.is_empty(): return PackedVector3Array()
	points.insert(0, a)
	points.append(b)
	var result := PackedVector3Array()
	for i in range(points.size()):
		if i > 0:
			var distance: float = points[i - 1].distance_to(points[i])
			for sample in range(1, ceili(distance / 0.2) + 1):
				if not _floor_passable(building, floor, points[i - 1].lerp(points[i], minf(1.0, sample * 0.2 / distance))): return PackedVector3Array()
		result.append(Vector3(origin.x + points[i].x, floor * world.campaign.layout.FLOOR_HEIGHT, origin.y + points[i].y))
	return result

func _ground_route(from: Vector2, target: Vector2) -> PackedVector2Array:
	var layout = world.campaign.layout
	if from.distance_to(target) <= 256.0:
		return layout.local_route(from, target)
	var starts: Array[Vector2] = layout._road_access(from)
	var ends: Array[Vector2] = layout._road_access(target)
	if starts.is_empty() or ends.is_empty(): return PackedVector2Array()
	var graph := AStar2D.new()
	var ids: Dictionary = {}
	for point: Vector2 in layout._road_nodes:
		ids[point] = ids.size()
		graph.add_point(ids[point], point)
	if not ids.has(starts[0]) or not ids.has(ends[0]): return PackedVector2Array()
	for point: Vector2 in layout._road_nodes:
		for neighbor: Vector2 in layout._road_nodes[point]:
			if ids.has(neighbor) and not graph.are_points_connected(ids[point], ids[neighbor]):
				graph.connect_points(ids[point], ids[neighbor])
	var arterial := graph.get_point_path(ids[starts[0]], ids[ends[0]])
	if arterial.is_empty(): return PackedVector2Array()
	var result: PackedVector2Array = layout.local_route(from, starts[0])
	result.append_array(arterial)
	result.append_array(layout.local_route(ends[0], target))
	return result

func _los(from: Vector3, target: Vector3) -> bool:
	var height := Vector3(0, 0.45, 0)
	var query := PhysicsRayQueryParameters3D.create(from + height, target + height, 1)
	return get_world_3d().direct_space_state.intersect_ray(query).is_empty()

func interact(identity: String) -> String:
	if not _running(): return ""
	var owner = world.survivors.get(identity)
	if not is_instance_valid(owner): return ""
	var closest := ""
	var distance := 2.5
	for id: String in nodes:
		if state.records[id].owner != identity or state.records[id].state == "dead": continue
		var point: Vector3 = nodes[id].global_position
		var d: float = owner.global_position.distance_to(point)
		if d <= distance and _los(owner.global_position, point):
			closest = id
			distance = d
	if not closest.is_empty():
		face_conversation(identity, closest)
	return closest

# Use the already accepted participant. Opening the allies tab alone is not a conversation.
func face_conversation(identity: String, id: String) -> void:
	if not nodes.has(id) or not state.records.has(id): return
	var record: Dictionary = state.records[id]
	if id != "lia_recruit" and record.name != "Lia": return
	if record.owner != identity or record.state not in ["following", "waiting"]: return
	if not _running() or identity != world.local_identity: return
	var network := world.get("network") as Node
	if is_instance_valid(network) and network.active: return
	var owner = world.survivors.get(identity)
	if not is_instance_valid(owner) or not owner.active: return
	if _threat_memory.has(id) or _sound_memory.has(id): return
	if motion_status.get(id, record.state) not in ["following", "waiting"]: return
	nodes[id].glance_at(owner.global_position)

func _shelter_point() -> Variant:
	if world.campaign.shelter.is_empty(): return null
	if world.has_method("ally_shelter_point"): return world.ally_shelter_point()
	return world.campaign.shelter.position

func _try_start_event(pending: Dictionary) -> void:
	var id: String = pending.ally_id
	if not nodes.has(id): return
	var origin: Vector3 = nodes[id].global_position
	var positions: Array[Vector3] = []
	# Two threats is an explicitly provisional presentation choice, within model's 1..4 bound.
	for i in range(16):
		var angle := float(i) * TAU / 16.0
		var candidate := origin + Vector3(cos(angle), 0, sin(angle)) * (4.5 + float(i % 3))
		var point = _free_ground(candidate)
		if point == null or not _los(origin, point): continue
		var separated := true
		for prior: Vector3 in positions:
			if prior.distance_to(point) < 2.0: separated = false
		if not separated: continue
		positions.append(point)
		if positions.size() >= 2: break
	if positions.is_empty():
		motion_status[id] = "blocked_event_spawn"
		return
	var guards: Dictionary = {}
	for i in range(positions.size()):
		guards["%s_g%d" % [pending.id, i]] = {"position": positions[i], "health": 60 if pending.kind == "kidnapped" else 50, "kind": "hostile" if pending.kind == "kidnapped" else "walker", "dead": false}
	var radius: float = float(state.config.approx_radius) * 0.5
	var approximate := origin + Vector3(radius, 0, radius * 0.2)
	if not world.campaign.layout.bounds.has_point(Vector2(approximate.x, approximate.z)):
		approximate = origin - Vector3(radius, 0, radius * 0.2)
	if not state.start_event(id, str(pending.kind), origin, approximate, guards): return
	_routes.erase(id)
	_refresh_guards()
	_notice("%s: pedido de socorro; localização aproximada. Resgate necessário." % state.records[id].name)

func _free_ground(candidate: Vector3) -> Variant:
	var layout = world.campaign.layout
	var p := Vector2(candidate.x, candidate.z)
	if not layout.passable(p): return null
	var ground: float = layout.height_at(p)
	# No threats materialize on roofs, unsupported terrain or a different floor.
	if absf(ground - candidate.y) > 0.8: return null
	var ray := PhysicsRayQueryParameters3D.create(Vector3(candidate.x, ground + 0.8, candidate.z), Vector3(candidate.x, ground - 0.5, candidate.z), 1)
	var hit := get_world_3d().direct_space_state.intersect_ray(ray)
	if hit.is_empty() or hit.normal.y < 0.7 or absf(hit.position.y - ground) > 0.3: return null
	var point: Vector3 = hit.position
	var shape := CapsuleShape3D.new()
	shape.radius = 0.3
	shape.height = 0.85
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = shape
	query.transform = Transform3D(Basis.IDENTITY, point + Vector3(0, 0.5, 0))
	query.collision_mask = 1 | 2 | 4
	if not get_world_3d().direct_space_state.intersect_shape(query, 1).is_empty(): return null
	return point

func _refresh_guards() -> void:
	var expected: Dictionary = {}
	hostiles.clear()
	for id: String in state.records:
		var record: Dictionary = state.records[id]
		if record.event.is_empty(): continue
		for guard_id: String in record.event.guards:
			expected[guard_id] = true
			var saved: Dictionary = record.event.guards[guard_id]
			if not guardnodes.has(guard_id):
				var body := Actor.new()
				body.name = "Guard_" + guard_id
				body.role = saved.kind
				body.infected_type = "walker" if saved.kind == "walker" else "hostile"
				body.actor_kind = "infected" if saved.kind == "walker" else "survivor"
				body.runtime = self
				body.set_meta("guard_id", guard_id)
				body.set_meta("event_ally_id", id)
				add_child(body)
				body.global_position = saved.position
				body.aim_direction = (saved.position - record.position).normalized()
				guardnodes[guard_id] = body
			var guard = guardnodes[guard_id]
			guard.health = int(saved.health)
			guard.active = not saved.dead
			if guard.active: hostiles.append(guard)
	for guard_id: String in guardnodes.keys():
		if not expected.has(guard_id):
			guardnodes[guard_id].queue_free()
			guardnodes.erase(guard_id)

func _sync_guards() -> void:
	for id: String in state.records:
		var event: Dictionary = state.records[id].event
		if event.is_empty(): continue
		var guards: Dictionary = {}
		for guard_id: String in event.guards:
			if not guardnodes.has(guard_id): continue
			var body = guardnodes[guard_id]
			guards[guard_id] = {"position": body.global_position, "health": body.health, "kind": body.role, "dead": not body.active}
		if not state.update_guards(id, event.id, guards):
			push_error("Ally runtime failed to publish event guards: " + id)

func _tick_guards(delta: float) -> void:
	for guard in guardnodes.values():
		var target: CharacterBody3D
		var distance := INF
		for candidate in world.survivors.values():
			if not is_instance_valid(candidate) or candidate.get("active") == false: continue
			var d: float = candidate.global_position.distance_to(guard.global_position)
			if d < distance and _guard_sees(guard, candidate):
				target = candidate
				distance = d
		var direction := Vector3.ZERO
		if target != null:
			guard.alert_state = "chase"
			guard.memory_time = 4.0
			guard.investigation_target = target.global_position
			if distance <= 1.05 and guard.cooldown <= 0 and not guard.attack_pending and guard.active and guard.stun_time <= 0 and guard.knockdown_time <= 0:
				guard.attack_time = 0.7
				guard.cooldown = 1.6
				guard.attack_pending = true
				guard.attack_target = target
		else:
			guard.memory_time = maxf(0, guard.memory_time - delta)
			guard.alert_state = "investigate" if guard.memory_time > 0 else "idle"
		if guard.memory_time > 0 and distance > 1.05:
			var offset: Vector3 = guard.investigation_target - guard.global_position
			offset.y = 0
			if offset.length() > 0.4: direction = _steer_safe(guard, offset.normalized())
		guard.drive(delta, direction, 1.05 if guard.role == "walker" else 2.6)
		if guard.attack_pending and guard.attack_time <= 0.18:
			guard.attack_pending = false
			var victim = guard.attack_target
			if guard.active and guard.knockdown_time <= 0 and guard.stun_time <= 0 and is_instance_valid(victim) and victim.get("active") != false and guard.global_position.distance_to(victim.global_position) <= 1.15 and _los(guard.global_position, victim.global_position):
				_guard_impact(guard, victim)

func _guard_impact(guard, victim) -> void:
	for identity: String in world.survivors:
		if world.survivors[identity] != victim: continue
		# Reuse campaign combat's real dodge/defense handling when available.
		var contexts = world.get("contexts")
		if contexts is Dictionary and contexts.has(identity) and contexts[identity].has_method("enemy_attack"):
			contexts[identity].enemy_attack(guard)
		else:
			world.receive_damage(identity, 12)
		return

func _steer_safe(body, direction: Vector3) -> Vector3:
	for angle: float in [0.0, PI / 4, -PI / 4, PI / 2, -PI / 2]:
		var candidate := direction.rotated(Vector3.UP, angle)
		var end: Vector3 = body.global_position + candidate * 0.85
		if world.campaign.layout.passable(Vector2(end.x, end.z)) and _los(body.global_position, end): return candidate
	return Vector3.ZERO

# Short-lived perception only: no enemy references, save data or replicated orders.
func _age_threat_memory(delta: float) -> void:
	for id: String in _threat_memory.keys():
		var record: Dictionary = state.records.get(id, {})
		var memory: Dictionary = _threat_memory[id]
		memory.remaining -= delta
		if memory.remaining <= 0.0 or record.get("state") not in ["following", "returning", "to_shelter", "waiting"]:
			_threat_memory.erase(id)

func _avoid_remembered_threat(id: String, body, desired: Vector3) -> Vector3:
	if not _threat_memory.has(id): return desired
	var point: Vector3 = _threat_memory[id].position
	var away: Vector3 = body.global_position - point
	if absf(away.y) > 1.4 or away.length() >= 11.0: return desired
	away.y = 0.0
	away = away.normalized()
	# Continue safe orders; only interrupt a direction toward the last sighting.
	if desired.dot(-away) <= 0.1: return desired
	_routes.erase(id)
	motion_status[id] = "warned" if _threat_memory[id].get("shared", false) else "avoiding"
	var detour := _steer_safe(body, away.rotated(Vector3.UP, PI / 3))
	# A blocked detour must not steer back into the remembered danger.
	return detour if detour.dot(away) >= 0.0 else Vector3.ZERO


func _age_sound_memory(delta: float) -> void:
	for id: String in _sound_memory.keys():
		var record: Dictionary = state.records.get(id, {})
		var memory: Dictionary = _sound_memory[id]
		memory.remaining -= delta
		if memory.remaining <= 0.0 or record.get("state") not in ["following", "returning", "to_shelter", "waiting"]:
			_sound_memory.erase(id)

func _sound_caution(id: String, body, desired: Vector3) -> Vector3:
	if not _sound_memory.has(id): return desired
	var offset: Vector3 = _sound_memory[id].position - body.global_position
	if absf(offset.y) > 1.4 or offset.length() > ALLY_HEARING_CAP: return desired
	offset.y = 0.0
	if desired.dot(offset.normalized()) <= 0.1: return desired
	# Keep progressing toward the order, even during repeated gunfire.
	motion_status[id] = "investigating_noise"
	return desired * 0.5

func _update_lia_contact(reports: Array[String]) -> void:
	var network := world.get("network") as Node
	if is_instance_valid(network) and network.active:
		_lia_contact.clear()
		return
	for id: String in _lia_contact.keys():
		if not nodes.has(id) or not state.records.has(id) or not nodes[id].active or not state.records[id].event.is_empty() or state.records[id].owner != world.local_identity:
			_lia_contact.erase(id)
		elif id not in reports:
			_lia_contact[id] = false
	for id: String in reports:
		var record: Dictionary = state.records[id]
		if id != "lia_recruit" and record.name != "Lia": continue
		if record.owner != world.local_identity: continue
		# Consume the transition even when another message owns the notice slot.
		var regained: bool = _lia_contact.has(id) and not _lia_contact[id]
		_lia_contact[id] = true
		if not regained: continue
		var now := Time.get_ticks_msec()
		if now < _lia_notice_until: continue
		var hud = world.get("hud")
		if is_instance_valid(hud) and now < hud._notice_until: continue
		_lia_notice_until = now + (hud.NOTICE_DURATION_MSEC if is_instance_valid(hud) else 4000)
		_notice("Lia: Vi um infectado de novo!")

func _share_sightings() -> void:
	var reports: Array[String] = []
	for id: String in _threat_memory:
		var memory: Dictionary = _threat_memory[id]
		if nodes.has(id) and state.records.has(id) and memory.remaining == THREAT_MEMORY_SECONDS and not memory.get("shared", false) and state.records[id].event.is_empty() and nodes[id].active:
			reports.append(id)
	_update_lia_contact(reports)
	if reports.is_empty(): return
	reports.sort()
	for id: String in nodes:
		var body = nodes[id]
		if not body.active or not state.records[id].event.is_empty(): continue
		var prior: Dictionary = _threat_memory.get(id, {})
		if not prior.is_empty() and not prior.get("shared", false): continue
		var closest := INF
		for source in reports:
			var witness = nodes[source]
			if witness.owner_identity != body.owner_identity: continue
			var point: Vector3 = _threat_memory[source].position
			var origin: Vector3 = body.global_position
			if absf(origin.y - witness.global_position.y) > 1.4 or absf(origin.y - point.y) > 1.4: continue
			if origin.distance_squared_to(witness.global_position) > 36.0 or not _los(origin, witness.global_position): continue
			var distance := origin.distance_squared_to(point)
			if distance >= closest: continue
			closest = distance
			_threat_memory[id] = {"position": point, "remaining": THREAT_MEMORY_SECONDS, "shared": true}

# Yield sideways only while closing in. Keep forward progress in narrow passages.
func _clear_step(body: CharacterBody3D, motion: Vector3) -> bool:
	# A floor contact during recovery does not block a horizontal stride.
	var hit := KinematicCollision3D.new()
	if not body.test_move(body.global_transform, motion, hit, 0.001, false, 4):
		return true
	for index in hit.get_collision_count():
		if hit.get_normal(index).dot(Vector3.UP) < cos(body.floor_max_angle):
			return false
	return true

# Keep the route through corners and allow normal recovery if the next step is blocked.
func _single_file(body: CharacterBody3D, direction: Vector3, target: Vector3) -> bool:
	var origin := body.global_position
	var offset := target - origin
	if absf(offset.y) > 0.85 or offset.length_squared() > 9.0: return false
	if not _los(origin, target) or not _clear_step(body, direction * 0.45): return false
	var side := direction.cross(Vector3.UP) * 0.85
	return not _clear_step(body, side) and not _clear_step(body, -side)

func _pass_allies(id: String, body, desired: Vector3) -> Vector3:
	var origin: Vector3 = body.global_position
	var right := desired.cross(Vector3.UP)
	var first := 0.55
	var result := desired
	for other_id: String in nodes:
		if other_id == id: continue
		var other = nodes[other_id]
		if not other.active: continue
		var offset: Vector3 = other.global_position - origin
		if absf(offset.y) > 0.85 or offset.length_squared() > 9.0 or offset.dot(desired) <= 0.0: continue
		offset.y = 0.0
		var closing: Vector3 = desired * 2.6 - other.velocity
		closing.y = 0.0
		if closing.length_squared() < 0.01: continue
		var time := offset.dot(closing) / closing.length_squared()
		if time <= 0.0 or time >= first: continue
		var gap := offset - closing * time
		if gap.length_squared() >= 0.64 or not _los(origin, other.global_position): continue
		var side := -right if gap.dot(right) > 0.05 else right
		var candidate := (desired + side).normalized()
		var end := origin + candidate * 0.85
		if not world.campaign.layout.passable(Vector2(end.x, end.z)) or not _los(origin, end) or not _clear_step(body, candidate * 0.85): continue
		first = time
		result = candidate
	return result

func _avoid_infected(id: String, body, desired: Vector3) -> Vector3:
	var nearest
	var distance := INF
	for enemy in world.enemies:
		if not is_instance_valid(enemy) or not enemy.active: continue
		if absf(body.global_position.y - enemy.global_position.y) > 1.4: continue
		var d: float = body.global_position.distance_to(enemy.global_position)
		if d < distance and d < 11.0 and _los(body.global_position, enemy.global_position):
			nearest = enemy
			distance = d
	if nearest == null:
		var remembered := _avoid_remembered_threat(id, body, desired)
		if remembered != desired: return remembered
		return _sound_caution(id, body, desired)
	var sight := 7.5
	var context = nearest.get("home")
	if is_instance_valid(context) and context.has_method("sight_range"): sight = context.sight_range(nearest.infected_type)
	var away: Vector3 = body.global_position - nearest.global_position
	away.y = 0
	away = away.normalized()
	_routes.erase(id)
	if distance <= sight:
		_threat_memory[id] = {"position": nearest.global_position, "remaining": THREAT_MEMORY_SECONDS}
		motion_status[id] = "fleeing"
		if nearest.has_method("hear_noise"): nearest.hear_noise(body.global_position, sight)
		return _steer_safe(body, away)
	if desired.dot(-away) > 0.1:
		motion_status[id] = "avoiding"
		return _steer_safe(body, away.rotated(Vector3.UP, PI / 3))
	# A distant infected outside the route does not clear a recent danger.
	return _avoid_remembered_threat(id, body, desired)

func _guard_sees(guard, target) -> bool:
	if not guard.active or not is_instance_valid(target): return false
	var offset: Vector3 = target.global_position - guard.global_position
	if absf(offset.y) > 1.4 or offset.length() > 7.5: return false
	if target.has_method("is_crouching") and target.is_crouching() and offset.length() > 0.8 and guard.aim_direction.dot(offset.normalized()) < 0.1:
		return false
	return _los(guard.global_position, target.global_position)

func can_rescue(id: String, identity: String) -> bool:
	if not _running() or not nodes.has(id) or not state.records.has(id) or _shelter_point() == null: return false
	var record: Dictionary = state.records[id]
	var owner = world.survivors.get(identity)
	if record.owner != identity or record.state not in ["kidnapped", "trapped"] or record.event.is_empty() or record.event.remaining <= 0 or not is_instance_valid(owner): return false
	if owner.get("active") == false or owner.global_position.distance_to(nodes[id].global_position) > 2.5 or not _los(owner.global_position, nodes[id].global_position): return false
	var alive := false
	for guard_id: String in record.event.guards:
		if not guardnodes.has(guard_id): return false
		var guard = guardnodes[guard_id]
		if not guard.active: continue
		alive = true
		if _guard_sees(guard, owner) or (guard.alert_state != "idle" and guard.memory_time > 0 and guard.global_position.distance_to(owner.global_position) < 12.0): return false
	if not alive: return true
	return record.state == "kidnapped" and owner.has_method("is_crouching") and owner.is_crouching()

func _rescue_verification(id: String, event_id: String, identity: String) -> bool:
	return state.records.has(id) and not state.records[id].event.is_empty() and state.records[id].event.id == event_id and can_rescue(id, identity)

func rescue(id: String, identity: String) -> bool:
	if not can_rescue(id, identity):
		if _shelter_point() == null: _notice("Resgate indisponível: nenhum abrigo ativo.")
		return false
	var event_id: String = state.records[id].event.id
	_sync_guards()
	var success: bool = state.rescue(id, identity, event_id, _rescue_verification.bind(identity), _shelter_point())
	if success:
		_routes.erase(id)
		refresh()
		_notice("%s resgatado; seguindo para o abrigo ativo." % state.records[id].name)
	return success

func damage_guard(body: CharacterBody3D, amount: int, _identity: String = "") -> void:
	if not _running() or not is_instance_valid(body) or not body in hostiles or amount < 0: return
	if amount > 0: body.take_damage(amount)
	_sync_guards()
	if not body.active: hostiles.erase(body)

func hear_noise(origin: Vector3, radius: float) -> void:
	if not _running() or not origin.is_finite() or not is_finite(radius) or radius <= 0.0: return
	for body in hostiles:
		if is_instance_valid(body): body.hear_noise(origin, radius)
	hear_ally_noise(origin, radius)

# Campaign already dispatches noise to infected and guards. This entry
# point lets it notify allies without changing or duplicating that dispatch.
func hear_ally_noise(origin: Vector3, radius: float) -> void:
	if not _running() or not origin.is_finite() or not is_finite(radius) or radius <= 0.0: return
	# Current campaign noise events have no source/type. Ignore ordinary
	# footsteps (even sprinting); a loud event is only a reason for caution.
	if radius < LOUD_NOISE_RADIUS: return
	for id: String in nodes:
		var record: Dictionary = state.records.get(id, {})
		if record.get("state") not in ["following", "returning", "to_shelter", "waiting"]: continue
		var body = nodes[id]
		if not is_instance_valid(body) or not body.active: continue
		var offset: Vector3 = origin - body.global_position
		var reach := minf(radius, ALLY_HEARING_CAP)
		if absf(offset.y) > 1.4 or offset.length() > reach: continue
		if not _los(body.global_position, origin): reach *= 0.5
		if offset.length() > reach: continue
		_sound_memory[id] = {"position": origin, "remaining": SOUND_MEMORY_SECONDS}

func _notice(text: String) -> void:
	if world.has_method("_show_notice"): world._show_notice(text)
