extends RefCounted
## Persistent travel authority only. Parent owns actors, physical danger and rescue checks.
## Tuning defaults are provisional; rare events remain OFF until explicitly configured.
const MAX_ALLIES := 32 # Validation/packet safety bound, not a balancing decision.
const MAX_GUARDS := 4
const DEFAULT_CONFIG := {"enabled": false, "rate_per_second": 0.0, "trapped_timeout": 120.0, "kidnapped_timeout": 120.0, "approx_radius": 30.0, "arrival_tolerance": 1.5}
const STATES := ["following", "to_shelter", "waiting", "returning", "trapped", "kidnapped", "dead"]
var layout
var allowed_owners: Array = []
var records: Dictionary = {}
var config: Dictionary = DEFAULT_CONFIG.duplicate(true)
var ended := false
var next_event_id := 1
var active_owner: Callable
var random_source: Callable

func setup(world_layout, owners: Array, options: Dictionary = {}) -> bool:
	if world_layout == null or not _owners_valid(owners):
		return false
	var candidate: Dictionary = DEFAULT_CONFIG.duplicate(true)
	candidate.merge(options, true)
	if not _config_valid(candidate):
		return false
	layout = world_layout
	allowed_owners = owners.duplicate()
	config = candidate
	reset()
	return true

func reset() -> void:
	records.clear()
	ended = false
	next_event_id = 1

func configure(options: Dictionary) -> bool:
	var candidate: Dictionary = config.duplicate(true)
	candidate.merge(options, true)
	if ended or not _config_valid(candidate):
		return false
	config = candidate
	return true

func register_ally(id: String, ally_name: String, owner: String, position: Vector3) -> bool:
	if ended or records.size() >= MAX_ALLIES or records.has(id) or not _id(id) or not _text(ally_name, 80) or not _owner(owner) or not _position(position):
		return false
	records[id] = {"id": id, "name": ally_name, "owner": owner, "state": "following", "health": 100, "position": position, "target": position, "shelter": position, "event": {}, "pending": {}}
	return true

func _authorized(id: String, owner: String) -> bool:
	return not ended and records.has(id) and records[id].owner == owner and _owner(owner) and records[id].state != "dead"

func send(id: String, owner: String, shelter_point: Vector3) -> bool:
	if not _authorized(id, owner) or records[id].state not in ["following", "waiting", "returning", "to_shelter"] or not _position(shelter_point):
		return false
	var r: Dictionary = records[id]
	r.state = "to_shelter"
	r.target = shelter_point
	r.shelter = shelter_point
	r.pending = {}
	return true

func call_ally(id: String, owner: String, group_point: Vector3) -> bool:
	if not _authorized(id, owner) or records[id].state != "waiting" or not _position(group_point):
		return false
	records[id].state = "returning"
	records[id].target = group_point
	return true

func update_position(id: String, actual_position: Vector3) -> bool:
	if ended or not records.has(id) or records[id].state == "dead" or not _position(actual_position):
		return false
	records[id].position = actual_position
	return true

func arrive(id: String, actual_position: Vector3) -> bool:
	if ended or not records.has(id) or not _position(actual_position):
		return false
	var r: Dictionary = records[id]
	if r.state not in ["to_shelter", "returning"] or actual_position.distance_to(r.target) > float(config.arrival_tolerance):
		return false
	r.position = actual_position
	r.state = "waiting" if r.state == "to_shelter" else "following"
	r.pending = {}
	return true

func tick(delta: float) -> Array:
	if ended or not is_finite(delta) or delta <= 0.0:
		return pending_events()
	for id in records.keys():
		var r: Dictionary = records[id]
		if r.state in ["trapped", "kidnapped"]:
			r.event.remaining = maxf(0.0, float(r.event.remaining) - delta)
			if r.event.remaining <= 0.0:
				mark_dead(id)
		elif config.enabled and float(config.rate_per_second) > 0.0 and r.state in ["to_shelter", "returning"] and r.pending.is_empty() and next_event_id < 1000000000:
			var roll := _roll()
			if roll >= 0.0 and roll < 1.0 - exp(-float(config.rate_per_second) * delta):
				var kind_roll := _roll()
				if kind_roll < 0.0:
					continue
				r.pending = {"id": "event-%d" % next_event_id, "ally_id": id, "kind": "trapped" if kind_roll < 0.5 else "kidnapped"}
				next_event_id += 1
	return pending_events()

func _roll() -> float:
	var value: Variant = random_source.call() if random_source.is_valid() else randf()
	return float(value) if _number(value, 0.0, 0.9999999999999999) else -1.0

func pending_events() -> Array:
	var result: Array = []
	for r in records.values():
		if not r.pending.is_empty():
			result.append(r.pending.duplicate(true))
	return result

