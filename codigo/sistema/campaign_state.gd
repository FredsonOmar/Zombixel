extends RefCounted
## Shared host authority. Presentation/physics/network belong to the parent world.
const CONSTRUCTION_COSTS: Dictionary = preload("res://dados/itens/conteudo_sessao.gd").CONSTRUCTION_COSTS
const RATE := 1.5
const BARRICADE_REPAIR_POINTS := 35.0
# Scenario rates mirror expedition_campaign._damage_closed_entries.
const ENTRY_NORMAL_DAMAGE_PER_SECOND := 12.0
const ENTRY_SPECIAL_DAMAGE_PER_SECOND := 20.0
const DOOR_MAX_INTEGRITY := 30.0
const BARRICADE_MAX_INTEGRITY := 100.0
const CRITICAL_ENTRY_RATIO := 0.3
const WORN_ENTRY_RATIO := 0.75
const ENTRY_MIN_INTEGRITY := 0.0000001
const DEPOT_CAPACITIES: Array[int] = preload("res://dados/itens/conteudo_sessao.gd").STORAGE_CAPACITIES
const DEPOT_KINDS: Array[String] = preload("res://dados/itens/conteudo_sessao.gd").KINDS
# Mirror full_session's existing awake drain and consumption rules; parity is tested.
const PROVISION_DRAIN := {"food": 0.10, "water": 0.16}
const PROVISION_GAIN := {"food": 35.0, "water": 40.0}
const PROVISION_RESERVE := 20.0
const PROVISION_MAX_HORIZON := 10080.0
const MAX_PLAYERS := 8
const PROXIMITY_VOICE_REACH := 18.0
const GENERATION_VERSION: int = preload("res://codigo/mundo/world_layout.gd").GENERATION_VERSION
var layout
var players: Dictionary = {}
var containers: Dictionary = {}
var shelter: Dictionary = {}
var barricades: Dictionary = {}
var bags: Dictionary = {}
var minute: float = 960.0
var elapsed_minutes: float = 0.0
var ended: bool = false
var next_bag_id: int = 1
var threat_at: Callable
var noise: Callable
var building_threat: Callable
var entry_under_attack: Callable
var construction_rules: Dictionary = CONSTRUCTION_COSTS.duplicate(true)
var beds: Dictionary = {}
var site_storage_levels: Dictionary = {}
# Ephemeral, server-observed points per survivor; never part of v6 saves.
var _refuge_recon: Dictionary = {}
const REFUGE_RECON_TTL: float = 15.0
const REFUGE_RECON_CAP: int = 512

func setup(seed: int, generation: int = GENERATION_VERSION) -> void:
	layout = load("res://codigo/mundo/world_layout.gd").new()
	layout.generate(seed, generation)
	players.clear()
	containers.clear()
	shelter.clear()
	barricades.clear()
	beds.clear()
	site_storage_levels.clear()
	_refuge_recon.clear()
	construction_rules = CONSTRUCTION_COSTS.duplicate(true)
	bags.clear()
	minute = 960.0
	elapsed_minutes = 0.0
	ended = false
	next_bag_id = 1
	for id in layout.containers:
		var entry: Dictionary = layout.containers[id].duplicate(true)
		entry.remaining = entry.contents.duplicate(true)
		entry.next_refill = float(entry.interval)
		entry.cycle = 0
		containers[id] = entry

func add_player(identity: String) -> Dictionary:
	if players.has(identity):
		set_connected(identity, true)
		return players[identity]
	if identity.is_empty() or identity.length() > 128 or players.size() >= MAX_PLAYERS or ended or layout == null:
		return {}
	var session = load("res://codigo/sistema/full_session.gd").new()
	var map = load("res://codigo/mundo/campaign_map.gd").new()
	map.configure(layout)
	var record: Dictionary = {"session": session, "map": map, "loot": _new_personal_loot(), "position": layout.returns[players.size()], "connected": true, "status": "active", "return_index": players.size(), "down_remaining": 0.0, "sleeping": false, "sleep_target": 0.0, "revive_target": "", "revive_progress": 0.0, "carried_by": "", "input": {}}
	session.minute = minute
	session.elapsed_minutes = elapsed_minutes
	players[identity] = record
	record.inspected_rooms = {}
	_sync_shelter()
	return record

func set_connected(identity: String, connected: bool) -> void:
	if players.has(identity):
		players[identity].connected = connected
		if not connected:
			leave_shelter(identity)
			_cancel_targeting(identity)
			drop_carried(identity)
			players[identity].input.clear()

func set_position(identity: String, position: Vector3) -> void:
	if players.has(identity) and position.is_finite():
		var record: Dictionary = players[identity]
		if not record.carried_by.is_empty():
			return
		if record.sleeping and record.position.distance_to(position) > 0.5:
			stop_sleep(identity)
		record.position = position
		if _actor_ready(identity):
			var building: Dictionary = layout.building_at(Vector2(position.x, position.z))
			var room: Dictionary = layout.room_at(position)
			if not building.is_empty() and not room.is_empty() and _inside(position) and _floor_free(position):
				record.inspected_rooms[_room_key(str(building.id), room)] = true
		if record.session.in_shelter and not _shelter_contains(position):
			leave_shelter(identity)
		for other_id in players:
			var other: Dictionary = players[other_id]
			if other.carried_by == identity:
				other.position = position
			if not other.revive_target.is_empty() and not _can_revive(other_id, other.revive_target):
				cancel_revive(other_id)

func tick(delta: float) -> void:
	if ended or not is_finite(delta) or delta <= 0.0:
		return
	var connected := false
	for record in players.values():
		connected = connected or record.connected
	if not connected:
		return
	_sync_shelter()
	var remaining: float = delta
	while remaining > 0.00000001 and not ended:
		var scale: float = _sleep_scale()
		var step: float = minf(remaining * scale, 1.0)
		for record in players.values():
			if record.sleeping:
				step = minf(step, maxf(0.0000001, (record.sleep_target - elapsed_minutes) / RATE))
		elapsed_minutes += step * RATE
		minute = fposmod(minute + step * RATE, 1440.0)
		for record in players.values():
			if record.status != "dead":
				record.session.tick(step, record.sleeping and record.session.in_shelter)
			record.session.minute = minute
			record.session.elapsed_minutes = elapsed_minutes
		remaining = maxf(0.0, remaining - step / scale)
		_life_step(step)
		_refill()
	_sleep_scale()

func _cancel_targeting(identity: String) -> void:
	cancel_revive(identity)
	for helper in players:
		if players[helper].revive_target == identity:
			cancel_revive(helper)

func damage(identity: String, amount: float) -> void:
	if ended or not players.has(identity) or not is_finite(amount) or amount <= 0.0:
		return
	var record: Dictionary = players[identity]
	if record.status not in ["active", "downed"]:
		return
	stop_sleep(identity)
	_cancel_targeting(identity)
	record.session.health = maxf(0.0, record.session.health - amount)
	if record.session.health <= 0.0 and record.status == "active":
		_down(identity)

func _down(identity: String) -> void:
	var record: Dictionary = players[identity]
	stop_sleep(identity)
	_cancel_targeting(identity)
	drop_carried(identity)
	if not record.carried_by.is_empty():
		drop_carried(record.carried_by)
	record.status = "downed"
	record.down_remaining = 15.0
	record.session.health = 0.0
	record.session.in_shelter = false
	record.input.clear()

func _drop_bag(record: Dictionary) -> void:
	var contents: Dictionary = {}
	for kind in record.session.inventory:
		if record.session.inventory[kind] > 0:
			contents[kind] = record.session.inventory[kind]
		record.session.inventory[kind] = 0
	var weapons: Dictionary = record.session.weapons.duplicate(true)
	record.session.weapons = {"melee": {}, "firearm": {}}
	if contents.is_empty() and weapons.melee.is_empty() and weapons.firearm.is_empty():
		return
	var id: String = "bag-%d" % next_bag_id
	next_bag_id += 1
	bags[id] = {"position": record.position, "contents": contents, "weapons": weapons, "expires": elapsed_minutes + 720.0}

func _return_position(record: Dictionary) -> Vector3:
	return shelter.position if not shelter.is_empty() else layout.returns[record.return_index]

func respawn(identity: String) -> bool:
	if ended or not players.has(identity) or players[identity].status != "waiting" or players[identity].session.permadead:
		return false
	var record: Dictionary = players[identity]
	var position: Vector3 = _return_position(record)
	# The bed's local radius is not enough if another room or entrance is under attack.
	if _shelter_rest_alert() or _threat(position):
		return false
	record.position = position
	record.status = "active"
	record.down_remaining = 0.0
	record.session.health = 100.0
	record.session.hunger = 100.0
	record.session.thirst = 100.0
	record.session.stamina = record.session.stamina_limit()
	record.session.in_shelter = false
	record.input.clear()
	return true

func _life_step(delta: float) -> void:
	for identity in players:
		var record: Dictionary = players[identity]
		if record.session.permadead:
			if record.status != "dead":
				_cancel_targeting(identity)
				stop_sleep(identity)
				drop_carried(identity)
				if not record.carried_by.is_empty():
					drop_carried(record.carried_by)
				record.status = "dead"
				record.down_remaining = 0.0
				record.session.in_shelter = false
				record.input.clear()
			continue
		if record.status == "active" and record.session.health <= 0.0:
			_down(identity)
		elif record.status == "downed":
			record.down_remaining = maxf(0.0, record.down_remaining - delta)
			if record.down_remaining <= 0.0:
				_drop_bag(record)
				_cancel_targeting(identity)
				if not record.carried_by.is_empty():
					drop_carried(record.carried_by)
				record.status = "waiting"
				record.position = _return_position(record)
		if record.status == "waiting":
			respawn(identity)
		if not record.revive_target.is_empty() and not _can_revive(identity, record.revive_target):
			cancel_revive(identity)
	for id in bags.keys():
		if elapsed_minutes >= bags[id].expires:
			bags.erase(id)
	if not players.is_empty() and active_count() == 0:
		var recoverable := false
		for record in players.values():
			recoverable = recoverable or record.status == "downed"
		ended = not recoverable

func _can_revive(helper: String, target: String) -> bool:
	if helper == target or not _active(helper) or not players.has(target):
		return false
	var a: Dictionary = players[helper]
	var b: Dictionary = players[target]
	return a.connected and not a.sleeping and a.carried_by.is_empty() and b.status == "downed" and b.down_remaining > 0.0 and not b.session.permadead and int(a.session.inventory.medicine) > 0 and _near(a.position, b.position)

func begin_revive(helper: String, target: String) -> bool:
	if not _can_revive(helper, target):
		return false
	if players[helper].revive_target != target:
		cancel_revive(helper)
		players[helper].revive_target = target
	return true

func hold_revive(helper: String, target: String, delta: float) -> bool:
	if not players.has(helper) or players[helper].revive_target != target or not is_finite(delta) or delta <= 0.0:
		return false
	if not _can_revive(helper, target):
		cancel_revive(helper)
		return false
	var a: Dictionary = players[helper]
	a.revive_progress = minf(3.0, a.revive_progress + delta)
	if a.revive_progress < 3.0:
		return false
	var b: Dictionary = players[target]
	a.session.inventory.medicine -= 1
	b.status = "active"
	b.down_remaining = 0.0
	b.session.health = 50.0
	if not b.carried_by.is_empty():
		drop_carried(b.carried_by)
	_cancel_targeting(target)
	a.session.award_xp("survival", 1)
	return true

func cancel_revive(helper: String) -> void:
	if players.has(helper):
		players[helper].revive_target = ""
		players[helper].revive_progress = 0.0

func transfer(sender: String, receiver: String, kind: String, count: int) -> int:
	if sender == receiver or not _active(sender) or not _active(receiver) or not players[sender].connected or count <= 0:
		return 0
	var a: Dictionary = players[sender]
	var b: Dictionary = players[receiver]
	if not a.session.inventory.has(kind) or not _near(a.position, b.position):
		return 0
	var moved: int = b.session.add_item(kind, mini(count, int(a.session.inventory[kind])))
	a.session.inventory[kind] -= moved
	return moved

func recover_bag(identity: String, id: String) -> Dictionary:
	var result: Dictionary = {"taken": {}, "remaining": {}, "taken_weapons": {}, "remaining_weapons": {}}
	if not _active(identity) or not players[identity].connected or not bags.has(id):
		return result
	var bag: Dictionary = bags[id]
	if elapsed_minutes >= bag.expires:
		bags.erase(id)
		return result
	result.remaining = bag.contents.duplicate(true)
	result.remaining_weapons = bag.weapons.duplicate(true)
	if not _near(players[identity].position, bag.position):
		return result
	var session = players[identity].session
	for kind in bag.contents.keys():
		var accepted: int = session.add_item(kind, int(bag.contents[kind]))
		if accepted > 0:
			result.taken[kind] = accepted
			bag.contents[kind] -= accepted
			if bag.contents[kind] <= 0:
				bag.contents.erase(kind)
	for slot in ["melee", "firearm"]:
		if not bag.weapons.get(slot, {}).is_empty() and not session.has_weapon(slot):
			session.weapons[slot] = bag.weapons[slot].duplicate(true)
			var weapon_id: String = session.weapons[slot].id
			if weapon_id.begins_with(slot + "-"):
				var suffix: String = weapon_id.trim_prefix(slot + "-")
				if suffix.is_valid_int():
					session.next_weapon_id = maxi(session.next_weapon_id, int(suffix) + 1)
			result.taken_weapons[slot] = session.weapons[slot].duplicate(true)
			bag.weapons[slot] = {}
	result.remaining = bag.contents.duplicate(true)
	result.remaining_weapons = bag.weapons.duplicate(true)
	if bag.contents.is_empty() and bag.weapons.get("melee", {}).is_empty() and bag.weapons.get("firearm", {}).is_empty():
		bags.erase(id)
	return result

func carry(helper: String, target: String) -> bool:
	if helper == target or not _active(helper) or not players[helper].connected or not players.has(target):
		return false
	var a: Dictionary = players[helper]
	var b: Dictionary = players[target]
	if not a.carried_by.is_empty() or not b.carried_by.is_empty() or not _near(a.position, b.position) or b.session.permadead:
		return false
	if b.status != "downed" and (b.status != "active" or b.session.infection < 80.0):
		return false
	for record in players.values():
		if record.carried_by == helper or record.carried_by == target:
			return false
	_cancel_targeting(helper)
	stop_sleep(helper)
	stop_sleep(target)
	b.carried_by = helper
	b.position = a.position
	b.session.in_shelter = false
	return true

func drop_carried(helper: String) -> void:
	for record in players.values():
		if record.carried_by == helper:
			record.carried_by = ""

func _building(id: String) -> Dictionary:
	for building: Dictionary in layout.buildings:
		if building.id == id:
			return building
	return {}

func _room_key(id: String, room: Dictionary) -> String:
	return "%s:%d:%s" % [id, int(room.floor), str(room.id)]

## Visits are personal evidence of exploration, not live enemy positions.
func shelter_room_status(identity: String, building_id: String) -> Dictionary:
	var result := {"valid": false, "rooms": [], "checked": 0, "total": 0, "complete": false}
	if layout == null or not players.has(identity):
		return result
	var building: Dictionary = _building(building_id)
	if building.is_empty():
		return result
	result.valid = true
	var record: Dictionary = players[identity]
	for room: Dictionary in building.rooms:
		var key := _room_key(building_id, room)
		var visited: bool = record.inspected_rooms.has(key)
		result.rooms.append({"id": str(room.id), "floor": int(room.floor), "checked": visited})
		if visited:
			result.checked += 1
	result.total = result.rooms.size()
	result.complete = result.total > 0 and result.checked == result.total
	return result

## A breached entrance makes previous room checks obsolete, even for absent
## teammates. Do not erase personal map exploration or checks at other sites.
func _invalidate_building_inspections(building_id: String) -> void:
	var building: Dictionary = _building(building_id)
	if building.is_empty():
		return
	for room: Dictionary in building.rooms:
		var key := _room_key(building_id, room)
		for record: Dictionary in players.values():
			record.inspected_rooms.erase(key)

func _entry_max_integrity(entry: Dictionary) -> float:
	if entry.is_empty():
		return 0.0
	return BARRICADE_MAX_INTEGRITY if entry.get("reinforced", false) else DOOR_MAX_INTEGRITY

func _entry_integrity_ratio(entry: Dictionary) -> float:
	var maximum := _entry_max_integrity(entry)
	return clampf(float(entry.get("health", 0.0)) / maximum, 0.0, 1.0) if maximum > 0.0 else 0.0

## Condition describes the material, separately from whether the door is open.
func _entry_condition(entry: Dictionary) -> String:
	if entry.is_empty():
		return "absent"
	var ratio := _entry_integrity_ratio(entry)
	if ratio >= 1.0:
		return "intact"
	if ratio >= WORN_ENTRY_RATIO:
		return "worn"
	if ratio > CRITICAL_ENTRY_RATIO:
		return "damaged"
	return "critical"

## An increasingly damaged obstruction leaks concealment continuously.
## Preserve the established intact/critical endpoints for both entry types.
func _entry_sleep_exposure(entry: Dictionary) -> float:
	if not entry.get("closed", false):
		return 0.35
	var protection := clampf(inverse_lerp(CRITICAL_ENTRY_RATIO, 1.0, _entry_integrity_ratio(entry)), 0.0, 1.0)
	var intact := 0.15 if entry.get("reinforced", false) else 0.25
	return lerpf(0.35, intact, protection)

func _entry_defense(building_id: String) -> String:
	var entry: Dictionary = barricades.get(building_id, {})
	if not entry.get("closed", false):
		return "open"
	if entry.health <= _entry_max_integrity(entry) * CRITICAL_ENTRY_RATIO:
		return "critical"
	return "reinforced" if entry.get("reinforced", false) else "door"

## Live report, derived from the host's current building and entry observations.
## Never serialized: an old checkpoint is not proof of current safety.
func shelter_security(building_id: String) -> Dictionary:
	var result := {"entry_state": "unknown", "integrity": 0.0, "max_integrity": 0.0, "integrity_ratio": 0.0, "condition": "unknown", "sleep_exposure": 0.35, "alert": "unknown", "infected": true, "threat_known": false, "attack_known": false, "under_attack": false}
	if layout == null or _building(building_id).is_empty():
		return result
	result.entry_state = _entry_defense(building_id)
	var entry: Dictionary = barricades.get(building_id, {})
	result.integrity = float(entry.get("health", 0.0))
	result.max_integrity = _entry_max_integrity(entry)
	result.integrity_ratio = _entry_integrity_ratio(entry)
	result.condition = _entry_condition(entry)
	result.sleep_exposure = _entry_sleep_exposure(entry)
	if building_threat.is_valid():
		var threat: Variant = building_threat.call(building_id)
		result.threat_known = threat is bool
		result.infected = not result.threat_known or threat
	if result.entry_state == "open":
		result.attack_known = true # No closed obstruction to assault.
	elif entry_under_attack.is_valid():
		var attack: Variant = entry_under_attack.call(building_id)
		result.attack_known = attack is bool
		result.under_attack = result.attack_known and attack
	if result.threat_known and result.infected:
		result.alert = "infected"
	elif result.under_attack:
		result.alert = "under_attack"
	elif result.threat_known and result.attack_known:
		result.alert = "clear"
	return result

func shelter_status(identity: String, building_id: String) -> Dictionary:
	var result: Dictionary = {"checked": 0, "total": 0, "infected": true, "bed": beds.has(building_id), "active": not shelter.is_empty() and shelter.get("building", "") == building_id, "reason": "invalid_building", "site_reason": "invalid_building", "can_activate": false}
	if layout == null:
		return result
	var building: Dictionary = _building(building_id)
	if building.is_empty():
		return result
	result.total = building.rooms.size()
	if not players.has(identity):
		result.reason = "invalid_actor"
		result.site_reason = "invalid_actor"
		return result
	var inspection: Dictionary = shelter_room_status(identity, building_id)
	result.checked = inspection.checked
	result.security = shelter_security(building_id)
	result.infected = result.security.infected
	# Site preparation is independent of the currently active base and distance.
	# The actual activation guard still checks both at confirmation.
	if not _actor_ready(identity):
		result.site_reason = "invalid_actor"
	elif result.checked < result.total:
		result.site_reason = "rooms_unchecked"
	elif not result.bed:
		result.site_reason = "bed_required"
	elif not building_threat.is_valid():
		result.site_reason = "threat_unknown"
	elif result.infected:
		result.site_reason = "infected"
	elif result.security.under_attack:
		result.site_reason = "under_attack"
	else:
		result.site_reason = "ready"
	if not _actor_ready(identity):
		result.reason = "invalid_actor"
	elif result.active:
		result.reason = "active"
	elif not shelter.is_empty():
		result.reason = "shared_shelter_exists"
	elif result.site_reason != "ready":
		result.reason = result.site_reason
	elif not _near(players[identity].position, beds[building_id].position):
		result.reason = "too_far"
	else:
		result.reason = "ready"
		result.can_activate = true
	return result

## Read-only planning for a selected site. Never moves supplies, reserves a
## bed, or bypasses the fresh activation and abandonment checks.
func shelter_relocation_status(identity: String, destination_id: String) -> Dictionary:
	var candidate: Dictionary = shelter_status(identity, destination_id)
	var source_id: String = str(shelter.get("building", ""))
	var valid_site: bool = candidate.site_reason != "invalid_building"
	var level: int = int(site_storage_levels.get(destination_id, 0)) if valid_site else 0
	var storage: Dictionary = shelter_storage_status(identity)
	if candidate.active:
		level = storage.level
	var near_destination: bool = valid_site and players.has(identity) and beds.has(destination_id) and _near(players[identity].position, beds[destination_id].position)
	return {
		"source_id": source_id,
		"source_storage": storage,
		"evacuation": shelter_evacuation_status(),
		"destination_id": destination_id,
		"same_site": candidate.active,
		"destination_reason": candidate.site_reason,
		"destination_prepared": candidate.site_reason == "ready",
		"destination_checked": candidate.checked,
		"destination_rooms": candidate.total,
		"destination_bed": candidate.bed,
		"destination_level": level,
		"destination_capacity": DEPOT_CAPACITIES[level] if valid_site else 0,
		"near_destination": near_destination,
		"can_activate_now": candidate.can_activate,
	}

## Compare authored geometry and live defenses without changing the existing
## per-site storage rules. Room centres are sampled placement candidates,
## not a packing estimate or permission to install multiple beds.
func shelter_site_profile(identity: String, building_id: String) -> Dictionary:
	var result := {"valid": false, "id": building_id}
	if layout == null or not players.has(identity):
		return result
	var building: Dictionary = _building(building_id)
	if building.is_empty():
		return result
	var status: Dictionary = shelter_status(identity, building_id)
	var level: int = int(site_storage_levels.get(building_id, 0))
	if status.active:
		level = int(shelter_storage_status(identity).level)
	var floor_area := 0.0
	for slab: Dictionary in building.slabs:
		floor_area += slab.rect.get_area()
	var room_centres := 0
	for room: Dictionary in building.rooms:
		if _construction_space(layout.room_position(building, room), building, Vector2(1, 2)) == "ready":
			room_centres += 1
	var security: Dictionary = status.security
	var vulnerabilities: Array[String] = []
	if security.alert != "clear":
		vulnerabilities.append("security_" + str(security.alert))
	if security.entry_state == "open":
		vulnerabilities.append("entry_exposed")
	elif security.entry_state == "critical":
		vulnerabilities.append("entry_critical")
	elif security.entry_state == "door":
		vulnerabilities.append("unreinforced_entry")
	elif security.condition != "intact":
		vulnerabilities.append("defense_worn")
	if not status.bed:
		vulnerabilities.append("bed_required")
	if status.checked < status.total:
		vulnerabilities.append("rooms_unchecked")
	var upgrade_cost := 0
	var costs: Array[int] = preload("res://dados/itens/conteudo_sessao.gd").STORAGE_COSTS
	for i: int in range(level, costs.size()):
		upgrade_cost += costs[i]
	var origin: Vector3 = players[identity].position
	var entrance: Vector3 = building.entrance
	return {"valid": true, "id": building_id, "type": building.type, "title": building.title, "district": building.district, "floors": int(building.floors), "room_count": int(status.total), "unchecked_rooms": int(status.total - status.checked), "footprint_area": building.size.x * building.size.y, "authored_slab_area": floor_area, "bed_candidate_centres": room_centres, "stair_count": building.stairs.size(), "modeled_entries": 1, "security": security, "vulnerabilities": vulnerabilities, "active": status.active, "prepared": status.site_reason == "ready" and security.alert == "clear", "can_activate": status.can_activate, "storage_level": level, "storage_capacity": DEPOT_CAPACITIES[level], "storage_max": DEPOT_CAPACITIES[-1], "expansion_scrap": upgrade_cost, "distance_planar": Vector2(origin.x, origin.z).distance_to(Vector2(entrance.x, entrance.z))}

## Explicit comparison criteria rather than an opaque universal quality score.
## All results are advisory; a larger building does not create extra slots.
func shelter_compare_sites(identity: String, building_ids: Array, criterion: String = "security") -> Dictionary:
	var result := {"valid": false, "criterion": criterion, "sites": [], "rejected": []}
	if criterion not in ["security", "storage", "space"] or building_ids.is_empty() or building_ids.size() > 32 or not players.has(identity):
		return result
	var seen: Dictionary = {}
	for id: Variant in building_ids:
		if not id is String or seen.has(id):
			return result
		seen[id] = true
	var sites: Array = result.sites
	for id: String in building_ids:
		var profile: Dictionary = shelter_site_profile(identity, id)
		if profile.valid:
			sites.append(profile)
		else:
			result.rejected.append(id)
	sites.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		if criterion == "security":
			var risk := {"clear": 0, "unknown": 1, "under_attack": 2, "infected": 3}
			var ar: int = risk.get(a.security.alert, 4)
			var br: int = risk.get(b.security.alert, 4)
			if ar != br:
				return ar < br
			var ah: float = a.security.integrity if a.security.entry_state != "open" else 0.0
			var bh: float = b.security.integrity if b.security.entry_state != "open" else 0.0
			if ah != bh:
				return ah > bh
			if a.unchecked_rooms != b.unchecked_rooms:
				return a.unchecked_rooms < b.unchecked_rooms
		elif criterion == "storage" and a.storage_capacity != b.storage_capacity:
			return a.storage_capacity > b.storage_capacity
		elif criterion == "space" and a.authored_slab_area != b.authored_slab_area:
			return a.authored_slab_area > b.authored_slab_area
		return a.id < b.id)
	result.valid = not sites.is_empty()
	return result

func _actor_ready(identity: String) -> bool:
	return _active(identity) and players[identity].connected and players[identity].session.health > 0.0 and players[identity].carried_by.is_empty() and not players[identity].sleeping

## Keep the historical placement contract for existing v6 checkpoints.
func _bed_fits(position: Vector3, building: Dictionary) -> bool:
	return _footprint_fits(position, building, Vector2(1, 2))

func _footprint_fits(position: Vector3, building: Dictionary, size: Vector2) -> bool:
	if building.is_empty() or not position.is_finite() or not size.is_finite() or size.x <= 0.0 or size.y <= 0.0:
		return false
	var origin: Vector3 = building.position
	var floor_index: int = roundi((position.y - origin.y) / 3.2)
	if floor_index < 0 or floor_index >= int(building.floors) or absf(position.y - origin.y - floor_index * 3.2) > 0.25:
		return false
	var local: Vector2 = Vector2(position.x - origin.x, position.z - origin.z)
	var footprint := Rect2(local - size * 0.5, size)
	var interior := Rect2(-building.size * 0.5, building.size)
	if not interior.encloses(footprint.grow(0.05)):
		return false
	for wall: Dictionary in building.get("walls", []):
		if int(wall.floor) == floor_index and wall.rect.grow(0.05).intersects(footprint, true):
			return false
	for stair: Dictionary in building.get("stairs", []):
		if floor_index not in [int(stair.floor), int(stair.floor) + 1]:
			continue
		var start: Vector3 = stair.start - origin
		var end: Vector3 = stair.end - origin
		var rect := Rect2(Vector2(start.x, start.z), Vector2.ZERO).expand(Vector2(end.x, end.z)).grow(float(stair.width) * 0.5)
		if rect.intersects(footprint, true):
			return false
	return true

## Remove the supported portions of a footprint; overlapping slabs cannot
## count twice and adjacent slabs can support one continuous construction.
func _floor_supported(footprint: Rect2, building: Dictionary, floor_index: int) -> bool:
	var uncovered: Array[Rect2] = [footprint]
	for slab: Dictionary in building.get("slabs", []):
		if int(slab.floor) != floor_index:
			continue
		var remaining: Array[Rect2] = []
		for patch: Rect2 in uncovered:
			var cut: Rect2 = patch.intersection(slab.rect)
			if not cut.has_area():
				remaining.append(patch)
				continue
			for piece: Rect2 in [
				Rect2(patch.position, Vector2(cut.position.x - patch.position.x, patch.size.y)),
				Rect2(Vector2(cut.end.x, patch.position.y), Vector2(patch.end.x - cut.end.x, patch.size.y)),
				Rect2(Vector2(cut.position.x, patch.position.y), Vector2(cut.size.x, cut.position.y - patch.position.y)),
				Rect2(Vector2(cut.position.x, cut.end.y), Vector2(cut.size.x, patch.end.y - cut.end.y))]:
				if piece.has_area():
					remaining.append(piece)
		uncovered = remaining
		if uncovered.is_empty():
			return true
	return false

## Match world_layout._authored_solids doorway widths; reserve a 1.2m
## approach on either side rather than only the wall's empty opening.
func _reserved_passage(footprint: Rect2, building: Dictionary, floor_index: int) -> bool:
	var half: Vector2 = building.size * 0.5
	if footprint.intersects(Rect2(-2.0, half.y - 1.35, 4.0, 2.4), true):
		return true
	for room: Dictionary in building.get("rooms", []):
		if int(room.floor) != floor_index or str(room.id).begins_with("hall"):
			continue
		var r: Rect2 = room.rect
		var center: Vector2 = r.get_center()
		if building.type == "hospital":
			var door_x: float = r.end.x if center.x < 0.0 else r.position.x
			if footprint.intersects(Rect2(door_x - 1.2, center.y - 1.5, 2.4, 3.0), true):
				return true
		elif center.y < 0.0 and footprint.intersects(Rect2(center.x - 1.4, r.end.y - 1.2, 2.8, 2.4), true):
			return true
	return false

func _construction_space(position: Vector3, building: Dictionary, size: Vector2) -> String:
	if not _footprint_fits(position, building, size):
		return "obstructed"
	var origin: Vector3 = building.position
	var floor_index: int = roundi((position.y - origin.y) / 3.2)
	var local := Vector2(position.x - origin.x, position.z - origin.z)
	var footprint := Rect2(local - size * 0.5, size)
	if not _floor_supported(footprint, building, floor_index):
		return "unsupported_floor"
	if _reserved_passage(footprint, building, floor_index):
		return "reserved_passage"
	return "ready"

## Sample bed-sized construction positions within each authored room on a
## selected floor. Keep circulation halls out of the suggestions. A sample
## count describes alternatives for ONE bed, not a furniture packing capacity.
## Existing placement authority still checks range, inventory and occupancy.
func shelter_space_status(identity: String, building_id: String, floor_index: int) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_building", "floor": floor_index, "rooms": [], "sampled": 0, "candidate_count": 0, "bed_exists": false, "bed_position": null, "existing_bed_space": "none", "recommended_position": null, "can_place_now": false}
	if layout == null or not players.has(identity):
		result.reason = "invalid_actor"
		return result
	var building: Dictionary = _building(building_id)
	if building.is_empty():
		return result
	if floor_index < 0 or floor_index >= int(building.floors):
		result.reason = "invalid_floor"
		return result
	result.valid = true
	result.reason = "no_candidate"
	var origin: Vector3 = building.position
	var actor_position: Vector3 = players[identity].position
	var size := Vector2(1.0, 2.0)
	var best_distance := INF
	if beds.has(building_id):
		result.bed_exists = true
		result.bed_position = beds[building_id].position
		result.existing_bed_space = _construction_space(result.bed_position, building, size)
	for room: Dictionary in building.rooms:
		if int(room.floor) != floor_index:
			continue
		var entry := {"id": str(room.id), "rect": room.rect, "sampled": 0, "candidate_count": 0, "rejected": {}, "suggestion": null, "reason": "no_candidate"}
		result.rooms.append(entry)
		if str(room.id).begins_with("hall"):
			entry.reason = "circulation_reserved"
			continue
		var rect: Rect2 = room.rect
		# Half extents plus a modest room-boundary clearance. The existing
		# geometry checks still reject actual walls, stairs and doorways.
		var margin := size * 0.5 + Vector2(0.25, 0.25)
		var points: Array[Vector2] = [rect.get_center()]
		var x: float = rect.position.x + margin.x
		while x <= rect.end.x - margin.x:
			var z: float = rect.position.y + margin.y
			while z <= rect.end.y - margin.y:
				var point := Vector2(x, z)
				if not point.is_equal_approx(points[0]):
					points.append(point)
				z += 2.0
			x += 2.0
		var room_best := INF
		for local: Vector2 in points:
			entry.sampled += 1
			result.sampled += 1
			var footprint := Rect2(local - size * 0.5, size)
			var reason := "outside_room"
			var position := origin + Vector3(local.x, floor_index * 3.2, local.y)
			if rect.encloses(footprint.grow(0.25)):
				reason = _construction_space(position, building, size)
			if reason != "ready":
				entry.rejected[reason] = int(entry.rejected.get(reason, 0)) + 1
				continue
			entry.candidate_count += 1
			result.candidate_count += 1
			var distance: float = actor_position.distance_squared_to(position)
			if distance < room_best:
				room_best = distance
				entry.suggestion = position
			if distance < best_distance:
				best_distance = distance
				result.recommended_position = position
		if entry.candidate_count > 0:
			entry.reason = "ready"
	if result.recommended_position != null:
		result.reason = bed_placement_status(identity, result.recommended_position)
		result.can_place_now = result.reason == "ready"
	return result

## Conservative one-metre, four-connected evacuation survey. It uses
## authored walls, slabs and stair links, not the live physics/navmesh.
func shelter_egress_status(building_id: String, origin: Vector3) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_building", "geometry_reachable": false, "can_exit_now": false, "entry_action": "unknown", "security_alert": "unknown", "waypoints": [], "distance": 0.0, "stairs_used": 0}
	if layout == null:
		return result
	var building: Dictionary = _building(building_id)
	if building.is_empty():
		return result
	if not origin.is_finite():
		result.reason = "invalid_origin"
		return result
	var centre: Vector3 = building.position
	var relative: Vector3 = origin - centre
	var floor_index: int = roundi(relative.y / 3.2)
	var start := Vector2(relative.x, relative.z)
	var half: Vector2 = building.size * 0.5
	if floor_index < 0 or floor_index >= int(building.floors) or absf(relative.y - floor_index * 3.2) > 0.25 or not Rect2(-half, building.size).has_point(start):
		result.reason = "invalid_origin"
		return result
	result.valid = true
	var security: Dictionary = shelter_security(building_id)
	result.security_alert = security.alert
	var entry: Dictionary = barricades.get(building_id, {})
	result.entry_action = "remove_reinforcement" if entry.get("reinforced", false) and entry.get("closed", false) else "open_door" if entry.get("closed", false) else "none"
	if not _egress_segment_clear(building, floor_index, start, start):
		result.reason = "origin_obstructed"
		return result
	var goal := Vector3i(0, 0, floori(half.y - 1.0))
	# The target is an interior approach to the single modeled ground entrance.
	if not _egress_segment_clear(building, 0, Vector2(goal.x, goal.z), Vector2(0, half.y - 0.5)):
		result.reason = "entrance_obstructed"
		return result
	var links: Dictionary = {}
	for stair: Dictionary in building.stairs:
		var low: int = int(stair.floor)
		var a: Vector3 = stair.start - centre
		var b: Vector3 = stair.end - centre
		var direction := Vector2(b.x - a.x, b.z - a.z).normalized()
		if direction == Vector2.ZERO or float(stair.width) < 0.8 or low < 0 or low + 1 >= int(building.floors):
			continue
		var lower: Vector2 = Vector2(a.x, a.z) - direction
		var upper: Vector2 = Vector2(b.x, b.z) + direction
		var from := Vector3i(roundi(lower.x), low, roundi(lower.y))
		var to := Vector3i(roundi(upper.x), low + 1, roundi(upper.y))
		if not _egress_segment_clear(building, low, Vector2(from.x, from.z), lower) or not _egress_segment_clear(building, low + 1, Vector2(to.x, to.z), upper):
			continue
		# Stairs bridge intentional slab gaps, but authored walls across
		# their lane still invalidate this connector.
		var stair_lane := Rect2(Vector2(a.x, a.z), Vector2.ZERO).expand(Vector2(b.x, b.z)).grow(0.4)
		var blocked := false
		for wall: Dictionary in building.walls:
			if int(wall.floor) in [low, low + 1] and wall.rect.intersects(stair_lane, true):
				blocked = true
				break
		if not blocked:
			if not links.has(from):
				links[from] = []
			if not links.has(to):
				links[to] = []
			links[from].append(to)
			links[to].append(from)
	var queue: Array[Vector3i] = []
	var previous: Dictionary = {}
	# Connect the exact origin to nearby lattice points without crossing walls.
	for x: int in range(floori(start.x), ceili(start.x) + 1):
		for z: int in range(floori(start.y), ceili(start.y) + 1):
			var node := Vector3i(x, floor_index, z)
			if _egress_segment_clear(building, floor_index, start, Vector2(x, z)):
				queue.append(node)
				previous[node] = null
	var cursor := 0
	while cursor < queue.size() and not previous.has(goal):
		var current: Vector3i = queue[cursor]
		cursor += 1
		for offset: Vector3i in [Vector3i(1, 0, 0), Vector3i(-1, 0, 0), Vector3i(0, 0, 1), Vector3i(0, 0, -1)]:
			var next: Vector3i = current + offset
			if not previous.has(next) and _egress_segment_clear(building, current.y, Vector2(current.x, current.z), Vector2(next.x, next.z)):
				previous[next] = current
				queue.append(next)
		for next: Vector3i in links.get(current, []):
			if not previous.has(next):
				previous[next] = current
				queue.append(next)
	if not previous.has(goal):
		result.reason = "no_sampled_route"
		return result
	var reversed: Array[Vector3i] = []
	var node: Variant = goal
	while node != null:
		reversed.append(node)
		node = previous[node]
	reversed.reverse()
	result.waypoints.append(origin)
	for cell: Vector3i in reversed:
		var point := centre + Vector3(cell.x, cell.y * 3.2, cell.z)
		var last: Vector3 = result.waypoints[-1]
		if not point.is_equal_approx(last):
			result.distance += last.distance_to(point)
			if absf(point.y - last.y) > 1.0:
				result.stairs_used += 1
			result.waypoints.append(point)
	result.geometry_reachable = true
	result.can_exit_now = result.entry_action == "none" and security.alert == "clear"
	result.reason = "security_" + str(security.alert) if security.alert != "clear" else result.entry_action if result.entry_action != "none" else "ready"
	return result

