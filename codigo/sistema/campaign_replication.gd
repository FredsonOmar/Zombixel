extends RefCounted
## Recipient-specific snapshots. The scene owns spawning and transport delivery.

const Codec = preload("res://codigo/sistema/campaign_snapshot_codec.gd")
const Identity = preload("res://codigo/sistema/campaign_identity.gd")
const AllyState = preload("res://codigo/sistema/ally_travel_state.gd")
const ACTOR_RADIUS := 160.0
const PROPERTY_RADIUS := 180.0
const MAX_PLAYERS := 8

static func build_for(campaign: RefCounted, identity: String, magazine: int) -> Dictionary:
	var record: Dictionary = campaign.players[identity]
	var personal_containers: Dictionary = {}
	for id: String in campaign.layout.containers:
		if campaign.layout.containers[id].position.distance_to(record.position) <= PROPERTY_RADIUS:
			personal_containers[id] = record.loot[id].duplicate(true)
	var beds: Dictionary = {}
	for id: String in campaign.beds:
		if campaign.beds[id].position.distance_to(record.position) <= PROPERTY_RADIUS:
			beds[id] = campaign.beds[id].duplicate(true)
	return {
		"personal_containers": personal_containers, "weapon_finds": [],
		"seed": campaign.layout.seed_value, "identity": identity,
		"minute": campaign.minute, "elapsed": campaign.elapsed_minutes, "ended": campaign.ended,
		"session": record.session.to_dict(), "map": Codec.map_snapshot_payload(record.map),
		"magazine": magazine, "position": record.position, "status": record.status, "sleeping": record.sleeping,
		"survivors": [], "infected": [], "shelter": campaign.shelter, "bags": campaign.bags, "barricades": campaign.barricades,
		"beds": beds, "generation_version": campaign.layout.generation_version,
	}

static func add_entities(state: Dictionary, players: Dictionary, survivors: Dictionary, enemies: Array[CharacterBody3D], weapon_nodes: Dictionary, taken_weapons: Dictionary) -> void:
	for identity: String in survivors:
		var record: Dictionary = players[identity]
		if record.position.distance_to(state.position) < ACTOR_RADIUS:
			var actor: CharacterBody3D = survivors[identity]
			state.survivors.append({"identity": identity, "position": actor.position, "health": actor.health, "status": record.status})
	for enemy: CharacterBody3D in enemies:
		if enemy.position.distance_to(state.position) < ACTOR_RADIUS:
			state.infected.append(Codec.enemy_snapshot(enemy))
	for id: String in weapon_nodes:
		var find: Node3D = weapon_nodes[id]
		if not taken_weapons.has(id) and find.position.distance_to(state.position) < ACTOR_RADIUS:
			state.weapon_finds.append({"id": id, "kind": find.get_meta("kind"), "position": find.position})

static func read_header(state: Dictionary, identity: String, max_generation: int) -> Dictionary:
	if str(state.get("identity", "")) != identity:
		return {}
	if not state.get("session") is Dictionary or not state.get("map") is Dictionary or not state.get("position") is Vector3:
		return {}
	if not _bounded_integer(state.get("magazine"), 0, 4):
		return {}
	var map_document: Dictionary = Codec.map_snapshot_document(state.map)
	if map_document.is_empty():
		return {}
	var generation: Variant = state.get("generation_version", 1)
	if not _bounded_integer(generation, 1, max_generation):
		return {}
	return {"generation": int(generation), "map_document": map_document}

static func read_allies(state: Dictionary, layout: RefCounted, identity: String, fallback_owners: Array) -> RefCounted:
	var owners: Variant = state.get("ally_owners", fallback_owners)
	if not owners is Array or owners.size() > MAX_PLAYERS:
		return null
	for owner: Variant in owners:
		if not Identity.is_hex(owner, 32):
			return null
	owners = owners.duplicate()
	if not owners.has(identity):
		owners.append(identity)
	var candidate := AllyState.new()
	if state.has("allies"):
		if not candidate.from_dict(state.allies, layout, owners):
			return null
	else:
		candidate.setup(layout, owners)
	return candidate

static func apply_model(campaign: RefCounted, identity: String, state: Dictionary, map_document: Dictionary) -> bool:
	var elapsed: float = float(state.elapsed)
	if not campaign.validate_personal_loot(state.get("personal_containers"), elapsed):
		return false
	var record: Dictionary = campaign.players[identity]
	if record.session.apply_dict(state.session) != OK or record.map.apply_dict(map_document) != OK:
		return false
	if campaign.apply_personal_loot(identity, state.personal_containers, elapsed) != OK:
		return false
	record.position = state.position
	record.status = state.status
	record.sleeping = state.sleeping
	campaign.minute = state.minute
	campaign.elapsed_minutes = state.elapsed
	campaign.ended = state.ended
	campaign.shelter = state.shelter
	campaign.bags = state.bags
	campaign.barricades = state.barricades
	campaign.beds = state.get("beds", {}).duplicate(true)
	return true

static func _bounded_integer(value: Variant, minimum: int, maximum: int) -> bool:
	return (value is int or value is float) and is_finite(float(value)) and value >= minimum and value <= maximum and float(value) == floor(float(value))