func start_event(id: String, kind: String, actual_position: Vector3, approximate_position: Vector3, guards: Dictionary) -> bool:
	if ended or not records.has(id) or kind not in ["trapped", "kidnapped"] or not _position(actual_position) or not _position(approximate_position):
		return false
	var r: Dictionary = records[id]
	if r.state not in ["to_shelter", "returning"] or r.pending.is_empty() or r.pending.kind != kind or actual_position.distance_to(approximate_position) > float(config.approx_radius) or not _guards_valid(guards, kind):
		return false
	# The runtime indexes physical guards globally, including defeated guards.
	# Reject a reused identity before consuming the pending rescue.
	for other: Dictionary in records.values():
		if other.event.is_empty():
			continue
		for guard_id in guards:
			if other.event.guards.has(guard_id):
				return false
	var living := false
	for guard: Dictionary in guards.values():
		living = living or not guard.dead
	if not living:
		return false
	r.position = actual_position
	r.event = {"id": r.pending.id, "kind": kind, "remaining": float(config[kind + "_timeout"]), "approx_position": approximate_position, "guards": guards.duplicate(true)}
	r.state = kind
	r.pending = {}
	return true

func update_guards(id: String, event_id: String, guards: Dictionary) -> bool:
	if ended or not records.has(id) or records[id].event.is_empty() or records[id].event.id != event_id:
		return false
	var event: Dictionary = records[id].event
	if not _guards_valid(guards, event.kind) or guards.size() != event.guards.size():
		return false
	for guard_id in guards:
		if not event.guards.has(guard_id) or guards[guard_id].kind != event.guards[guard_id].kind or guards[guard_id].health > event.guards[guard_id].health or (event.guards[guard_id].dead and not guards[guard_id].dead):
			return false
	event.guards = guards.duplicate(true)
	return true

func rescue(id: String, owner: String, event_id: String, verification: Callable, shelter_point: Vector3) -> bool:
	if not _rescuable(id, owner, event_id) or not _position(shelter_point) or not verification.is_valid():
		return false
	if verification.call(id, event_id) != true or not _rescuable(id, owner, event_id):
		return false
	var r: Dictionary = records[id]
	r.state = "to_shelter"
	r.target = shelter_point
	r.shelter = shelter_point
	r.event = {}
	r.pending = {}
	return true

func _rescuable(id: String, owner: String, event_id: String) -> bool:
	return _authorized(id, owner) and records[id].state in ["trapped", "kidnapped"] and not records[id].event.is_empty() and records[id].event.id == event_id and records[id].event.remaining > 0.0

func damage(id: String, amount: float) -> bool:
	if ended or not records.has(id) or records[id].state == "dead" or not is_finite(amount) or amount <= 0.0:
		return false
	records[id].health = maxi(0, int(records[id].health) - ceili(minf(amount, 100.0)))
	if records[id].health == 0:
		mark_dead(id)
	return true

func mark_dead(id: String) -> bool:
	if ended or not records.has(id) or records[id].state == "dead":
		return false
	records[id].state = "dead"
	records[id].health = 0
	records[id].pending = {}
	records[id].event = {}
	return true

func _guards_valid(guards: Dictionary, event_kind: String) -> bool:
	if guards.is_empty() or guards.size() > MAX_GUARDS:
		return false
	for id in guards:
		var g: Variant = guards[id]
		if not _id(id) or not _keys(g, ["position", "health", "kind", "dead"]):
			return false
		if not g.position is Vector3 or not _position(g.position) or not _integer(g.health, 0, 100000) or not g.dead is bool or g.dead != (g.health == 0):
			return false
		if g.kind != ("walker" if event_kind == "trapped" else "hostile"):
			return false
	return true

func _integer(value: Variant, low: int, high: int) -> bool:
	return _number(value, low, high) and float(value) == floor(float(value))

func to_dict() -> Dictionary:
	return {"version": 1, "config": config.duplicate(true), "ended": ended, "next_event_id": next_event_id, "records": _encode(records)}

func _encode(value: Variant) -> Variant:
	if value is Vector3:
		return [value.x, value.y, value.z]
	if value is Dictionary:
		var result := {}
		for key in value:
			result[key] = _encode(value[key])
		return result
	return value

func from_dict(data: Variant, world_layout, owners: Array) -> bool:
	if not _keys(data, ["version", "config", "ended", "next_event_id", "records"]):
		return false
	if not _number(data.version, 1, 1) or not data.config is Dictionary or not data.ended is bool or not _integer(data.next_event_id, 1, 1000000000) or not data.records is Dictionary or data.records.size() > MAX_ALLIES:
		return false
	if not _config_valid(data.config):
		return false
	var candidate = get_script().new()
	if not candidate.setup(world_layout, owners, data.config):
		return false
	var seen_events := {}
	var seen_guards := {}
	for id in data.records:
		if not _id(id):
			return false
		var r: Dictionary = candidate._decode_record(id, data.records[id], int(data.next_event_id))
		if r.is_empty():
			return false
		for event: Dictionary in [r.event, r.pending]:
			if not event.is_empty():
				if seen_events.has(event.id):
					return false
				seen_events[event.id] = true
		if not r.event.is_empty():
			for guard_id in r.event.guards:
				if seen_guards.has(guard_id):
					return false
				seen_guards[guard_id] = true
		candidate.records[id] = r
	# No live field, owner list, config or callback is replaced before complete validation.
	layout = world_layout
	allowed_owners = owners.duplicate()
	config = candidate.config
	records = candidate.records
	ended = data.ended
	next_event_id = int(data.next_event_id)
	return true