func _egress_segment_clear(building: Dictionary, floor_index: int, a: Vector2, b: Vector2) -> bool:
	var lane := Rect2(a, Vector2.ZERO).expand(b).grow(0.4)
	if not Rect2(-building.size * 0.5, building.size).encloses(lane):
		return false
	for wall: Dictionary in building.walls:
		if int(wall.floor) == floor_index and wall.rect.intersects(lane, true):
			return false
	# Reserve stair runs for explicit vertical connectors; do not walk
	# straight across a staircase just because the ground slab exists.
	var centre: Vector3 = building.position
	for stair: Dictionary in building.stairs:
		if floor_index not in [int(stair.floor), int(stair.floor) + 1]:
			continue
		var start: Vector3 = stair.start - centre
		var end: Vector3 = stair.end - centre
		var run := Rect2(Vector2(start.x, start.z), Vector2.ZERO).expand(Vector2(end.x, end.z))
		# Expand sideways only, preserving the landing ends.
		if absf(end.z - start.z) >= absf(end.x - start.x):
			run = run.grow_individual(float(stair.width) * 0.5, 0, float(stair.width) * 0.5, 0)
		else:
			run = run.grow_individual(0, float(stair.width) * 0.5, 0, float(stair.width) * 0.5)
		if run.intersects(lane, true):
			return false
	return _floor_supported(lane, building, floor_index)

func shelter_return_access_status(building_id: String) -> Dictionary:
	if not beds.has(building_id):
		return {"valid": false, "reason": "no_bed", "geometry_reachable": false, "can_exit_now": false}
	return shelter_egress_status(building_id, beds[building_id].position)

## Read-only preview and authoritative placement share one validation path.
func bed_placement_status(identity: String, position: Vector3) -> String:
	if not _actor_ready(identity):
		return "invalid_actor"
	if not position.is_finite():
		return "invalid_position"
	if not _near(players[identity].position, position):
		return "too_far"
	var building: Dictionary = layout.building_at(Vector2(position.x, position.z))
	if building.is_empty():
		return "outside_building"
	if beds.has(building.id):
		return "bed_exists"
	if int(players[identity].session.inventory.get("bed", 0)) <= 0:
		return "bed_required"
	return _construction_space(position, building, Vector2(1, 2))

func place_bed(identity: String, position: Vector3) -> bool:
	if bed_placement_status(identity, position) != "ready":
		return false
	var building: Dictionary = layout.building_at(Vector2(position.x, position.z))
	players[identity].session.inventory.bed -= 1
	beds[building.id] = {"position": position, "owner": identity}
	return true

func activate_shelter(identity: String, building_id: String) -> bool:
	if not shelter_status(identity, building_id).can_activate:
		return false
	var stash: Dictionary = {}
	for kind in players[identity].session.inventory:
		stash[kind] = 0
	shelter = {"position": beds[building_id].position, "stash": stash, "storage_level": int(site_storage_levels.get(building_id, 0)), "building": building_id, "legacy": false}
	_sync_shelter()
	return true

func _shelter_contains(position: Vector3) -> bool:
	if shelter.is_empty() or not position.is_finite():
		return false
	if shelter.get("legacy", false):
		return _near(position, shelter.position, 4.0)
	return _building_contains(_building(str(shelter.get("building", ""))), position)

## Physical occupancy is independent of depot access or sleep mode.
func _building_contains(building: Dictionary, position: Vector3) -> bool:
	if building.is_empty() or not position.is_finite():
		return false
	var origin: Vector3 = building.position
	return Rect2(Vector2(origin.x, origin.z) - building.size * 0.5, building.size).has_point(Vector2(position.x, position.z)) and position.y >= origin.y - 0.25 and position.y <= origin.y + (int(building.floors) - 1) * 3.2 + 1.0

## Reposition an installed bed without dismantling the shared base.
## A single move is local and on the same floor; it is not a teleport,
## a pathfinding command or a new construction recipe.
func bed_move_status(identity: String, building_id: String, destination: Vector3) -> Dictionary:
	var result := {"reason": "invalid_actor", "can_move": false, "source": null, "destination": destination, "active": false, "sleepers": [], "occupants": []}
	if layout == null or not _actor_ready(identity):
		return result
	var building: Dictionary = _building(building_id)
	if building.is_empty():
		result.reason = "invalid_building"
		return result
	if not beds.has(building_id):
		result.reason = "no_bed"
		return result
	var source: Vector3 = beds[building_id].position
	result.source = source
	result.active = not shelter.is_empty() and shelter.get("building", "") == building_id
	if not destination.is_finite():
		result.reason = "invalid_position"
		return result
	if source.distance_to(destination) <= 0.01:
		result.reason = "unchanged"
		return result
	if absf(destination.y - source.y) > 0.25:
		result.reason = "different_floor"
		return result
	var actor: Vector3 = players[identity].position
	if not _near(actor, source) or not _near(actor, destination) or not _near(source, destination):
		result.reason = "too_far"
		return result
	var space: String = _construction_space(destination, building, Vector2(1, 2))
	if space != "ready":
		result.reason = space
		return result
	# Conservatively validate the swept axis-aligned footprint. An intervening
	# wall or stair must not be crossed even if both endpoint positions fit.
	var sweep_size := Vector2(1.0 + absf(destination.x - source.x), 2.0 + absf(destination.z - source.z))
	var midpoint: Vector3 = (source + destination) * 0.5
	var local := Vector2(midpoint.x - building.position.x, midpoint.z - building.position.z)
	var floor_index: int = roundi((midpoint.y - building.position.y) / 3.2)
	if not _footprint_fits(midpoint, building, sweep_size) or not _floor_supported(Rect2(local - sweep_size * 0.5, sweep_size), building, floor_index):
		result.reason = "path_obstructed"
		return result
	var security: Dictionary = shelter_security(building_id)
	if security.alert != "clear":
		result.reason = "security_" + str(security.alert)
		return result
	if _threat(source) or _threat(destination):
		result.reason = "local_threat"
		return result
	var ids: Array = players.keys()
	ids.sort()
	for who: String in ids:
		var record: Dictionary = players[who]
		if record.sleeping and ((result.active and _shelter_contains(record.position)) or _near(record.position, source, 1.5)):
			result.sleepers.append(who)
		if who == identity or record.status not in ["active", "downed"]:
			continue
		var offset: Vector3 = record.position - destination
		if absf(offset.y) <= 1.0 and absf(offset.x) <= 0.9 and absf(offset.z) <= 1.4:
			result.occupants.append(who)
	if not result.sleepers.is_empty():
		result.reason = "sleepers_present"
	elif not result.occupants.is_empty():
		result.reason = "destination_occupied"
	else:
		result.reason = "ready"
		result.can_move = true
	return result

func move_bed(identity: String, building_id: String, destination: Vector3) -> bool:
	var status: Dictionary = bed_move_status(identity, building_id, destination)
	if not status.can_move:
		return false
	beds[building_id].position = destination
	if status.active:
		# Keep the same stash dictionary, owner, upgrades and access flags.
		# Future returns resolve the new position through _return_position.
		shelter.position = destination
	return true

func pickup_bed(identity: String, building_id: String) -> bool:
	if not _actor_ready(identity) or not beds.has(building_id) or (not shelter.is_empty() and shelter.get("building", "") == building_id):
		return false
	var session = players[identity].session
	if not _near(players[identity].position, beds[building_id].position) or not session.inventory.has("bed") or session.bag_count() >= session.capacity:
		return false
	session.inventory.bed += 1
	beds.erase(building_id)
	return true

## A read-only report for future HUD integration. Use the same abandonment
## guard at confirmation; a previous preview never reserves inventory.
func _abandon_reason(identity: String) -> String:
	if not _actor_ready(identity):
		return "invalid_actor"
	if shelter.is_empty():
		return "no_shelter"
	if not _near(players[identity].position, shelter.position):
		return "too_far"
	for count: Variant in shelter.stash.values():
		if count != 0:
			return "stash_not_empty"
	var site: String = str(shelter.get("building", ""))
	var session = players[identity].session
	if beds.has(site) and (not session.inventory.has("bed") or session.bag_count() >= session.capacity):
		return "bag_full"
	return "ready"

func shelter_storage_status(identity: String) -> Dictionary:
	var reason: String = _abandon_reason(identity)
	var result := {"capacity": 0, "used": 0, "free": 0, "level": 0, "can_access": false, "can_abandon": reason == "ready", "abandon_reason": reason}
	if shelter.is_empty():
		return result
	var level: int = int(shelter.storage_level)
	# Direct session upgrades are reconciled at the next synchronization.
	for record: Dictionary in players.values():
		level = maxi(level, int(record.session.storage_level))
	result.level = level
	result.capacity = DEPOT_CAPACITIES[level]
	for count: Variant in shelter.stash.values():
		result.used += int(count)
	result.free = maxi(0, result.capacity - result.used)
	result.can_access = _actor_ready(identity) and players[identity].session.in_shelter and _shelter_contains(players[identity].position)
	return result

## Awake-time forecast in world minutes, not real-time duration. Each survivor
## uses carried supplies first. Shared stock is allocated once, only to actors
## with current depot access. No automatic eating, transfer or reservation.
func shelter_provision_status(horizon_minutes: float = 1440.0) -> Dictionary:
	var result := {"valid": false, "horizon_minutes": 0.0, "reserve": PROVISION_RESERVE, "survivors": {}, "excluded": [], "stored": {"food": 0, "water": 0}, "unallocated": {"food": 0, "water": 0}, "shortfall": {"food": 0, "water": 0}, "covered": false}
	if layout == null or ended or not is_finite(horizon_minutes) or horizon_minutes < 0.0 or horizon_minutes > PROVISION_MAX_HORIZON:
		return result
	result.valid = true
	result.horizon_minutes = horizon_minutes
	for kind: String in PROVISION_DRAIN:
		result.stored[kind] = int(shelter.get("stash", {}).get(kind, 0))
		result.unallocated[kind] = result.stored[kind]
	var ids: Array = players.keys()
	ids.sort()
	for identity: String in ids:
		var record: Dictionary = players[identity]
		if not _active(identity) or not record.connected or record.session.health <= 0.0:
			result.excluded.append(identity)
			continue
		var session = record.session
		var access: bool = _actor_ready(identity) and session.in_shelter and _shelter_contains(record.position)
		var forecast := {"depot_access": access, "food": {}, "water": {}}
		for kind: String in PROVISION_DRAIN:
			var current: float = session.hunger if kind == "food" else session.thirst
			var rate: float = float(PROVISION_DRAIN[kind]) * session.needs_drain_scale() / session.GAME_MINUTES_PER_SECOND
			var gain: float = PROVISION_GAIN[kind]
			var carried: int = int(session.inventory[kind])
			var needed: int = ceili(maxf(0.0, PROVISION_RESERVE + horizon_minutes * rate - current) / gain)
			var from_bag: int = mini(needed, carried)
			var from_depot: int = mini(needed - from_bag, int(result.unallocated[kind])) if access else 0
			result.unallocated[kind] -= from_depot
			var missing: int = needed - from_bag - from_depot
			result.shortfall[kind] += missing
			forecast[kind] = {"current": current, "carried": carried, "required": needed, "from_bag": from_bag, "from_depot": from_depot, "shortfall": missing, "portable_minutes_to_empty": (current + carried * gain) / rate}
		result.survivors[identity] = forecast
	result.covered = not result.survivors.is_empty() and result.shortfall.food == 0 and result.shortfall.water == 0
	return result

## Plan a single survivor's round trip without assuming loot or resupply en route.
## The pickup estimate assumes timely manual consumption to preserve the reserve.
## No route, stock or inventory slot is reserved by this read-only calculation.
func shelter_expedition_status(identity: String, outbound_minutes: float, search_minutes: float, return_minutes: float) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_duration", "can_depart": false, "total_minutes": 0.0, "required": {}, "load_from_depot": {}, "missing": {}, "consumed_before_pickup": {}, "departure_free": 0, "pickup_free": 0, "deposit_free": 0, "deliverable": 0}
	var total: float = outbound_minutes + search_minutes + return_minutes
	if not is_finite(total) or not _number(outbound_minutes, 0.0, PROVISION_MAX_HORIZON) or not _number(search_minutes, 0.0, PROVISION_MAX_HORIZON) or not _number(return_minutes, 0.0, PROVISION_MAX_HORIZON) or total <= 0.0 or total > PROVISION_MAX_HORIZON:
		return result
	result.total_minutes = total
	if layout == null or not _actor_ready(identity):
		result.reason = "invalid_actor"
		return result
	if shelter.is_empty():
		result.reason = "no_shelter"
		return result
	var record: Dictionary = players[identity]
	var session = record.session
	if not session.in_shelter or not _shelter_contains(record.position):
		result.reason = "access_denied"
		return result
	result.valid = true
	var slots: int = maxi(0, session.capacity - session.bag_count())
	var load_count := 0
	var consumed := 0
	for kind: String in PROVISION_DRAIN:
		var current: float = session.hunger if kind == "food" else session.thirst
		var rate: float = float(PROVISION_DRAIN[kind]) * session.needs_drain_scale() / session.GAME_MINUTES_PER_SECOND
		var gain: float = PROVISION_GAIN[kind]
		var needed: int = ceili(maxf(0.0, PROVISION_RESERVE + total * rate - current) / gain)
		var from_depot: int = maxi(0, needed - int(session.inventory[kind]))
		var before_pickup: int = ceili(maxf(0.0, PROVISION_RESERVE + (outbound_minutes + search_minutes) * rate - current) / gain)
		result.required[kind] = needed
		result.load_from_depot[kind] = from_depot
		result.missing[kind] = maxi(0, from_depot - int(shelter.stash[kind]))
		result.consumed_before_pickup[kind] = before_pickup
		load_count += from_depot
		consumed += before_pickup
	if result.missing.food > 0 or result.missing.water > 0:
		result.reason = "supplies_required"
	elif load_count > slots:
		result.reason = "bag_full"
	else:
		result.reason = "ready"
		result.can_depart = true
		result.departure_free = slots - load_count
		result.pickup_free = mini(session.capacity, int(result.departure_free) + consumed)
		result.deposit_free = int(shelter_storage_status(identity).free) + load_count
		result.deliverable = mini(result.pickup_free, result.deposit_free)
	return result

## A cooperative plan combines the existing personal forecasts, but counts the
## shared depot and its return capacity only once. No teammate's inventory
## is changed or loaded on their behalf.
func shelter_team_expedition_status(identities: Array, outbound_minutes: float, search_minutes: float, return_minutes: float) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_team", "can_depart": false, "members": {}, "blocked_members": {}, "total_minutes": 0.0, "load_from_depot": {"food": 0, "water": 0}, "shared_missing": {"food": 0, "water": 0}, "departure_free": 0, "pickup_free": 0, "deposit_free": 0, "deliverable": 0, "delivery_allocations": {}}
	if identities.is_empty() or identities.size() > MAX_PLAYERS:
		return result
	var seen: Dictionary = {}
	for identity: Variant in identities:
		if not identity is String or identity.is_empty() or seen.has(identity):
			return result
		seen[identity] = true
	var ids: Array = identities.duplicate()
	ids.sort()
	for identity: String in ids:
		var plan: Dictionary = shelter_expedition_status(identity, outbound_minutes, search_minutes, return_minutes)
		result.members[identity] = plan
		result.total_minutes = plan.total_minutes
		if not plan.valid:
			result.reason = plan.reason
			result.blocked_members[identity] = plan.reason
			return result
		if not plan.can_depart:
			result.blocked_members[identity] = plan.reason
		for kind: String in PROVISION_DRAIN:
			result.load_from_depot[kind] += int(plan.load_from_depot[kind])
	result.valid = true
	var loaded := 0
	for kind: String in PROVISION_DRAIN:
		var wanted: int = result.load_from_depot[kind]
		result.shared_missing[kind] = maxi(0, wanted - int(shelter.stash[kind]))
		loaded += wanted
	if result.shared_missing.food > 0 or result.shared_missing.water > 0:
		result.reason = "supplies_required"
		return result
	if not result.blocked_members.is_empty():
		result.reason = "member_blocked"
		return result
	result.reason = "ready"
	result.can_depart = true
	result.deposit_free = int(shelter_storage_status(ids[0]).free) + loaded
	var deposit_left: int = result.deposit_free
	for identity: String in ids:
		var plan: Dictionary = result.members[identity]
		result.departure_free += int(plan.departure_free)
		result.pickup_free += int(plan.pickup_free)
		var delivery: int = mini(deposit_left, int(plan.pickup_free))
		result.delivery_allocations[identity] = delivery
		result.deliverable += delivery
		deposit_left -= delivery
	return result

## Protect the remaining occupants' provision budget for the expedition's
## entire absence plus an optional delay. This is advisory, never a lock on
## food/water consumption or withdrawal. Occupants may open the depot later.
func shelter_expedition_reserve_status(identities: Array, outbound_minutes: float, search_minutes: float, return_minutes: float, buffer_minutes: float = 0.0) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_duration", "can_depart": false, "horizon_minutes": 0.0, "buffer_minutes": 0.0, "expedition": {}, "residents": {}, "excluded": [], "reserve_required": {"food": 0, "water": 0}, "available_for_expedition": {"food": 0, "water": 0}, "base_shortfall_after_departure": {"food": 0, "water": 0}, "total_shortfall": {"food": 0, "water": 0}}
	var trip: Dictionary = shelter_team_expedition_status(identities, outbound_minutes, search_minutes, return_minutes)
	result.expedition = trip
	if not trip.valid:
		result.reason = trip.reason
		return result
	var horizon: float = trip.total_minutes + buffer_minutes
	if not _number(buffer_minutes, 0.0, PROVISION_MAX_HORIZON) or not is_finite(horizon) or horizon > PROVISION_MAX_HORIZON:
		return result
	result.valid = true
	result.horizon_minutes = horizon
	result.buffer_minutes = buffer_minutes
	var ids: Array = players.keys()
	ids.sort()
	for identity: String in ids:
		if identities.has(identity):
			continue
		var record: Dictionary = players[identity]
		if not _active(identity) or not record.connected or record.session.health <= 0.0 or not _shelter_contains(record.position):
			result.excluded.append(identity)
			continue
		var session = record.session
		var resident: Dictionary = {}
		for kind: String in PROVISION_DRAIN:
			var current: float = session.hunger if kind == "food" else session.thirst
			var rate: float = float(PROVISION_DRAIN[kind]) * session.needs_drain_scale() / session.GAME_MINUTES_PER_SECOND
			var gain: float = PROVISION_GAIN[kind]
			var needed: int = ceili(maxf(0.0, PROVISION_RESERVE + horizon * rate - current) / gain)
			var from_depot: int = maxi(0, needed - int(session.inventory[kind]))
			resident[kind] = {"required": needed, "from_depot": from_depot}
			result.reserve_required[kind] += from_depot
		result.residents[identity] = resident
	for kind: String in PROVISION_DRAIN:
		var stock: int = int(shelter.stash[kind])
		var reserve: int = int(result.reserve_required[kind])
		var load_count: int = int(trip.load_from_depot[kind])
		result.available_for_expedition[kind] = maxi(0, stock - reserve)
		result.base_shortfall_after_departure[kind] = maxi(0, reserve - maxi(0, stock - load_count))
		result.total_shortfall[kind] = maxi(0, reserve + load_count - stock)
	if not trip.can_depart:
		result.reason = trip.reason
	elif result.total_shortfall.food > 0 or result.total_shortfall.water > 0:
		result.reason = "base_reserve_required"
	else:
		result.reason = "ready"
		result.can_depart = true
	return result

## Prioritized host-side emergency report. Severity is advisory, not a
## command to move, spend supplies or abandon the shelter.
func shelter_emergency_status(identity: String, horizon_minutes: float = 360.0) -> Dictionary:
	var result := {"valid": false, "reason": "no_shelter", "severity": "unknown", "priority": "none", "issues": [], "security": {}, "storage": {}, "maintenance": {}, "provisions": {}, "evacuation": {}, "occupants": []}
	if shelter.is_empty():
		return result
	if not players.has(identity) or layout == null or ended:
		result.reason = "invalid_actor"
		return result
	var provisions: Dictionary = shelter_provision_status(horizon_minutes)
	if not provisions.valid:
		result.reason = "invalid_duration"
		return result
	result.valid = true
	result.reason = "ready"
	var id: String = str(shelter.get("building", ""))
	var security: Dictionary = shelter_security(id)
	var storage: Dictionary = shelter_storage_status(identity)
	var evacuation: Dictionary = shelter_evacuation_status()
	result.security = security
	result.storage = storage
	result.evacuation = evacuation
	result.provisions = provisions
	var issues: Array = result.issues
	if security.alert == "infected":
		issues.append({"code": "interior_threat", "severity": "emergency"})
	if security.under_attack:
		issues.append({"code": "entry_assault", "severity": "emergency"})
	var ids: Array = players.keys()
	ids.sort()
	for who: String in ids:
		var record: Dictionary = players[who]
		if not _shelter_contains(record.position):
			continue
		if record.status == "downed":
			issues.append({"code": "survivor_downed", "severity": "emergency", "identity": who})
		elif record.status == "active" and record.connected and not record.session.permadead:
			result.occupants.append(who)
			if record.session.hunger <= 0.0 or record.session.thirst <= 0.0:
				issues.append({"code": "survivor_depleted", "severity": "emergency", "identity": who})
	if security.alert == "unknown":
		issues.append({"code": "security_unconfirmed", "severity": "urgent"})
	if security.entry_state == "critical":
		issues.append({"code": "defense_critical", "severity": "urgent"})
	if not shelter.get("legacy", false):
		result.maintenance = barricade_maintenance_status(identity, id)
		if security.entry_state == "open":
			issues.append({"code": "entry_exposed", "severity": "urgent"})
		elif security.condition in ["worn", "damaged"]:
			issues.append({"code": "defense_worn", "severity": "warning"})
	# The overall forecast also includes expedition members; identify their
	# shortage separately so the base's own status is not misrepresented.
	var local_shortfall := {"food": 0, "water": 0}
	for who: String in result.occupants:
		if provisions.survivors.has(who):
			for kind: String in PROVISION_DRAIN:
				local_shortfall[kind] += int(provisions.survivors[who][kind].shortfall)
	if local_shortfall.water > 0:
		issues.append({"code": "water_shortage", "severity": "urgent", "amount": local_shortfall.water})
	if local_shortfall.food > 0:
		issues.append({"code": "food_shortage", "severity": "urgent", "amount": local_shortfall.food})
	if evacuation.remaining_count > 0:
		issues.append({"code": "evacuation_cargo_shortfall", "severity": "warning", "amount": evacuation.remaining_count})
	if evacuation.bed_required and evacuation.bed_carrier.is_empty():
		issues.append({"code": "bed_recovery_unavailable", "severity": "warning"})
	if storage.free == 0:
		issues.append({"code": "depot_full", "severity": "warning"})
	# Stable severity ordering retains the declared priority within each tier.
	var ordered: Array = []
	for severity: String in ["emergency", "urgent", "warning"]:
		for issue: Dictionary in issues:
			if issue.severity == severity:
				ordered.append(issue)
	result.issues = ordered
	result.severity = "stable" if ordered.is_empty() else ordered[0].severity
	result.priority = "none" if ordered.is_empty() else ordered[0].code
	return result

## Ordered recovery checklist for the active building shelter. This is a
## stricter planning target than the existing sleep/depot access rules.
## Threat clearance is live; no permanent "recovered" flag is serialized.
func shelter_recovery_status(identity: String, horizon_minutes: float = 360.0) -> Dictionary:
	var result := {"valid": false, "reason": "no_shelter", "ready": false, "stage": "unavailable", "remaining_rooms": [], "defense_action": "none", "construction": {}, "maintenance": {}, "resupply": {"food": 0, "water": 0}, "emergency": {}, "steps": []}
	if shelter.is_empty():
		return result
	if shelter.get("legacy", false):
		result.reason = "legacy_shelter"
		return result
	var report: Dictionary = shelter_emergency_status(identity, horizon_minutes)
	if not report.valid:
		result.reason = report.reason
		return result
	var id: String = str(shelter.get("building", ""))
	var inspection: Dictionary = shelter_room_status(identity, id)
	if not inspection.valid:
		result.reason = "invalid_building"
		return result
	result.valid = true
	result.reason = "ready"
	result.emergency = report
	for room: Dictionary in inspection.rooms:
		if not room.checked:
			result.remaining_rooms.append(room)
	var security: Dictionary = report.security
	if security.entry_state in ["open", "door"] or not barricades.get(id, {}).get("reinforced", false):
		result.defense_action = "reinforce"
		result.construction = barricade_construction_status(identity, id, _entry_position(id))
	elif security.integrity_ratio < 1.0:
		result.defense_action = "repair"
		result.maintenance = report.maintenance
	var casualties := false
	for issue: Dictionary in report.issues:
		if issue.code in ["survivor_downed", "survivor_depleted"]:
			casualties = true
		if issue.code == "food_shortage":
			result.resupply.food = issue.amount
		elif issue.code == "water_shortage":
			result.resupply.water = issue.amount
	var steps: Array = result.steps
	steps.append({"code": "clear_threats", "complete": security.alert == "clear"})
	steps.append({"code": "stabilize_survivors", "complete": not casualties})
	steps.append({"code": "restore_defense", "complete": result.defense_action == "none"})
	steps.append({"code": "reinspect_rooms", "complete": inspection.complete})
	steps.append({"code": "replenish_supplies", "complete": result.resupply.food == 0 and result.resupply.water == 0})
	result.stage = "operational"
	for step: Dictionary in steps:
		if not step.complete:
			result.stage = step.code
			break
	result.ready = result.stage == "operational"
	return result

## An evacuation snapshot assigns only currently accessible physical capacity.
## Reserve one backpack slot for the bed before distributing stored items.
## The assignment is advice, not an inventory reservation or a remote command.
func shelter_evacuation_status() -> Dictionary:
	var result := {"active": not shelter.is_empty(), "stored": 0, "transport_slots": 0, "bed_required": false, "bed_carrier": "", "allocations": {}, "remaining": {}, "remaining_count": 0, "can_empty_in_one_load": false, "can_abandon_after_load": false}
	if shelter.is_empty():
		return result
	var ids: Array = players.keys()
	ids.sort()
	var free_slots: Dictionary = {}
	var bed_carrier: String = ""
	result.bed_required = beds.has(str(shelter.get("building", "")))
	for identity: String in ids:
		if not _actor_ready(identity):
			continue
		var record: Dictionary = players[identity]
		var free: int = maxi(0, record.session.capacity - record.session.bag_count())
		var access: bool = record.session.in_shelter and _shelter_contains(record.position)
		if access:
			free_slots[identity] = free
		if _near(record.position, shelter.position) and (not result.bed_required or (record.session.inventory.has("bed") and free > 0)):
			# Prefer an actor who does not need their slots for the depot.
			if bed_carrier.is_empty() or (free_slots.has(bed_carrier) and not access):
				bed_carrier = identity
	if result.bed_required and not bed_carrier.is_empty():
		result.bed_carrier = bed_carrier
		if free_slots.has(bed_carrier):
			free_slots[bed_carrier] -= 1
	var stock: Dictionary = shelter.stash.duplicate(true)
	for kind: String in stock:
		result.stored += int(stock[kind])
	for identity: String in ids:
		if not free_slots.has(identity):
			continue
		var free: int = free_slots[identity]
		result.transport_slots += free
		var allocation: Dictionary = {}
		for kind: String in DEPOT_KINDS:
			var count: int = mini(free, int(stock.get(kind, 0)))
			if count > 0:
				allocation[kind] = count
				stock[kind] -= count
				free -= count
		if not allocation.is_empty():
			result.allocations[identity] = allocation
	for kind: String in stock:
		if stock[kind] > 0:
			result.remaining[kind] = stock[kind]
			result.remaining_count += int(stock[kind])
	result.can_empty_in_one_load = result.remaining_count == 0
	result.can_abandon_after_load = result.can_empty_in_one_load and not bed_carrier.is_empty()
	return result

## Survey the people separately from cargo evacuation. A missing sampled
## route is a planning blocker, not proof that the physics engine traps them.
## Assistance suggestions are immediate local opportunities, not reservations.
func _new_team_egress_report() -> Dictionary:
	return {"valid": false, "reason": "no_shelter", "members": {}, "outside": [], "excluded": [], "isolated": [], "unassessed": [], "needs_assistance": [], "needs_wake": [], "disconnected": [], "assistance": {}, "unassigned": [], "can_exit_now": false, "all_routes_found": false, "cargo": {}}

func shelter_team_egress_status() -> Dictionary:
	var result: Dictionary = _new_team_egress_report()
	if shelter.is_empty():
		return result
	if shelter.get("legacy", false):
		result.reason = "legacy_shelter"
		return result
	var id: String = str(shelter.get("building", ""))
	if layout == null or ended or _building(id).is_empty():
		result.reason = "unavailable"
		return result
	result.valid = true
	result.cargo = shelter_evacuation_status()
	return _building_team_egress_status(id, result)

## Reuse the same occupant and rescue survey at alternate sites. The caller
## owns the site context and decides whether any cargo report applies.
func _building_team_egress_status(id: String, result: Dictionary) -> Dictionary:
	var building: Dictionary = _building(id)
	var ids: Array = players.keys()
	ids.sort()
	var carrying: Dictionary = {}
	for who: String in ids:
		var carrier: String = players[who].carried_by
		if not carrier.is_empty():
			carrying[carrier] = who
	for who: String in ids:
		var record: Dictionary = players[who]
		if record.status not in ["active", "downed"] or record.session.permadead:
			result.excluded.append(who)
			continue
		if not _building_contains(building, record.position):
			result.outside.append(who)
			continue
		var route: Dictionary = shelter_egress_status(id, record.position)
		var member := {"route": route, "status": "ready", "carrier": record.carried_by, "carrying": carrying.get(who, ""), "down_remaining": record.down_remaining, "terminal_infection": record.session.infection >= 80.0}
		result.members[who] = member
		if not route.valid or route.reason == "origin_obstructed":
			result.unassessed.append(who)
		elif not route.geometry_reachable:
			result.isolated.append(who)
		if not record.connected:
			result.disconnected.append(who)
		if record.sleeping:
			result.needs_wake.append(who)
		if not record.carried_by.is_empty():
			member.status = "carried"
		elif record.status == "downed":
			member.status = "needs_assistance"
			result.needs_assistance.append(who)
		elif not record.connected:
			member.status = "disconnected"
		elif record.sleeping:
			member.status = "sleeping"
		elif not route.geometry_reachable:
			member.status = "route_unconfirmed"
		elif not route.can_exit_now:
			member.status = "exit_blocked"
	# Assign at most one nearby casualty per available helper. Prefer the
	# shortest remaining down timer, then stable identities. Never imply
	# that a helper can reach someone through a wall or another floor.
	var casualties: Array = result.needs_assistance.duplicate()
	casualties.sort_custom(func(a: String, b: String) -> bool:
		var ta: float = players[a].down_remaining
		var tb: float = players[b].down_remaining
		return a < b if ta == tb else ta < tb)
	var used: Dictionary = {}
	var centre: Vector3 = building.position
	for target: String in casualties:
		var casualty: Dictionary = players[target]
		var assigned := false
		for helper: String in ids:
			if helper == target or used.has(helper) or carrying.has(helper) or not result.members.has(helper) or not _actor_ready(helper):
				continue
			var a: Vector3 = players[helper].position - centre
			var b: Vector3 = casualty.position - centre
			var floor_index: int = roundi(a.y / 3.2)
			if absf(a.y - b.y) > 0.25 or not _near(a, b) or not result.members[helper].route.geometry_reachable:
				continue
			if not _egress_segment_clear(building, floor_index, Vector2(a.x, a.z), Vector2(b.x, b.z)):
				continue
			result.assistance[target] = {"helper": helper, "action": "revive" if _can_revive(helper, target) and casualty.down_remaining > 3.0 else "carry"}
			used[helper] = true
			assigned = true
			break
		if not assigned:
			result.unassigned.append(target)
	result.all_routes_found = not result.members.is_empty() and result.isolated.is_empty() and result.unassessed.is_empty()
	result.can_exit_now = result.all_routes_found and result.needs_assistance.is_empty() and result.needs_wake.is_empty() and result.disconnected.is_empty()
	for who: String in result.members:
		var member: Dictionary = result.members[who]
		if not member.route.can_exit_now:
			result.can_exit_now = false
		if member.status == "carried":
			if not result.members.has(member.carrier) or result.members[member.carrier].status != "ready":
				result.can_exit_now = false
	result.reason = "ready" if result.can_exit_now else "no_occupants" if result.members.is_empty() else "attention_required"
	return result

## Local regrouping survey. Candidates are fixed relative to the modeled
## entrance, so a selected index remains stable when threats change.
## Only the short exterior approach is sampled, not each survivor's journey.
func shelter_rally_status(identities: Array, candidate_index: int = -1) -> Dictionary:
	var result := {"valid": false, "reason": "no_shelter", "candidates": [], "selected_index": -1, "point": null, "members": {}, "gathered": [], "missing": [], "needs_assistance": [], "all_gathered": false, "can_return": false, "return_reason": "unavailable", "return_access": {}}
	if shelter.is_empty() or shelter.get("legacy", false):
		return result
	var id: String = str(shelter.get("building", ""))
	if layout == null or ended or _building(id).is_empty():
		result.reason = "unavailable"
		return result
	if identities.is_empty() or identities.size() > MAX_PLAYERS:
		result.reason = "invalid_team"
		return result
	var seen: Dictionary = {}
	for who: Variant in identities:
		if not who is String or seen.has(who) or not players.has(who) or players[who].status not in ["active", "downed"] or players[who].session.permadead:
			result.reason = "invalid_team"
			return result
		seen[who] = true
	if candidate_index < -1 or candidate_index >= 6:
		result.reason = "invalid_candidate"
		return result
	result.valid = true
	_survey_rally_candidates(_entry_position(id), candidate_index, result)
	if result.selected_index == -1:
		result.reason = "no_clear_candidate"
		return result
	var selected: Dictionary = result.candidates[result.selected_index]
	var point: Vector3 = selected.position
	result.point = point
	result.reason = selected.approach.reason
	var ids: Array = identities.duplicate()
	ids.sort()
	for who: String in ids:
		var record: Dictionary = players[who]
		var present: bool = not _shelter_contains(record.position) and _near(record.position, point, 3.0)
		var ready: bool = present and _actor_ready(who)
		result.members[who] = {"present": present, "ready": ready, "inside": _shelter_contains(record.position), "connected": record.connected, "sleeping": record.sleeping, "status": record.status, "carrier": record.carried_by, "distance": record.position.distance_to(point)}
		if present:
			result.gathered.append(who)
		else:
			result.missing.append(who)
		if record.status == "downed" or not record.carried_by.is_empty():
			result.needs_assistance.append(who)
	result.all_gathered = result.missing.is_empty()
	var access: Dictionary = shelter_return_access_status(id)
	result.return_access = access
	if selected.approach.reason != "clear":
		result.return_reason = selected.approach.reason
	elif not result.all_gathered:
		result.return_reason = "team_not_gathered"
	elif not result.needs_assistance.is_empty():
		result.return_reason = "assistance_required"
	elif not access.geometry_reachable:
		result.return_reason = "return_route_unconfirmed"
	elif not access.can_exit_now:
		result.return_reason = access.reason
	else:
		var ready := true
		for member: Dictionary in result.members.values():
			ready = ready and member.ready
		if not ready:
			result.return_reason = "member_unavailable"
		else:
			var bed_safe: Variant = threat_at.call(beds[id].position) if threat_at.is_valid() else null
			result.return_reason = "threat_unknown" if not bed_safe is bool else "local_threat" if bed_safe else "ready"
			result.can_return = result.return_reason == "ready"
	return result

