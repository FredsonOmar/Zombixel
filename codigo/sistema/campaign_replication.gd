extends RefCounted
## Recipient-specific snapshots. The scene owns spawning and transport delivery.

const Codec = preload("res://codigo/sistema/campaign_snapshot_codec.gd")
const Identity = preload("res://codigo/sistema/campaign_identity.gd")
const AllyState = preload("res://codigo/sistema/ally_travel_state.gd")
const ACTOR_RADIUS := 160.0
const PROPERTY_RADIUS := 180.0
const ACTOR_RADIUS_SQUARED := ACTOR_RADIUS * ACTOR_RADIUS
const PROPERTY_RADIUS_SQUARED := PROPERTY_RADIUS * PROPERTY_RADIUS
const MAX_PLAYERS := 8
const ENTITY_CELL_SIZE := ACTOR_RADIUS
# Keep Vector2i cell coordinates comfortably within their integer range.
const ENTITY_GRID_LIMIT := 100000000.0

static func build_for(campaign: RefCounted, identity: String, magazine: int) -> Dictionary:
	var record: Dictionary = campaign.players[identity]
	var personal_containers: Dictionary = {}
	for id: String in campaign.layout.containers:
		if campaign.layout.containers[id].position.distance_squared_to(record.position) <= PROPERTY_RADIUS_SQUARED:
			personal_containers[id] = record.loot[id].duplicate(true)
	var beds: Dictionary = {}
	for id: String in campaign.beds:
		if campaign.beds[id].position.distance_squared_to(record.position) <= PROPERTY_RADIUS_SQUARED:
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
		if record.position.distance_squared_to(state.position) < ACTOR_RADIUS_SQUARED:
			var actor: CharacterBody3D = survivors[identity]
			state.survivors.append({"identity": identity, "position": actor.position, "health": actor.health, "status": record.status})
	for enemy: CharacterBody3D in enemies:
		if enemy.position.distance_squared_to(state.position) < ACTOR_RADIUS_SQUARED:
			state.infected.append(Codec.enemy_snapshot(enemy))
	for id: String in weapon_nodes:
		var find: Node3D = weapon_nodes[id]
		if not taken_weapons.has(id) and find.position.distance_squared_to(state.position) < ACTOR_RADIUS_SQUARED:
			state.weapon_finds.append({"id": id, "kind": find.get_meta("kind"), "position": find.position})

# Explicit synchronous publication batch. Capture only public entities visible
# to at least one requested observer, once, then project independently.
# Never cache across frames: a new publication must capture fresh authority.
# Index observer coverage rather than building a second copy of the horde.
# A point can only be visible to observers in its own or adjacent XZ cells.
# The final comparison remains spherical (including Y).
static func _entity_cell(point: Vector3) -> Vector2i:
	return Vector2i(floori(point.x / ENTITY_CELL_SIZE), floori(point.z / ENTITY_CELL_SIZE))

static func _grid_safe(point: Vector3) -> bool:
	return point.is_finite() and absf(point.x) < ENTITY_GRID_LIMIT and absf(point.z) < ENTITY_GRID_LIMIT

static func _observer_grid(observers: Array[Vector3]) -> Dictionary:
	var grid := {}
	for i in range(observers.size()):
		if not _grid_safe(observers[i]):
			return {} # Rare extreme coordinates retain the linear path.
		var center := _entity_cell(observers[i])
		for x in range(-1, 2):
			for z in range(-1, 2):
				var cell := center + Vector2i(x, z)
				if not grid.has(cell):
					grid[cell] = []
				grid[cell].append(i)
	return grid

static func _batch_visibility(point: Vector3, observers: Array[Vector3], grid: Dictionary, stats: Dictionary) -> Array:
	var visible := []
	if not point.is_finite():
		return visible
	var candidates: Array = range(observers.size()) if grid.is_empty() or not _grid_safe(point) else grid.get(_entity_cell(point), [])
	stats.points += 1
	for i in candidates:
		stats.distance_checks += 1
		if point.distance_squared_to(observers[i]) < ACTOR_RADIUS_SQUARED:
			visible.append(i)
	return visible

static func _append_batch_record(batch: Dictionary, key: String, point: Vector3, record: Dictionary, visible: Array) -> void:
	var index: int = batch[key].size()
	batch[key].append({"visibility_position": point, "record": record})
	for observer_index in visible:
		batch.membership[observer_index][key].append(index)

static func prepare_entity_batch(observers: Array[Vector3], players: Dictionary, survivors: Dictionary, enemies: Array[CharacterBody3D], weapon_nodes: Dictionary, taken_weapons: Dictionary) -> Dictionary:
	var batch := {"survivors": [], "infected": [], "weapon_finds": [], "observers": observers.duplicate(), "membership": [], "spatial_stats": {"points": 0, "distance_checks": 0, "cells": 0}}
	if observers.is_empty() or observers.size() > MAX_PLAYERS - 1:
		return {}
	for observer in observers:
		if not observer.is_finite():
			return {}
	var grid := _observer_grid(observers)
	batch.spatial_stats.cells = grid.size()
	for observer in observers:
		batch.membership.append({"survivors": [], "infected": [], "weapon_finds": []})
	for identity: String in survivors:
		var record: Dictionary = players[identity]
		var visible := _batch_visibility(record.position, observers, grid, batch.spatial_stats)
		if not visible.is_empty():
			var actor: CharacterBody3D = survivors[identity]
			# Visibility uses the campaign position, as in add_entities.
			_append_batch_record(batch, "survivors", record.position, {"identity": identity, "position": actor.position, "health": actor.health, "status": record.status}, visible)
	for enemy: CharacterBody3D in enemies:
		var visible := _batch_visibility(enemy.position, observers, grid, batch.spatial_stats)
		if not visible.is_empty():
			_append_batch_record(batch, "infected", enemy.position, Codec.enemy_snapshot(enemy), visible)
	for id: String in weapon_nodes:
		if taken_weapons.has(id):
			continue
		var find: Node3D = weapon_nodes[id]
		var visible := _batch_visibility(find.position, observers, grid, batch.spatial_stats)
		if not visible.is_empty():
			_append_batch_record(batch, "weapon_finds", find.position, {"id": id, "kind": find.get_meta("kind"), "position": find.position}, visible)
	return batch

static func add_prepared_entities(state: Dictionary, batch: Dictionary) -> bool:
	# Prevent accidental use for an observer outside the captured union.
	if batch.is_empty() or not state.get("position") is Vector3 or not batch.observers.has(state.position):
		return false
	for key in ["survivors", "infected", "weapon_finds"]:
		if not state.get(key) is Array:
			return false
	var observer_index: int = batch.observers.find(state.position)
	var membership: Dictionary = batch.membership[observer_index]
	for key in ["survivors", "infected", "weapon_finds"]:
		for index in membership[key]:
			# Membership was checked exactly during capture; original order
			# is preserved and no mutable record escapes the batch.
			state[key].append(batch[key][index].record.duplicate(true))
	return true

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