func _decode_record(id: String, value: Variant, counter: int) -> Dictionary:
	if not _keys(value, ["id", "name", "owner", "state", "health", "position", "target", "shelter", "event", "pending"]):
		return {}
	if value.id != id or not _text(value.name, 80) or not value.owner is String or not value.owner in allowed_owners or not value.state is String or not value.state in STATES or not _integer(value.health, 0, 100):
		return {}
	if (value.state == "dead") != (value.health == 0) or not value.event is Dictionary or not value.pending is Dictionary:
		return {}
	var r: Dictionary = value.duplicate(true)
	for key in ["position", "target", "shelter"]:
		if not _serialized_position(r[key]):
			return {}
		r[key] = _vector(r[key])
	r.health = int(r.health)
	var danger: bool = r.state in ["trapped", "kidnapped"]
	if danger != not r.event.is_empty():
		return {}
	if danger:
		var e: Dictionary = r.event
		if not _keys(e, ["id", "kind", "remaining", "approx_position", "guards"]):
			return {}
		if not _event_id(e.id, counter) or e.kind != r.state or not _number(e.remaining, 0.0, 86400) or float(e.remaining) <= 0.0 or not _serialized_position(e.approx_position) or not e.guards is Dictionary or e.guards.size() > MAX_GUARDS:
			return {}
		e.approx_position = _vector(e.approx_position)
		if e.approx_position.distance_to(r.position) > float(config.approx_radius):
			return {}
		for guard_id in e.guards:
			var g: Variant = e.guards[guard_id]
			if not _keys(g, ["position", "health", "kind", "dead"]) or not _serialized_position(g.position):
				return {}
			g.position = _vector(g.position)
		if not _guards_valid(e.guards, e.kind):
			return {}
		for g: Dictionary in e.guards.values():
			g.health = int(g.health)
	if not r.pending.is_empty():
		var p: Dictionary = r.pending
		if not r.state in ["to_shelter", "returning"] or not _keys(p, ["id", "ally_id", "kind"]):
			return {}
		if not _event_id(p.id, counter) or p.ally_id != id or not p.kind in ["trapped", "kidnapped"]:
			return {}
	return r

func _event_id(value: Variant, counter: int) -> bool:
	if not _id(value) or not value.begins_with("event-"):
		return false
	var suffix: String = value.substr(6)
	if suffix.is_empty() or not suffix.is_valid_int():
		return false
	var number := int(suffix)
	return number > 0 and number < counter and str(number) == suffix

func _serialized_position(value: Variant) -> bool:
	if not value is Array or value.size() != 3:
		return false
	for number in value:
		if not _number(number, -10000000, 10000000):
			return false
	return _position(_vector(value))

func _vector(value: Array) -> Vector3:
	return Vector3(float(value[0]), float(value[1]), float(value[2]))

func _owner(owner: String) -> bool:
	return owner in allowed_owners and (not active_owner.is_valid() or active_owner.call(owner) == true)

func _position(p: Vector3) -> bool:
	return layout != null and p.is_finite() and absf(p.y) <= 1000.0 and layout.bounds.has_point(Vector2(p.x, p.z))

func _text(value: Variant, maximum: int) -> bool:
	if not value is String or value.is_empty() or value.length() > maximum:
		return false
	for c in value:
		if c.unicode_at(0) < 32 or c.unicode_at(0) == 127:
			return false
	return true

func _id(value: Variant) -> bool:
	if not _text(value, 64):
		return false
	for c in value:
		if not c in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-":
			return false
	return true

func _owners_valid(owners: Array) -> bool:
	if owners.size() > 8:
		return false
	var seen := {}
	for owner in owners:
		if not _text(owner, 128) or seen.has(owner):
			return false
		seen[owner] = true
	return true

func _number(value: Variant, low: float, high: float) -> bool:
	return (value is int or value is float) and is_finite(float(value)) and float(value) >= low and float(value) <= high

func _keys(value: Variant, keys: Array) -> bool:
	if not value is Dictionary or value.size() != keys.size():
		return false
	for key in keys:
		if not value.has(key):
			return false
	return true

func _config_valid(value: Dictionary) -> bool:
	if not _keys(value, DEFAULT_CONFIG.keys()) or not value.enabled is bool:
		return false
	return _number(value.rate_per_second, 0, 1000) and _number(value.trapped_timeout, 0.001, 86400) and _number(value.kidnapped_timeout, 0.001, 86400) and _number(value.approx_radius, 0.001, 1000) and _number(value.arrival_tolerance, 0.001, 10)