## Shared candidate geometry; the site-specific return checks stay separate.
func _survey_rally_candidates(entrance: Vector3, candidate_index: int, result: Dictionary) -> void:
	var offsets: Array[Vector2] = [Vector2(0, 6), Vector2(-4, 6), Vector2(4, 6), Vector2(0, 10), Vector2(-4, 10), Vector2(4, 10)]
	var start := Vector2(entrance.x, entrance.z + 1.5)
	for i: int in range(offsets.size()):
		var target := Vector2(entrance.x, entrance.z) + offsets[i]
		var route: Dictionary = _rally_approach(start, target)
		result.candidates.append({"index": i, "position": Vector3(target.x, layout.height_at(target), target.y), "approach": route})
		if candidate_index == -1 and result.selected_index == -1 and route.reason == "clear":
			result.selected_index = i
	if candidate_index >= 0:
		result.selected_index = candidate_index

func _rally_approach(start: Vector2, target: Vector2) -> Dictionary:
	var result := {"reason": "clear", "geometry_reachable": true, "threat_known": true, "threat_detected": false, "distance": start.distance_to(target)}
	var steps: int = maxi(1, ceili(start.distance_to(target)))
	var last_height: float = layout.height_at(start)
	for i: int in range(steps + 1):
		var point: Vector2 = start.lerp(target, float(i) / steps)
		var height: float = layout.height_at(point)
		if not layout.passable(point) or not layout.building_at(point).is_empty() or absf(height - last_height) > 0.5:
			result.geometry_reachable = false
			result.reason = "approach_obstructed"
			return result
		last_height = height
		var observed: Variant = threat_at.call(Vector3(point.x, height, point.y)) if threat_at.is_valid() else null
		if not observed is bool:
			result.threat_known = false
		elif observed:
			result.threat_detected = true
	result.reason = "local_threat" if result.threat_detected else "threat_unknown" if not result.threat_known else "clear"
	return result

## Temporary refuge candidates use ordinary indoor camping, never another
## shared depot or return anchor. Require personal inspection, live clearance
## and a sampled escape route that does not require destroying reinforcement.
func shelter_contingency_site_status(identity: String, building_id: String) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_building", "id": building_id, "security": {}, "checked": 0, "total": 0, "point": null, "route": {}, "distance": null, "recommended": false, "can_rest_now": false}
	if layout == null or not _actor_ready(identity):
		result.reason = "invalid_actor"
		return result
	var building: Dictionary = _building(building_id)
	if building.is_empty():
		return result
	if shelter.is_empty() or shelter.get("legacy", false):
		result.reason = "no_primary_shelter"
		return result
	if shelter.get("building", "") == building_id:
		result.reason = "primary_shelter"
		return result
	result.valid = true
	var inspection: Dictionary = shelter_room_status(identity, building_id)
	result.checked = inspection.checked
	result.total = inspection.total
	var security: Dictionary = shelter_security(building_id)
	result.security = security
	if security.alert != "clear":
		result.reason = "security_" + str(security.alert)
		return result
	if barricades.get(building_id, {}).get("reinforced", false):
		result.reason = "reinforced_exit"
		return result
	if not inspection.complete:
		result.reason = "rooms_unchecked"
		return result
	var actor: Vector3 = players[identity].position
	var points: Array[Vector3] = []
	# Prefer the actual standing position if it is inside an authored room.
	var actual_room: Dictionary = layout.room_at(actor)
	if not actual_room.is_empty() and layout.building_at(Vector2(actor.x, actor.z)).get("id", "") == building_id and not str(actual_room.id).begins_with("hall"):
		points.append(actor)
	for room: Dictionary in building.rooms:
		if not str(room.id).begins_with("hall"):
			var point: Vector3 = layout.room_position(building, room)
			if not points.has(point):
				points.append(point)
	points.sort_custom(func(a: Vector3, b: Vector3) -> bool:
		return actor.distance_squared_to(a) < actor.distance_squared_to(b))
	result.reason = "no_rest_point"
	for point: Vector3 in points:
		if not _floor_free(point):
			continue
		var observed: Variant = threat_at.call(point) if threat_at.is_valid() else null
		if not observed is bool or observed:
			result.reason = "local_threat" if observed is bool else "threat_unknown"
			continue
		var route: Dictionary = shelter_egress_status(building_id, point)
		if not route.geometry_reachable:
			continue
		result.point = point
		result.route = route
		result.distance = actor.distance_to(point)
		result.recommended = true
		result.can_rest_now = actor.is_equal_approx(point) and not players[identity].session.in_shelter
		result.reason = "ready" if result.can_rest_now else "travel_required"
		return result
	return result

## Selected sites only: no scan of the entire generated world and no claim
## that straight-line distance is a navigable exterior route.
func shelter_contingency_status(identity: String, building_ids: Array) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_selection", "primary_id": str(shelter.get("building", "")), "sites": [], "rejected": [], "recommended_id": ""}
	if not _actor_ready(identity) or building_ids.is_empty() or building_ids.size() > 8:
		return result
	var seen: Dictionary = {}
	for id: Variant in building_ids:
		if not id is String or seen.has(id):
			return result
		seen[id] = true
	if shelter.is_empty() or shelter.get("legacy", false):
		result.reason = "no_primary_shelter"
		return result
	result.valid = true
	for id: String in building_ids:
		var site: Dictionary = shelter_contingency_site_status(identity, id)
		if site.valid:
			result.sites.append(site)
		else:
			result.rejected.append({"id": id, "reason": site.reason})
	result.sites.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		if a.recommended != b.recommended:
			return a.recommended
		if a.recommended and a.distance != b.distance:
			return a.distance < b.distance
		return a.id < b.id)
	result.reason = "no_clear_refuge"
	if not result.sites.is_empty() and result.sites[0].recommended:
		result.recommended_id = result.sites[0].id
		result.reason = "ready"
	return result

## Outside the primary shelter, camping does not suspend food or water
## consumption. Budget each selected survivor separately, including travel
## and delay; never assume transfers, loot, or access to the primary depot.
## Coverage is a provision estimate, not permission to travel or sleep.
func shelter_contingency_provision_status(identities: Array, building_id: String, outbound_minutes: float, stay_minutes: float, return_minutes: float, buffer_minutes: float = 0.0) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_duration", "id": building_id, "reserve": PROVISION_RESERVE, "total_minutes": 0.0, "travel_and_buffer_minutes": 0.0, "stay_minutes": 0.0, "members": {}, "blocked_members": [], "carried": {"food": 0, "water": 0}, "required": {"food": 0, "water": 0}, "shortfall": {"food": 0, "water": 0}, "covered": false, "return_covered": false, "max_stay_minutes": 0.0, "limiting_members": [], "security": {}}
	var total: float = outbound_minutes + stay_minutes + return_minutes + buffer_minutes
	if not _number(outbound_minutes, 0.0, PROVISION_MAX_HORIZON) or not _number(stay_minutes, 0.0, PROVISION_MAX_HORIZON) or not _number(return_minutes, 0.0, PROVISION_MAX_HORIZON) or not _number(buffer_minutes, 0.0, PROVISION_MAX_HORIZON) or not is_finite(total) or total > PROVISION_MAX_HORIZON:
		return result
	if layout == null or ended or shelter.is_empty() or shelter.get("legacy", false):
		result.reason = "no_primary_shelter"
		return result
	if building_id == shelter.get("building", "") or _building(building_id).is_empty():
		result.reason = "invalid_refuge"
		return result
	result.reason = "invalid_team"
	if identities.is_empty() or identities.size() > MAX_PLAYERS:
		return result
	var seen: Dictionary = {}
	for who: Variant in identities:
		if not who is String or who.is_empty() or seen.has(who) or not players.has(who):
			return result
		seen[who] = true
	var ids: Array = identities.duplicate()
	ids.sort()
	for who: String in ids:
		var record: Dictionary = players[who]
		if not _active(who) or not record.connected or record.session.health <= 0.0 or not record.carried_by.is_empty():
			result.blocked_members.append(who)
	if not result.blocked_members.is_empty():
		result.reason = "member_unavailable"
		return result
	result.valid = true
	result.total_minutes = total
	result.stay_minutes = stay_minutes
	var fixed_minutes: float = outbound_minutes + return_minutes + buffer_minutes
	result.travel_and_buffer_minutes = fixed_minutes
	result.security = shelter_security(building_id)
	var horizon_limit: float = PROVISION_MAX_HORIZON - fixed_minutes
	var group_stay: float = INF
	result.return_covered = true
	for who: String in ids:
		var record: Dictionary = players[who]
		var session = record.session
		var member := {"food": {}, "water": {}, "sleeping": record.sleeping, "covered": true, "return_covered": true, "max_stay_minutes": 0.0, "limiting_kind": ""}
		var raw_stay: float = INF
		for kind: String in PROVISION_DRAIN:
			var current: float = session.hunger if kind == "food" else session.thirst
			var rate: float = float(PROVISION_DRAIN[kind]) * session.needs_drain_scale() / session.GAME_MINUTES_PER_SECOND
			var gain: float = PROVISION_GAIN[kind]
			var count: int = int(session.inventory[kind])
			var required: int = ceili(maxf(0.0, PROVISION_RESERVE + total * rate - current) / gain)
			var fixed_required: int = ceili(maxf(0.0, PROVISION_RESERVE + fixed_minutes * rate - current) / gain)
			var missing: int = maxi(0, required - count)
			var margin: float = (current + count * gain - PROVISION_RESERVE) / rate - fixed_minutes
			if margin < raw_stay:
				raw_stay = margin
				member.limiting_kind = kind
			member[kind] = {"current": current, "carried": count, "required": required, "shortfall": missing, "travel_and_buffer_required": fixed_required, "stay_margin_minutes": margin, "portable_minutes_to_reserve": maxf(0.0, (current + count * gain - PROVISION_RESERVE) / rate)}
			member.covered = member.covered and missing == 0
			member.return_covered = member.return_covered and count >= fixed_required
			result.carried[kind] += count
			result.required[kind] += required
			result.shortfall[kind] += missing
		member.max_stay_minutes = clampf(raw_stay, 0.0, horizon_limit)
		result.return_covered = result.return_covered and member.return_covered
		result.members[who] = member
		if raw_stay < group_stay and not is_equal_approx(raw_stay, group_stay):
			group_stay = raw_stay
			result.limiting_members = [who]
		elif is_equal_approx(raw_stay, group_stay):
			result.limiting_members.append(who)
	result.max_stay_minutes = clampf(group_stay, 0.0, horizon_limit)
	result.covered = result.shortfall.food == 0 and result.shortfall.water == 0
	result.reason = "ready" if result.covered else "stay_shortfall" if result.return_covered else "travel_reserve_shortfall"
	return result

## A conservative direct-transfer plan for the selected refuge team.
## Preserve each donor's entire planned requirement; prioritize recipients'
## travel reserve before their stay. Never borrow depot items or assume relay
## transfers, simultaneous swaps, movement, consumption, or future free slots.
func shelter_contingency_redistribution_status(identities: Array, building_id: String, outbound_minutes: float, stay_minutes: float, return_minutes: float, buffer_minutes: float = 0.0) -> Dictionary:
	var baseline: Dictionary = shelter_contingency_provision_status(identities, building_id, outbound_minutes, stay_minutes, return_minutes, buffer_minutes)
	var result := {"valid": baseline.valid, "reason": baseline.reason, "baseline": baseline, "steps": [], "members": {}, "shortfall": {"food": 0, "water": 0}, "return_shortfall": {"food": 0, "water": 0}, "covered": false, "return_covered": false, "max_stay_minutes": 0.0, "moved": {"food": 0, "water": 0}}
	if not baseline.valid:
		return result
	var ids: Array = baseline.members.keys()
	ids.sort()
	for who: String in ids:
		var session = players[who].session
		result.members[who] = {"food": int(session.inventory.food), "water": int(session.inventory.water), "free": maxi(0, session.capacity - session.bag_count()), "ready": _actor_ready(who), "shortfall": {}, "return_shortfall": {}, "max_stay_minutes": 0.0}
	return _plan_provision_transfers(result)

## Shared redistribution arithmetic for real bags and projected post-loot
## bags. For local collection plans, additionally require a clear direct
## interaction between occupants of the chosen refuge.
func _plan_provision_transfers(result: Dictionary, building: Dictionary = {}) -> Dictionary:
	var baseline: Dictionary = result.baseline
	var ids: Array = result.members.keys()
	ids.sort()
	for requirement: String in ["travel_and_buffer_required", "required"]:
		for receiver: String in ids:
			var target: Dictionary = result.members[receiver]
			if not target.ready:
				continue
			for kind: String in PROVISION_DRAIN:
				var wanted: int = int(baseline.members[receiver][kind][requirement])
				for sender: String in ids:
					if sender == receiver or not result.members[sender].ready or not _near(players[sender].position, players[receiver].position):
						continue
					if not building.is_empty():
						var from: Vector3 = players[sender].position - building.position
						var to: Vector3 = players[receiver].position - building.position
						if absf(from.y - to.y) > 0.25 or not _egress_segment_clear(building, roundi(from.y / 3.2), Vector2(from.x, from.z), Vector2(to.x, to.z)):
							continue
					var source: Dictionary = result.members[sender]
					var spare: int = maxi(0, int(source[kind]) - int(baseline.members[sender][kind].required))
					var amount: int = mini(spare, mini(int(target.free), maxi(0, wanted - int(target[kind]))))
					if amount <= 0:
						continue
					source[kind] -= amount
					source.free += amount
					target[kind] += amount
					target.free -= amount
					result.moved[kind] += amount
					result.steps.append({"sender": sender, "receiver": receiver, "kind": kind, "count": amount})
	var fixed_minutes: float = baseline.travel_and_buffer_minutes
	result.max_stay_minutes = PROVISION_MAX_HORIZON - fixed_minutes
	for who: String in ids:
		var member: Dictionary = result.members[who]
		var session = players[who].session
		var raw_stay: float = INF
		for kind: String in PROVISION_DRAIN:
			var forecast: Dictionary = baseline.members[who][kind]
			var missing: int = maxi(0, int(forecast.required) - int(member[kind]))
			var return_missing: int = maxi(0, int(forecast.travel_and_buffer_required) - int(member[kind]))
			member.shortfall[kind] = missing
			member.return_shortfall[kind] = return_missing
			result.shortfall[kind] += missing
			result.return_shortfall[kind] += return_missing
			var rate: float = float(PROVISION_DRAIN[kind]) * session.needs_drain_scale() / session.GAME_MINUTES_PER_SECOND
			var margin: float = (float(forecast.current) + int(member[kind]) * float(PROVISION_GAIN[kind]) - PROVISION_RESERVE) / rate - fixed_minutes
			raw_stay = minf(raw_stay, margin)
		member.max_stay_minutes = clampf(raw_stay, 0.0, PROVISION_MAX_HORIZON - fixed_minutes)
		result.max_stay_minutes = minf(result.max_stay_minutes, member.max_stay_minutes)
	result.covered = result.shortfall.food == 0 and result.shortfall.water == 0
	result.return_covered = result.return_shortfall.food == 0 and result.return_shortfall.water == 0
	result.reason = "ready" if result.covered else "stay_shortfall" if result.return_covered else "travel_reserve_shortfall"
	return result

## Cheap live guard for an explicitly selected refuge. The authored route
## geometry is static; entry state and infection can change during sleep.
## Do not run a full path search on every accelerated simulation step.
func _contingency_rest_reason(identity: String, building_id: String) -> String:
	if layout == null or not _active(identity):
		return "invalid_actor"
	var record: Dictionary = players[identity]
	if not record.connected or record.session.health <= 0.0 or not record.carried_by.is_empty():
		return "invalid_actor"
	if shelter.is_empty() or shelter.get("legacy", false) or shelter.get("building", "") == building_id or record.session.in_shelter:
		return "refuge_context_changed"
	if _building(building_id).is_empty():
		return "invalid_building"
	var point: Vector3 = record.position
	var room: Dictionary = layout.room_at(point)
	if layout.building_at(Vector2(point.x, point.z)).get("id", "") != building_id or room.is_empty() or str(room.id).begins_with("hall") or not _floor_free(point):
		return "invalid_rest_point"
	var security: Dictionary = shelter_security(building_id)
	if security.alert != "clear":
		return "security_" + str(security.alert)
	if barricades.get(building_id, {}).get("reinforced", false):
		return "reinforced_exit"
	if not shelter_room_status(identity, building_id).complete:
		return "rooms_unchecked"
	var observed: Variant = threat_at.call(point) if threat_at.is_valid() else null
	if not observed is bool:
		return "threat_unknown"
	return "local_threat" if observed else "ready"

## A watcher is a real awake survivor in the same inspected refuge, not
## an NPC assignment, a visibility guarantee, or an automatic defense.
func _contingency_watcher_ready(identity: String, watcher: String, building_id: String) -> bool:
	return watcher != identity and _actor_ready(watcher) and _contingency_rest_reason(watcher, building_id) == "ready"

## Test a sight segment against authored ground-floor wall rectangles.
## This is deliberately not a physics raycast or a test of enemy visibility.
func _watch_sight_clear(building: Dictionary, from: Vector2, to: Vector2) -> bool:
	for wall: Dictionary in building.walls:
		if int(wall.floor) != 0:
			continue
		var r: Rect2 = wall.rect.grow(0.05)
		if r.has_point(from) or r.has_point(to):
			return false
		var corners: Array[Vector2] = [r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]
		for i: int in range(4):
			if Geometry2D.segment_intersects_segment(from, to, corners[i], corners[(i + 1) % 4]) != null:
				return false
	return true

## Inspect one proposed observation point. Sight samples are just inside
## the single authored entrance, never a claim of outdoor or 360-degree
## coverage. Standing clearance, circulation and retreat are independent.
func _watch_post_report(building: Dictionary, position: Vector3, security: Dictionary, survey_route: bool = true) -> Dictionary:
	var result := {"position": position, "reason": "invalid_post", "visible_samples": 0, "sample_count": 3, "blind_samples": [], "route": {}, "recommended": false, "room": "", "distance_to_entry": null}
	if not position.is_finite():
		return result
	var origin: Vector3 = building.position
	var entry: Vector3 = building.entrance
	var local := Vector2(position.x - origin.x, position.z - origin.z)
	result.distance_to_entry = position.distance_to(entry)
	if absf(position.y - origin.y) > 0.25 or float(result.distance_to_entry) > 8.0:
		return result
	var room: Dictionary = layout.room_at(position)
	if layout.building_at(Vector2(position.x, position.z)).get("id", "") != building.id or room.is_empty() or str(room.id).begins_with("hall"):
		return result
	result.room = str(room.id)
	if not _egress_segment_clear(building, 0, local, local):
		result.reason = "obstructed"
		return result
	if _reserved_passage(Rect2(local - Vector2(0.4, 0.4), Vector2(0.8, 0.8)), building, 0):
		result.reason = "reserved_passage"
		return result
	if beds.has(building.id):
		var bed: Vector3 = beds[building.id].position
		if absf(bed.y - position.y) <= 0.25 and absf(bed.x - position.x) <= 0.9 and absf(bed.z - position.z) <= 1.4:
			result.reason = "bed_obstructed"
			return result
	for x: float in [-1.0, 0.0, 1.0]:
		var sample := Vector2(entry.x - origin.x + x, entry.z - origin.z - 0.5)
		if _watch_sight_clear(building, local, sample):
			result.visible_samples += 1
		else:
			result.blind_samples.append(origin + Vector3(sample.x, 0.0, sample.y))
	if survey_route:
		result.route = shelter_egress_status(str(building.id), position)
	if survey_route and not result.route.geometry_reachable:
		result.reason = "no_escape_route"
	elif security.alert != "clear":
		result.reason = "security_" + str(security.alert)
	elif barricades.get(building.id, {}).get("reinforced", false):
		result.reason = "reinforced_exit"
	else:
		var observed: Variant = threat_at.call(position) if threat_at.is_valid() else null
		if not observed is bool or observed:
			result.reason = "local_threat" if observed is bool else "threat_unknown"
		elif result.visible_samples < result.sample_count:
			result.reason = "partial_coverage" if result.visible_samples > 0 else "blind_post"
		else:
			result.reason = "ready"
			result.recommended = true
	return result

## Stable candidate order, shared by previews and timed post-bound rest.
func _watch_post_offsets() -> Array[Vector3]:
	return [Vector3(-3, 0, -3), Vector3(3, 0, -3), Vector3(0, 0, -3), Vector3(-3, 0, -5), Vector3(3, 0, -5), Vector3(0, 0, -5)]

## During a shift recheck the actual position, standing clearance and all
## three sight samples. Authored route geometry is surveyed at admission,
## not searched again at every accelerated simulation step.
func _contingency_watch_post_reason(watcher: String, building_id: String, post_index: int, survey_route: bool = false) -> String:
	var offsets: Array[Vector3] = _watch_post_offsets()
	if post_index < 0 or post_index >= offsets.size() or layout == null:
		return "invalid_post"
	if not _actor_ready(watcher) or _contingency_rest_reason(watcher, building_id) != "ready":
		return "watcher_unavailable"
	var building: Dictionary = _building(building_id)
	if building.is_empty():
		return "invalid_post"
	var anchor: Vector3 = building.entrance + offsets[post_index]
	var point: Vector3 = players[watcher].position
	if point.distance_to(anchor) > 0.75:
		return "watcher_off_post"
	var security: Dictionary = shelter_security(building_id)
	if survey_route:
		var selected: Dictionary = _watch_post_report(building, anchor, security)
		if not selected.recommended:
			return selected.reason
	var current: Dictionary = _watch_post_report(building, point, security, survey_route)
	return current.reason

## Bounded ground-floor observation survey for a personally inspected
## alternate refuge. The existing watch action remains voluntary; this
## report neither places the watcher nor reserves a position.
func shelter_contingency_watch_posts(identity: String, building_id: String) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_actor", "id": building_id, "security": {}, "candidates": [], "current": {}, "recommended_index": -1, "point": null, "can_watch_here": false, "modeled_entries": 0, "exterior_assessed": false, "door_blocks_exterior": false}
	if layout == null or not _actor_ready(identity):
		return result
	var building: Dictionary = _building(building_id)
	if building.is_empty() or shelter.is_empty() or shelter.get("legacy", false) or shelter.get("building", "") == building_id:
		result.reason = "invalid_refuge"
		return result
	result.valid = true
	result.modeled_entries = 1
	var security: Dictionary = shelter_security(building_id)
	result.security = security
	result.door_blocks_exterior = bool(barricades.get(building_id, {}).get("closed", false))
	if not shelter_room_status(identity, building_id).complete:
		result.reason = "rooms_unchecked"
		return result
	var actor: Vector3 = players[identity].position
	result.current = _watch_post_report(building, actor, security)
	result.can_watch_here = result.current.recommended and _contingency_rest_reason(identity, building_id) == "ready"
	var offsets: Array[Vector3] = _watch_post_offsets()
	var best_distance: float = INF
	for index: int in range(offsets.size()):
		var post: Dictionary = _watch_post_report(building, building.entrance + offsets[index], security)
		post.index = index
		result.candidates.append(post)
		if post.recommended:
			var distance: float = actor.distance_squared_to(post.position)
			if distance < best_distance:
				best_distance = distance
				result.recommended_index = index
				result.point = post.position
	result.reason = "ready" if result.can_watch_here or result.recommended_index >= 0 else "no_clear_post"
	return result

## One rotation gives each selected survivor one watch and equal scheduled
## rest. Every handoff needs fresh authorization; supplies are advisory.
func shelter_contingency_watch_status(identities: Array, building_id: String, shift_minutes: float) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_duration", "id": building_id, "shift_minutes": 0.0, "cycle_minutes": 0.0, "members": {}, "blocked_members": {}, "shifts": [], "all_ready": false, "cycle_covered": false, "provisions": {}}
	if not _number(shift_minutes, 1.0, 360.0):
		return result
	if identities.size() < 2 or identities.size() > MAX_PLAYERS:
		result.reason = "invalid_team"
		return result
	var total: float = shift_minutes * identities.size()
	var provisions: Dictionary = shelter_contingency_provision_status(identities, building_id, 0.0, total, 0.0)
	result.provisions = provisions
	if not provisions.valid:
		result.reason = provisions.reason
		return result
	result.valid = true
	result.shift_minutes = shift_minutes
	result.cycle_minutes = total
	result.cycle_covered = provisions.covered
	var ids: Array = provisions.members.keys()
	ids.sort()
	for who: String in ids:
		var rest: Dictionary = shelter_contingency_rest_status(who, building_id)
		var ready: bool = _actor_ready(who) and rest.safe_to_rest
		var reason: String = "ready" if ready else "member_not_ready" if not _actor_ready(who) else rest.reason
		result.members[who] = {"ready": ready, "reason": reason, "watch_minutes": shift_minutes, "rest_minutes": total - shift_minutes}
		if not ready:
			result.blocked_members[who] = reason
	result.all_ready = result.blocked_members.is_empty()
	if not result.all_ready:
		result.reason = "member_blocked"
		return result
	for index: int in range(ids.size()):
		var watcher: String = ids[index]
		var sleepers: Array = ids.duplicate()
		sleepers.erase(watcher)
		result.shifts.append({"watcher": watcher, "sleepers": sleepers, "start_offset_minutes": index * shift_minutes, "end_offset_minutes": (index + 1) * shift_minutes})
	result.reason = "ready" if result.cycle_covered else "supplies_required"
	return result

## On-demand evacuation assessment, including a route from the actual
## position even when security has deteriorated. Geometry is not live
## navigation; no movement or door action is performed.
func shelter_contingency_rest_status(identity: String, building_id: String) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_actor", "id": building_id, "guarded": false, "sleeping": false, "safe_to_rest": false, "must_wake": false, "route": {}, "can_exit_now": false, "watcher": "", "watcher_ready": false, "watch_post_index": -1, "watch_post_reason": "unassigned"}
	if layout == null or not players.has(identity):
		return result
	var record: Dictionary = players[identity]
	result.guarded = record.get("contingency_sleep", "") == building_id and not building_id.is_empty()
	result.sleeping = record.sleeping
	result.reason = _contingency_rest_reason(identity, building_id)
	if not _building(building_id).is_empty():
		result.route = shelter_egress_status(building_id, record.position)
		result.valid = result.route.valid
		var observed: Variant = threat_at.call(record.position) if threat_at.is_valid() else null
		result.can_exit_now = result.route.can_exit_now and _actor_ready(identity) and observed is bool and not observed
		if result.reason == "ready" and not result.route.geometry_reachable:
			result.reason = "no_escape_route"
	if result.guarded:
		result.watcher = str(record.get("contingency_watcher", ""))
		if not result.watcher.is_empty():
			result.watcher_ready = _contingency_watcher_ready(identity, result.watcher, building_id)
			result.watch_post_index = int(record.get("contingency_watch_post", -1))
			if result.watch_post_index >= 0:
				result.watch_post_reason = _contingency_watch_post_reason(result.watcher, building_id, result.watch_post_index)
				result.watcher_ready = result.watcher_ready and result.watch_post_reason == "ready"
			if result.reason == "ready" and not result.watcher_ready:
				result.reason = result.watch_post_reason if result.watch_post_index >= 0 else "watcher_unavailable"
	result.safe_to_rest = result.reason == "ready"
	result.must_wake = result.guarded and result.sleeping and not result.safe_to_rest
	return result

## Explicit guarded entry into ordinary camping. The live guard is transient:
## a checkpoint resumes awake, requiring fresh threat evidence and consent.
## No inventory withdrawal, base activation or automatic movement.
func start_contingency_sleep(identity: String, building_id: String) -> bool:
	var status: Dictionary = shelter_contingency_site_status(identity, building_id)
	if not status.can_rest_now or not start_sleep(identity):
		return false
	players[identity].contingency_sleep = building_id
	return true

## Only the requesting sleeper starts a timed shift. The watcher is neither
## moved nor locked awake; losing their readiness interrupts this sleep.
## Explicit shifts may cross dawn, and use world minutes, not wall time.
func start_contingency_watch_sleep(identity: String, watcher: String, building_id: String, shift_minutes: float) -> bool:
	if not _number(shift_minutes, 1.0, 360.0) or not _contingency_watcher_ready(identity, watcher, building_id):
		return false
	var status: Dictionary = shelter_contingency_rest_status(watcher, building_id)
	if not status.safe_to_rest or not start_contingency_sleep(identity, building_id):
		return false
	var record: Dictionary = players[identity]
	record.contingency_watcher = watcher
	record.sleep_target = elapsed_minutes + shift_minutes
	return true

## Explicit opt-in for a particular surveyed post. No change to ordinary
## watch shifts, and no teleport, reservation or forced watcher action.
func start_contingency_post_sleep(identity: String, watcher: String, building_id: String, shift_minutes: float, post_index: int) -> bool:
	if not _number(shift_minutes, 1.0, 360.0) or watcher == identity:
		return false
	if _contingency_watch_post_reason(watcher, building_id, post_index, true) != "ready":
		return false
	if not start_contingency_watch_sleep(identity, watcher, building_id, shift_minutes):
		return false
	players[identity].contingency_watch_post = post_index
	return true

## Preview a continuous handoff of all the outgoing watcher's sleepers
## at this refuge. Both watchers must be ready simultaneously; a lost watch
## cannot be retroactively repaired. Bound sleepers keep their selected post.
## No new sleep, time extension, movement, reservation or automatic consent.
func shelter_contingency_handoff_status(outgoing: String, incoming: String, building_id: String) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_watchers", "id": building_id, "outgoing": outgoing, "incoming": incoming, "dependents": [], "blocked": {}, "can_handoff": false}
	if layout == null or outgoing == incoming or not players.has(outgoing) or not players.has(incoming):
		return result
	if ended or shelter.is_empty() or shelter.get("legacy", false) or shelter.get("building", "") == building_id or _building(building_id).is_empty():
		result.reason = "invalid_refuge"
		return result
	result.valid = true
	var ids: Array = players.keys()
	ids.sort()
	for who: String in ids:
		var record: Dictionary = players[who]
		if not record.sleeping or record.get("contingency_sleep", "") != building_id or record.get("contingency_watcher", "") != outgoing:
			continue
		var index: int = int(record.get("contingency_watch_post", -1))
		result.dependents.append({"identity": who, "post_index": index, "sleep_target": record.sleep_target, "remaining_minutes": maxf(0.0, float(record.sleep_target) - elapsed_minutes)})
	if result.dependents.is_empty():
		result.reason = "no_dependents"
		return result
	if not _actor_ready(outgoing) or _contingency_rest_reason(outgoing, building_id) != "ready":
		result.reason = "outgoing_unavailable"
		return result
	if not _actor_ready(incoming) or _contingency_rest_reason(incoming, building_id) != "ready":
		result.reason = "incoming_unavailable"
		return result
	var incoming_rest: Dictionary = shelter_contingency_rest_status(incoming, building_id)
	if not incoming_rest.safe_to_rest:
		result.reason = "incoming_" + str(incoming_rest.reason)
		return result
	var surveyed: Dictionary = {}
	for dependent: Dictionary in result.dependents:
		var who: String = dependent.identity
		var reason: String = _contingency_rest_reason(who, building_id)
		if dependent.remaining_minutes <= 0.0000001:
			reason = "shift_expired"
		elif reason == "ready":
			var index: int = dependent.post_index
			if index >= 0:
				if not surveyed.has(index):
					var old_reason: String = _contingency_watch_post_reason(outgoing, building_id, index, true)
					var new_reason: String = _contingency_watch_post_reason(incoming, building_id, index, true) if old_reason == "ready" else "not_assessed"
					surveyed[index] = "outgoing_" + old_reason if old_reason != "ready" else "incoming_" + new_reason if new_reason != "ready" else "ready"
				reason = surveyed[index]
		if reason != "ready":
			result.blocked[who] = reason
	result.can_handoff = result.blocked.is_empty()
	result.reason = "ready" if result.can_handoff else "dependent_blocked"
	return result

## Host command: revalidate the whole group before writing anything.
## Preserve every deadline and post, including different remaining durations.
func handoff_contingency_watch(outgoing: String, incoming: String, building_id: String) -> bool:
	var status: Dictionary = shelter_contingency_handoff_status(outgoing, incoming, building_id)
	if not status.can_handoff:
		return false
	for dependent: Dictionary in status.dependents:
		players[dependent.identity].contingency_watcher = incoming
	return true

## Augment a small bipartite assignment (at most MAX_PLAYERS actors).
## An idle reserve may replace only one group in the independent plan.
func _assign_watch_reserve(watcher: String, groups: Dictionary, assigned: Dictionary, seen: Dictionary) -> bool:
	for reserve: String in groups[watcher].idle_candidates:
		if seen.has(reserve):
			continue
		seen[reserve] = true
		if not assigned.has(reserve) or _assign_watch_reserve(str(assigned[reserve]), groups, assigned, seen):
			assigned[reserve] = watcher
			return true
	return false

## Read-only redundancy survey of actual active shifts, not a failover
## promise. Reuse the handoff authority: both watches must still be ready.
## Existing watchers can be listed as shared options but are never counted
## as independent reserves, even if they watch another refuge.
func shelter_contingency_watch_reserve_status(building_id: String) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_refuge", "id": building_id, "groups": {}, "unwatched_sleepers": [], "degraded_groups": [], "without_idle_reserve": [], "unmatched_groups": [], "independent_assignments": {}, "all_currently_covered": false, "all_independently_replaceable": false}
	if layout == null or ended or shelter.is_empty() or shelter.get("legacy", false) or shelter.get("building", "") == building_id or _building(building_id).is_empty():
		return result
	result.valid = true
	var ids: Array = players.keys()
	ids.sort()
	var occupied_watchers: Dictionary = {}
	for who: String in ids:
		var record: Dictionary = players[who]
		if not record.sleeping or str(record.get("contingency_sleep", "")).is_empty():
			continue
		var watcher: String = str(record.get("contingency_watcher", ""))
		if not watcher.is_empty():
			occupied_watchers[watcher] = true
		if record.contingency_sleep != building_id:
			continue
		if watcher.is_empty():
			result.unwatched_sleepers.append(who)
			continue
		if not result.groups.has(watcher):
			result.groups[watcher] = {"dependents": [], "blocked": {}, "current_ready": false, "idle_candidates": [], "shared_candidates": [], "rejected": {}, "assigned_reserve": ""}
		var group: Dictionary = result.groups[watcher]
		group.dependents.append(who)
		var reason: String = _contingency_rest_reason(who, building_id)
		if float(record.sleep_target) <= elapsed_minutes + 0.0000001:
			reason = "shift_expired"
		elif reason == "ready" and not _contingency_watcher_ready(who, watcher, building_id):
			reason = "watcher_unavailable"
		elif reason == "ready" and record.has("contingency_watch_post"):
			reason = _contingency_watch_post_reason(watcher, building_id, int(record.contingency_watch_post))
		if reason != "ready":
			group.blocked[who] = reason
	var watchers: Array = result.groups.keys()
	watchers.sort()
	if watchers.is_empty():
		result.reason = "no_active_watch"
		return result
	for watcher: String in watchers:
		var group: Dictionary = result.groups[watcher]
		group.current_ready = group.blocked.is_empty()
		if not group.current_ready:
			result.degraded_groups.append(watcher)
			continue
		for candidate: String in ids:
			if candidate == watcher:
				continue
			var handoff: Dictionary = shelter_contingency_handoff_status(watcher, candidate, building_id)
			if not handoff.can_handoff:
				group.rejected[candidate] = {"reason": handoff.reason, "blocked": handoff.blocked}
			elif occupied_watchers.has(candidate):
				group.shared_candidates.append(candidate)
			else:
				group.idle_candidates.append(candidate)
		if group.idle_candidates.is_empty():
			result.without_idle_reserve.append(watcher)
	var assigned: Dictionary = {}
	for watcher: String in watchers:
		if result.groups[watcher].current_ready:
			_assign_watch_reserve(watcher, result.groups, assigned, {})
	for reserve: String in assigned:
		var watcher: String = assigned[reserve]
		result.independent_assignments[watcher] = reserve
		result.groups[watcher].assigned_reserve = reserve
	for watcher: String in watchers:
		if not result.independent_assignments.has(watcher):
			result.unmatched_groups.append(watcher)
	result.all_currently_covered = result.degraded_groups.is_empty() and result.unwatched_sleepers.is_empty()
	result.all_independently_replaceable = result.all_currently_covered and result.unmatched_groups.is_empty()
	result.reason = "coverage_degraded" if not result.all_currently_covered else "ready" if result.all_independently_replaceable else "reserve_shortfall"
	return result

## Alternate refuges have occupants, but never their own shared depot.
func _contingency_emergency_building(building_id: String) -> Dictionary:
	if layout == null or ended or shelter.is_empty() or shelter.get("legacy", false) or shelter.get("building", "") == building_id:
		return {}
	return _building(building_id)

## Local manual alarm, including preventive evacuation. Only an awake
## occupant can issue it. No damage, noise injection, teleport, inventory
## transfer or change to the primary base; ordinary campers elsewhere stay
## asleep. The host can present the returned list to its own UI.
func raise_contingency_alarm(identity: String, building_id: String) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_refuge", "id": building_id, "woken": []}
	var building: Dictionary = _contingency_emergency_building(building_id)
	if building.is_empty():
		return result
	result.reason = "invalid_actor"
	if not _actor_ready(identity):
		return result
	if not _building_contains(building, players[identity].position):
		result.reason = "outside_refuge"
		return result
	result.valid = true
	var ids: Array = players.keys()
	ids.sort()
	for who: String in ids:
		var record: Dictionary = players[who]
		if record.sleeping and record.status == "active" and not record.session.permadead and _building_contains(building, record.position):
			stop_sleep(who)
			result.woken.append(who)
	result.reason = "alarm_raised" if not result.woken.is_empty() else "no_sleepers"
	return result

## An on-demand evacuation brief uses actual occupants and live observations.
## A geometric route is not a guarantee of safe movement through a threat.
## Assistance remains advisory, especially when the building is under attack.
func shelter_contingency_emergency_status(building_id: String) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_refuge", "id": building_id, "severity": "unknown", "security": {}, "team": {}, "local_threats": [], "unknown_observations": [], "priorities": [], "can_exit_now": false}
	if _contingency_emergency_building(building_id).is_empty():
		return result
	result.valid = true
	result.security = shelter_security(building_id)
	var team: Dictionary = _new_team_egress_report()
	team.valid = true
	team = _building_team_egress_status(building_id, team)
	result.team = team
	if team.members.is_empty():
		result.reason = "no_occupants"
		result.severity = "none"
		return result
	for who: String in team.members:
		var observed: Variant = threat_at.call(players[who].position) if threat_at.is_valid() else null
		if not observed is bool:
			result.unknown_observations.append(who)
		elif observed:
			result.local_threats.append(who)
	if not team.needs_wake.is_empty():
		result.priorities.append("wake_occupants")
	if not team.needs_assistance.is_empty():
		result.priorities.append("assist_casualties")
	if not team.disconnected.is_empty():
		result.priorities.append("account_for_disconnected")
	if not team.all_routes_found:
		result.priorities.append("verify_escape_routes")
	if result.security.entry_state != "open":
		result.priorities.append("assess_entry")
	if result.security.alert != "clear" or not result.local_threats.is_empty() or not result.unknown_observations.is_empty():
		result.priorities.append("verify_threats")
	result.can_exit_now = team.can_exit_now and result.local_threats.is_empty() and result.unknown_observations.is_empty()
	var emergency: bool = result.security.alert in ["infected", "under_attack"] or not result.local_threats.is_empty() or not team.needs_assistance.is_empty()
	result.severity = "emergency" if emergency else "attention" if not result.can_exit_now else "clear"
	result.reason = "ready" if result.can_exit_now else "attention_required"
	if result.can_exit_now:
		result.priorities.append("regroup_outside")
	return result

## An explicit evacuation roster may include survivors already outside.
## Report omitted occupants separately; a gathered roster is not proof the
## whole building has been evacuated. Return is to this refuge, not the
## main bed, and needs fresh personal inspection and destination clearance.
func shelter_contingency_rally_status(identities: Array, building_id: String, candidate_index: int = -1) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_refuge", "id": building_id, "candidates": [], "selected_index": -1, "point": null, "members": {}, "gathered": [], "missing": [], "needs_assistance": [], "remaining_inside": [], "unlisted_occupants": [], "all_gathered": false, "building_evacuated": false, "can_return": false, "return_reason": "unavailable", "return_sites": {}, "blocked_members": {}, "security": {}}
	var building: Dictionary = _contingency_emergency_building(building_id)
	if building.is_empty():
		return result
	result.reason = "invalid_team"
	if identities.is_empty() or identities.size() > MAX_PLAYERS:
		return result
	var seen: Dictionary = {}
	for who: Variant in identities:
		if not who is String or seen.has(who) or not players.has(who) or players[who].status not in ["active", "downed"] or players[who].session.permadead:
			return result
		seen[who] = true
	if candidate_index < -1 or candidate_index >= 6:
		result.reason = "invalid_candidate"
		return result
	result.valid = true
	result.security = shelter_security(building_id)
	var all_ids: Array = players.keys()
	all_ids.sort()
	for who: String in all_ids:
		var record: Dictionary = players[who]
		if record.status in ["active", "downed"] and not record.session.permadead and _building_contains(building, record.position):
			result.remaining_inside.append(who)
			if not seen.has(who):
				result.unlisted_occupants.append(who)
	result.building_evacuated = result.remaining_inside.is_empty()
	_survey_rally_candidates(building.entrance, candidate_index, result)
	if result.selected_index < 0:
		result.reason = "no_clear_candidate"
		result.return_reason = "no_clear_candidate"
		return result
	var selected: Dictionary = result.candidates[result.selected_index]
	var point: Vector3 = selected.position
	result.point = point
	result.reason = selected.approach.reason
	var ids: Array = identities.duplicate()
	ids.sort()
	for who: String in ids:
		var record: Dictionary = players[who]
		var inside: bool = _building_contains(building, record.position)
		var present: bool = not inside and _near(record.position, point, 3.0) and layout.building_at(Vector2(record.position.x, record.position.z)).is_empty()
		var reason: String = "not_gathered"
		if present:
			var observed: Variant = threat_at.call(record.position) if threat_at.is_valid() else null
			reason = "member_unavailable" if not _actor_ready(who) else "threat_unknown" if not observed is bool else "local_threat" if observed else "ready"
		result.members[who] = {"present": present, "inside": inside, "ready": reason == "ready", "reason": reason, "connected": record.connected, "sleeping": record.sleeping, "status": record.status, "carrier": record.carried_by, "distance": record.position.distance_to(point)}
		if present:
			result.gathered.append(who)
		else:
			result.missing.append(who)
		if record.status == "downed" or not record.carried_by.is_empty():
			result.needs_assistance.append(who)
		if reason != "ready":
			result.blocked_members[who] = reason
	result.all_gathered = result.missing.is_empty()
	if selected.approach.reason != "clear":
		result.return_reason = selected.approach.reason
	elif not result.all_gathered:
		result.return_reason = "team_not_gathered"
	elif not result.needs_assistance.is_empty():
		result.return_reason = "assistance_required"
	elif not result.blocked_members.is_empty():
		result.return_reason = "member_blocked"
	elif result.security.alert != "clear":
		result.return_reason = "security_" + str(result.security.alert)
	elif result.security.entry_state != "open":
		result.return_reason = "remove_reinforcement" if barricades.get(building_id, {}).get("reinforced", false) else "open_door"
	else:
		for who: String in ids:
			var site: Dictionary = shelter_contingency_site_status(who, building_id)
			result.return_sites[who] = site
			if not site.recommended or not site.route.get("can_exit_now", false):
				result.blocked_members[who] = site.reason
		result.can_return = result.blocked_members.is_empty()
		result.return_reason = "ready" if result.can_return else "refuge_not_ready"
	return result

## Compare explicitly supplied destinations and travel budgets for a one-way
## withdrawal. The source rally and each arrival approach are local surveys;
## the intervening journey is NOT pathfound, timed or threat-cleared.
## No destination reserves stock or changes the primary return anchor.
func shelter_contingency_withdrawal_status(identities: Array, building_id: String, candidate_index: int, destinations: Array, arrival_minutes: float = 0.0, buffer_minutes: float = 0.0) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_selection", "source_id": building_id, "rally": {}, "destinations": [], "recommended_id": "", "departure_ready": false, "departure_reason": "unavailable", "can_depart": false, "journey_assessed": false}
	if _contingency_emergency_building(building_id).is_empty():
		result.reason = "invalid_refuge"
		return result
	if candidate_index < 0 or candidate_index >= 6 or destinations.is_empty() or destinations.size() > 8:
		return result
	if not _number(arrival_minutes, 0.0, PROVISION_MAX_HORIZON) or not _number(buffer_minutes, 0.0, PROVISION_MAX_HORIZON):
		result.reason = "invalid_duration"
		return result
	var seen: Dictionary = {}
	for option: Variant in destinations:
		if not _keys(option, ["id", "travel_minutes"]) or not option.id is String or option.id == building_id or seen.has(option.id) or _building(option.id).is_empty():
			return result
		if not _number(option.travel_minutes, 1.0, PROVISION_MAX_HORIZON) or float(option.travel_minutes) + arrival_minutes + buffer_minutes > PROVISION_MAX_HORIZON:
			result.reason = "invalid_duration"
			return result
		seen[option.id] = true
	var rally: Dictionary = shelter_contingency_rally_status(identities, building_id, candidate_index)
	result.rally = rally
	if not rally.valid:
		result.reason = rally.reason
		return result
	result.valid = true
	if not rally.all_gathered:
		result.departure_reason = "team_not_gathered"
	elif not rally.building_evacuated:
		result.departure_reason = "occupants_remaining"
	elif not rally.needs_assistance.is_empty():
		result.departure_reason = "assistance_required"
	elif rally.reason != "clear":
		result.departure_reason = rally.reason
	# The rally's blocked_members also includes failures to reenter the
	# refuge. A withdrawal needs actual member readiness, not reentry.
	elif rally.members.values().any(func(member: Dictionary) -> bool: return not member.ready):
		result.departure_reason = "member_blocked"
	else:
		result.departure_ready = true
		result.departure_reason = "ready"
	var ids: Array = identities.duplicate()
	ids.sort()
	var primary_id: String = str(shelter.get("building", ""))
	var start: Vector3 = rally.point
	for option: Dictionary in destinations:
		var id: String = option.id
		var target: Dictionary = _building(id)
		var budget: Dictionary = shelter_contingency_provision_status(ids, building_id, float(option.travel_minutes), arrival_minutes, 0.0, buffer_minutes)
		var security: Dictionary = shelter_security(id)
		var arrival := {"candidates": [], "selected_index": -1}
		_survey_rally_candidates(target.entrance, -1, arrival)
		var site := {"id": id, "primary": id == primary_id, "travel_minutes": float(option.travel_minutes), "distance": Vector2(start.x, start.z).distance_to(Vector2(target.entrance.x, target.entrance.z)), "provisions": budget, "security": security, "arrival": arrival, "members": {}, "destination_ready": false, "recommended": false, "reason": "unavailable"}
		if security.alert != "clear":
			site.reason = "security_" + str(security.alert)
		elif security.entry_state != "open":
			site.reason = "remove_reinforcement" if barricades.get(id, {}).get("reinforced", false) else "open_door"
		elif arrival.selected_index < 0:
			site.reason = "arrival_approach_unconfirmed"
		elif site.primary:
			var access: Dictionary = shelter_return_access_status(id)
			site.access = access
			if not access.can_exit_now:
				site.reason = access.reason
			else:
				var observed: Variant = threat_at.call(beds[id].position) if threat_at.is_valid() else null
				site.reason = "threat_unknown" if not observed is bool else "local_threat" if observed else "ready"
		else:
			site.reason = "ready"
			for who: String in ids:
				var rest: Dictionary = shelter_contingency_site_status(who, id)
				site.members[who] = rest
				if not rest.recommended or not rest.route.get("can_exit_now", false):
					site.reason = "refuge_not_ready"
		site.destination_ready = site.reason == "ready"
		if site.destination_ready and not budget.covered:
			site.reason = "supplies_required" if budget.valid else budget.reason
		site.recommended = site.destination_ready and budget.valid and budget.covered
		result.destinations.append(site)
	result.destinations.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		if a.recommended != b.recommended:
			return a.recommended
		if a.travel_minutes != b.travel_minutes:
			return a.travel_minutes < b.travel_minutes
		if a.distance != b.distance:
			return a.distance < b.distance
		return a.id < b.id)
	if result.destinations[0].recommended:
		result.recommended_id = result.destinations[0].id
	result.can_depart = result.departure_ready and not result.recommended_id.is_empty()
	result.reason = "no_ready_destination" if result.recommended_id.is_empty() else "ready_to_plan_departure" if result.can_depart else result.departure_reason
	return result

## Ordered one-way itinerary. Each prefix budgets from the ORIGINAL carried
## inventory, including all preceding rests. No assumed loot or depot refill.
## The single contingency buffer is reserved at every checkpoint, not added
## once per leg. Only the final stop may be the primary shelter.
func shelter_contingency_itinerary_status(identities: Array, building_id: String, candidate_index: int, stops: Array, buffer_minutes: float = 0.0) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_itinerary", "source_id": building_id, "stages": [], "departure": {}, "total_minutes": 0.0, "buffer_minutes": 0.0, "first_blocked_index": -1, "reachable_prefix": 0, "all_stages_ready": false, "can_plan_departure": false, "journey_assessed": false}
	if _contingency_emergency_building(building_id).is_empty():
		result.reason = "invalid_refuge"
		return result
	if stops.is_empty() or stops.size() > 8:
		return result
	if not _number(buffer_minutes, 0.0, PROVISION_MAX_HORIZON):
		result.reason = "invalid_duration"
		return result
	var seen: Dictionary = {}
	var options: Array = []
	var elapsed: float = 0.0
	var primary_id: String = str(shelter.get("building", ""))
	for i: int in range(stops.size()):
		var stop: Variant = stops[i]
		if not _keys(stop, ["id", "travel_minutes", "rest_minutes"]) or not stop.id is String or stop.id == building_id or seen.has(stop.id) or _building(stop.id).is_empty():
			return result
		if stop.id == primary_id and i != stops.size() - 1:
			result.reason = "primary_must_be_final"
			return result
		if not _number(stop.travel_minutes, 1.0, PROVISION_MAX_HORIZON) or not _number(stop.rest_minutes, 0.0, PROVISION_MAX_HORIZON):
			result.reason = "invalid_duration"
			return result
		elapsed += float(stop.travel_minutes) + float(stop.rest_minutes)
		if elapsed + buffer_minutes > PROVISION_MAX_HORIZON:
			result.reason = "invalid_duration"
			return result
		seen[stop.id] = true
		options.append({"id": stop.id, "travel_minutes": elapsed})
	# Reuse existing local departure and destination checks. For this call
	# the supplied travel duration represents each cumulative END checkpoint.
	var survey: Dictionary = shelter_contingency_withdrawal_status(identities, building_id, candidate_index, options, 0.0, buffer_minutes)
	if not survey.valid:
		result.reason = survey.reason
		return result
	result.valid = true
	result.total_minutes = elapsed
	result.buffer_minutes = buffer_minutes
	result.departure = {"ready": survey.departure_ready, "reason": survey.departure_reason, "rally": survey.rally}
	var by_id: Dictionary = {}
	for site: Dictionary in survey.destinations:
		by_id[site.id] = site
	elapsed = 0.0
	var previous_point: Vector3 = survey.rally.point
	var previous_required := {"food": 0, "water": 0}
	for i: int in range(stops.size()):
		var stop: Dictionary = stops[i]
		var site: Dictionary = by_id[stop.id]
		var arrival_time: float = elapsed + float(stop.travel_minutes)
		var finish_time: float = arrival_time + float(stop.rest_minutes)
		var arrival_budget: Dictionary = shelter_contingency_provision_status(identities, building_id, arrival_time, 0.0, 0.0, buffer_minutes)
		var finish_budget: Dictionary = site.provisions
		var reason: String = "ready"
		if not arrival_budget.valid:
			reason = arrival_budget.reason
		elif not arrival_budget.covered:
			reason = "arrival_shortfall"
		elif not site.destination_ready:
			reason = site.reason
		elif not finish_budget.covered:
			reason = "rest_shortfall"
		var incremental: Dictionary = {}
		if finish_budget.valid:
			for kind: String in PROVISION_DRAIN:
				incremental[kind] = int(finish_budget.required[kind]) - int(previous_required[kind])
			previous_required = finish_budget.required.duplicate()
		var entrance: Vector3 = _building(stop.id).entrance
		var leg_distance: float = Vector2(previous_point.x, previous_point.z).distance_to(Vector2(entrance.x, entrance.z))
		var stage := {"index": i, "id": stop.id, "travel_minutes": float(stop.travel_minutes), "rest_minutes": float(stop.rest_minutes), "arrival_offset_minutes": arrival_time, "finish_offset_minutes": finish_time, "distance": leg_distance, "arrival_budget": arrival_budget, "finish_budget": finish_budget, "incremental_required": incremental, "destination_ready": site.destination_ready, "security": site.security, "arrival": site.arrival, "members": site.members, "reason": reason, "prefix_ready": false}
		if site.has("access"):
			stage.access = site.access
		if result.first_blocked_index < 0 and reason != "ready":
			result.first_blocked_index = i
		stage.prefix_ready = result.first_blocked_index < 0
		if stage.prefix_ready:
			result.reachable_prefix += 1
		result.stages.append(stage)
		previous_point = entrance
		elapsed = finish_time
	result.all_stages_ready = result.first_blocked_index < 0
	result.can_plan_departure = survey.departure_ready and result.all_stages_ready
	result.reason = "stage_blocked" if not result.all_stages_ready else "ready_to_plan_departure" if result.can_plan_departure else survey.departure_reason
	return result

## Replan from the CURRENT refuge and actual carried inventory/needs.
## Already elapsed time is reflected in the live session, never charged
## again. Only a still-pending delay is added to the remaining budget.
## Options are complete alternative suffixes, not interchangeable legs.
func shelter_contingency_replan_status(identities: Array, building_id: String, candidate_index: int, alternatives: Array, pending_delay_minutes: float = 0.0, buffer_minutes: float = 0.0) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_alternatives", "source_id": building_id, "pending_delay_minutes": 0.0, "buffer_minutes": 0.0, "alternatives": [], "recommended_option": "", "can_plan_departure": false, "journey_assessed": false}
	if _contingency_emergency_building(building_id).is_empty():
		result.reason = "invalid_refuge"
		return result
	if alternatives.is_empty() or alternatives.size() > 4:
		return result
	if not _number(pending_delay_minutes, 0.0, PROVISION_MAX_HORIZON) or not _number(buffer_minutes, 0.0, PROVISION_MAX_HORIZON) or pending_delay_minutes + buffer_minutes > PROVISION_MAX_HORIZON:
		result.reason = "invalid_duration"
		return result
	var seen: Dictionary = {}
	for option: Variant in alternatives:
		if not _keys(option, ["id", "stops"]) or not option.id is String or option.id.is_empty() or seen.has(option.id) or not option.stops is Array:
			return result
		seen[option.id] = true
	result.valid = true
	result.pending_delay_minutes = pending_delay_minutes
	result.buffer_minutes = buffer_minutes
	for option: Dictionary in alternatives:
		var plan: Dictionary = shelter_contingency_itinerary_status(identities, building_id, candidate_index, option.stops, pending_delay_minutes + buffer_minutes)
		var final_budget: Dictionary = {}
		if plan.valid and not plan.stages.is_empty():
			final_budget = plan.stages[-1].finish_budget
		var extra_delay: float = 0.0
		if final_budget.get("valid", false) and final_budget.covered:
			extra_delay = final_budget.max_stay_minutes
		result.alternatives.append({"id": option.id, "plan": plan, "remaining_minutes": plan.total_minutes + pending_delay_minutes, "budget_minutes": plan.total_minutes + pending_delay_minutes + buffer_minutes, "additional_delay_margin": extra_delay, "eligible": plan.valid and plan.all_stages_ready, "reason": plan.reason})
	result.alternatives.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		if a.eligible != b.eligible:
			return a.eligible
		if a.remaining_minutes != b.remaining_minutes:
			return a.remaining_minutes < b.remaining_minutes
		if a.additional_delay_margin != b.additional_delay_margin:
			return a.additional_delay_margin > b.additional_delay_margin
		return a.id < b.id)
	var best: Dictionary = result.alternatives[0]
	result.reason = "no_ready_alternative"
	if best.eligible:
		result.recommended_option = best.id
		result.can_plan_departure = best.plan.can_plan_departure
		result.reason = "ready_to_plan_departure" if result.can_plan_departure else best.plan.reason
	return result

## Identical local admission for independent and sequential previews.
func _resupply_access_reason(identity: String, building: Dictionary, id: String, security: Dictionary) -> String:
	if not _actor_ready(identity):
		return "invalid_actor"
	var current: Vector3 = players[identity].position
	var point: Vector3 = layout.containers[id].position
	if not _building_contains(building, current) or not _near(current, point) or absf(current.y - point.y) > 0.25:
		return "out_of_reach"
	var origin: Vector3 = building.position
	var local: Vector3 = current - origin
	var target: Vector3 = point - origin
	if not _egress_segment_clear(building, roundi(local.y / 3.2), Vector2(local.x, local.z), Vector2(target.x, target.z)):
		return "approach_obstructed"
	if security.alert != "clear":
		return "security_" + str(security.alert)
	var at_actor: Variant = threat_at.call(current) if threat_at.is_valid() else null
	var at_box: Variant = threat_at.call(point) if threat_at.is_valid() else null
	if not at_actor is bool or not at_box is bool or at_actor or at_box:
		return "local_threat" if (at_actor is bool and at_actor) or (at_box is bool and at_box) else "threat_unknown"
	return "ready" if players[identity].loot.has(id) else "stock_unknown"

## Use the real session inventory rules on a detached scratch session.
func _resupply_scratch(session):
	var scratch = session.get_script().new()
	scratch.inventory = session.inventory.duplicate(true)
	scratch.capacity = session.capacity
	scratch.health = session.health
	scratch.permadead = session.permadead
	return scratch

func _preview_resupply_take(scratch, stock: Dictionary) -> Dictionary:
	var remaining: Dictionary = stock.duplicate(true)
	var taken: Dictionary = {}
	var priority: Array[String] = scratch.first_map_loot_priority(remaining)
	var order: Array = priority + remaining.keys()
	for index: int in range(order.size()):
		var kind: String = order[index]
		var available: int = int(remaining.get(kind, 0))
		var count: int = scratch.add_item(kind, 1 if index < priority.size() else available)
		if count <= 0:
			continue
		taken[kind] = int(taken.get(kind, 0)) + count
		remaining[kind] -= count
		if remaining[kind] == 0:
			remaining.erase(kind)
	return taken

## Personal, local resupply alternatives. Never expose another survivor's
## loot ledger, remote contents, future refills or the primary depot.
## Each candidate is an independent preview of ONE existing loot action,
## including first-map priority and competing non-provision items.
func shelter_contingency_resupply_status(identity: String, building_id: String, container_ids: Array, horizon_minutes: float, buffer_minutes: float = 0.0) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_selection", "id": building_id, "baseline": {}, "candidates": [], "recommended_id": "", "can_collect_now": false}
	var building: Dictionary = _contingency_emergency_building(building_id)
	if building.is_empty():
		result.reason = "invalid_refuge"
		return result
	if not _actor_ready(identity):
		result.reason = "invalid_actor"
		return result
	if container_ids.is_empty() or container_ids.size() > 8:
		return result
	var seen: Dictionary = {}
	for id: Variant in container_ids:
		if not id is String or seen.has(id) or not layout.containers.has(id) or layout.containers[id].building != building_id:
			return result
		seen[id] = true
	var baseline: Dictionary = shelter_contingency_provision_status([identity], building_id, 0.0, horizon_minutes, 0.0, buffer_minutes)
	result.baseline = baseline
	if not baseline.valid:
		result.reason = baseline.reason
		return result
	result.valid = true
	var record: Dictionary = players[identity]
	var session = record.session
	var security: Dictionary = baseline.security
	var required: Dictionary = baseline.required
	for id: String in container_ids:
		var report := {"id": id, "reason": "out_of_reach", "assessed": false, "taken": {}, "projected_shortfall": {}, "projected_margin_minutes": 0.0, "covered": false, "recommended": false}
		result.candidates.append(report)
		report.reason = _resupply_access_reason(identity, building, id, security)
		if report.reason != "ready":
			continue
		report.assessed = true
		report.taken = _preview_resupply_take(_resupply_scratch(session), record.loot[id].remaining)
		var margin: float = PROVISION_MAX_HORIZON - baseline.total_minutes
		for kind: String in PROVISION_DRAIN:
			var forecast: Dictionary = baseline.members[identity][kind]
			var carried: int = int(forecast.carried) + int(report.taken.get(kind, 0))
			report.projected_shortfall[kind] = maxi(0, int(required[kind]) - carried)
			var rate: float = float(PROVISION_DRAIN[kind]) * session.needs_drain_scale() / session.GAME_MINUTES_PER_SECOND
			margin = minf(margin, (float(forecast.current) + carried * float(PROVISION_GAIN[kind]) - PROVISION_RESERVE) / rate - baseline.total_minutes)
		report.projected_margin_minutes = maxf(0.0, margin)
		report.covered = report.projected_shortfall.food == 0 and report.projected_shortfall.water == 0
		var helps: bool = report.projected_shortfall.food < baseline.shortfall.food or report.projected_shortfall.water < baseline.shortfall.water
		report.recommended = helps
		report.reason = "ready" if helps else "no_provision_gain"
	result.candidates.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		if a.recommended != b.recommended:
			return a.recommended
		if a.covered != b.covered:
			return a.covered
		if a.recommended and a.projected_shortfall.water + a.projected_shortfall.food != b.projected_shortfall.water + b.projected_shortfall.food:
			return a.projected_shortfall.water + a.projected_shortfall.food < b.projected_shortfall.water + b.projected_shortfall.food
		if a.projected_margin_minutes != b.projected_margin_minutes:
			return a.projected_margin_minutes > b.projected_margin_minutes
		return a.id < b.id)
	if result.candidates[0].recommended:
		result.recommended_id = result.candidates[0].id
		result.can_collect_now = true
	result.reason = "ready" if result.can_collect_now else "already_covered" if baseline.covered else "no_local_resupply"
	return result

## Ordered, explicit team collection plan. Each step is a single normal
## personal loot interaction from the actor's CURRENT position. All steps
## are admitted before previewing stock; no movement, transfer or refill.
## Same container may occur once per owner, never twice for the same owner.
func shelter_contingency_collection_status(identities: Array, building_id: String, steps: Array, horizon_minutes: float, buffer_minutes: float = 0.0) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_selection", "id": building_id, "baseline": {}, "steps": [], "members": {}, "blocked_steps": [], "projected_shortfall": {"food": 0, "water": 0}, "projected_margin_minutes": 0.0, "covered": false, "all_steps_ready": false}
	var building: Dictionary = _contingency_emergency_building(building_id)
	if building.is_empty():
		result.reason = "invalid_refuge"
		return result
	if steps.is_empty() or steps.size() > 32:
		return result
	var baseline: Dictionary = shelter_contingency_provision_status(identities, building_id, 0.0, horizon_minutes, 0.0, buffer_minutes)
	result.baseline = baseline
	if not baseline.valid:
		result.reason = baseline.reason
		return result
	var seen: Dictionary = {}
	for step: Variant in steps:
		if not _keys(step, ["identity", "container_id"]) or not step.identity is String or not step.container_id is String or not baseline.members.has(step.identity) or not layout.containers.has(step.container_id) or layout.containers[step.container_id].building != building_id:
			return result
		if not seen.has(step.identity):
			seen[step.identity] = {}
		if seen[step.identity].has(step.container_id):
			return result
		seen[step.identity][step.container_id] = true
	result.valid = true
	for i: int in range(steps.size()):
		var step: Dictionary = steps[i]
		var reason: String = _resupply_access_reason(step.identity, building, step.container_id, baseline.security)
		result.steps.append({"index": i, "identity": step.identity, "container_id": step.container_id, "reason": reason, "taken": {}, "free_after": null})
		if reason != "ready":
			result.blocked_steps.append(i)
	if not result.blocked_steps.is_empty():
		result.reason = "step_blocked"
		return result
	result.all_steps_ready = true
	var scratch: Dictionary = {}
	for who: String in baseline.members:
		scratch[who] = _resupply_scratch(players[who].session)
	for step: Dictionary in result.steps:
		var bag = scratch[step.identity]
		step.taken = _preview_resupply_take(bag, players[step.identity].loot[step.container_id].remaining)
		step.free_after = maxi(0, bag.capacity - bag.bag_count())
	var margin: float = PROVISION_MAX_HORIZON - baseline.total_minutes
	for who: String in baseline.members:
		var session = players[who].session
		var bag = scratch[who]
		var member := {"carried": {}, "shortfall": {}, "free": maxi(0, bag.capacity - bag.bag_count()), "margin_minutes": 0.0}
		var member_margin: float = PROVISION_MAX_HORIZON - baseline.total_minutes
		for kind: String in PROVISION_DRAIN:
			var carried: int = int(bag.inventory[kind])
			var forecast: Dictionary = baseline.members[who][kind]
			var rate: float = float(PROVISION_DRAIN[kind]) * session.needs_drain_scale() / session.GAME_MINUTES_PER_SECOND
			member.carried[kind] = carried
			member.shortfall[kind] = maxi(0, int(forecast.required) - carried)
			result.projected_shortfall[kind] += member.shortfall[kind]
			member_margin = minf(member_margin, (float(forecast.current) + carried * float(PROVISION_GAIN[kind]) - PROVISION_RESERVE) / rate - baseline.total_minutes)
		member.margin_minutes = maxf(0.0, member_margin)
		margin = minf(margin, member_margin)
		result.members[who] = member
	result.projected_margin_minutes = maxf(0.0, margin)
	result.covered = result.projected_shortfall.food == 0 and result.projected_shortfall.water == 0
	result.reason = "ready" if result.covered else "supplies_required"
	return result

## Rank a personal collection sequence by unmet units, then interaction
## count, remaining autonomy and free slots. Negative margin distinguishes
## equally incomplete plans without treating surplus as someone else's stock.
func _collection_sequence_score(identity: String, baseline: Dictionary, bag, sequence: Array) -> Dictionary:
	var session = players[identity].session
	var missing: int = 0
	var margin: float = PROVISION_MAX_HORIZON - baseline.total_minutes
	for kind: String in PROVISION_DRAIN:
		var forecast: Dictionary = baseline.members[identity][kind]
		var count: int = int(bag.inventory[kind])
		missing += maxi(0, int(forecast.required) - count)
		var rate: float = float(PROVISION_DRAIN[kind]) * session.needs_drain_scale() / session.GAME_MINUTES_PER_SECOND
		margin = minf(margin, (float(forecast.current) + count * float(PROVISION_GAIN[kind]) - PROVISION_RESERVE) / rate - baseline.total_minutes)
	return {"missing": missing, "margin": margin, "free": maxi(0, bag.capacity - bag.bag_count()), "sequence": sequence.duplicate()}

func _better_collection_sequence(a: Dictionary, b: Dictionary) -> bool:
	if a.missing != b.missing:
		return a.missing < b.missing
	if a.sequence.size() != b.sequence.size():
		return a.sequence.size() < b.sequence.size()
	if not is_equal_approx(a.margin, b.margin):
		return a.margin > b.margin
	return a.free > b.free

## Exhaustive prefixes over at most four distinct local containers: at
## most 65 states per owner. Sorted input and first-wins ties are stable.
func _search_collection_sequences(identity: String, baseline: Dictionary, bag, remaining: Array, sequence: Array, best: Dictionary) -> void:
	var score: Dictionary = _collection_sequence_score(identity, baseline, bag, sequence)
	if best.is_empty() or _better_collection_sequence(score, best):
		best.merge(score, true)
	if score.missing == 0 or score.free == 0:
		return
	for id: String in remaining:
		var trial = _resupply_scratch(bag)
		if _preview_resupply_take(trial, players[identity].loot[id].remaining).is_empty():
			continue
		var suffix: Array = remaining.duplicate()
		suffix.erase(id)
		var next: Array = sequence.duplicate()
		next.append(id)
		_search_collection_sequences(identity, baseline, trial, suffix, next, best)

## Bounded optimizer over explicitly selected local containers. Owners
## have independent loot and bags, so optimize each separately. Do not
## spend actions once the requested reserve is covered, and do not pool
## surplus or predict movement, future refills, or transfers.
func shelter_contingency_collection_optimization(identities: Array, building_id: String, container_ids: Array, horizon_minutes: float, buffer_minutes: float = 0.0) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_selection", "id": building_id, "baseline": {}, "members": {}, "steps": [], "collection": {}, "projected_shortfall": {}, "projected_margin_minutes": 0.0, "covered": false, "can_collect_now": false}
	var building: Dictionary = _contingency_emergency_building(building_id)
	if building.is_empty():
		result.reason = "invalid_refuge"
		return result
	if container_ids.is_empty() or container_ids.size() > 4:
		return result
	var seen: Dictionary = {}
	for id: Variant in container_ids:
		if not id is String or seen.has(id) or not layout.containers.has(id) or layout.containers[id].building != building_id:
			return result
		seen[id] = true
	var baseline: Dictionary = shelter_contingency_provision_status(identities, building_id, 0.0, horizon_minutes, 0.0, buffer_minutes)
	result.baseline = baseline
	if not baseline.valid:
		result.reason = baseline.reason
		return result
	result.valid = true
	var ids: Array = container_ids.duplicate()
	ids.sort()
	for who: String in baseline.members:
		var admitted: Array = []
		var rejected: Dictionary = {}
		for id: String in ids:
			var reason: String = _resupply_access_reason(who, building, id, baseline.security)
			if reason == "ready":
				admitted.append(id)
			else:
				rejected[id] = reason
		var best: Dictionary = {}
		_search_collection_sequences(who, baseline, _resupply_scratch(players[who].session), admitted, [], best)
		result.members[who] = {"selected": best.sequence, "rejected": rejected, "missing_units": best.missing, "margin_minutes": maxf(0.0, best.margin), "free_after": best.free}
		for id: String in best.sequence:
			result.steps.append({"identity": who, "container_id": id})
	if result.steps.is_empty():
		result.projected_shortfall = baseline.shortfall.duplicate()
		result.projected_margin_minutes = maxf(0.0, baseline.max_stay_minutes - horizon_minutes)
		result.covered = baseline.covered
		result.reason = "already_covered" if baseline.covered else "no_local_improvement"
		return result
	var collection: Dictionary = shelter_contingency_collection_status(identities, building_id, result.steps, horizon_minutes, buffer_minutes)
	result.collection = collection
	if not collection.valid or not collection.all_steps_ready:
		result.reason = "collection_revalidation_failed"
		return result
	result.projected_shortfall = collection.projected_shortfall
	result.projected_margin_minutes = collection.projected_margin_minutes
	result.covered = collection.covered
	result.can_collect_now = true
	result.reason = "ready" if result.covered else "supplies_required"
	return result

## Explicit collection sequence followed by conservative local transfers.
## A collector may gather for others even when personally covered. Preview
## all loot first, then share only excess over the donor's full requirement.
## Empty steps mean redistribution of current carried stock only.
func shelter_contingency_collection_redistribution_status(identities: Array, building_id: String, steps: Array, horizon_minutes: float, buffer_minutes: float = 0.0) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_refuge", "id": building_id, "baseline": {}, "collection": {}, "redistribution": {}, "blocked_members": {}, "projected_shortfall": {}, "projected_margin_minutes": 0.0, "covered": false, "can_plan": false}
	var building: Dictionary = _contingency_emergency_building(building_id)
	if building.is_empty():
		return result
	var baseline: Dictionary = shelter_contingency_provision_status(identities, building_id, 0.0, horizon_minutes, 0.0, buffer_minutes)
	result.baseline = baseline
	if not baseline.valid:
		result.reason = baseline.reason
		return result
	result.projected_shortfall = baseline.shortfall.duplicate()
	result.projected_margin_minutes = maxf(0.0, baseline.max_stay_minutes - horizon_minutes)
	if not steps.is_empty():
		var collection: Dictionary = shelter_contingency_collection_status(identities, building_id, steps, horizon_minutes, buffer_minutes)
		result.collection = collection
		if not collection.valid or not collection.all_steps_ready:
			result.valid = collection.valid
			result.reason = collection.reason
			return result
	result.valid = true
	var sharing := {"valid": true, "reason": "unavailable", "baseline": baseline, "steps": [], "members": {}, "shortfall": {"food": 0, "water": 0}, "return_shortfall": {"food": 0, "water": 0}, "covered": false, "return_covered": false, "max_stay_minutes": 0.0, "moved": {"food": 0, "water": 0}}
	for who: String in baseline.members:
		var session = players[who].session
		var reason: String = _local_provision_sharing_reason(who, building, baseline.security)
		if reason != "ready":
			result.blocked_members[who] = reason
		var counts: Dictionary = {"food": int(session.inventory.food), "water": int(session.inventory.water)}
		var free: int = maxi(0, session.capacity - session.bag_count())
		if not steps.is_empty():
			var projected: Dictionary = result.collection.members[who]
			counts = projected.carried
			free = projected.free
		sharing.members[who] = {"food": counts.food, "water": counts.water, "free": free, "ready": reason == "ready", "shortfall": {}, "return_shortfall": {}, "max_stay_minutes": 0.0}
	result.redistribution = _plan_provision_transfers(sharing, building)
	result.projected_shortfall = sharing.shortfall
	result.projected_margin_minutes = maxf(0.0, sharing.max_stay_minutes - horizon_minutes)
	result.covered = sharing.covered
	result.can_plan = not sharing.steps.is_empty()
	for step: Dictionary in result.collection.get("steps", []):
		if not step.taken.is_empty():
			result.can_plan = true
			break
	result.reason = "ready" if result.covered else "supplies_required" if result.can_plan else "no_local_improvement"
	return result

## Shared local admission for both batch and interleaved redistribution.
func _local_provision_sharing_reason(who: String, building: Dictionary, security: Dictionary) -> String:
	if not _actor_ready(who):
		return "member_unavailable"
	var point: Vector3 = players[who].position
	if not _building_contains(building, point) or not _floor_free(point):
		return "outside_refuge"
	if security.alert != "clear":
		return "security_" + str(security.alert)
	var observed: Variant = threat_at.call(point) if threat_at.is_valid() else null
	return "threat_unknown" if not observed is bool else "local_threat" if observed else "ready"

## Apply a conservative transfer round to scratch bags only. Each round
## uses the same donor reserve, capacity and geometry rules as V44.
func _interleaved_sharing_round(baseline: Dictionary, building: Dictionary, bags: Dictionary, blocked: Dictionary, actions: Array) -> Dictionary:
	var sharing := {"valid": true, "reason": "unavailable", "baseline": baseline, "steps": [], "members": {}, "shortfall": {"food": 0, "water": 0}, "return_shortfall": {"food": 0, "water": 0}, "covered": false, "return_covered": false, "max_stay_minutes": 0.0, "moved": {"food": 0, "water": 0}}
	for who: String in baseline.members:
		var bag = bags[who]
		sharing.members[who] = {"food": int(bag.inventory.food), "water": int(bag.inventory.water), "free": maxi(0, bag.capacity - bag.bag_count()), "ready": not blocked.has(who), "shortfall": {}, "return_shortfall": {}, "max_stay_minutes": 0.0}
	_plan_provision_transfers(sharing, building)
	for step: Dictionary in sharing.steps:
		bags[step.sender].inventory[step.kind] -= step.count
		bags[step.receiver].inventory[step.kind] += step.count
		var action: Dictionary = step.duplicate()
		action.action = "transfer"
		actions.append(action)
	return sharing

## Interleave sharing BEFORE the first collection and AFTER each subsequent
## collection. A donation may free a real slot for a later personal loot
## interaction. No automatic execution, movement, consumption, refill or
## relay is assumed. Each owner/container may be visited once per preview.
func shelter_contingency_interleaved_collection_status(identities: Array, building_id: String, steps: Array, horizon_minutes: float, buffer_minutes: float = 0.0) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_refuge", "id": building_id, "baseline": {}, "actions": [], "rounds": [], "blocked_steps": [], "blocked_members": {}, "final_sharing": {}, "projected_shortfall": {}, "projected_margin_minutes": 0.0, "covered": false, "can_plan": false}
	var building: Dictionary = _contingency_emergency_building(building_id)
	if building.is_empty():
		return result
	result.reason = "invalid_selection"
	if steps.size() > 32:
		return result
	var baseline: Dictionary = shelter_contingency_provision_status(identities, building_id, 0.0, horizon_minutes, 0.0, buffer_minutes)
	result.baseline = baseline
	if not baseline.valid:
		result.reason = baseline.reason
		return result
	result.projected_shortfall = baseline.shortfall.duplicate()
	result.projected_margin_minutes = maxf(0.0, baseline.max_stay_minutes - horizon_minutes)
	var seen: Dictionary = {}
	for step: Variant in steps:
		if not _keys(step, ["identity", "container_id"]) or not step.identity is String or not step.container_id is String or not baseline.members.has(step.identity) or not layout.containers.has(step.container_id) or layout.containers[step.container_id].building != building_id:
			return result
		if not seen.has(step.identity):
			seen[step.identity] = {}
		if seen[step.identity].has(step.container_id):
			return result
		seen[step.identity][step.container_id] = true
	result.valid = true
	# Validate every collection before inspecting any private stock.
	for i: int in range(steps.size()):
		var step: Dictionary = steps[i]
		var reason: String = _resupply_access_reason(step.identity, building, step.container_id, baseline.security)
		if reason != "ready":
			result.blocked_steps.append({"index": i, "reason": reason})
	if not result.blocked_steps.is_empty():
		result.reason = "step_blocked"
		return result
	var bags: Dictionary = {}
	for who: String in baseline.members:
		var reason: String = _local_provision_sharing_reason(who, building, baseline.security)
		if reason != "ready":
			result.blocked_members[who] = reason
		bags[who] = _resupply_scratch(players[who].session)
	var sharing: Dictionary = _interleaved_sharing_round(baseline, building, bags, result.blocked_members, result.actions)
	result.rounds.append({"after_collection": -1, "transfers": sharing.steps, "shortfall": sharing.shortfall})
	for i: int in range(steps.size()):
		var step: Dictionary = steps[i]
		var bag = bags[step.identity]
		var free_before: int = maxi(0, bag.capacity - bag.bag_count())
		var taken: Dictionary = _preview_resupply_take(bag, players[step.identity].loot[step.container_id].remaining)
		var action := {"action": "loot", "identity": step.identity, "container_id": step.container_id, "taken": taken, "free_before": free_before, "free_after": maxi(0, bag.capacity - bag.bag_count())}
		# Keep even zero-yield rounds visible; only nonempty actions count.
		result.actions.append(action)
		sharing = _interleaved_sharing_round(baseline, building, bags, result.blocked_members, result.actions)
		result.rounds.append({"after_collection": i, "transfers": sharing.steps, "shortfall": sharing.shortfall})
	result.final_sharing = sharing
	result.projected_shortfall = sharing.shortfall
	result.projected_margin_minutes = maxf(0.0, sharing.max_stay_minutes - horizon_minutes)
	result.covered = sharing.covered
	for action: Dictionary in result.actions:
		if action.action == "transfer" or not action.taken.is_empty():
			result.can_plan = true
			break
	result.reason = "ready" if result.covered else "supplies_required" if result.can_plan else "no_local_improvement"
	return result

## Revalidate one previously forecast action using the CURRENT needs,
## actual inventory and local observations. No persistent cursor or
## reservation: the caller advances only after the real action succeeds.
func shelter_contingency_next_action_status(identities: Array, building_id: String, action: Variant, horizon_minutes: float, buffer_minutes: float = 0.0) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_refuge", "id": building_id, "baseline": {}, "observed": {}, "can_execute": false, "replan_required": false}
	var building: Dictionary = _contingency_emergency_building(building_id)
	if building.is_empty():
		return result
	var baseline: Dictionary = shelter_contingency_provision_status(identities, building_id, 0.0, horizon_minutes, 0.0, buffer_minutes)
	result.baseline = baseline
	if not baseline.valid:
		result.reason = baseline.reason
		return result
	result.reason = "invalid_action"
	if action == null:
		result.valid = true
		result.reason = "already_covered" if baseline.covered else "plan_exhausted"
		result.replan_required = not baseline.covered
		return result
	if not action is Dictionary:
		return result
	var kind: Variant = action.get("action")
	if not kind is String:
		return result
	if kind == "loot":
		if not _keys(action, ["action", "identity", "container_id", "taken", "free_before", "free_after"]) or not action.identity is String or not baseline.members.has(action.identity) or not action.container_id is String or not layout.containers.has(action.container_id) or layout.containers[action.container_id].building != building_id or not action.taken is Dictionary or not _whole(action.free_before, 0, 12) or not _whole(action.free_after, 0, 12):
			return result
		var units: int = 0
		for item: Variant in action.taken:
			if not item is String or not DEPOT_KINDS.has(item) or not _whole(action.taken[item], 1, 12):
				return result
			units += int(action.taken[item])
		if int(action.free_before) - int(action.free_after) != units:
			return result
	elif kind == "transfer":
		if not _keys(action, ["action", "sender", "receiver", "kind", "count"]) or not action.sender is String or not action.receiver is String or action.sender == action.receiver or not baseline.members.has(action.sender) or not baseline.members.has(action.receiver) or not action.kind is String or not PROVISION_DRAIN.has(action.kind) or not _whole(action.count, 1, 12):
			return result
	else:
		return result
	result.valid = true
	if baseline.covered:
		result.reason = "already_covered"
		return result
	result.replan_required = true
	if kind == "loot":
		var reason: String = _resupply_access_reason(action.identity, building, action.container_id, baseline.security)
		if reason != "ready":
			result.reason = reason
			return result
		var bag = _resupply_scratch(players[action.identity].session)
		var free_before: int = maxi(0, bag.capacity - bag.bag_count())
		var taken: Dictionary = _preview_resupply_take(bag, players[action.identity].loot[action.container_id].remaining)
		var free_after: int = maxi(0, bag.capacity - bag.bag_count())
		result.observed = {"taken": taken, "free_before": free_before, "free_after": free_after}
		if taken != action.taken:
			result.reason = "loot_changed"
			return result
		if free_before != int(action.free_before) or free_after != int(action.free_after):
			result.reason = "capacity_changed"
			return result
		if taken.is_empty():
			result.reason = "empty_collection"
			return result
	else:
		for who: String in [action.sender, action.receiver]:
			var reason: String = _local_provision_sharing_reason(who, building, baseline.security)
			if reason != "ready":
				result.reason = reason
				return result
		var from: Vector3 = players[action.sender].position
		var to: Vector3 = players[action.receiver].position
		if not _near(from, to) or absf(from.y - to.y) > 0.25:
			result.reason = "out_of_reach"
			return result
		from -= building.position
		to -= building.position
		if not _egress_segment_clear(building, roundi(from.y / 3.2), Vector2(from.x, from.z), Vector2(to.x, to.z)):
			result.reason = "approach_obstructed"
			return result
		var source: Dictionary = baseline.members[action.sender][action.kind]
		var target: Dictionary = baseline.members[action.receiver][action.kind]
		var session = players[action.receiver].session
		var spare: int = maxi(0, int(source.carried) - int(source.required))
		var missing: int = int(target.shortfall)
		var free: int = maxi(0, session.capacity - session.bag_count())
		result.observed = {"donor_spare": spare, "receiver_shortfall": missing, "receiver_free": free, "max_transfer": mini(spare, mini(missing, free))}
		if spare < int(action.count):
			result.reason = "donor_reserve_changed"
			return result
		if missing < int(action.count):
			result.reason = "receiver_needs_changed"
			return result
		if free < int(action.count):
			result.reason = "capacity_changed"
			return result
	result.reason = "ready"
	result.can_execute = true
	result.replan_required = false
	return result

## Recovery is explicit and read-only. Replan only when the next action
## became stale or the supplied plan ran out, from actual live bags and
## an explicit candidate list. No completed action is presumed or replayed.
func shelter_contingency_resume_collection_status(identities: Array, building_id: String, next_action: Variant, container_ids: Array, horizon_minutes: float, buffer_minutes: float = 0.0) -> Dictionary:
	var check: Dictionary = shelter_contingency_next_action_status(identities, building_id, next_action, horizon_minutes, buffer_minutes)
	var result := {"valid": check.valid, "reason": check.reason, "next": check, "replacement": {}, "can_continue": check.can_execute, "can_replace": false}
	if check.valid and check.replan_required:
		var replacement: Dictionary = shelter_contingency_interleaved_collection_optimization(identities, building_id, container_ids, horizon_minutes, buffer_minutes)
		result.replacement = replacement
		result.can_replace = replacement.valid and replacement.can_plan
	return result

## Compare withdrawal destinations against actual stock first. For an
## underfunded, locally ready destination, separately forecast preparation
## at the CURRENT refuge, charging its caller-supplied duration once.
## Projected loot is never substituted into the actual departure report.
## Each destination owns an independent alternative, not a combined load.
func shelter_contingency_prepared_withdrawal_status(identities: Array, building_id: String, candidate_index: int, destinations: Array, container_ids: Array, preparation_minutes: float, arrival_minutes: float = 0.0, buffer_minutes: float = 0.0) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_selection", "id": building_id, "withdrawal": {}, "destinations": [], "recommended_id": "", "can_depart_now": false, "can_prepare": false, "preparation_minutes": preparation_minutes, "requires_fresh_departure_check": true, "journey_assessed": false}
	if _contingency_emergency_building(building_id).is_empty():
		result.reason = "invalid_refuge"
		return result
	# Bound the number of independent optimizer runs.
	if destinations.is_empty() or destinations.size() > 4 or container_ids.is_empty() or container_ids.size() > 4:
		return result
	if not _number(preparation_minutes, 0.0, PROVISION_MAX_HORIZON) or not _number(arrival_minutes, 0.0, PROVISION_MAX_HORIZON) or not _number(buffer_minutes, 0.0, PROVISION_MAX_HORIZON):
		result.reason = "invalid_duration"
		return result
	var seen: Dictionary = {}
	for id: Variant in container_ids:
		if not id is String or seen.has(id) or not layout.containers.has(id) or layout.containers[id].building != building_id:
			return result
		seen[id] = true
	for option: Variant in destinations:
		if not _keys(option, ["id", "travel_minutes"]):
			return result
		if not _number(option.travel_minutes, 1.0, PROVISION_MAX_HORIZON) or float(option.travel_minutes) + preparation_minutes + arrival_minutes + buffer_minutes > PROVISION_MAX_HORIZON:
			result.reason = "invalid_duration"
			return result
	var withdrawal: Dictionary = shelter_contingency_withdrawal_status(identities, building_id, candidate_index, destinations, arrival_minutes, buffer_minutes)
	result.withdrawal = withdrawal
	if not withdrawal.valid:
		result.reason = withdrawal.reason
		return result
	result.valid = true
	result.can_depart_now = withdrawal.can_depart
	var source_clear: bool = withdrawal.rally.reason == "clear" and withdrawal.rally.unlisted_occupants.is_empty()
	for site: Dictionary in withdrawal.destinations:
		var budget: Dictionary = site.provisions
		var row := {"id": site.id, "current": site, "preparation": {}, "projected_shortfall": budget.shortfall.duplicate(), "projected_covered": false, "conditional_ready": false, "can_depart_now": withdrawal.departure_ready and site.recommended, "rank": 2, "reason": site.reason, "total_minutes": float(site.travel_minutes) + arrival_minutes + buffer_minutes}
		if site.recommended:
			row.projected_covered = true
			row.rank = 0
			row.reason = "carried_ready"
		elif not budget.valid:
			row.reason = budget.reason
		elif site.destination_ready and source_clear:
			var horizon: float = float(site.travel_minutes) + arrival_minutes + preparation_minutes
			var forecast: Dictionary = shelter_contingency_interleaved_collection_optimization(identities, building_id, container_ids, horizon, buffer_minutes)
			row.preparation = forecast
			row.total_minutes = horizon + buffer_minutes
			if forecast.valid:
				row.projected_shortfall = forecast.projected_shortfall.duplicate()
				row.projected_covered = forecast.covered
				row.conditional_ready = forecast.covered and forecast.can_plan
			if row.conditional_ready:
				row.rank = 1
				row.reason = "preparation_required"
			else:
				row.reason = "supplies_required" if forecast.valid else forecast.reason
		elif site.destination_ready:
			row.reason = "source_regrouping_unconfirmed"
		result.destinations.append(row)
	result.destinations.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		if a.rank != b.rank:
			return a.rank < b.rank
		if a.total_minutes != b.total_minutes:
			return a.total_minutes < b.total_minutes
		if a.current.distance != b.current.distance:
			return a.current.distance < b.current.distance
		return a.id < b.id)
	var best: Dictionary = result.destinations[0]
	if best.rank == 0:
		result.recommended_id = best.id
		result.reason = withdrawal.reason
	elif best.rank == 1:
		result.recommended_id = best.id
		result.can_prepare = true
		result.reason = "preparation_required"
	else:
		result.reason = "no_ready_destination"
	return result

## Budget a cumulative checkpoint from one hypothetical post-preparation
## inventory. Required units already include all elapsed travel/rest time
## and the single reserve. Surplus of one member never pays another's debt.
func _prepared_itinerary_checkpoint(budget: Dictionary, projected: Dictionary) -> Dictionary:
	var result := {"valid": budget.valid, "total_minutes": budget.total_minutes, "required": budget.required.duplicate(), "carried": {"food": 0, "water": 0}, "shortfall": {"food": 0, "water": 0}, "members": {}, "covered": false}
	if not budget.valid:
		return result
	for who: String in budget.members:
		var missing: Dictionary = {}
		var carried: Dictionary = {}
		for kind: String in PROVISION_DRAIN:
			var count: int = int(projected[who][kind]) if projected.has(who) else int(budget.members[who][kind].carried)
			carried[kind] = count
			missing[kind] = maxi(0, int(budget.members[who][kind].required) - count)
			result.carried[kind] += count
			result.shortfall[kind] += missing[kind]
		result.members[who] = {"carried": carried, "shortfall": missing}
	result.covered = result.shortfall.food == 0 and result.shortfall.water == 0
	return result

## Prepare at the CURRENT refuge for the entire ordered itinerary. One
## collection/sharing forecast funds every cumulative checkpoint, never
## a separate loot allocation per leg. Later stops do not supply loot.
## All local destination surveys and actual departure readiness remain
## independent of hypothetical inventory. Preparation duration is an
## explicit estimate; no action timing or travel path is simulated.
func shelter_contingency_prepared_itinerary_status(identities: Array, building_id: String, candidate_index: int, stops: Array, container_ids: Array, preparation_minutes: float, buffer_minutes: float = 0.0) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_selection", "id": building_id, "current": {}, "preparation": {}, "stages": [], "preparation_minutes": preparation_minutes, "projected_total_minutes": 0.0, "projected_reachable_prefix": 0, "first_projected_blocked_index": -1, "projected_all_stages_ready": false, "can_prepare": false, "can_depart_now": false, "requires_fresh_departure_check": true, "journey_assessed": false}
	if _contingency_emergency_building(building_id).is_empty():
		result.reason = "invalid_refuge"
		return result
	if container_ids.is_empty() or container_ids.size() > 4:
		return result
	var seen: Dictionary = {}
	for id: Variant in container_ids:
		if not id is String or seen.has(id) or not layout.containers.has(id) or layout.containers[id].building != building_id:
			return result
		seen[id] = true
	if not _number(preparation_minutes, 0.0, PROVISION_MAX_HORIZON):
		result.reason = "invalid_duration"
		return result
	var current: Dictionary = shelter_contingency_itinerary_status(identities, building_id, candidate_index, stops, buffer_minutes)
	result.current = current
	if not current.valid:
		result.reason = current.reason
		return result
	if current.total_minutes + preparation_minutes + buffer_minutes > PROVISION_MAX_HORIZON:
		result.reason = "invalid_duration"
		return result
	result.valid = true
	result.can_depart_now = current.can_plan_departure
	result.projected_total_minutes = current.total_minutes + buffer_minutes
	result.reason = current.reason
	var all_destinations_ready: bool = current.stages.all(func(stage: Dictionary) -> bool: return stage.destination_ready and stage.finish_budget.valid)
	var rally: Dictionary = current.departure.rally
	var projected: Dictionary = {}
	var preparation_time: float = 0.0
	if not current.all_stages_ready and all_destinations_ready and rally.reason == "clear" and rally.unlisted_occupants.is_empty():
		var forecast: Dictionary = shelter_contingency_interleaved_collection_optimization(identities, building_id, container_ids, current.total_minutes + preparation_minutes, buffer_minutes)
		result.preparation = forecast
		if forecast.valid and not forecast.plan.final_sharing.is_empty():
			projected = forecast.plan.final_sharing.members
			preparation_time = preparation_minutes
			result.projected_total_minutes += preparation_time
	for stage: Dictionary in current.stages:
		var arrival_budget: Dictionary = stage.arrival_budget
		var finish_budget: Dictionary = stage.finish_budget
		if preparation_time > 0.0:
			arrival_budget = shelter_contingency_provision_status(identities, building_id, stage.arrival_offset_minutes + preparation_time, 0.0, 0.0, buffer_minutes)
			finish_budget = shelter_contingency_provision_status(identities, building_id, stage.finish_offset_minutes + preparation_time, 0.0, 0.0, buffer_minutes)
		var arrival: Dictionary = _prepared_itinerary_checkpoint(arrival_budget, projected)
		var finish: Dictionary = _prepared_itinerary_checkpoint(finish_budget, projected)
		var reason: String = "ready"
		if not arrival.valid:
			reason = arrival_budget.reason
		elif not arrival.covered:
			reason = "arrival_shortfall"
		elif not stage.destination_ready:
			reason = "destination_not_ready"
		elif not finish.covered:
			reason = "rest_shortfall"
		if result.first_projected_blocked_index < 0 and reason != "ready":
			result.first_projected_blocked_index = stage.index
		var prefix_ready: bool = result.first_projected_blocked_index < 0
		if prefix_ready:
			result.projected_reachable_prefix += 1
		result.stages.append({"index": stage.index, "id": stage.id, "destination_ready": stage.destination_ready, "arrival_offset_minutes": stage.arrival_offset_minutes + preparation_time, "finish_offset_minutes": stage.finish_offset_minutes + preparation_time, "arrival": arrival, "finish": finish, "reason": reason, "prefix_ready": prefix_ready})
	result.projected_all_stages_ready = result.first_projected_blocked_index < 0
	result.can_prepare = not result.preparation.is_empty() and result.preparation.valid and result.preparation.can_plan and result.preparation.covered and result.projected_all_stages_ready
	if result.can_prepare:
		result.reason = "preparation_required"
	return result

## Compare independent full itineraries. Prefer an itinerary already
## funded by carried supplies, then a feasible local preparation plan.
## Within each class minimize elapsed time, then maximize remaining
## autonomy, then minimize preparation interactions. No hypothetical
## stock is shared across competing alternatives.
func shelter_contingency_prepared_replan_status(identities: Array, building_id: String, candidate_index: int, alternatives: Array, container_ids: Array, preparation_minutes: float, buffer_minutes: float = 0.0) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_alternatives", "id": building_id, "alternatives": [], "recommended_option": "", "can_prepare": false, "can_depart_now": false, "requires_fresh_departure_check": true, "journey_assessed": false}
	if _contingency_emergency_building(building_id).is_empty():
		result.reason = "invalid_refuge"
		return result
	if alternatives.is_empty() or alternatives.size() > 4 or container_ids.is_empty() or container_ids.size() > 4 or candidate_index < 0 or candidate_index >= 6:
		return result
	if not _number(preparation_minutes, 0.0, PROVISION_MAX_HORIZON) or not _number(buffer_minutes, 0.0, PROVISION_MAX_HORIZON) or preparation_minutes + buffer_minutes > PROVISION_MAX_HORIZON:
		result.reason = "invalid_duration"
		return result
	var seen_boxes: Dictionary = {}
	for id: Variant in container_ids:
		if not id is String or seen_boxes.has(id) or not layout.containers.has(id) or layout.containers[id].building != building_id:
			return result
		seen_boxes[id] = true
	var seen: Dictionary = {}
	for option: Variant in alternatives:
		if not _keys(option, ["id", "stops"]) or not option.id is String or option.id.is_empty() or seen.has(option.id) or not option.stops is Array:
			return result
		seen[option.id] = true
	# Validate the common roster without surveying or exposing local stock.
	var baseline: Dictionary = shelter_contingency_provision_status(identities, building_id, 0.0, 0.0, 0.0, buffer_minutes)
	if not baseline.valid:
		result.reason = baseline.reason
		return result
	result.valid = true
	for option: Dictionary in alternatives:
		var plan: Dictionary = shelter_contingency_prepared_itinerary_status(identities, building_id, candidate_index, option.stops, container_ids, preparation_minutes, buffer_minutes)
		var rank: int = 2
		var margin: float = 0.0
		var actions: int = 0
		if plan.valid and plan.current.all_stages_ready:
			rank = 0
			margin = plan.current.stages[-1].finish_budget.max_stay_minutes
		elif plan.valid and plan.can_prepare:
			rank = 1
			margin = plan.preparation.projected_margin_minutes
			actions = plan.preparation.plan.actions.size()
		result.alternatives.append({"id": option.id, "plan": plan, "rank": rank, "eligible": rank < 2, "budget_minutes": plan.projected_total_minutes, "remaining_minutes": maxf(0.0, plan.projected_total_minutes - buffer_minutes), "additional_delay_margin": margin, "preparation_actions": actions, "reason": plan.reason})
	result.alternatives.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		if a.rank != b.rank:
			return a.rank < b.rank
		if a.budget_minutes != b.budget_minutes:
			return a.budget_minutes < b.budget_minutes
		if a.additional_delay_margin != b.additional_delay_margin:
			return a.additional_delay_margin > b.additional_delay_margin
		if a.preparation_actions != b.preparation_actions:
			return a.preparation_actions < b.preparation_actions
		return a.id < b.id)
	result.reason = "no_ready_alternative"
	var best: Dictionary = result.alternatives[0]
	if best.eligible:
		result.recommended_option = best.id
		result.can_prepare = best.plan.can_prepare
		result.can_depart_now = best.plan.can_depart_now
		result.reason = best.reason
	return result

## Generate direct and single-stop alternatives from an explicit known
## refuge pool. A leg limit models the caller's desired interval between
## checkpoints, not physical reachability. Distances are planar; estimated
## game minutes use a supplied effective speed and round upward.
func shelter_contingency_generated_itinerary_status(identities: Array, building_id: String, candidate_index: int, destination_id: String, intermediate_ids: Array, container_ids: Array, meters_per_minute: float, max_leg_meters: float, rest_minutes: float, preparation_minutes: float, buffer_minutes: float = 0.0) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_selection", "id": building_id, "destination_id": destination_id, "generated": [], "excluded": [], "comparison": {}, "recommended_option": "", "can_prepare": false, "can_depart_now": false, "journey_assessed": false, "distance_basis": "planar_estimate", "meters_per_minute": meters_per_minute, "max_leg_meters": max_leg_meters}
	var source: Dictionary = _contingency_emergency_building(building_id)
	if source.is_empty():
		result.reason = "invalid_refuge"
		return result
	var destination: Dictionary = _building(destination_id)
	if destination.is_empty() or destination_id == building_id or candidate_index < 0 or candidate_index >= 6 or intermediate_ids.size() > 3 or container_ids.is_empty() or container_ids.size() > 4:
		return result
	if not _number(meters_per_minute, 0.01, 1000000.0) or not _number(max_leg_meters, 0.01, 1000000000.0) or not _number(rest_minutes, 0.0, PROVISION_MAX_HORIZON) or not _number(preparation_minutes, 0.0, PROVISION_MAX_HORIZON) or not _number(buffer_minutes, 0.0, PROVISION_MAX_HORIZON) or preparation_minutes + buffer_minutes > PROVISION_MAX_HORIZON:
		result.reason = "invalid_duration"
		return result
	var seen: Dictionary = {}
	for id: Variant in intermediate_ids:
		if not id is String or id == building_id or id == destination_id or id == shelter.get("building", "") or seen.has(id) or _building(id).is_empty():
			return result
		seen[id] = true
	seen.clear()
	for id: Variant in container_ids:
		if not id is String or seen.has(id) or not layout.containers.has(id) or layout.containers[id].building != building_id:
			return result
		seen[id] = true
	var baseline: Dictionary = shelter_contingency_provision_status(identities, building_id, 0.0, 0.0, 0.0, buffer_minutes)
	if not baseline.valid:
		result.reason = baseline.reason
		return result
	var rally: Dictionary = shelter_contingency_rally_status(identities, building_id, candidate_index)
	if not rally.valid:
		result.reason = rally.reason
		return result
	result.valid = true
	var ids: Array = intermediate_ids.duplicate()
	ids.sort()
	var paths: Array = [[destination_id]]
	for id: String in ids:
		paths.append([id, destination_id])
	var options: Array = []
	for path: Array in paths:
		var key: String = "direct" if path.size() == 1 else "via:" + str(path[0])
		var previous: Vector3 = rally.point
		var legs: Array = []
		var stops: Array = []
		var total: float = 0.0
		var reason: String = "ready"
		for i: int in range(path.size()):
			var target: Vector3 = _building(path[i]).entrance
			var distance: float = Vector2(previous.x, previous.z).distance_to(Vector2(target.x, target.z))
			var minutes: float = maxf(1.0, ceilf(distance / meters_per_minute))
			var rest: float = rest_minutes if i < path.size() - 1 else 0.0
			legs.append({"id": path[i], "distance": distance, "travel_minutes": minutes})
			stops.append({"id": path[i], "travel_minutes": minutes, "rest_minutes": rest})
			total += minutes + rest
			if distance > max_leg_meters:
				reason = "leg_limit"
			previous = target
		if reason == "ready" and total + preparation_minutes + buffer_minutes > PROVISION_MAX_HORIZON:
			reason = "duration_limit"
		var candidate := {"id": key, "stops": stops, "legs": legs, "estimated_minutes": total, "reason": reason}
		if reason == "ready":
			result.generated.append(candidate)
			options.append({"id": key, "stops": stops})
		else:
			result.excluded.append(candidate)
	if options.is_empty():
		result.reason = "no_candidate_within_limits"
		return result
	var comparison: Dictionary = shelter_contingency_prepared_replan_status(identities, building_id, candidate_index, options, container_ids, preparation_minutes, buffer_minutes)
	result.comparison = comparison
	result.reason = comparison.reason
	result.recommended_option = comparison.recommended_option
	result.can_prepare = comparison.can_prepare
	result.can_depart_now = comparison.can_depart_now
	return result

## Enumerate simple paths in a small explicit graph. At most six
## intermediate vertices are admitted by the public caller (1957 possible
## complete simple paths). Positive edge costs allow safe budget pruning.
func _refuge_graph_visit(edges: Dictionary, current: String, destination: String, visited: Array, legs: Array, elapsed: float, budget: float, rest_minutes: float, paths: Array) -> void:
	for edge: Dictionary in edges[current]:
		if visited.has(edge.id):
			continue
		var rest: float = 0.0 if edge.id == destination else rest_minutes
		var total: float = elapsed + edge.travel_minutes + rest
		if total > budget:
			continue
		var next_visited: Array = visited + [edge.id]
		var next_legs: Array = legs + [edge]
		if edge.id == destination:
			var stops: Array = []
			for leg: Dictionary in next_legs:
				stops.append({"id": leg.id, "travel_minutes": leg.travel_minutes, "rest_minutes": 0.0 if leg.id == destination else rest_minutes})
			var path: Array = next_visited.slice(1)
			var key: String = "direct" if path.size() == 1 else "graph:" + JSON.stringify(path)
			paths.append({"id": key, "stops": stops, "legs": next_legs, "estimated_minutes": total})
		else:
			_refuge_graph_visit(edges, edge.id, destination, next_visited, next_legs, total, budget, rest_minutes, paths)

## Conservative exterior corridor survey using the existing world model.
## Match the world's fine line sampling; do not permit crossing a building
## interior as a shortcut. The terrain length includes sampled elevation.
## This is not runtime collision clearance or a search for detours.
func _refuge_terrain_leg(start: Vector2, target: Vector2) -> Dictionary:
	var planar: float = start.distance_to(target)
	var result := {"ready": false, "reason": "sample_limit", "planar_distance": planar, "distance": 0.0, "max_grade": 0.0, "crossings": [], "samples": 0}
	if layout == null or not start.is_finite() or not target.is_finite() or planar > 4096.0 * 0.35:
		return result
	var segments: int = maxi(1, ceili(planar / 0.35))
	var previous: Vector2 = start
	var last_height: float = layout.height_at(start)
	for i: int in range(segments + 1):
		var point: Vector2 = start.lerp(target, float(i) / segments)
		result.samples += 1
		if not layout.bounds.grow(-0.5).has_point(point):
			result.reason = "outside_map"
			return result
		for cliff: Rect2 in layout.cliffs:
			if cliff.grow(0.35).has_point(point):
				result.reason = "cliff"
				return result
		if not layout.building_at(point).is_empty():
			result.reason = "building_obstructed"
			return result
		for body: Dictionary in layout.water:
			if not body.rect.has_point(point):
				continue
			var crossed: bool = false
			for crossing: Dictionary in layout.crossings:
				if crossing.water == body.id and crossing.rect.grow(-0.4).has_point(point):
					crossed = true
					if not result.crossings.has(crossing.id):
						result.crossings.append(crossing.id)
			if not crossed:
				result.reason = "water_without_crossing"
				return result
		if not layout.passable(point):
			result.reason = "terrain_obstructed"
			return result
		var height: float = layout.height_at(point)
		var horizontal: float = previous.distance_to(point)
		var rise: float = absf(height - last_height)
		if horizontal > 0.00001:
			result.max_grade = maxf(result.max_grade, rise / horizontal)
			if result.max_grade > 0.5:
				result.reason = "slope_limit"
				return result
		result.distance += Vector2(horizontal, rise).length()
		previous = point
		last_height = height
	result.crossings.sort()
	result.ready = true
	result.reason = "sampled_clear"
	return result

## Validate every segment of a proposed exterior detour using V54.
func _refuge_terrain_polyline(points: Array, limit: float) -> Dictionary:
	var result := {"ready": false, "reason": "terrain_leg_limit", "distance": 0.0, "max_grade": 0.0, "crossings": [], "samples": 0}
	for i: int in range(points.size() - 1):
		var segment: Dictionary = _refuge_terrain_leg(points[i], points[i + 1])
		result.samples += segment.samples
		if not segment.ready:
			result.reason = segment.reason
			return result
		result.distance += segment.distance
		if result.distance > limit:
			return result
		result.max_grade = maxf(result.max_grade, segment.max_grade)
		for id: String in segment.crossings:
			if not result.crossings.has(id):
				result.crossings.append(id)
	result.crossings.sort()
	result.ready = true
	result.reason = "sampled_clear"
	return result

func _refuge_detour_candidate(points: Array, limit: float, candidates: Array) -> void:
	var length: float = 0.0
	for i: int in range(points.size() - 1):
		length += points[i].distance_to(points[i + 1])
	if length <= limit:
		candidates.append({"points": points, "lower_bound": length})

## A bounded search of lateral detours and authored crossing approaches.
## No arbitrary teleport through a river or obstacle. Every segment of
## the winning polyline must pass the same terrain survey as a direct leg.
## Runtime threat_at only sees active enemies; a remote false must not
## be interpreted as reconnaissance. Restrict observations to 12 metres
## from a ready team member's actual position. Samples are snapshots,
## not visibility tests, continuous clearance or future predictions.
func _refuge_corridor_samples(points: Array) -> Array:
	var ordered: Array = points.duplicate()
	if not ordered.is_empty() and ordered[-1] < ordered[0]:
		ordered.reverse()
	var samples: Array = []
	for i: int in range(ordered.size() - 1):
		var start: Vector2 = ordered[i]
		var target: Vector2 = ordered[i + 1]
		var segments: int = maxi(1, ceili(start.distance_to(target) / 4.0))
		for j: int in range(0 if i == 0 else 1, segments + 1):
			samples.append(start.lerp(target, float(j) / segments))
	return samples

func _refuge_recon_observation(point: Vector2, roster: Array) -> Variant:
	var newest: float = -1.0
	var observed: Variant = null
	for who: String in roster:
		var record: Dictionary = _refuge_recon.get(who, {}).get(point, {})
		if record.is_empty() or record.at > elapsed_minutes or elapsed_minutes - record.at >= REFUGE_RECON_TTL:
			continue
		if record.at > newest or (record.at == newest and record.threatened):
			newest = record.at
			observed = record.threatened
	return observed

## Explicit reconnaissance: only the actual ready survivor can record
## nearby samples. No caller-supplied threat values or timestamps.
## The cache is bounded per survivor and never authorizes departure.
func shelter_contingency_record_recon(identity: String, waypoints: Array) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_selection", "identity": identity, "samples": 0, "recorded": 0, "unknown": 0, "retained": 0, "ttl_minutes": REFUGE_RECON_TTL}
	if layout == null or ended or not _actor_ready(identity):
		result.reason = "invalid_actor"
		return result
	if waypoints.size() < 2 or waypoints.size() > 4:
		return result
	var length: float = 0.0
	for i: int in range(waypoints.size()):
		var point: Variant = waypoints[i]
		if not point is Vector2 or not point.is_finite() or not layout.bounds.grow(-0.5).has_point(point):
			return result
		if i > 0:
			length += waypoints[i - 1].distance_to(point)
	if length > 4096.0 * 0.35:
		return result
	result.valid = true
	var cache: Dictionary = _refuge_recon.get(identity, {})
	for point: Vector2 in cache.keys():
		if cache[point].at > elapsed_minutes or elapsed_minutes - cache[point].at >= REFUGE_RECON_TTL:
			cache.erase(point)
	var observer: Vector3 = players[identity].position
	for point: Vector2 in _refuge_corridor_samples(waypoints):
		result.samples += 1
		var world_point := Vector3(point.x, layout.height_at(point), point.y)
		if observer.distance_to(world_point) > 12.0:
			result.unknown += 1
			continue
		var observed: Variant = null
		if layout.passable(point) and layout.building_at(point).is_empty() and threat_at.is_valid():
			observed = threat_at.call(world_point)
		cache.erase(point)
		if not observed is bool:
			result.unknown += 1
			continue
		cache[point] = {"at": elapsed_minutes, "threatened": observed}
		result.recorded += 1
		while cache.size() > REFUGE_RECON_CAP:
			cache.erase(cache.keys()[0])
	_refuge_recon[identity] = cache
	result.retained = cache.size()
	result.reason = "recorded" if result.recorded > 0 else "no_local_observation"
	return result

func _refuge_corridor_risk(points: Array, observers: Array, recon_roster: Array = []) -> Dictionary:
	var result := {"rank": 0, "reason": "sampled_clear", "clear": 0, "unknown": 0, "threatened": 0, "samples": 0, "historical": 0, "historical_threatened": 0}
	for point: Vector2 in _refuge_corridor_samples(points):
		var world_point := Vector3(point.x, layout.height_at(point), point.y)
		var observed: Variant = null
		var local: bool = false
		for observer: Vector3 in observers:
			if observer.distance_to(world_point) <= 12.0:
				local = true
				if threat_at.is_valid():
					observed = threat_at.call(world_point)
				break
		# Local observations always override history, including unknown.
		if not local and not recon_roster.is_empty():
			observed = _refuge_recon_observation(point, recon_roster)
			if observed is bool:
				result.historical += 1
				if observed:
					result.historical_threatened += 1
		result.samples += 1
		if not observed is bool:
			result.unknown += 1
		elif observed:
			result.threatened += 1
		else:
			result.clear += 1
	if result.threatened > 0:
		result.rank = 2
		result.reason = "historical_threat" if result.threatened == result.historical_threatened else "local_threat"
	elif result.unknown > 0 or result.samples == 0:
		result.rank = 1
		result.reason = "threat_unknown"
	elif result.historical > 0:
		result.reason = "historical_clear"
	result.tier = 3 if result.rank == 2 else 2 if result.rank == 1 else 1 if result.historical > 0 else 0
	return result

func _refuge_terrain_detour(start: Vector2, target: Vector2, leg_limit: float, assess_threats: bool = false, observers: Array = [], recon_roster: Array = []) -> Dictionary:
	var direct: Dictionary = _refuge_terrain_leg(start, target)
	direct.waypoints = [start, target] if direct.ready else []
	direct.detour = false
	direct.direct_reason = direct.reason
	direct.attempted = 0
	direct.search_truncated = false
	if direct.ready and assess_threats:
		direct.risk = _refuge_corridor_risk(direct.waypoints, observers, recon_roster)
	if direct.ready and (not assess_threats or direct.risk.tier == 0):
		return direct
	if direct.reason in ["sample_limit", "outside_map"] or start.is_equal_approx(target):
		return direct
	var limit: float = minf(leg_limit, 4096.0 * 0.35)
	var local: Array = []
	var normal: Vector2 = (target - start).normalized().orthogonal()
	var middle: Vector2 = start.lerp(target, 0.5)
	for offset: float in [4.0, 8.0, 16.0, 32.0]:
		for side: float in [-1.0, 1.0]:
			_refuge_detour_candidate([start, middle + normal * offset * side, target], limit, local)
	var crossings: Array = []
	for crossing: Dictionary in layout.crossings:
		var rect: Rect2 = crossing.rect
		# The long axis spans the authored water crossing. Use points just
		# beyond both ends; the whole crossing must remain inside its usable width.
		var axis: Vector2 = Vector2.RIGHT if rect.size.x >= rect.size.y else Vector2.DOWN
		var half: float = maxf(rect.size.x, rect.size.y) * 0.5 + 1.0
		var a: Vector2 = rect.get_center() - axis * half
		var b: Vector2 = rect.get_center() + axis * half
		_refuge_detour_candidate([start, a, b, target], limit, crossings)
		_refuge_detour_candidate([start, b, a, target], limit, crossings)
	crossings.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		if a.lower_bound != b.lower_bound:
			return a.lower_bound < b.lower_bound
		return str(a.points) < str(b.points))
	direct.search_truncated = crossings.size() > 4
	local.append_array(crossings.slice(0, 4))
	local.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		if a.lower_bound != b.lower_bound:
			return a.lower_bound < b.lower_bound
		return str(a.points) < str(b.points))
	var best: Dictionary = direct.duplicate(true) if direct.ready and direct.distance <= limit else {}
	for candidate: Dictionary in local:
		if not best.is_empty() and (not assess_threats or best.risk.tier == 0) and candidate.lower_bound >= best.distance:
			break
		direct.attempted += 1
		var report: Dictionary = _refuge_terrain_polyline(candidate.points, limit)
		if not report.ready:
			continue
		if assess_threats:
			report.risk = _refuge_corridor_risk(candidate.points, observers, recon_roster)
		if best.is_empty() or (assess_threats and report.risk.tier < best.risk.tier) or ((not assess_threats or report.risk.tier == best.risk.tier) and report.distance < best.distance):
			best = report
			best.waypoints = candidate.points.duplicate()
			best.detour = true
	if best.is_empty():
		return direct
	best.planar_distance = start.distance_to(target)
	best.direct_reason = direct.reason
	best.attempted = direct.attempted
	best.search_truncated = direct.search_truncated
	return best

func _refuge_graph_candidates(points: Dictionary, source: String, destination: String, speed: float, leg_limit: float, rest_minutes: float, budget: float, terrain_checked: bool = false, allow_detours: bool = false, assess_threats: bool = false, observers: Array = [], recon_roster: Array = []) -> Dictionary:
	terrain_checked = terrain_checked or assess_threats
	var ids: Array = points.keys()
	ids.sort()
	var edges: Dictionary = {}
	var edge_count: int = 0
	var rejected_edges: Array = []
	var surveyed: Dictionary = {}
	for from: String in ids:
		edges[from] = []
		if from == destination:
			continue
		for to: String in ids:
			if from == to or to == source:
				continue
			var distance: float = points[from].distance_to(points[to])
			if distance > leg_limit:
				continue
			var edge := {"from": from, "id": to, "distance": distance, "travel_minutes": maxf(1.0, ceilf(distance / speed))}
			if terrain_checked:
				# Geometry is symmetric; avoid sampling the reverse corridor twice.
				var key: String = JSON.stringify([from, to] if from < to else [to, from])
				if not surveyed.has(key):
					var start: Vector2 = points[from] if from < to else points[to]
					var target: Vector2 = points[to] if from < to else points[from]
					surveyed[key] = _refuge_terrain_detour(start, target, leg_limit, assess_threats, observers, recon_roster) if allow_detours else _refuge_terrain_leg(start, target)
					if assess_threats and not allow_detours and surveyed[key].ready:
						surveyed[key].risk = _refuge_corridor_risk([start, target], observers, recon_roster)
						surveyed[key].waypoints = [start, target]
				var report: Dictionary = surveyed[key]
				if report.has("waypoints") and from > to:
					report = report.duplicate(true)
					report.waypoints.reverse()
				if not report.ready or report.distance > leg_limit:
					rejected_edges.append({"from": from, "id": to, "reason": report.reason if not report.ready else "terrain_leg_limit"})
					continue
				if assess_threats and report.risk.rank == 2:
					rejected_edges.append({"from": from, "id": to, "reason": report.risk.reason, "risk": report.risk})
					continue
				edge.distance = report.distance
				edge.travel_minutes = maxf(1.0, ceilf(report.distance / speed))
				edge.terrain = report
			edges[from].append(edge)
			edge_count += 1
	var paths: Array = []
	_refuge_graph_visit(edges, source, destination, [source], [], 0.0, budget, rest_minutes, paths)
	if assess_threats:
		for path: Dictionary in paths:
			var rank: int = 0
			var unknown: int = 0
			var historical: int = 0
			var tier: int = 0
			var samples: int = 0
			for leg: Dictionary in path.legs:
				rank = maxi(rank, leg.terrain.risk.rank)
				tier = maxi(tier, leg.terrain.risk.tier)
				unknown += int(leg.terrain.risk.unknown)
				historical += int(leg.terrain.risk.historical)
				samples += int(leg.terrain.risk.samples)
			path.risk = {"rank": rank, "tier": tier, "reason": "threat_unknown" if rank != 0 else "historical_clear" if historical > 0 else "sampled_clear", "unknown": unknown, "historical": historical, "samples": samples}
	paths.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		if assess_threats and a.risk.tier != b.risk.tier:
			return a.risk.tier < b.risk.tier
		if a.estimated_minutes != b.estimated_minutes:
			return a.estimated_minutes < b.estimated_minutes
		if a.stops.size() != b.stops.size():
			return a.stops.size() < b.stops.size()
		return a.id < b.id)
	var detour_search_truncated: bool = allow_detours and surveyed.values().any(func(report: Dictionary) -> bool: return report.search_truncated)
	return {"paths": paths, "edge_count": edge_count, "rejected_edges": rejected_edges, "surveyed_corridors": surveyed.size(), "detour_search_truncated": detour_search_truncated}

## Generate multi-stop itineraries over known, currently surveyed refuges.
## Admission uses the existing withdrawal destination checks, not merely
## a clear building flag. The shortest four budget-compatible simple
## paths compete in V51. Optional sampled detours do not guarantee runtime
## navigation or safety from enemies. No future loot is assumed.
func shelter_contingency_graph_itinerary_status(identities: Array, building_id: String, candidate_index: int, destination_id: String, intermediate_ids: Array, container_ids: Array, meters_per_minute: float, max_leg_meters: float, rest_minutes: float, preparation_minutes: float, buffer_minutes: float = 0.0, terrain_checked: bool = false, allow_detours: bool = false, assess_threats: bool = false, use_recon: bool = false) -> Dictionary:
	assess_threats = assess_threats or use_recon
	terrain_checked = terrain_checked or allow_detours or assess_threats
	var result := {"valid": false, "reason": "invalid_selection", "id": building_id, "destination_id": destination_id, "nodes": [], "rejected": {}, "edge_count": 0, "candidate_count": 0, "generated": [], "comparison": {}, "recommended_option": "", "can_prepare": false, "can_depart_now": false, "search_truncated": false, "journey_assessed": false, "distance_basis": "planar_estimate"}
	if _contingency_emergency_building(building_id).is_empty():
		result.reason = "invalid_refuge"
		return result
	if _building(destination_id).is_empty() or destination_id == building_id or candidate_index < 0 or candidate_index >= 6 or intermediate_ids.size() > 6 or container_ids.is_empty() or container_ids.size() > 4:
		return result
	if not _number(meters_per_minute, 0.01, 1000000.0) or not _number(max_leg_meters, 0.01, 1000000000.0) or not _number(rest_minutes, 0.0, PROVISION_MAX_HORIZON) or not _number(preparation_minutes, 0.0, PROVISION_MAX_HORIZON) or not _number(buffer_minutes, 0.0, PROVISION_MAX_HORIZON) or preparation_minutes + buffer_minutes > PROVISION_MAX_HORIZON:
		result.reason = "invalid_duration"
		return result
	var seen: Dictionary = {}
	for id: Variant in intermediate_ids:
		if not id is String or id == building_id or id == destination_id or id == shelter.get("building", "") or seen.has(id) or _building(id).is_empty():
			return result
		seen[id] = true
	seen.clear()
	for id: Variant in container_ids:
		if not id is String or seen.has(id) or not layout.containers.has(id) or layout.containers[id].building != building_id:
			return result
		seen[id] = true
	var baseline: Dictionary = shelter_contingency_provision_status(identities, building_id, 0.0, 0.0, 0.0, buffer_minutes)
	if not baseline.valid:
		result.reason = baseline.reason
		return result
	var ids: Array = intermediate_ids.duplicate()
	ids.append(destination_id)
	ids.sort()
	var survey_options: Array = []
	for id: String in ids:
		survey_options.append({"id": id, "travel_minutes": 1.0})
	var survey: Dictionary = shelter_contingency_withdrawal_status(identities, building_id, candidate_index, survey_options)
	if not survey.valid:
		result.reason = survey.reason
		return result
	result.valid = true
	var start: Vector3 = survey.rally.point
	var points: Dictionary = {building_id: Vector2(start.x, start.z)}
	for site: Dictionary in survey.destinations:
		if not site.destination_ready:
			result.rejected[site.id] = site.reason
			continue
		# Exterior-to-exterior corridors use the actual surveyed approach
		# point rather than a door on the building footprint.
		var point: Vector3 = site.arrival.candidates[site.arrival.selected_index].position if terrain_checked else _building(site.id).entrance
		points[site.id] = Vector2(point.x, point.z)
	result.nodes = points.keys()
	result.nodes.sort()
	if not points.has(destination_id):
		result.reason = "destination_not_ready"
		return result
	var observers: Array = []
	if assess_threats:
		for who: String in baseline.members:
			if _actor_ready(who):
				observers.append(players[who].position)
	var graph: Dictionary = _refuge_graph_candidates(points, building_id, destination_id, meters_per_minute, max_leg_meters, rest_minutes, PROVISION_MAX_HORIZON - preparation_minutes - buffer_minutes, terrain_checked, allow_detours, assess_threats, observers, baseline.members.keys() if use_recon else [])
	result.edge_count = graph.edge_count
	if terrain_checked:
		result.distance_basis = "sampled_terrain_detours" if allow_detours else "sampled_terrain_corridors"
		result.rejected_edges = graph.rejected_edges
		result.surveyed_corridors = graph.surveyed_corridors
		if allow_detours:
			result.detour_search_truncated = graph.detour_search_truncated
	if assess_threats:
		result.threat_assessment = "local_and_recent_recon" if use_recon else "local_snapshot"
		if use_recon:
			result.recon_ttl_minutes = REFUGE_RECON_TTL
		result.observation_radius = 12.0
		result.threat_sample_spacing = 4.0
		result.route_risk = {}
	result.candidate_count = graph.paths.size()
	if graph.paths.is_empty():
		result.reason = "no_candidate_within_limits"
		return result
	result.search_truncated = graph.paths.size() > 4
	result.generated = graph.paths.slice(0, 4)
	var options: Array = []
	for path: Dictionary in result.generated:
		options.append({"id": path.id, "stops": path.stops})
	var comparison: Dictionary = shelter_contingency_prepared_replan_status(identities, building_id, candidate_index, options, container_ids, preparation_minutes, buffer_minutes)
	result.comparison = comparison
	result.reason = comparison.reason
	result.recommended_option = comparison.recommended_option
	result.can_prepare = comparison.can_prepare
	result.can_depart_now = comparison.can_depart_now
	if assess_threats:
		# Re-rank eligible options by risk, then retain V51's ordering
		# within the same risk class. Its report remains a budget survey.
		var risks: Dictionary = {}
		for path: Dictionary in result.generated:
			risks[path.id] = path.risk
		var best: Dictionary = {}
		for option: Dictionary in comparison.alternatives:
			if option.eligible and (best.is_empty() or risks[option.id].tier < risks[best.id].tier):
				best = option
		if not best.is_empty():
			result.recommended_option = best.id
			result.route_risk = risks[best.id]
			result.can_prepare = best.plan.can_prepare
			result.local_departure_ready = best.plan.can_depart_now
			result.can_depart_now = best.plan.can_depart_now and result.route_risk.tier == 0
			result.reason = ("route_recon_refresh_required" if result.route_risk.tier == 1 else "route_threat_unknown") if result.route_risk.tier > 0 and not result.can_prepare else best.reason
	return result

## Plan one bounded reconnaissance excursion from a real gathered team.
## The first unknown sample is the next investigation priority. Choose a
## station on the preceding live/recently observed prefix, within 8m.
## A historical approach is conditional on fresh checks before each step.
## Budget the scout's return AND the waiting team's delay, followed by the
## caller's remaining withdrawal estimate. Never move or record observations.
func shelter_contingency_scout_status(identities: Array, building_id: String, candidate_index: int, waypoints: Array, meters_per_minute: float, inspection_minutes: float, withdrawal_minutes: float, buffer_minutes: float = 0.0) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_selection", "id": building_id, "rally": {}, "risk": {}, "target": null, "target_kind": "", "station": null, "approach_risk": {}, "candidates": [], "recommended_scout": "", "can_plan": false, "requires_fresh_observation": true, "requires_approach_refresh": false, "journey_assessed": false}
	if _contingency_emergency_building(building_id).is_empty():
		result.reason = "invalid_refuge"
		return result
	if identities.size() < 2 or candidate_index < 0 or candidate_index >= 6 or waypoints.size() < 2 or waypoints.size() > 4:
		return result
	if not _number(meters_per_minute, 0.01, 1000000.0) or not _number(inspection_minutes, 1.0, PROVISION_MAX_HORIZON) or not _number(withdrawal_minutes, 0.0, PROVISION_MAX_HORIZON) or not _number(buffer_minutes, 0.0, PROVISION_MAX_HORIZON) or inspection_minutes + withdrawal_minutes + buffer_minutes > PROVISION_MAX_HORIZON:
		result.reason = "invalid_duration"
		return result
	var length: float = 0.0
	for i: int in range(waypoints.size()):
		var point: Variant = waypoints[i]
		if not point is Vector2 or not point.is_finite() or not layout.bounds.grow(-0.5).has_point(point):
			return result
		if i > 0:
			var segment: float = waypoints[i - 1].distance_to(point)
			if segment <= 0.00001:
				return result
			length += segment
	if length > 4096.0 * 0.35:
		return result
	var baseline: Dictionary = shelter_contingency_provision_status(identities, building_id, 0.0, 0.0, 0.0, 0.0)
	if not baseline.valid:
		result.reason = baseline.reason
		return result
	var rally: Dictionary = shelter_contingency_rally_status(identities, building_id, candidate_index)
	result.rally = rally
	if not rally.valid:
		result.reason = rally.reason
		return result
	var origin := Vector2(rally.point.x, rally.point.z)
	if not waypoints[0].is_equal_approx(origin):
		result.reason = "route_not_at_rally"
		return result
	result.valid = true
	if not rally.all_gathered or not rally.building_evacuated or not rally.needs_assistance.is_empty() or rally.reason != "clear" or rally.members.values().any(func(member: Dictionary) -> bool: return not member.ready):
		result.reason = "regrouping_required"
		return result
	var terrain: Dictionary = _refuge_terrain_polyline(waypoints, 4096.0 * 0.35)
	if not terrain.ready:
		result.reason = terrain.reason
		return result
	var roster: Array = baseline.members.keys()
	var observers: Array = []
	for who: String in roster:
		observers.append(players[who].position)
	var risk: Dictionary = _refuge_corridor_risk(waypoints, observers, roster)
	result.risk = risk
	if risk.rank == 2:
		result.reason = risk.reason
		return result
	if risk.tier == 0:
		result.reason = "already_observed"
		return result
	if risk.tier == 1:
		result.reason = "recon_complete_refresh_required"
		return result
	var samples: Array = _refuge_corridor_samples(waypoints)
	if samples[0] != waypoints[0]:
		samples.reverse()
	var target_index: int = -1
	for i: int in range(samples.size()):
		var point: Vector2 = samples[i]
		var world_point := Vector3(point.x, layout.height_at(point), point.y)
		var local: bool = observers.any(func(observer: Vector3) -> bool: return observer.distance_to(world_point) <= 12.0)
		if local:
			var observed: Variant = threat_at.call(world_point) if threat_at.is_valid() else null
			if not observed is bool or observed:
				result.reason = "observation_unavailable" if not observed is bool else "local_threat"
				return result
			continue
		var recent: Variant = _refuge_recon_observation(point, roster)
		if recent is bool and not recent:
			continue
		target_index = i
		result.target = point
		result.target_kind = "unknown"
		break
	if target_index <= 0:
		result.reason = "observation_unavailable"
		return result
	# Require a station BEFORE the unknown sample, never assume the scout
	# can traverse it. Keep the original polyline sampling and direction.
	var station_index: int = -1
	var target_world := Vector3(result.target.x, layout.height_at(result.target), result.target.y)
	for i: int in range(target_index):
		var point: Vector2 = samples[i]
		var world_point := Vector3(point.x, layout.height_at(point), point.y)
		if world_point.distance_to(target_world) <= 8.0:
			station_index = i
			break
	if station_index < 0:
		result.reason = "no_observation_station"
		return result
	result.station = samples[station_index]
	var prefix: Array = samples.slice(0, station_index + 1)
	var prefix_terrain: Dictionary = _refuge_terrain_polyline(prefix, 4096.0 * 0.35)
	var prefix_risk: Dictionary = _refuge_corridor_risk(prefix if prefix.size() > 1 else [origin, origin], observers, roster)
	result.approach_risk = prefix_risk
	result.requires_approach_refresh = prefix_risk.tier == 1
	if not prefix_terrain.ready or prefix_risk.tier > 1:
		result.reason = "approach_not_observed"
		return result
	for who: String in roster:
		var position: Vector3 = players[who].position
		var start := Vector2(position.x, position.z)
		var approach: Dictionary = _refuge_terrain_leg(start, origin)
		var local_risk: Dictionary = _refuge_corridor_risk([start, origin], observers)
		var row := {"identity": who, "eligible": false, "reason": "approach_not_observed", "distance": 0.0, "excursion_minutes": 0.0, "budget_minutes": 0.0, "budget": {}, "outbound": [], "return_path": []}
		if approach.ready and local_risk.tier == 0:
			row.distance = approach.distance + prefix_terrain.distance
			var travel: float = ceilf(row.distance / meters_per_minute)
			row.excursion_minutes = travel * 2.0 + inspection_minutes
			row.budget_minutes = row.excursion_minutes + withdrawal_minutes + buffer_minutes
			row.outbound = [start] + prefix
			row.return_path = row.outbound.duplicate()
			row.return_path.reverse()
			var budget: Dictionary = shelter_contingency_provision_status(roster, building_id, row.excursion_minutes, withdrawal_minutes, 0.0, buffer_minutes)
			row.budget = budget
			row.eligible = budget.valid and budget.covered
			row.reason = "conditional_recon" if row.eligible else budget.reason
		result.candidates.append(row)
	result.candidates.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		if a.eligible != b.eligible:
			return a.eligible
		if a.excursion_minutes != b.excursion_minutes:
			return a.excursion_minutes < b.excursion_minutes
		if a.eligible:
			var am: float = a.budget.members[a.identity].max_stay_minutes
			var bm: float = b.budget.members[b.identity].max_stay_minutes
			if am != bm:
				return am > bm
		return a.identity < b.identity)
	var best: Dictionary = result.candidates[0]
	result.reason = "no_funded_scout"
	if best.eligible:
		result.recommended_scout = best.identity
		result.can_plan = true
		result.reason = "conditional_recon"
	return result

## Revalidate an explicit scout route at its actual current segment.
## Cursor means the last reached waypoint in the chosen direction.
## No persisted mission, automatic movement, consumption or observation.
## Emergency return is a separate advisory, even when reserves are low.
func shelter_contingency_scout_step_status(identities: Array, building_id: String, candidate_index: int, scout_id: String, outbound: Array, cursor: int, phase: String, target: Vector2, meters_per_minute: float, inspection_remaining: float, withdrawal_minutes: float, buffer_minutes: float = 0.0) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_selection", "phase": phase, "scout": scout_id, "cursor": cursor, "next_index": -1, "next_point": null, "can_advance": false, "can_inspect": false, "can_return_step": false, "abort_recommended": false, "regrouped": false, "return_path": [], "return_minutes": 0.0, "remaining_minutes": 0.0, "budget": {}, "return_budget": {}, "scout_return_budget": {}, "next_risk": {}, "return_risk": {}, "waiting_ready": false, "journey_assessed": false}
	if _contingency_emergency_building(building_id).is_empty():
		result.reason = "invalid_refuge"
		return result
	if identities.size() < 2 or not identities.has(scout_id) or candidate_index < 0 or candidate_index >= 6 or outbound.size() < 2 or outbound.size() > 364 or cursor < 0 or cursor >= outbound.size() or phase not in ["outbound", "inspect", "return"]:
		return result
	if not _number(meters_per_minute, 0.01, 1000000.0) or not _number(inspection_remaining, 0.0, PROVISION_MAX_HORIZON) or not _number(withdrawal_minutes, 0.0, PROVISION_MAX_HORIZON) or not _number(buffer_minutes, 0.0, PROVISION_MAX_HORIZON) or inspection_remaining + withdrawal_minutes + buffer_minutes > PROVISION_MAX_HORIZON:
		result.reason = "invalid_duration"
		return result
	if not target.is_finite() or not layout.bounds.grow(-0.5).has_point(target):
		return result
	var total_length: float = 0.0
	for i: int in range(outbound.size()):
		var point: Variant = outbound[i]
		if not point is Vector2 or not point.is_finite() or not layout.bounds.grow(-0.5).has_point(point):
			return result
		if i > 0:
			var length: float = outbound[i - 1].distance_to(point)
			if length > 4.01:
				return result
			total_length += length
	if total_length > 4096.0 * 0.35 + 3.0 or outbound[-1].distance_to(target) > 8.01:
		return result
	if phase == "inspect" and cursor != outbound.size() - 1:
		return result
	var baseline: Dictionary = shelter_contingency_provision_status(identities, building_id, 0.0, 0.0, 0.0, 0.0)
	if not baseline.valid and baseline.reason != "member_unavailable":
		result.reason = baseline.reason
		return result
	if not _actor_ready(scout_id):
		result.reason = "scout_unavailable"
		return result
	var rally: Dictionary = shelter_contingency_rally_status(identities, building_id, candidate_index)
	if not rally.valid or rally.point == null:
		result.reason = rally.reason
		return result
	var origin := Vector3(outbound[0].x, layout.height_at(outbound[0]), outbound[0].y)
	if not _near(origin, rally.point, 3.0):
		result.reason = "route_not_at_rally"
		return result
	var position: Vector3 = players[scout_id].position
	var actual := Vector2(position.x, position.z)
	if absf(position.y - layout.height_at(actual)) > 0.5:
		result.reason = "scout_off_ground"
		return result
	var anchor: Vector2 = outbound[cursor]
	var next: int = cursor + (-1 if phase == "return" else 1)
	if phase == "inspect" or next < 0 or next >= outbound.size():
		next = cursor
	var projected: Vector2 = Geometry2D.get_closest_point_to_segment(actual, anchor, outbound[next]) if next != cursor else anchor
	if actual.distance_to(projected) > 0.35:
		result.reason = "scout_off_route"
		return result
	result.valid = true
	result.waiting_ready = baseline.valid and rally.reason == "clear" and rally.building_evacuated and rally.needs_assistance.is_empty()
	for who: String in identities:
		if who != scout_id and (not rally.members.has(who) or not rally.members[who].ready):
			result.waiting_ready = false
	var retreat: Array = [actual]
	var retreat_index: int = cursor if phase != "return" else next
	for i: int in range(retreat_index, -1, -1):
		if not retreat[-1].is_equal_approx(outbound[i]):
			retreat.append(outbound[i])
	result.return_path = retreat
	var retreat_terrain: Dictionary = _refuge_terrain_polyline(retreat, 4096.0 * 0.35 + 3.0)
	result.return_risk = _refuge_corridor_risk(retreat if retreat.size() > 1 else [actual, actual], [position])
	result.return_minutes = ceilf(retreat_terrain.distance / meters_per_minute) if retreat_terrain.ready else 0.0
	if retreat_terrain.ready:
		result.return_budget = shelter_contingency_provision_status(identities, building_id, result.return_minutes, 0.0, 0.0, buffer_minutes)
		result.scout_return_budget = shelter_contingency_provision_status([scout_id], building_id, result.return_minutes, 0.0, 0.0, buffer_minutes)
	if retreat.size() > 1:
		var first: Dictionary = _refuge_terrain_leg(actual, retreat[1])
		var first_risk: Dictionary = _refuge_corridor_risk([actual, retreat[1]], [position])
		# A missing or disconnected teammate does not prevent a locally
		# clear retreat. Regrouping is checked separately on arrival.
		result.can_return_step = first.ready and first_risk.tier == 0 and (retreat.size() > 2 or rally.reason == "clear")
	elif phase == "return" and cursor == 0 and result.waiting_ready and rally.members[scout_id].ready:
		result.regrouped = true
	if phase == "return":
		result.next_index = next
		result.next_point = outbound[next] if not result.regrouped else null
		# A duplicate or already reached waypoint needs only cursor
		# advancement, not a new movement toward a later point.
		if next != cursor and actual.is_equal_approx(outbound[next]):
			result.can_return_step = true
		elif next == cursor:
			result.can_return_step = false
		result.reason = "regrouped" if result.regrouped else "return_step_ready" if result.can_return_step else "return_blocked"
		return result
	var remaining: Array = [actual]
	for i: int in range(next, outbound.size()):
		if not remaining[-1].is_equal_approx(outbound[i]):
			remaining.append(outbound[i])
	var remaining_terrain: Dictionary = _refuge_terrain_polyline(remaining, 4096.0 * 0.35 + 3.0)
	var full_return: Array = outbound.duplicate()
	full_return.reverse()
	var full_return_terrain: Dictionary = _refuge_terrain_polyline(full_return, 4096.0 * 0.35 + 3.0)
	var next_terrain: Dictionary = _refuge_terrain_leg(actual, outbound[next])
	result.next_risk = _refuge_corridor_risk([actual, outbound[next]], [position])
	result.next_index = next
	result.next_point = outbound[next]
	result.reason = "conditional_step"
	if not result.waiting_ready:
		result.reason = "waiting_team_changed"
	elif not retreat_terrain.ready or not remaining_terrain.ready or not full_return_terrain.ready or not next_terrain.ready:
		result.reason = "terrain_changed"
	elif result.return_risk.rank == 2 or result.next_risk.rank == 2:
		result.reason = "local_threat"
	elif result.next_risk.tier != 0:
		result.reason = "observation_unavailable"
	else:
		result.remaining_minutes = ceilf(remaining_terrain.distance / meters_per_minute) + inspection_remaining + ceilf(full_return_terrain.distance / meters_per_minute)
		result.budget = shelter_contingency_provision_status(identities, building_id, result.remaining_minutes, withdrawal_minutes, 0.0, buffer_minutes)
		if not result.budget.valid or not result.budget.covered:
			result.reason = "mission_reserve_shortfall"
		elif phase == "inspect" or next == cursor:
			var target_world := Vector3(target.x, layout.height_at(target), target.y)
			var observation: Variant = threat_at.call(target_world) if position.distance_to(target_world) <= 12.0 and threat_at.is_valid() else null
			if not layout.passable(target) or not layout.building_at(target).is_empty():
				result.reason = "terrain_changed"
			elif not observation is bool or observation:
				result.reason = "local_threat" if observation is bool else "observation_unavailable"
			else:
				result.can_inspect = true
				result.reason = "inspection_ready"
		else:
			result.can_advance = true
	result.abort_recommended = not result.can_advance and not result.can_inspect
	return result

## Emergency alternatives from actual exterior positions, not the old
## mission cursor. A helper must leave at least one ready member waiting.
## All routes are advisory, and no supplies or medicine are reserved.
func shelter_contingency_scout_rescue_status(identities: Array, building_id: String, candidate_index: int, scout_id: String, meters_per_minute: float, max_leg_meters: float, assistance_minutes: float, buffer_minutes: float = 0.0) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_selection", "scout": scout_id, "rally": {}, "self_return": {}, "helpers": [], "recommended_action": "", "recommended_helper": "", "can_plan": false, "requires_fresh_checks": true, "journey_assessed": false}
	if _contingency_emergency_building(building_id).is_empty():
		result.reason = "invalid_refuge"
		return result
	if identities.size() < 2 or not identities.has(scout_id) or candidate_index < 0 or candidate_index >= 6:
		return result
	if not _number(meters_per_minute, 0.01, 1000000.0) or not _number(max_leg_meters, 0.01, 4096.0 * 0.35) or not _number(assistance_minutes, 0.0, PROVISION_MAX_HORIZON) or not _number(buffer_minutes, 0.0, PROVISION_MAX_HORIZON) or assistance_minutes + buffer_minutes > PROVISION_MAX_HORIZON:
		result.reason = "invalid_duration"
		return result
	var rally: Dictionary = shelter_contingency_rally_status(identities, building_id, candidate_index)
	result.rally = rally
	if not rally.valid or rally.point == null:
		result.reason = rally.reason
		return result
	var casualty: Dictionary = players[scout_id]
	var downed: bool = casualty.status == "downed"
	if not casualty.connected or not casualty.carried_by.is_empty() or (not downed and not _actor_ready(scout_id)):
		result.reason = "scout_unavailable"
		return result
	var scout_point: Vector3 = casualty.position
	var target := Vector2(scout_point.x, scout_point.z)
	if absf(scout_point.y - layout.height_at(target)) > 0.5 or not layout.building_at(target).is_empty():
		result.reason = "scout_not_exterior"
		return result
	var waiting: Array = []
	var observers: Array = []
	for who: String in rally.members:
		if who == scout_id:
			if not downed:
				observers.append(scout_point)
			continue
		if not rally.members[who].ready:
			result.reason = "waiting_team_changed"
			return result
		waiting.append(who)
		observers.append(players[who].position)
	result.valid = true
	if rally.reason != "clear" or not rally.building_evacuated:
		result.reason = "rally_unavailable"
		return result
	if not downed and rally.members[scout_id].ready:
		result.reason = "already_regrouped"
		return result
	var origin := Vector2(rally.point.x, rally.point.z)
	var self_route: Dictionary = _refuge_terrain_detour(target, origin, max_leg_meters, true, observers, identities)
	var self_row := {"route": self_route, "eligible": false, "reason": "scout_requires_revive" if downed else "route_unavailable", "minutes": 0.0, "budget": {}}
	if not downed and self_route.ready and self_route.distance <= max_leg_meters:
		self_row.minutes = ceilf(self_route.distance / meters_per_minute)
		self_row.budget = shelter_contingency_provision_status(identities, building_id, self_row.minutes, 0.0, 0.0, buffer_minutes)
		self_row.eligible = self_route.risk.tier <= 1 and self_row.budget.valid and self_row.budget.covered
		self_row.reason = "conditional_return" if self_row.eligible else self_route.risk.reason if self_route.risk.tier > 1 else self_row.budget.reason
	result.self_return = self_row
	if self_row.eligible:
		result.can_plan = true
		result.recommended_action = "self_return"
		result.reason = "conditional_return"
		return result
	if waiting.size() < 2:
		result.reason = "no_spare_helper"
		return result
	waiting.sort()
	for who: String in waiting:
		var helper: Dictionary = players[who]
		var start := Vector2(helper.position.x, helper.position.z)
		var route: Dictionary = _refuge_terrain_detour(start, target, max_leg_meters, true, observers, identities)
		var row := {"identity": who, "action": "revive" if downed else "resupply", "route": route, "return_path": [], "eligible": false, "reason": "route_unavailable", "minutes": 0.0, "arrival_minutes": 0.0, "budget": {}, "transfers": {}, "medicine": 0, "deadline_seconds": casualty.down_remaining if downed else 0.0, "requires_post_revive_replan": downed}
		if players.values().any(func(record: Dictionary) -> bool: return record.carried_by == who):
			row.reason = "helper_carrying"
		elif not route.ready or route.distance > max_leg_meters:
			pass
		elif route.risk.tier > 1:
			row.reason = route.risk.reason
		else:
			row.arrival_minutes = ceilf(route.distance / meters_per_minute)
			row.minutes = row.arrival_minutes * 2.0 + assistance_minutes + (3.0 * RATE if downed else 0.0)
			row.return_path = route.waypoints.duplicate()
			row.return_path.reverse()
			if downed:
				row.budget = shelter_contingency_provision_status(waiting, building_id, row.minutes, 0.0, 0.0, buffer_minutes)
				# Downed countdown uses simulation seconds, not game minutes.
				if int(helper.session.inventory.medicine) < 1:
					row.reason = "medicine_required"
				elif row.arrival_minutes / RATE + assistance_minutes / RATE + 3.0 >= casualty.down_remaining:
					row.reason = "revive_deadline"
				elif not row.budget.valid or not row.budget.covered:
					row.reason = "helper_reserve_shortfall"
				else:
					row.medicine = 1
					row.eligible = true
					row.reason = "conditional_revive"
			else:
				row.budget = shelter_contingency_provision_status(identities, building_id, row.minutes, 0.0, 0.0, buffer_minutes)
				if not row.budget.valid:
					row.reason = row.budget.reason
				else:
					var spare_slots: int = maxi(0, casualty.session.capacity - casualty.session.bag_count())
					var possible: bool = true
					for member: String in waiting:
						if not row.budget.members[member].covered:
							possible = false
					for kind: String in PROVISION_DRAIN:
						var need: int = int(row.budget.members[scout_id][kind].shortfall)
						var surplus: int = int(row.budget.members[who][kind].carried) - int(row.budget.members[who][kind].required)
						if need > 0:
							if need > surplus or need > spare_slots:
								possible = false
							else:
								row.transfers[kind] = need
								spare_slots -= need
					row.eligible = possible and not row.transfers.is_empty()
					if not row.eligible:
						row.transfers.clear()
					row.reason = "conditional_resupply" if row.eligible else "resupply_unavailable"
		result.helpers.append(row)
	result.helpers.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		if a.eligible != b.eligible:
			return a.eligible
		var a_risk: int = int(a.route.risk.tier) if a.route.ready else 4
		var b_risk: int = int(b.route.risk.tier) if b.route.ready else 4
		if a_risk != b_risk:
			return a_risk < b_risk
		if a.minutes != b.minutes:
			return a.minutes < b.minutes
		return a.identity < b.identity)
	result.reason = "no_rescue_candidate"
	if result.helpers[0].eligible:
		result.can_plan = true
		result.recommended_action = result.helpers[0].action
		result.recommended_helper = result.helpers[0].identity
		result.reason = result.helpers[0].reason
	return result

## Compare complete interleaved prefixes. A lower shortage wins; ties
## prefer fewer interactions and then greater remaining autonomy.
func _better_interleaved_collection(a: Dictionary, b: Dictionary) -> bool:
	var missing: int = _team_collection_missing(a.plan)
	var previous: int = _team_collection_missing(b.plan)
	if missing != previous:
		return missing < previous
	if a.plan.actions.size() != b.plan.actions.size():
		return a.plan.actions.size() < b.plan.actions.size()
	if a.plan.projected_margin_minutes != b.plan.projected_margin_minutes:
		return a.plan.projected_margin_minutes > b.plan.projected_margin_minutes
	return a.key < b.key

## Bounded beam search over distinct owner/container pairs. Keep a few
## promising prefixes, including neutral steps that actually yield items:
## those can prepare a later transfer or change first-map loot priority.
## Every branch uses V46's exact local preview, including its initial and
## intermediate sharing rounds. The empty (transfer-only) plan competes
## too. No claim of global optimality, no real inventory or stock changes.
func shelter_contingency_interleaved_collection_optimization(identities: Array, building_id: String, container_ids: Array, horizon_minutes: float, buffer_minutes: float = 0.0) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_selection", "id": building_id, "baseline": {}, "steps": [], "plan": {}, "rejected": {}, "projected_shortfall": {}, "projected_margin_minutes": 0.0, "covered": false, "can_plan": false, "evaluated": 0, "evaluation_limit": 256, "beam_width": 4, "depth_limit": 8, "search_truncated": false, "globally_optimal": false}
	var building: Dictionary = _contingency_emergency_building(building_id)
	if building.is_empty():
		result.reason = "invalid_refuge"
		return result
	if container_ids.is_empty() or container_ids.size() > 4:
		return result
	var seen: Dictionary = {}
	for id: Variant in container_ids:
		if not id is String or seen.has(id) or not layout.containers.has(id) or layout.containers[id].building != building_id:
			return result
		seen[id] = true
	var base: Dictionary = shelter_contingency_interleaved_collection_status(identities, building_id, [], horizon_minutes, buffer_minutes)
	result.baseline = base.baseline
	if not base.valid or base.final_sharing.is_empty():
		result.reason = base.reason
		return result
	result.valid = true
	result.evaluated = 1
	var best := {"steps": [], "plan": base, "key": ""}
	var frontier: Array = [best]
	var candidates: Array = []
	var ids: Array = container_ids.duplicate()
	ids.sort()
	for who: String in base.baseline.members:
		var rejected: Dictionary = {}
		for id: String in ids:
			var reason: String = _resupply_access_reason(who, building, id, base.baseline.security)
			if reason == "ready":
				candidates.append({"identity": who, "container_id": id})
			else:
				rejected[id] = reason
		result.rejected[who] = rejected
	if not base.covered:
		for depth: int in range(mini(result.depth_limit, candidates.size())):
			var next: Array = []
			for prefix: Dictionary in frontier:
				if prefix.plan.covered:
					continue
				for index: int in range(candidates.size()):
					var candidate: Dictionary = candidates[index]
					if prefix.steps.has(candidate):
						continue
					if result.evaluated >= result.evaluation_limit:
						result.search_truncated = true
						break
					var sequence: Array = prefix.steps.duplicate()
					sequence.append(candidate)
					var plan: Dictionary = shelter_contingency_interleaved_collection_status(identities, building_id, sequence, horizon_minutes, buffer_minutes)
					result.evaluated += 1
					if not plan.valid or plan.final_sharing.is_empty():
						continue
					var yielded: bool = false
					for action: Dictionary in plan.actions:
						if action.action == "loot" and action.identity == candidate.identity and action.container_id == candidate.container_id:
							yielded = not action.taken.is_empty()
							break
					if not yielded:
						continue
					var branch := {"steps": sequence, "plan": plan, "key": prefix.key + "%02d," % index}
					if _better_interleaved_collection(branch, best):
						best = branch
					if not plan.covered:
						next.append(branch)
				if result.evaluated >= result.evaluation_limit:
					break
			if next.is_empty():
				break
			next.sort_custom(_better_interleaved_collection)
			if next.size() > result.beam_width:
				result.search_truncated = true
				next.resize(result.beam_width)
			frontier = next
			if result.evaluated >= result.evaluation_limit:
				result.search_truncated = true
				break
			if depth + 1 == result.depth_limit and depth + 1 < candidates.size():
				result.search_truncated = true
	result.steps = best.steps
	result.plan = best.plan
	result.projected_shortfall = best.plan.projected_shortfall
	result.projected_margin_minutes = best.plan.projected_margin_minutes
	result.covered = best.plan.covered
	result.can_plan = best.plan.can_plan
	result.reason = "already_covered" if base.baseline.covered else best.plan.reason
	return result

## Compare whole plans AFTER local sharing, not just the collector's
## individual shortage. Stable candidate order breaks exact ties.
func _team_collection_missing(plan: Dictionary) -> int:
	return int(plan.projected_shortfall.food) + int(plan.projected_shortfall.water)

func _better_team_collection(a: Dictionary, b: Dictionary) -> bool:
	var missing: int = _team_collection_missing(a)
	var previous: int = _team_collection_missing(b)
	if missing != previous:
		return missing < previous
	var actions: int = a.collection.get("steps", []).size() + a.redistribution.steps.size()
	var previous_actions: int = b.collection.get("steps", []).size() + b.redistribution.steps.size()
	if actions != previous_actions:
		return actions < previous_actions
	return a.projected_margin_minutes > b.projected_margin_minutes and not is_equal_approx(a.projected_margin_minutes, b.projected_margin_minutes)

## Bounded greedy extension. Only add actions that strictly reduce the
## remaining collective shortage. Every trial uses the same authoritative
## capacity, personal loot and local transfer preview as an explicit plan.
func _extend_team_collection(identities: Array, building_id: String, candidates: Array, selected: Array, plan: Dictionary, horizon: float, buffer: float, stats: Dictionary) -> Dictionary:
	var current: Dictionary = plan
	var steps: Array = selected.duplicate(true)
	while not current.covered and steps.size() < candidates.size():
		var best: Dictionary = {}
		var chosen: Dictionary = {}
		for candidate: Dictionary in candidates:
			if steps.has(candidate):
				continue
			var trial_steps: Array = steps.duplicate()
			trial_steps.append(candidate)
			var trial: Dictionary = shelter_contingency_collection_redistribution_status(identities, building_id, trial_steps, horizon, buffer)
			stats.evaluated += 1
			if not trial.valid or trial.redistribution.is_empty() or _team_collection_missing(trial) >= _team_collection_missing(current):
				continue
			if best.is_empty() or _better_team_collection(trial, best):
				best = trial
				chosen = candidate
		if best.is_empty():
			break
		steps.append(chosen)
		current = best
	return {"steps": steps, "plan": current}

## Compare transfer-only, a collective greedy sequence and a seed from
## the exhaustive personal optimizer (which can find non-greedy orders).
## At most four containers per owner, 32 distinct interactions. This is a
## bounded heuristic, not a global optimum over interleaved transfers.
func shelter_contingency_team_collection_optimization(identities: Array, building_id: String, container_ids: Array, horizon_minutes: float, buffer_minutes: float = 0.0) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_selection", "id": building_id, "baseline": {}, "steps": [], "plan": {}, "rejected": {}, "projected_shortfall": {}, "projected_margin_minutes": 0.0, "covered": false, "can_plan": false, "evaluated": 0, "globally_optimal": false}
	var building: Dictionary = _contingency_emergency_building(building_id)
	if building.is_empty():
		result.reason = "invalid_refuge"
		return result
	if container_ids.is_empty() or container_ids.size() > 4:
		return result
	var seen: Dictionary = {}
	for id: Variant in container_ids:
		if not id is String or seen.has(id) or not layout.containers.has(id) or layout.containers[id].building != building_id:
			return result
		seen[id] = true
	var base: Dictionary = shelter_contingency_collection_redistribution_status(identities, building_id, [], horizon_minutes, buffer_minutes)
	result.baseline = base.baseline
	if not base.valid:
		result.reason = base.reason
		return result
	result.valid = true
	var stats := {"evaluated": 1}
	var best := {"steps": [], "plan": base}
	var candidates: Array = []
	var ids: Array = container_ids.duplicate()
	ids.sort()
	for who: String in base.baseline.members:
		var rejected: Dictionary = {}
		for id: String in ids:
			var reason: String = _resupply_access_reason(who, building, id, base.baseline.security)
			if reason == "ready":
				candidates.append({"identity": who, "container_id": id})
			else:
				rejected[id] = reason
		result.rejected[who] = rejected
	if not base.covered and not candidates.is_empty():
		best = _extend_team_collection(identities, building_id, candidates, [], base, horizon_minutes, buffer_minutes, stats)
		var personal: Dictionary = shelter_contingency_collection_optimization(identities, building_id, ids, horizon_minutes, buffer_minutes)
		if personal.can_collect_now and not personal.steps.is_empty():
			var seed: Dictionary = shelter_contingency_collection_redistribution_status(identities, building_id, personal.steps, horizon_minutes, buffer_minutes)
			stats.evaluated += 1
			if seed.valid and not seed.redistribution.is_empty() and _team_collection_missing(seed) < _team_collection_missing(base):
				var extended: Dictionary = _extend_team_collection(identities, building_id, candidates, personal.steps, seed, horizon_minutes, buffer_minutes, stats)
				if _better_team_collection(extended.plan, best.plan):
					best = extended
	result.steps = best.steps
	result.plan = best.plan
	result.projected_shortfall = best.plan.projected_shortfall
	result.projected_margin_minutes = best.plan.projected_margin_minutes
	result.covered = best.plan.covered
	result.can_plan = best.plan.can_plan
	result.evaluated = stats.evaluated
	result.reason = "already_covered" if base.baseline.covered else best.plan.reason
	return result

## Revalidate a proposed load at execution; stale plans cannot reserve items.
## One survivor takes only actual available units, never another player's load.
func withdraw_shelter_supplies(identity: String, selection: Dictionary) -> Dictionary:
	var result := {"taken": {}, "excess": {}, "reason": "invalid_selection"}
	if shelter.is_empty():
		result.reason = "no_shelter"
		return result
	for kind: Variant in selection:
		if not kind is String or not shelter.stash.has(kind) or not _whole(selection[kind]):
			return result
	if not _actor_ready(identity) or not players[identity].session.in_shelter or not _shelter_contains(players[identity].position):
		result.reason = "access_denied"
		return result
	var session = players[identity].session
	result.reason = "ready"
	for kind: String in DEPOT_KINDS:
		var wanted: int = int(selection.get(kind, 0))
		if wanted <= 0:
			continue
		var taken: int = session.withdraw_item(kind, wanted)
		if taken > 0:
			result.taken[kind] = taken
		if taken < wanted:
			result.excess[kind] = wanted - taken
	return result

func abandon_shelter(identity: String) -> bool:
	if _abandon_reason(identity) != "ready":
		return false
	var site: String = str(shelter.get("building", ""))
	var refund: bool = beds.has(site)
	var session = players[identity].session
	# Validation precedes synchronization and all shared-state mutations.
	_sync_shelter()
	if not site.is_empty():
		site_storage_levels[site] = int(shelter.storage_level)
	if refund:
		session.inventory.bed += 1
		beds.erase(site)
	# Only people resting at the abandoned site lose their resting place.
	# Remote campers keep their independent sleep schedule.
	for identity_at_site: String in players:
		if players[identity_at_site].sleeping and _shelter_contains(players[identity_at_site].position):
			stop_sleep(identity_at_site)
	shelter.clear()
	for record: Dictionary in players.values():
		record.session.shelter_built = false
		record.session.in_shelter = false
		record.session.storage_level = 0
		record.session.stash = {}
		for kind in record.session.inventory:
			record.session.stash[kind] = 0
	return true

func _sync_shelter() -> void:
	if shelter.is_empty():
		return
	for record in players.values():
		shelter.storage_level = maxi(int(shelter.storage_level), int(record.session.storage_level))
	var site: String = str(shelter.get("building", ""))
	if not site.is_empty() and int(shelter.storage_level) > 0:
		site_storage_levels[site] = int(shelter.storage_level)
	for record in players.values():
		record.session.shelter_built = true
		record.session.storage_level = shelter.storage_level
		record.session.stash = shelter.stash

func build_shelter(identity: String, position: Vector3) -> bool:
	if not position.is_finite():
		return false
	var building: Dictionary = layout.building_at(Vector2(position.x, position.z))
	if building.is_empty() or not _actor_ready(identity) or not _near(players[identity].position, position):
		return false
	return activate_shelter(identity, str(building.id))

func enter_shelter(identity: String) -> bool:
	if not _actor_ready(identity) or not _shelter_contains(players[identity].position):
		return false
	_sync_shelter()
	players[identity].session.in_shelter = true
	return true

func leave_shelter(identity: String) -> void:
	if players.has(identity):
		stop_sleep(identity)
		players[identity].session.in_shelter = false

func _inside(position: Vector3) -> bool:
	var point := Vector2(position.x, position.z)
	for building in layout.buildings:
		var origin: Vector3 = building.position
		var local := point - Vector2(origin.x, origin.z)
		for room in building.rooms:
			if room.rect.has_point(local) and absf(position.y - origin.y - int(room.floor) * 3.2) <= 1.0:
				return true
	return false

func _floor_free(position: Vector3) -> bool:
	if not position.is_finite():
		return false
	var point := Vector2(position.x, position.z)
	if not layout.bounds.has_point(point):
		return false
	if _inside(position):
		for building in layout.buildings:
			var origin: Vector3 = building.position
			var local := point - Vector2(origin.x, origin.z)
			for wall in building.get("walls", []):
				if absf(position.y - origin.y - int(wall.floor) * 3.2) <= 1.0 and wall.rect.grow(0.4).has_point(local):
					return false
		return true
	return layout.passable(point) and absf(position.y - layout.height_at(point)) <= 1.0

## Parent AI can scale detection by this value; an actual nearby threat always wakes.
func sleep_exposure(identity: String) -> float:
	if not players.has(identity) or not players[identity].sleeping:
		return 1.0
	if players[identity].session.in_shelter:
		if shelter.get("legacy", false):
			return 0.15
		return _entry_sleep_exposure(barricades.get(str(shelter.get("building", "")), {}))
	return 0.35 if _inside(players[identity].position) else 1.0

func _threat(position: Vector3) -> bool:
	return threat_at.is_valid() and bool(threat_at.call(position))

func _shelter_rest_alert() -> bool:
	if shelter.is_empty() or shelter.get("legacy", false):
		return false
	return shelter_security(str(shelter.get("building", ""))).alert != "clear"

func minutes_to_morning() -> float:
	var until := fposmod(360.0 - minute, 1440.0)
	return 1440.0 if until < 0.000001 else until

func start_sleep(identity: String) -> bool:
	if not _active(identity) or not players[identity].connected:
		return false
	var record: Dictionary = players[identity]
	if record.sleeping and not str(record.get("contingency_sleep", "")).is_empty():
		return false # A guarded shift cannot be extended by ordinary sleep.
	if not record.carried_by.is_empty() or not _floor_free(record.position) or _threat(record.position):
		return false
	if _shelter_contains(record.position) and _shelter_rest_alert():
		return false
	record.sleeping = true
	record.sleep_target = elapsed_minutes + minutes_to_morning()
	return true

func stop_sleep(identity: String) -> void:
	if players.has(identity):
		players[identity].sleeping = false
		players[identity].sleep_target = 0.0
		players[identity].erase("contingency_sleep")
		players[identity].erase("contingency_watcher")
		players[identity].erase("contingency_watch_post")

func _sleep_scale() -> float:
	var sleepers := 0
	var all_asleep := true
	var alert_checked := false
	var shelter_alert := false
	for identity in players:
		var record: Dictionary = players[identity]
		var at_shelter: bool = record.sleeping and _shelter_contains(record.position)
		if at_shelter and not alert_checked:
			shelter_alert = _shelter_rest_alert()
			alert_checked = true
		if record.sleeping:
			var refuge: String = str(record.get("contingency_sleep", ""))
			var danger: bool = _contingency_rest_reason(identity, refuge) != "ready" if not refuge.is_empty() else _threat(record.position)
			var watcher: String = str(record.get("contingency_watcher", ""))
			if not watcher.is_empty() and not _contingency_watcher_ready(identity, watcher, refuge):
				danger = true
			if not danger and record.has("contingency_watch_post"):
				danger = _contingency_watch_post_reason(watcher, refuge, int(record.contingency_watch_post)) != "ready"
			if danger or (at_shelter and shelter_alert) or elapsed_minutes + 0.0000001 >= record.sleep_target or record.status != "active":
				stop_sleep(identity)
		if record.connected and record.status == "active":
			if not record.sleeping:
				all_asleep = false
			else:
				sleepers += 1
	return 60.0 if all_asleep and sleepers > 0 else 1.0

func _entry_position(id: String) -> Variant:
	for building in layout.buildings:
		if building.id == id:
			return building.get("entrance")
	return null

func _valid_entry(identity: String, id: String, position: Vector3) -> bool:
	if not _actor_ready(identity) or not position.is_finite():
		return false
	var entry: Variant = _entry_position(id)
	return entry is Vector3 and entry.distance_to(position) <= 0.25 and _near(players[identity].position, entry)

func set_entry_closed(identity: String, id: String, position: Vector3, closed: bool) -> bool:
	if not _valid_entry(identity, id, position):
		return false
	if barricades.has(id):
		if barricades[id].get("reinforced", true) and not closed:
			return false
		barricades[id].closed = closed
	else:
		barricades[id] = {"position": _entry_position(id), "health": DOOR_MAX_INTEGRITY, "closed": closed, "reinforced": false}
	return true

## Quote the real construction action, including inherited damage.
func barricade_construction_status(identity: String, entry_id: String, position: Vector3) -> Dictionary:
	var result := {"reason": "invalid_building", "can_build": false, "recipe_known": false, "cost": {}, "missing_materials": {}, "projected_integrity": 0.0}
	if layout == null or not _entry_position(entry_id) is Vector3:
		return result
	var entry: Dictionary = barricades.get(entry_id, {})
	if entry.get("reinforced", false):
		result.reason = "already_reinforced"
		return result
	var existing_health: float = float(entry.get("health", DOOR_MAX_INTEGRITY))
	result.projected_integrity = clampf(existing_health, 0.0, DOOR_MAX_INTEGRITY) + BARRICADE_MAX_INTEGRITY - DOOR_MAX_INTEGRITY
	var cost: Variant = construction_rules.get("barricade")
	result.recipe_known = _cost_valid(cost, false)
	if result.recipe_known:
		for kind: String in cost:
			var required: int = int(cost[kind])
			var carried: int = int(players[identity].session.inventory.get(kind, 0)) if players.has(identity) else 0
			result.cost[kind] = required
			if carried < required:
				result.missing_materials[kind] = required - carried
	if not _actor_ready(identity):
		result.reason = "invalid_actor"
	elif not _valid_entry(identity, entry_id, position):
		result.reason = "invalid_position"
	elif not result.recipe_known:
		result.reason = "recipe_pending"
	elif not result.missing_materials.is_empty():
		result.reason = "materials_required"
	else:
		result.reason = "ready"
		result.can_build = true
	return result

func set_barricade(identity: String, entry_id: String, position: Vector3) -> bool:
	var status: Dictionary = barricade_construction_status(identity, entry_id, position)
	if not status.can_build:
		return false
	_pay(identity, "barricade")
	var entrance: Vector3 = _entry_position(entry_id)
	var reinforced_health: float = status.projected_integrity
	barricades[entry_id] = {"position": entrance, "health": reinforced_health, "closed": true, "reinforced": true}
	if noise.is_valid():
		noise.call(entrance, 20.0)
	return true

func _cost_valid(value: Variant, pending_allowed: bool = true) -> bool:
	if not value is Dictionary or (not pending_allowed and value.is_empty()):
		return false
	for kind: Variant in value:
		if not kind is String or not load("res://codigo/sistema/full_session.gd").KINDS.has(kind) or not _whole(value[kind], 1.0, 12.0):
			return false
	return true

func _can_pay(identity: String, action: String) -> bool:
	var cost: Variant = construction_rules.get(action)
	if not _actor_ready(identity) or not _cost_valid(cost, false):
		return false
	for kind: String in cost:
		if int(players[identity].session.inventory.get(kind, 0)) < int(cost[kind]):
			return false
	return true

func _pay(identity: String, action: String) -> void:
	for kind: String in construction_rules[action]:
		players[identity].session.inventory[kind] -= int(construction_rules[action][kind])

## Read-only maintenance estimate. Materials are carried by the selected
## survivor, not reserved from the depot or another player's inventory.
func barricade_maintenance_status(identity: String, id: String) -> Dictionary:
	var result := {"reason": "invalid_building", "can_repair": false, "missing_integrity": 0.0, "next_gain": 0.0, "batches": 0, "affordable_batches": 0, "recipe_known": false, "batch_cost": {}, "total_cost": {}, "missing_materials": {}, "projected_integrity": 0.0}
	if layout == null or _building(id).is_empty():
		return result
	var entry: Dictionary = barricades.get(id, {})
	if entry.is_empty():
		result.reason = "no_barricade"
		return result
	if not entry.get("reinforced", false):
		result.reason = "not_reinforced"
		return result
	if not _number(entry.health, ENTRY_MIN_INTEGRITY, BARRICADE_MAX_INTEGRITY):
		result.reason = "invalid_integrity"
		return result
	var health: float = float(entry.health)
	result.missing_integrity = BARRICADE_MAX_INTEGRITY - health
	result.projected_integrity = health
	result.next_gain = minf(result.missing_integrity, BARRICADE_REPAIR_POINTS)
	result.batches = ceili(result.missing_integrity / BARRICADE_REPAIR_POINTS)
	var cost: Variant = construction_rules.get("repair")
	result.recipe_known = _cost_valid(cost, false)
	if result.recipe_known:
		result.affordable_batches = result.batches if players.has(identity) else 0
		for kind: String in cost:
			var unit_cost: int = int(cost[kind])
			var required: int = unit_cost * int(result.batches)
			var carried: int = int(players[identity].session.inventory.get(kind, 0)) if players.has(identity) else 0
			result.batch_cost[kind] = unit_cost
			result.total_cost[kind] = required
			if required > carried:
				result.missing_materials[kind] = required - carried
			result.affordable_batches = mini(result.affordable_batches, floori(float(carried) / unit_cost))
		result.projected_integrity = minf(BARRICADE_MAX_INTEGRITY, health + int(result.affordable_batches) * BARRICADE_REPAIR_POINTS)
	if not _actor_ready(identity):
		result.reason = "invalid_actor"
	elif result.batches == 0:
		result.reason = "full_integrity"
	elif not result.recipe_known:
		result.reason = "recipe_pending"
	elif not _valid_entry(identity, id, entry.position):
		result.reason = "too_far"
	elif result.affordable_batches == 0:
		result.reason = "materials_required"
	elif not entry_under_attack.is_valid():
		result.reason = "attack_unknown"
	else:
		var attacked: Variant = entry_under_attack.call(id)
		if not attacked is bool:
			result.reason = "attack_unknown"
		elif attacked:
			result.reason = "under_attack"
		else:
			result.reason = "ready"
			result.can_repair = true
	return result

## Hypothetical sustained attack in simulation seconds, not a live enemy count.
## No repairs, cooldowns or interruptions are assumed during the scenario.
func barricade_resilience_status(identity: String, id: String, normal_attackers: Variant, special_attackers: Variant, duration_seconds: float) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_scenario", "entry_state": "unknown", "damage_per_second": 0.0, "duration_seconds": duration_seconds, "damage": 0.0, "integrity": 0.0, "max_integrity": 0.0, "projected_integrity": 0.0, "time_to_critical_seconds": null, "time_to_breach_seconds": null, "survives": false, "intact_survives": false, "preparation": {}, "recovery": {}}
	if not _whole(normal_attackers, 0.0, 256.0) or not _whole(special_attackers, 0.0, 256.0) or not _number(duration_seconds, 0.0, 3600.0):
		return result
	if layout == null or _building(id).is_empty():
		result.reason = "invalid_building"
		return result
	if not players.has(identity) or ended:
		result.reason = "invalid_actor"
		return result
	result.valid = true
	result.reason = "ready"
	var entry: Dictionary = barricades.get(id, {})
	var closed: bool = entry.get("closed", false)
	var reinforced: bool = entry.get("reinforced", false)
	var maximum: float = _entry_max_integrity(entry)
	var health: float = float(entry.get("health", 0.0))
	var rate: float = float(normal_attackers) * ENTRY_NORMAL_DAMAGE_PER_SECOND + float(special_attackers) * ENTRY_SPECIAL_DAMAGE_PER_SECOND
	var damage: float = rate * duration_seconds
	var critical: float = maximum * CRITICAL_ENTRY_RATIO
	result.entry_state = _entry_defense(id)
	result.damage_per_second = rate
	result.damage = damage
	result.integrity = health
	result.max_integrity = maximum
	if closed:
		result.projected_integrity = maxf(0.0, health - damage)
		if result.projected_integrity < ENTRY_MIN_INTEGRITY:
			result.projected_integrity = 0.0
		result.survives = result.projected_integrity > 0.0
		result.intact_survives = maximum - damage >= ENTRY_MIN_INTEGRITY
		if health <= critical:
			result.time_to_critical_seconds = 0.0
		elif rate > 0.0:
			result.time_to_critical_seconds = (health - critical) / rate
		if rate > 0.0:
			result.time_to_breach_seconds = health / rate
	else:
		# An open entrance offers no obstruction, but its physical door is
		# not damaged by the runtime's closed-entry attack loop.
		result.projected_integrity = health
		result.time_to_critical_seconds = 0.0
		result.time_to_breach_seconds = 0.0
	# Aim to retain at least 30% integrity after the hypothetical attack.
	# The target is capped at 100; unattainable targets remain explicit.
	if closed and reinforced:
		var desired: float = damage + BARRICADE_MAX_INTEGRITY * CRITICAL_ENTRY_RATIO
		var target: float = minf(BARRICADE_MAX_INTEGRITY, desired)
		var batches: int = ceili(maxf(0.0, target - health) / BARRICADE_REPAIR_POINTS)
		var prepared: float = minf(BARRICADE_MAX_INTEGRITY, health + batches * BARRICADE_REPAIR_POINTS)
		result.preparation = {"action": "repair" if batches > 0 else "none", "target_attainable": desired <= BARRICADE_MAX_INTEGRITY, "target_integrity": target, "batches": batches, "projected_integrity": prepared, "after_attack": maxf(0.0, prepared - damage), "materials": _maintenance_reserve(identity, id, "repair", batches)}
	else:
		var quote: Dictionary = barricade_construction_status(identity, id, _entry_position(id))
		var desired: float = damage + BARRICADE_MAX_INTEGRITY * CRITICAL_ENTRY_RATIO
		var target: float = minf(BARRICADE_MAX_INTEGRITY, desired)
		var initial: float = float(quote.projected_integrity)
		var batches: int = ceili(maxf(0.0, target - initial) / BARRICADE_REPAIR_POINTS)
		var prepared: float = minf(BARRICADE_MAX_INTEGRITY, initial + batches * BARRICADE_REPAIR_POINTS)
		result.preparation = {"action": "reinforce", "target_attainable": desired <= BARRICADE_MAX_INTEGRITY, "construction": quote, "target_integrity": target, "batches": batches, "projected_integrity": prepared, "after_attack": maxf(0.0, prepared - damage), "materials": _maintenance_reserve(identity, id, "repair", batches)}
	# Recovery reserve is an independent alternative, based on the current
	# defense taking the attack without preventive repairs.
	if not closed or not result.survives or not reinforced:
		result.recovery = {"action": "reinforce", "batches": 1, "materials": _maintenance_reserve(identity, id, "barricade", 1)}
	else:
		var batches: int = ceili((BARRICADE_MAX_INTEGRITY - float(result.projected_integrity)) / BARRICADE_REPAIR_POINTS)
		result.recovery = {"action": "repair" if batches > 0 else "none", "batches": batches, "materials": _maintenance_reserve(identity, id, "repair", batches)}
	return result

## Stock totals are advisory, not proof that all materials fit one backpack
## or that the survivor can perform the action during a live attack.
func _maintenance_reserve(identity: String, id: String, action: String, batches: int) -> Dictionary:
	var result := {"recipe_known": true, "required": {}, "carried": {}, "stored": {}, "missing": {}}
	if batches == 0:
		return result
	var recipe: Variant = construction_rules.get(action)
	result.recipe_known = _cost_valid(recipe, false)
	if not result.recipe_known:
		return result
	var local_depot: bool = not shelter.is_empty() and shelter.get("building", "") == id
	for kind: String in recipe:
		var required: int = int(recipe[kind]) * batches
		var carried: int = int(players[identity].session.inventory.get(kind, 0))
		var stored: int = int(shelter.stash.get(kind, 0)) if local_depot else 0
		result.required[kind] = required
		result.carried[kind] = carried
		result.stored[kind] = stored
		if carried + stored < required:
			result.missing[kind] = required - carried - stored
	return result

## Stage cooperative repairs: use complete carried recipes first, then
## propose explicit depot withdrawals followed by individual repair actions.
## A recipe is never split between actors; the preview reserves nothing.
func barricade_team_maintenance_status(identities: Array, id: String) -> Dictionary:
	var result := {"valid": false, "reason": "invalid_team", "members": {}, "steps": [], "batch_cost": {}, "required_batches": 0, "carried_batches": 0, "planned_batches": 0, "remaining_batches": 0, "depot_load": {}, "projected_integrity": 0.0, "can_restore": false}
	if identities.is_empty() or identities.size() > MAX_PLAYERS:
		return result
	var seen: Dictionary = {}
	for identity: Variant in identities:
		if not identity is String or identity.is_empty() or seen.has(identity) or not players.has(identity):
			return result
		seen[identity] = true
	if layout == null or _building(id).is_empty():
		result.reason = "invalid_building"
		return result
	var entry: Dictionary = barricades.get(id, {})
	if entry.is_empty() or not entry.get("reinforced", false):
		result.reason = "reinforcement_required"
		return result
	if not _number(entry.health, ENTRY_MIN_INTEGRITY, BARRICADE_MAX_INTEGRITY):
		result.reason = "invalid_integrity"
		return result
	result.valid = true
	var health: float = float(entry.health)
	var batches: int = ceili((BARRICADE_MAX_INTEGRITY - health) / BARRICADE_REPAIR_POINTS)
	result.required_batches = batches
	result.remaining_batches = batches
	result.projected_integrity = health
	if batches == 0:
		result.reason = "full_integrity"
		result.can_restore = true
		return result
	var recipe: Variant = construction_rules.get("repair")
	if not _cost_valid(recipe, false):
		result.reason = "recipe_pending"
		return result
	var batch_size := 0
	for kind: String in recipe:
		result.batch_cost[kind] = int(recipe[kind])
		batch_size += int(recipe[kind])
	var ids: Array = identities.duplicate()
	ids.sort()
	var working: Dictionary = {}
	var local_depot: bool = not shelter.is_empty() and shelter.get("building", "") == id
	for identity: String in ids:
		var record: Dictionary = players[identity]
		var reason := "ready"
		if not _actor_ready(identity):
			reason = "invalid_actor"
		elif not _valid_entry(identity, id, entry.position):
			reason = "too_far"
		var access: bool = reason == "ready" and local_depot and record.session.in_shelter and _shelter_contains(record.position)
		result.members[identity] = {"reason": reason, "depot_access": access, "batches": 0}
		if reason == "ready":
			working[identity] = {"inventory": record.session.inventory.duplicate(true), "free": maxi(0, record.session.capacity - record.session.bag_count())}
	if working.is_empty():
		result.reason = "no_ready_members"
		return result
	if not entry_under_attack.is_valid():
		result.reason = "attack_unknown"
		return result
	var attacked: Variant = entry_under_attack.call(id)
	if not attacked is bool or attacked:
		result.reason = "under_attack" if attacked is bool else "attack_unknown"
		return result
	var stock: Dictionary = shelter.stash.duplicate(true) if local_depot else {}
	# A second phase may load materials only at the same active base and only
	# after the earlier carried batches have freed backpack slots.
	for allow_depot: bool in [false, true]:
		for identity: String in ids:
			if not working.has(identity):
				continue
			if allow_depot and not result.members[identity].depot_access:
				continue
			var state: Dictionary = working[identity]
			while result.planned_batches < batches:
				var load_items: Dictionary = {}
				var load_count := 0
				var possible := true
				for kind: String in recipe:
					var missing: int = maxi(0, int(recipe[kind]) - int(state.inventory[kind]))
					if missing > 0:
						if not allow_depot or missing > int(stock.get(kind, 0)):
							possible = false
							break
						load_items[kind] = missing
						load_count += missing
				if not possible or load_count > int(state.free):
					break
				for kind: String in load_items:
					stock[kind] -= load_items[kind]
					state.inventory[kind] += load_items[kind]
					result.depot_load[kind] = int(result.depot_load.get(kind, 0)) + int(load_items[kind])
				for kind: String in recipe:
					state.inventory[kind] -= int(recipe[kind])
				state.free += batch_size - load_count
				var gain: float = minf(BARRICADE_REPAIR_POINTS, BARRICADE_MAX_INTEGRITY - result.projected_integrity)
				result.projected_integrity += gain
				result.steps.append({"identity": identity, "withdraw": load_items, "gain": gain})
				result.members[identity].batches += 1
				result.planned_batches += 1
				if not allow_depot:
					result.carried_batches += 1
	result.remaining_batches = batches - int(result.planned_batches)
	result.can_restore = result.remaining_batches == 0
	result.reason = "ready" if result.can_restore else "partial" if result.planned_batches > 0 else "materials_required"
	return result

func repair_barricade(identity: String, id: String) -> bool:
	return repair_barricade_result(identity, id).ok

## Execute once. The notice describes this action, not the cost of all remaining batches.
func repair_barricade_result(identity: String, id: String) -> Dictionary:
	var status: Dictionary = barricade_maintenance_status(identity, id)
	var result := {"ok": status.can_repair, "reason": status.reason, "notice": ""}
	if not status.can_repair:
		match status.reason:
			"full_integrity":
				result.notice = "Barricada com vida máxima."
			"materials_required":
				const Labels = preload("res://dados/interface/textos_hud_campanha.gd")
				var missing: PackedStringArray = []
				for kind: String in status.batch_cost:
					var deficit := int(status.batch_cost[kind]) - int(players[identity].session.inventory.get(kind, 0))
					if deficit > 0:
						missing.append("%s ×%d" % [Labels.ITEM_NAMES.get(kind, kind), deficit])
				result.notice = "Falta para reparar: %s." % ", ".join(missing)
		return result
	_pay(identity, "repair")
	barricades[id].health = minf(BARRICADE_MAX_INTEGRITY, barricades[id].health + BARRICADE_REPAIR_POINTS)
	return result

func damage_barricade(id: String, amount: float) -> void:
	if not ended and barricades.has(id) and barricades[id].closed and is_finite(amount) and amount > 0.0:
		barricades[id].health = maxf(0.0, barricades[id].health - amount)
		# Do not leave a residual obstruction below the checkpoint's minimum.
		if barricades[id].health < ENTRY_MIN_INTEGRITY:
			barricades.erase(id)
			_invalidate_building_inspections(id)
			for identity: String in players:
				var record: Dictionary = players[identity]
				if record.sleeping and (record.get("contingency_sleep", "") == id or (shelter.get("building", "") == id and _shelter_contains(record.position))):
					stop_sleep(identity)

func _near(a: Vector3, b: Vector3, reach: float = 2.5) -> bool:
	return absf(a.y - b.y) <= 1.0 and Vector2(a.x, a.z).distance_to(Vector2(b.x, b.z)) <= reach

func _active(identity: String) -> bool:
	return not ended and players.has(identity) and players[identity].status == "active" and not players[identity].session.permadead

func set_minimap_orientation(identity: String, rotates: Variant) -> void:
	if not players.has(identity):
		return
	var record: Dictionary = players[identity]
	if record.get("connected", true) and record.status == "active" and rotates is bool:
		record.map.minimap_rotates = rotates

## Map annotations are allowed while consulting the map or paused in skills.
func update_waypoints(identity: String, points: Variant, active: Variant) -> void:
	if not players.has(identity):
		return
	var record: Dictionary = players[identity]
	if not record.get("connected", true) or record.status != "active" or not record.session.has_map():
		return
	if not points is Array or points.size() > maxi(10, record.map.waypoints.size()) or not _whole(active, -1, points.size() - 1):
		return
	var targets: Array[Vector2] = []
	for point in points:
		if not point is Vector2 or not point.is_finite() or not layout.bounds.has_point(point):
			return
		targets.append(point)
	record.map.waypoints = targets
	record.map.active_destination = int(active)

func authorize_voice(identity: String, via_radio: bool, duration: float) -> bool:
	if not players.has(identity) or players[identity].status != "active":
		return false
	return not via_radio or players[identity].session.transmit_radio(duration)

func can_hear_voice(listener: String, speaker: String, via_radio: bool) -> bool:
	if not players.has(listener) or not players.has(speaker):
		return false
	if via_radio:
		return players[listener].session.radio_ready()
	return players[listener].position.distance_to(players[speaker].position) <= PROXIMITY_VOICE_REACH

func _observe_box(identity: String, id: String) -> void:
	# Only the actor's own completed interaction records loot knowledge.
	# Nearby allies discover POIs independently, never this mutable loot ledger.
	var record: Dictionary = players[identity]
	if record.session.has_map():
		record.map.observe_container(id, record.loot[id].remaining.is_empty(), elapsed_minutes)

## Personal timers keep the existing campaign interval/cycle cadence, but never
## inherit anybody else's depleted stock. Each record owns its nested counts.
func _new_personal_loot() -> Dictionary:
	var result: Dictionary = {}
	for id: String in layout.containers:
		var definition: Dictionary = layout.containers[id]
		var cycle: int = int(floorf(elapsed_minutes / float(definition.interval)))
		result[id] = {"remaining": layout.refill_contents(id, cycle), "cycle": cycle,
			"next_refill": float(definition.interval) * (cycle + 1)}
	return result

## Detached presentation snapshots. Never infer local stock from the legacy
## shared containers ledger, and never expose another survivor's private state.
func container_for(identity: String, id: String) -> Dictionary:
	if not players.has(identity) or not players[identity].loot.has(id):
		return {}
	var result: Dictionary = layout.containers[id].duplicate(true)
	result.merge(players[identity].loot[id].duplicate(true), true)
	result["open"] = result.remaining.is_empty()
	return result

func get_personal_container(identity: String, id: String) -> Dictionary:
	return container_for(identity, id)

func containers_for(identity: String) -> Dictionary:
	var result: Dictionary = {}
	if players.has(identity):
		for id: String in players[identity].loot:
			result[id] = container_for(identity, id)
	return result

func _refill() -> void:
	for id in containers:
		var box: Dictionary = containers[id]
		if elapsed_minutes >= box.next_refill:
			var cycles: int = int(floorf((elapsed_minutes - box.next_refill) / float(box.interval))) + 1
			box.cycle += cycles
			box.remaining = layout.refill_contents(id, int(box.cycle)) if layout.has_method("refill_contents") else box.contents.duplicate(true)
			box.next_refill += cycles * float(box.interval)
	# Legacy global stock still advances for old host consumers, but its timer
	# cannot broadcast or reset any individual's private knowledge or inventory.
	for record: Dictionary in players.values():
		for id: String in record.loot:
			var box: Dictionary = record.loot[id]
			var interval: float = float(layout.containers[id].interval)
			if elapsed_minutes >= box.next_refill:
				var cycles: int = int(floorf((elapsed_minutes - box.next_refill) / interval)) + 1
				box.cycle += cycles
				box.remaining = layout.refill_contents(id, int(box.cycle))
				box.next_refill += cycles * interval
				record.map.container_refilled(id)

func loot(identity: String, container_id: String) -> Dictionary:
	var result: Dictionary = {"taken": {}, "remaining": {}}
	if not players.has(identity) or not players[identity].loot.has(container_id):
		return result
	var box: Dictionary = players[identity].loot[container_id]
	result.remaining = box.remaining.duplicate(true)
	if not _active(identity) or not players[identity].connected or not _near(players[identity].position, layout.containers[container_id].position):
		return result
	var session = players[identity].session
	var priority: Array[String] = session.first_map_loot_priority(box.remaining)
	var loot_order: Array = priority + box.remaining.keys()
	for index: int in loot_order.size():
		var kind: String = loot_order[index]
		var available: int = int(box.remaining.get(kind, 0))
		var count: int = session.add_item(kind, 1 if index < priority.size() else available)
		if count > 0:
			result.taken[kind] = int(result.taken.get(kind, 0)) + count
			box.remaining[kind] -= count
			if box.remaining[kind] == 0:
				box.remaining.erase(kind)
	if not result.taken.is_empty():
		session.award_xp("discovery", 1)
	_observe_box(identity, container_id)
	result.remaining = box.remaining.duplicate(true)
	return result

func active_count() -> int:
	var count := 0
	for record in players.values():
		if record.status == "active" and not record.session.permadead:
			count += 1
	return count

const SAVE_VERSION := 6
const MAP_MATERIALS: Array[String] = ["paper", "pencil", "pen", "map"]
const MAX_INTEGER := 9007199254740991.0

func _pack(value: Variant) -> Variant:
	if value is Vector3:
		return {"$v3": [value.x, value.y, value.z]}
	if value is Vector2:
		return {"$v2": [value.x, value.y]}
	if value is Rect2:
		return {"$rect": [value.position.x, value.position.y, value.size.x, value.size.y]}
	if value is Dictionary:
		var result: Dictionary = {}
		for key in value:
			result[key] = _pack(value[key])
		return result
	if value is Array:
		var result: Array = []
		for item in value:
			result.append(_pack(item))
		return result
	return value

func _unpack(value: Variant) -> Variant:
	if value is Dictionary:
		if value.size() == 1 and value.has("$v3"):
			return Vector3(value["$v3"][0], value["$v3"][1], value["$v3"][2])
		if value.size() == 1 and value.has("$v2"):
			return Vector2(value["$v2"][0], value["$v2"][1])
		var result: Dictionary = {}
		for key in value:
			result[key] = _unpack(value[key])
		return result
	if value is Array:
		var result: Array = []
		for item in value:
			result.append(_unpack(item))
		return result
	return value

func _vector(position: Vector3) -> Array:
	return [position.x, position.y, position.z]

func to_dict() -> Dictionary:
	_sync_shelter()
	var records: Dictionary = {}
	for identity in players:
		var record: Dictionary = players[identity]
		records[identity] = {"session": record.session.to_dict(), "map": record.map.to_dict(), "loot": record.loot.duplicate(true), "position": _vector(record.position), "connected": record.connected, "status": record.status, "return_index": record.return_index, "down_remaining": record.down_remaining, "sleeping": record.sleeping, "sleep_target": record.sleep_target, "revive_target": record.revive_target, "revive_progress": record.revive_progress, "carried_by": record.carried_by, "input": _pack(record.input)}
		# Keep v6's strict schema. Explicitly guarded sleep must be reauthorized
		# against live callbacks after load; ordinary camping remains resumable.
		if not str(record.get("contingency_sleep", "")).is_empty():
			records[identity].sleeping = false
			records[identity].sleep_target = 0.0
		records[identity].inspected_rooms = record.inspected_rooms.duplicate(true)
	var boxes: Dictionary = {}
	for id in containers:
		var box: Dictionary = containers[id]
		boxes[id] = {"remaining": box.remaining.duplicate(true), "next_refill": box.next_refill, "cycle": box.get("cycle", 0)}
	var base: Dictionary = {}
	if not shelter.is_empty():
		base = {"position": _vector(shelter.position), "stash": shelter.stash.duplicate(true), "storage_level": shelter.storage_level, "building": shelter.get("building", ""), "legacy": shelter.get("legacy", false)}
	var placed: Dictionary = {}
	for id: String in beds:
		placed[id] = {"position": _vector(beds[id].position), "owner": beds[id].owner}
	var entries: Dictionary = {}
	for id in barricades:
		var entry: Dictionary = barricades[id]
		entries[id] = {"position": _vector(entry.position), "health": entry.health, "closed": entry.closed, "reinforced": entry.get("reinforced", true)}
	var dropped: Dictionary = {}
	for id in bags:
		var bag: Dictionary = bags[id]
		dropped[id] = {"position": _vector(bag.position), "contents": bag.contents.duplicate(true), "weapons": bag.weapons.duplicate(true), "expires": bag.expires}
	return {"model": "campaign_state", "version": SAVE_VERSION, "seed": layout.seed_value if layout != null else 0, "layout": _pack(layout.to_dict()) if layout != null else {}, "minute": minute, "elapsed_minutes": elapsed_minutes, "ended": ended, "next_bag_id": next_bag_id, "players": records, "containers": boxes, "shelter": base, "barricades": entries, "bags": dropped, "construction_rules": construction_rules.duplicate(true), "beds": placed, "site_storage_levels": site_storage_levels.duplicate(true)}

func _number(value: Variant, low: float = 0.0, high: float = MAX_INTEGER) -> bool:
	return (value is int or value is float) and is_finite(float(value)) and float(value) >= low and float(value) <= high

func _whole(value: Variant, low: float = 0.0, high: float = MAX_INTEGER) -> bool:
	return _number(value, low, high) and floorf(float(value)) == float(value)

func _keys(value: Variant, names: Array) -> bool:
	if not value is Dictionary or value.size() != names.size():
		return false
	for name in names:
		if not value.has(name):
			return false
	return true

func _array_numbers(value: Variant, count: int) -> bool:
	if not value is Array or value.size() != count:
		return false
	for number in value:
		if not _number(number, -1000000000.0, 1000000000.0):
			return false
	return true

func _position(value: Variant) -> bool:
	return _array_numbers(value, 3) and layout.bounds.has_point(Vector2(value[0], value[2])) and absf(float(value[1])) <= 1000.0

func _v3(value: Array) -> Vector3:
	return Vector3(float(value[0]), float(value[1]), float(value[2]))

func _equivalent(a: Variant, b: Variant) -> bool:
	if (a is int or a is float) and (b is int or b is float):
		return is_finite(float(a)) and is_finite(float(b)) and absf(float(a) - float(b)) <= 0.00000001
	if a is Dictionary and b is Dictionary:
		if a.size() != b.size():
			return false
		for key in a:
			if not b.has(key) or not _equivalent(a[key], b[key]):
				return false
		return true
	if a is Array and b is Array:
		if a.size() != b.size():
			return false
		for i in range(a.size()):
			if not _equivalent(a[i], b[i]):
				return false
		return true
	return typeof(a) == typeof(b) and a == b

func _input_valid(value: Variant, depth: int = 0) -> bool:
	if depth > 8:
		return false
	if value is Dictionary:
		if value.size() > 32:
			return false
		if value.has("$v3"):
			return value.size() == 1 and _array_numbers(value["$v3"], 3)
		if value.has("$v2"):
			return value.size() == 1 and _array_numbers(value["$v2"], 2)
		for key in value:
			if not key is String or key.length() > 128 or not _input_valid(value[key], depth + 1):
				return false
		return true
	if value is Array:
		if value.size() > 32:
			return false
		for item in value:
			if not _input_valid(item, depth + 1):
				return false
		return true
	return value == null or value is bool or (value is String and value.length() <= 256) or _number(value, -1000000000.0, 1000000000.0)

func _counts(value: Variant, limit: int, template: Dictionary = {}) -> bool:
	if not value is Dictionary:
		return false
	var total: int = 0
	var model = load("res://codigo/sistema/full_session.gd")
	for kind in value:
		if not kind is String or not model.KINDS.has(kind) or not _whole(value[kind], 1.0, float(limit)):
			return false
		if not template.is_empty() and int(value[kind]) > int(template.get(kind, 0)):
			return false
		total += int(value[kind])
	return total <= limit

## The old layout differs ONLY by the four physical-map material counts.
## Validate its complete historical geometry/loot before replacing the detached
## layout snapshot; never strip arbitrary incoming fields to make them match.
func _migrate(data: Dictionary) -> Dictionary:
	var result: Dictionary = data.duplicate(true)
	if result.get("model") != "campaign_state" or not _whole(result.get("version"), 2.0, float(SAVE_VERSION)):
		return {}
	if float(result.version) == float(SAVE_VERSION):
		return result
	if float(result.version) == 5.0:
		return _migrate_building_shelter(result)
	if float(result.version) == 4.0:
		return _migrate_building_shelter(_migrate_personal_loot(result))
	if not _whole(result.get("seed"), -MAX_INTEGER, MAX_INTEGER) or float(result.seed) == 0.0:
		return {}
	var regenerated = load("res://codigo/mundo/world_layout.gd").new()
	var generation: Variant = result.get("layout", {}).get("generation_version", 1) if result.get("layout") is Dictionary else null
	if not _whole(generation, 1.0, float(GENERATION_VERSION)):
		return {}
	regenerated.generate(int(result.seed), int(generation))
	var canonical_layout: Dictionary = _pack(regenerated.to_dict())
	var legacy_layout: Dictionary = canonical_layout.duplicate(true)
	for box in legacy_layout.containers.values():
		for kind in MAP_MATERIALS:
			box.contents.erase(kind)
	if not _equivalent(legacy_layout, result.get("layout")):
		return {}
	# Existing depleted/partial stock and sparse dropped bags stay untouched.
	# New materials can enter these containers only on a future real refill.
	for field in ["containers", "bags"]:
		if result.get(field) is Dictionary:
			for entry in result[field].values():
				if entry is Dictionary:
					var counts: Variant = entry.get("remaining" if field == "containers" else "contents")
					if counts is Dictionary:
						for kind in MAP_MATERIALS:
							if counts.has(kind):
								return {}
	if result.get("shelter") is Dictionary and not result.shelter.is_empty():
		var stash: Variant = result.shelter.get("stash")
		var kinds: Array[String] = load("res://codigo/sistema/full_session.gd").KINDS.duplicate()
		kinds.erase("bed")
		if not stash is Dictionary or stash.size() != kinds.size() - MAP_MATERIALS.size():
			return {}
		for kind in kinds:
			if not MAP_MATERIALS.has(kind) and not stash.has(kind):
				return {}
		for kind in MAP_MATERIALS:
			stash[kind] = 0
	if float(result.version) == 2.0:
		var sequence := 1
		if result.get("bags") is Dictionary:
			for id in result.bags:
				if id is String and id.begins_with("bag-") and id.trim_prefix("bag-").is_valid_int():
					sequence = maxi(sequence, int(id.trim_prefix("bag-")) + 1)
				if result.bags[id] is Dictionary and not result.bags[id].has("weapons"):
					result.bags[id].weapons = {"melee": {}, "firearm": {}}
		result.next_bag_id = result.get("next_bag_id", sequence)
	# These fields were optional in the first v3 authority integration too.
	if result.get("players") is Dictionary:
		for record in result.players.values():
			if record is Dictionary and not record.has("input"):
				record.input = {}
	if result.get("barricades") is Dictionary:
		for entry in result.barricades.values():
			if entry is Dictionary and not entry.has("reinforced"):
				entry.reinforced = true
	result.version = 4
	result.layout = canonical_layout
	return _migrate_building_shelter(_migrate_personal_loot(result))

## Historical shared stock becomes an independent exact copy for every existing
## survivor. Do not refill, grant new materials, or rewrite the source checkpoint.
func _migrate_personal_loot(data: Dictionary) -> Dictionary:
	if not data.get("players") is Dictionary or not data.get("containers") is Dictionary:
		return {}
	for record: Variant in data.players.values():
		if not _keys(record, ["session", "map", "position", "connected", "status", "return_index", "down_remaining", "sleeping", "sleep_target", "revive_target", "revive_progress", "carried_by", "input"]):
			return {}
		record["loot"] = data.containers.duplicate(true)
	data.version = 5
	return data

## V5 and earlier had no bed keys anywhere. Validate the historical key sets
## before appending only the new fields; malformed old data must not be healed.
func _migrate_building_shelter(data: Dictionary) -> Dictionary:
	if not _keys(data, ["model", "version", "seed", "layout", "minute", "elapsed_minutes", "ended", "next_bag_id", "players", "containers", "shelter", "barricades", "bags"]) or not data.players is Dictionary or not data.shelter is Dictionary:
		return {}
	var old_kinds: Array[String] = load("res://codigo/sistema/full_session.gd").KINDS.duplicate()
	old_kinds.erase("bed")
	for record: Variant in data.players.values():
		if not _keys(record, ["session", "map", "loot", "position", "connected", "status", "return_index", "down_remaining", "sleeping", "sleep_target", "revive_target", "revive_progress", "carried_by", "input"]):
			return {}
		if not record.loot is Dictionary:
			return {}
		if not record.session is Dictionary:
			return {}
		if record.session.get("model") == "full_session" and not _whole(record.session.get("version"), 3.0, 4.0):
			return {}
		for box: Variant in record.loot.values():
			if not box is Dictionary or not box.get("remaining") is Dictionary or box.remaining.has("bed"):
				return {}
		record.inspected_rooms = {}
	if not data.shelter.is_empty():
		if not _keys(data.shelter, ["position", "stash", "storage_level"]) or not _keys(data.shelter.stash, old_kinds):
			return {}
		data.shelter.stash.bed = 0
		data.shelter.building = ""
		data.shelter.legacy = true
	for field: String in ["containers", "bags"]:
		if not data.get(field) is Dictionary:
			return {}
		for entry: Variant in data[field].values():
			var counts: Variant = entry.get("remaining" if field == "containers" else "contents") if entry is Dictionary else null
			if not counts is Dictionary or counts.has("bed"):
				return {}
	data.construction_rules = CONSTRUCTION_COSTS.duplicate(true)
	data.beds = {}
	data.site_storage_levels = {}
	data.version = SAVE_VERSION
	return data

func _restore(data: Dictionary) -> Error:
	if not _keys(data, ["model", "version", "seed", "layout", "minute", "elapsed_minutes", "ended", "next_bag_id", "players", "containers", "shelter", "barricades", "bags", "construction_rules", "beds", "site_storage_levels"]):
		return ERR_INVALID_DATA
	if data.model != "campaign_state" or not _whole(data.version, float(SAVE_VERSION), float(SAVE_VERSION)) or not _whole(data.seed, -MAX_INTEGER, MAX_INTEGER) or float(data.seed) == 0.0:
		return ERR_INVALID_DATA
	if not _number(data.minute, 0.0, 1439.999999999) or not _number(data.elapsed_minutes) or not data.ended is bool or not _whole(data.next_bag_id, 1.0):
		return ERR_INVALID_DATA
	if not data.players is Dictionary or data.players.size() > MAX_PLAYERS or not data.containers is Dictionary or not data.shelter is Dictionary or not data.barricades is Dictionary or not data.bags is Dictionary:
		return ERR_INVALID_DATA
	if not data.layout is Dictionary or not _whole(data.layout.get("generation_version", 1), 1.0, float(GENERATION_VERSION)):
		return ERR_INVALID_DATA
	setup(int(data.seed), int(data.layout.get("generation_version", 1)))
	if not _keys(data.construction_rules, ["bed", "barricade", "repair"]) or not data.beds is Dictionary or not data.site_storage_levels is Dictionary:
		return ERR_INVALID_DATA
	for cost: Variant in data.construction_rules.values():
		if not _cost_valid(cost):
			return ERR_INVALID_DATA
	construction_rules = data.construction_rules.duplicate(true)
	# Earlier v6 checkpoints stored empty placeholders for these two recipes.
	for action: String in ["bed", "repair"]:
		if construction_rules[action].is_empty():
			construction_rules[action] = CONSTRUCTION_COSTS[action].duplicate()
	for cost: Dictionary in construction_rules.values():
		for kind: String in cost:
			cost[kind] = int(cost[kind])
	for id: Variant in data.site_storage_levels:
		if not id is String or _building(id).is_empty() or not _whole(data.site_storage_levels[id], 0.0, 3.0):
			return ERR_INVALID_DATA
		site_storage_levels[id] = int(data.site_storage_levels[id])
	for id: Variant in data.beds:
		var raw: Variant = data.beds[id]
		if not id is String or not _keys(raw, ["position", "owner"]) or not _position(raw.position) or not raw.owner is String or not data.players.has(raw.owner) or not _bed_fits(_v3(raw.position), _building(id)):
			return ERR_INVALID_DATA
		beds[id] = {"position": _v3(raw.position), "owner": raw.owner}
	if not _equivalent(_pack(layout.to_dict()), data.layout):
		return ERR_INVALID_DATA
	minute = float(data.minute)
	elapsed_minutes = float(data.elapsed_minutes)
	ended = data.ended
	next_bag_id = int(data.next_bag_id)
	if not data.shelter.is_empty():
		if not _keys(data.shelter, ["position", "stash", "storage_level", "building", "legacy"]) or not _position(data.shelter.position) or not _whole(data.shelter.storage_level, 0.0, 3.0) or not data.shelter.building is String or not data.shelter.legacy is bool:
			return ERR_INVALID_DATA
		var point: Vector3 = _v3(data.shelter.position)
		if data.shelter.legacy:
			if not data.shelter.building.is_empty() or not layout.valid_base(Vector2(point.x, point.z)) or absf(point.y - layout.height_at(Vector2(point.x, point.z))) > 1.0:
				return ERR_INVALID_DATA
		elif not beds.has(data.shelter.building) or point.distance_to(beds[data.shelter.building].position) > 0.0001 or int(data.shelter.storage_level) < int(site_storage_levels.get(data.shelter.building, 0)):
			return ERR_INVALID_DATA
		var stash_validator = load("res://codigo/sistema/full_session.gd").new()
		if not stash_validator._valid_counts(data.shelter.stash, stash_validator.STORAGE_CAPACITIES[int(data.shelter.storage_level)]):
			return ERR_INVALID_DATA
		shelter = {"position": point, "stash": data.shelter.stash.duplicate(true), "storage_level": int(data.shelter.storage_level), "building": data.shelter.building, "legacy": data.shelter.legacy}
	var indices: Dictionary = {}
	for identity in data.players:
		var raw: Variant = data.players[identity]
		if not identity is String or identity.is_empty() or identity.length() > 128 or not _keys(raw, ["session", "map", "loot", "position", "connected", "status", "return_index", "down_remaining", "sleeping", "sleep_target", "revive_target", "revive_progress", "carried_by", "input", "inspected_rooms"]):
			return ERR_INVALID_DATA
		if not _inspections_valid(raw.inspected_rooms):
			return ERR_INVALID_DATA
		if not _personal_loot_valid(raw.loot):
			return ERR_INVALID_DATA
		if not raw.session is Dictionary or not raw.map is Dictionary or not _position(raw.position) or not raw.connected is bool or not raw.sleeping is bool or not raw.status is String or raw.status not in ["active", "downed", "waiting", "dead"]:
			return ERR_INVALID_DATA
		if not _whole(raw.return_index, 0.0, float(layout.returns.size() - 1)) or indices.has(int(raw.return_index)) or not _number(raw.down_remaining, 0.0, 15.0) or not _number(raw.sleep_target) or not _number(raw.revive_progress, 0.0, 2.999999999):
			return ERR_INVALID_DATA
		if not raw.revive_target is String or not raw.carried_by is String or not raw.input is Dictionary or not _input_valid(raw.input):
			return ERR_INVALID_DATA
		var session = load("res://codigo/sistema/full_session.gd").new()
		var map = load("res://codigo/mundo/campaign_map.gd").new()
		map.configure(layout)
		if session.apply_dict(raw.session) != OK or map.apply_dict(raw.map) != OK:
			return ERR_INVALID_DATA
		# Historical map visits already paid exploration XP. Seed only private
		# receipts on detached loaded objects, never mutate the source document.
		if float(raw.session.version) < 4.0:
			for cell: String in map.visited:
				session.exploration_rewards["cell:" + cell] = true
			for poi: String in map.discovered:
				session.exploration_rewards["poi:" + poi] = true
		if not is_equal_approx(session.minute, minute) or not is_equal_approx(session.elapsed_minutes, elapsed_minutes):
			return ERR_INVALID_DATA
		if (raw.status == "dead") != session.permadead or (raw.status == "active" and session.health <= 0.0) or (raw.status != "active" and session.health != 0.0):
			return ERR_INVALID_DATA
		if (raw.status == "downed") != (float(raw.down_remaining) > 0.0):
			return ERR_INVALID_DATA
		if raw.sleeping and (raw.status != "active" or float(raw.sleep_target) <= elapsed_minutes or float(raw.sleep_target) > elapsed_minutes + 1440.000001):
			return ERR_INVALID_DATA
		if not raw.sleeping and float(raw.sleep_target) != 0.0:
			return ERR_INVALID_DATA
		if raw.revive_target.is_empty() and float(raw.revive_progress) != 0.0:
			return ERR_INVALID_DATA
		if session.shelter_built != not shelter.is_empty() or (shelter.is_empty() and session.in_shelter):
			return ERR_INVALID_DATA
		if not shelter.is_empty() and (session.storage_level != shelter.storage_level or not _equivalent(session.stash, shelter.stash)):
			return ERR_INVALID_DATA
		if session.in_shelter and (raw.status != "active" or not _shelter_contains(_v3(raw.position))):
			return ERR_INVALID_DATA
		var record: Dictionary = raw.duplicate(true)
		record.session = session
		record.map = map
		record.position = _v3(raw.position)
		record.return_index = int(raw.return_index)
		record.input = _unpack(raw.input)
		for box: Dictionary in record.loot.values():
			box.cycle = int(box.cycle)
			box.next_refill = float(box.next_refill)
			for kind: String in box.remaining:
				box.remaining[kind] = int(box.remaining[kind])
		players[identity] = record
		indices[record.return_index] = true
	if players.is_empty() and not shelter.is_empty():
		return ERR_INVALID_DATA
	var carriers: Dictionary = {}
	for identity in players:
		var record: Dictionary = players[identity]
		if not record.revive_target.is_empty() and not _can_revive_loaded(identity, record.revive_target):
			return ERR_INVALID_DATA
		if not record.carried_by.is_empty():
			var helper: String = record.carried_by
			if helper == identity or not players.has(helper) or carriers.has(helper) or players[helper].status != "active" or not players[helper].carried_by.is_empty() or not _near(record.position, players[helper].position) or record.sleeping or (record.status != "downed" and (record.status != "active" or record.session.infection < 80.0)):
				return ERR_INVALID_DATA
			carriers[helper] = identity
	if data.containers.size() != containers.size():
		return ERR_INVALID_DATA
	for id in data.containers:
		var raw: Variant = data.containers[id]
		if not containers.has(id) or not _keys(raw, ["remaining", "next_refill", "cycle"]) or not _whole(raw.cycle) or not _number(raw.next_refill, elapsed_minutes, MAX_INTEGER) or float(raw.next_refill) <= elapsed_minutes:
			return ERR_INVALID_DATA
		var box: Dictionary = containers[id]
		var expected: Dictionary = layout.refill_contents(id, int(raw.cycle)) if layout.has_method("refill_contents") else box.contents
		if not _counts(raw.remaining, 96, expected) or not is_equal_approx(float(raw.next_refill), float(box.interval) * (float(raw.cycle) + 1.0)):
			return ERR_INVALID_DATA
		box.remaining = raw.remaining.duplicate(true)
		for kind in box.remaining:
			box.remaining[kind] = int(box.remaining[kind])
		box.next_refill = float(raw.next_refill)
		box.cycle = int(raw.cycle)
	for id in data.barricades:
		var raw: Variant = data.barricades[id]
		if not id is String or not _keys(raw, ["position", "health", "closed", "reinforced"]) or not _position(raw.position) or not raw.closed is bool or not raw.reinforced is bool or not _number(raw.health, ENTRY_MIN_INTEGRITY, BARRICADE_MAX_INTEGRITY if raw.reinforced else DOOR_MAX_INTEGRITY):
			return ERR_INVALID_DATA
		var entry: Variant = _entry_position(id)
		if not entry is Vector3 or entry.distance_to(_v3(raw.position)) > 0.25 or (raw.reinforced and not raw.closed):
			return ERR_INVALID_DATA
		barricades[id] = {"position": _v3(raw.position), "health": float(raw.health), "closed": raw.closed, "reinforced": raw.reinforced}
	var validator = load("res://codigo/sistema/full_session.gd").new()
	for id in data.bags:
		var raw: Variant = data.bags[id]
		if not id is String or not id.begins_with("bag-") or not id.trim_prefix("bag-").is_valid_int() or not _whole(int(id.trim_prefix("bag-")), 1.0, next_bag_id - 1.0) or not _keys(raw, ["position", "contents", "weapons", "expires"]):
			return ERR_INVALID_DATA
		if not _position(raw.position) or not _counts(raw.contents, 12) or not validator._valid_weapons(raw.weapons, int(MAX_INTEGER)) or not _number(raw.expires, elapsed_minutes, elapsed_minutes + 720.000001) or float(raw.expires) <= elapsed_minutes:
			return ERR_INVALID_DATA
		var contents: Dictionary = raw.contents.duplicate(true)
		for kind in contents:
			contents[kind] = int(contents[kind])
		bags[id] = {"position": _v3(raw.position), "contents": contents, "weapons": raw.weapons.duplicate(true), "expires": float(raw.expires)}
	var recoverable := false
	for record in players.values():
		recoverable = recoverable or record.status in ["active", "downed"]
	if ended and recoverable or not ended and not players.is_empty() and not recoverable:
		return ERR_INVALID_DATA
	if not shelter.is_empty():
		for kind in shelter.stash:
			shelter.stash[kind] = int(shelter.stash[kind])
	_sync_shelter()
	return OK

func _inspections_valid(value: Variant) -> bool:
	if not value is Dictionary:
		return false
	var valid: Dictionary = {}
	for building: Dictionary in layout.buildings:
		for room: Dictionary in building.rooms:
			valid[_room_key(str(building.id), room)] = true
	for key: Variant in value:
		if not key is String or not valid.has(key) or not value[key] is bool or not value[key]:
			return false
	return true

## Snapshot receivers validate against the incoming authority clock before
## committing it. Supplying a clock never mutates this campaign's live clock.
func validate_personal_loot(value: Variant, at_minutes: float = -1.0) -> bool:
	var clock: float = elapsed_minutes if at_minutes == -1.0 else at_minutes
	return layout != null and _number(clock) and _personal_loot_valid(value, clock, true)

func apply_personal_loot(identity: String, value: Variant, at_minutes: float = -1.0) -> Error:
	if not players.has(identity):
		return ERR_INVALID_PARAMETER
	if not validate_personal_loot(value, at_minutes):
		return ERR_INVALID_DATA
	var detached: Dictionary = value.duplicate(true)
	for box: Dictionary in detached.values():
		box.cycle = int(box.cycle)
		box.next_refill = float(box.next_refill)
		for kind: String in box.remaining:
			box.remaining[kind] = int(box.remaining[kind])
	# Network projections contain only nearby containers. Validate every incoming
	# record before merging; absent distant entries and other owners stay intact.
	players[identity].loot.merge(detached, true)
	return OK

func _personal_loot_valid(value: Variant, at_minutes: float = -1.0, subset: bool = false) -> bool:
	var clock: float = elapsed_minutes if at_minutes == -1.0 else at_minutes
	if not value is Dictionary or value.size() > layout.containers.size() or (not subset and value.size() != layout.containers.size()):
		return false
	for id: Variant in value:
		var raw: Variant = value[id]
		if not id is String or not layout.containers.has(id) or not _keys(raw, ["remaining", "next_refill", "cycle"]):
			return false
		if not _whole(raw.cycle) or not _number(raw.next_refill) or float(raw.next_refill) <= clock:
			return false
		var interval: float = float(layout.containers[id].interval)
		if float(raw.next_refill) > clock + interval + 0.00000001 or absf(float(raw.next_refill) - interval * (float(raw.cycle) + 1.0)) > 0.00000001:
			return false
		if not _counts(raw.remaining, 96, layout.refill_contents(id, int(raw.cycle))):
			return false
	return true

func _can_revive_loaded(helper: String, target: String) -> bool:
	# No threat callback or live-world reads during a transactional restore.
	if helper == target or not players.has(target):
		return false
	var a: Dictionary = players[helper]
	var b: Dictionary = players[target]
	return a.status == "active" and a.connected and not a.sleeping and a.carried_by.is_empty() and b.status == "downed" and int(a.session.inventory.medicine) > 0 and _near(a.position, b.position)

func apply_dict(data: Dictionary) -> Error:
	var migrated: Dictionary = _migrate(data)
	if migrated.is_empty():
		return ERR_INVALID_DATA
	var candidate = get_script().new()
	var error: Error = candidate._restore(migrated)
	if error != OK:
		return error
	# All validation, including cross-player references, has finished. Runtime
	# threat/noise callbacks remain bound to this host; no callback is serialized.
	_refuge_recon.clear()
	layout = candidate.layout
	players = candidate.players
	containers = candidate.containers
	shelter = candidate.shelter
	beds = candidate.beds
	construction_rules = candidate.construction_rules
	site_storage_levels = candidate.site_storage_levels
	barricades = candidate.barricades
	bags = candidate.bags
	minute = candidate.minute
	elapsed_minutes = candidate.elapsed_minutes
	ended = candidate.ended
	next_bag_id = candidate.next_bag_id
	return OK

func save_to(path: String) -> Error:
	if path.is_empty():
		return ERR_INVALID_PARAMETER
	var document: Dictionary = to_dict()
	var validator = get_script().new()
	if validator.apply_dict(document) != OK:
		return ERR_INVALID_DATA
	var encoded: String = JSON.stringify(document, "", true, true)
	if encoded.length() > 33554432 or DirAccess.dir_exists_absolute(path):
		return ERR_FILE_CANT_WRITE
	# DirAccess.rename_absolute removes the destination first on Windows.
	# Engine safe-save uses a unique same-directory temporary and ReplaceFileW;
	# it never exposes a half-written JSON document as the destination.
	OS.set_use_file_access_save_and_swap(true)
	var file: FileAccess = FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		return FileAccess.get_open_error()
	file.store_string(encoded)
	file.flush()
	var error: Error = file.get_error()
	file.close()
	if error != OK:
		return error
	var check_file: FileAccess = FileAccess.open(path, FileAccess.READ)
	if check_file == null:
		return FileAccess.get_open_error()
	var written: String = check_file.get_as_text()
	check_file.close()
	return OK if written == encoded else ERR_FILE_CANT_WRITE

func load_from(path: String) -> Error:
	if path.is_empty():
		return ERR_INVALID_PARAMETER
	var file: FileAccess = FileAccess.open(path, FileAccess.READ)
	if file == null:
		return FileAccess.get_open_error()
	if file.get_length() > 33554432:
		file.close()
		return ERR_INVALID_DATA
	var encoded: String = file.get_as_text()
	file.close()
	var json := JSON.new()
	if json.parse(encoded) != OK:
		return ERR_PARSE_ERROR
	if not json.data is Dictionary:
		return ERR_INVALID_DATA
	return apply_dict(json.data)

