extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []
const MATERIALS: Array[String] = ["paper", "pencil", "pen", "map"]

func _initialize() -> void:
	call_deferred("_run")

func check(value: bool, label: String) -> void:
	if value:
		passed.append(label)
		print("PASS ", label)
	else:
		failed.append(label)
		print("FAIL ", label)

func _run() -> void:
	create_timer(45.0).timeout.connect(func() -> void: quit(1))
	var script: GDScript = load("res://codigo/sistema/campaign_state.gd")
	_test_ownership(script)
	_test_migration(script)
	_test_map_lifecycle(script)
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _empty(session) -> void:
	for kind in session.inventory:
		session.inventory[kind] = 0

func _test_ownership(script: GDScript) -> void:
	var c = script.new()
	c.setup(812)
	var a: Dictionary = c.add_player("looter")
	var b: Dictionary = c.add_player("ally")
	var unknown: Dictionary = c.add_player("unknown")
	var remote: Dictionary = c.add_player("remote")
	var id: String = c.containers.keys()[0]
	var box: Dictionary = c.containers[id]
	for identity in ["looter", "ally", "unknown"]:
		_empty(c.players[identity].session)
		c.set_position(identity, box.position)
	a.session.inventory.map = 1
	b.session.inventory.map = 1
	for identity in ["looter", "ally", "unknown"]:
		c.players[identity].loot[id].remaining = {"food": 1}
	b.map.observe_container(id, false, 0.0)
	remote.map.observe_container(id, true, 0.0)
	c.set_connected("remote", false)
	check(c.loot("looter", id).taken == {"food": 1} and a.map.containers.get(id, {}).get("looted", false), "map-carrying looter records their completed loot action")
	check(not b.map.containers[id].looted and unknown.map.containers.is_empty(), "nearby allies neither update old loot indicators nor discover emptiness from another looter")
	var own: Dictionary = a.map.to_dict()
	var ally: Dictionary = b.map.to_dict()
	c.tick(0.25)
	check(a.map.to_dict() == own and b.map.to_dict() == ally and unknown.map.containers.is_empty(), "ordinary clock ticks never poll or distribute container observations")
	check(c.loot("ally", id).taken == {"food": 1} and b.map.containers[id].looted, "an ally independently loots and learns emptiness only through their own explicit action")
	check(c.loot("unknown", id).taken == {"food": 1} and unknown.map.containers.is_empty() and unknown.map.discovered.is_empty(), "looting without a carried map grants items but no map observations")
	for record: Dictionary in c.players.values():
		record.loot[id].next_refill = c.elapsed_minutes + 1.5
	c.tick(1.01)
	check(not a.map.containers[id].looted and not b.map.containers[id].looted and not remote.map.containers[id].looted, "each actual personal refill invalidates only its owner's known empty indicator, including disconnected owners")
	check(a.map.containers[id].minute == own.state.containers[id].minute and b.map.containers[id].minute < c.elapsed_minutes and remote.map.containers[id].minute == 0.0 and unknown.map.containers.is_empty(), "refill preserves observation timestamps and never reveals a new container")
	var after: Dictionary = b.map.to_dict()
	c.tick(0.1)
	check(b.map.to_dict() == after, "post-refill ticks leave independent observations unchanged")
	c.damage("looter", 200.0)
	var downed: Dictionary = a.map.to_dict()
	c.loot("looter", id)
	check(a.map.to_dict() == downed, "inactive looter cannot record new map knowledge")

## Construct the real historical schemas without touching any user checkpoint.
## Geometry and every original loot count remain byte-for-byte fixture values.
func _historical_v5(document: Dictionary) -> Dictionary:
	var old: Dictionary = document.duplicate(true)
	old.version = 5
	for field: String in ["beds", "construction_rules", "site_storage_levels"]: old.erase(field)
	for record: Dictionary in old.players.values():
		record.erase("inspected_rooms")
		record.session.version = 4
		for field: String in ["inventory", "stash"]: record.session.state[field].erase("bed")
	if not old.shelter.is_empty():
		old.shelter.erase("building")
		old.shelter.erase("legacy")
		old.shelter.stash.erase("bed")
	return old

func _legacy(document: Dictionary, version: int = 3) -> Dictionary:
	var old: Dictionary = _historical_v5(document)
	old.version = version
	for box in old.layout.containers.values():
		for kind in MATERIALS:
			box.contents.erase(kind)
	for box in old.containers.values():
		for kind in MATERIALS:
			box.remaining.erase(kind)
	for record in old.players.values():
		record.erase("loot")
		record.session.version = 3
		record.session.state.erase("exploration_rewards")
		for kind in MATERIALS:
			record.session.state.inventory.erase(kind)
			record.session.state.stash.erase(kind)
		record.map.version = 1
		record.map.state.erase("active_destination")
		for field in ["street_cells", "interior_cells", "faded_buildings", "minimap_rotates"]:
			record.map.state.erase(field)
	if not old.shelter.is_empty():
		for kind in MATERIALS:
			old.shelter.stash.erase(kind)
	for bag in old.bags.values():
		for kind in MATERIALS:
			bag.contents.erase(kind)
	if version == 2:
		old.erase("next_bag_id")
		for record in old.players.values():
			record.erase("input")
		for bag in old.bags.values():
			bag.erase("weapons")
		for entry in old.barricades.values():
			entry.erase("reinforced")
	return old

func _plot(c) -> Vector3:
	for x in range(-3800, 3800, 80):
		for z in range(-3800, 3800, 80):
			var point := Vector2(x, z)
			if c.layout.valid_base(point):
				return Vector3(x, c.layout.height_at(point), z)
	return Vector3(INF, INF, INF)

func _write(path: String, document: Dictionary) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify(document, "", true, true))
	file.close()

func _test_migration(script: GDScript) -> void:
	var c = script.new()
	c.setup(812)
	var a: Dictionary = c.add_player("owner")
	var b: Dictionary = c.add_player("ally")
	var plot: Vector3 = _plot(c)
	_empty(a.session)
	c.set_position("owner", plot)
	# This suite intentionally migrates a historical ground shelter. It must load
	# the old schema, not call the now-prohibited six-scrap ground construction.
	var historical: Dictionary = _historical_v5(c.to_dict())
	var stock: Dictionary = historical.players.owner.session.state.stash.duplicate(true)
	historical.shelter = {"position": [plot.x, plot.y, plot.z], "stash": stock, "storage_level": 0}
	for record: Dictionary in historical.players.values(): record.session.state.shelter_built = true
	check(c.apply_dict(historical) == OK and not c.shelter.is_empty(), "legacy migration fixture explicitly loads a historical v5 ground shelter")
	a = c.players.owner
	b = c.players.ally
	a.session.stash.scrap = 3
	a.session.inventory.food = 1
	a.map.visit(c.layout.buildings[0].entrance)
	a.map.add_waypoint(Vector2(100, 100))
	var id: String = c.containers.keys()[0]
	c.containers[id].remaining = {}
	var partial_id: String = c.containers.keys()[1]
	var partial: Dictionary = c.containers[partial_id].remaining
	for kind in partial.keys():
		if MATERIALS.has(kind):
			partial.erase(kind)
		else:
			partial[kind] = 1
	c.set_position("ally", plot)
	c.damage("ally", 200.0)
	c.tick(15.0)
	var bag_id: String = c.bags.keys()[0]
	var current: Dictionary = c.to_dict()
	var old: Dictionary = _legacy(current)
	var pristine: String = JSON.stringify(old, "", true, true)
	var path := "user://physical_map_legacy_checks.json"
	_write(path, old)
	var restored = script.new()
	var error: Error = restored.load_from(path)
	check(error == OK, "complete pre-physical-map campaign v3/session v3/map v1 JSON reloads")
	if error != OK:
		DirAccess.remove_absolute(path)
		return
	check(restored.to_dict().version == 6 and restored._equivalent(restored.to_dict().layout, current.layout), "legacy migration captures the full regenerated current layout in a v6 campaign")
	check(restored.containers[id].remaining.is_empty() and restored.containers[partial_id].remaining == partial and restored.bags[bag_id].contents == old.bags[bag_id].contents, "migration preserves depleted/partial containers and sparse bags without material grants")
	var zero_new := true
	for kind in MATERIALS:
		zero_new = zero_new and restored.players.owner.session.inventory[kind] == 0 and restored.shelter.stash[kind] == 0 and restored.players.ally.session.stash[kind] == 0
	check(zero_new and restored.players.owner.session.inventory.food == 1 and restored.shelter.stash.scrap == 3, "legacy inventories and shared stash gain only zero-valued material keys")
	check(restored.players.owner.map.visited == a.map.visited and restored.players.owner.map.discovered == a.map.discovered and restored.players.owner.map.waypoints == a.map.waypoints and restored.players.owner.map.active_destination == -1, "legacy map knowledge survives with no invented active destination")
	restored.players.owner.session.stash.food = 1
	check(restored.players.ally.session.stash.food == 1 and restored.shelter.stash.food == 1, "migrated shelter binds both sessions to exactly one shared stash")
	check(JSON.stringify(old, "", true, true) == pristine and FileAccess.get_file_as_string(path) == pristine, "detached migration never rewrites its source dictionary or historical file")
	var upgraded := "user://physical_map_upgraded_checks.json"
	check(restored.save_to(upgraded) == OK and c.load_from(upgraded) == OK and c.to_dict().version == 6, "migrated campaign saves and reloads as strict full-layout v6 JSON")
	var v2: Dictionary = _legacy(current, 2)
	check(restored.apply_dict(v2) == OK and restored.to_dict().version == 6 and restored.players.owner.input.is_empty() and restored.bags[bag_id].weapons == {"melee": {}, "firearm": {}}, "pre-physical-map v2 retains explicit optional-field migration")
	var before: String = JSON.stringify(restored.to_dict(), "", true, true)
	var invalids: Array[Dictionary] = []
	var bad: Dictionary = old.duplicate(true)
	bad.layout.buildings[0].position["$v3"][0] += 1
	invalids.append(bad)
	bad = old.duplicate(true)
	var loot_key: String = bad.layout.containers[partial_id].contents.keys()[0]
	bad.layout.containers[partial_id].contents[loot_key] += 1
	invalids.append(bad)
	bad = old.duplicate(true)
	bad.layout.containers[partial_id].contents["unknown_material"] = 1
	invalids.append(bad)
	bad = old.duplicate(true)
	bad.shelter.stash["unknown_material"] = 0
	invalids.append(bad)
	bad = old.duplicate(true)
	bad.shelter.stash.erase("food")
	invalids.append(bad)
	bad = old.duplicate(true)
	bad.players.owner.session.state.inventory.erase("food")
	invalids.append(bad)
	bad = old.duplicate(true)
	bad.players.owner.session.state.inventory["map"] = 0
	invalids.append(bad)
	bad = old.duplicate(true)
	bad.containers[id].remaining = {"map": 1}
	invalids.append(bad)
	bad = old.duplicate(true)
	bad.bags[bag_id].contents["map"] = 1
	invalids.append(bad)
	bad = old.duplicate(true)
	bad.players.owner.map.state.visited["bogus"] = true
	invalids.append(bad)
	bad = old.duplicate(true)
	bad.version = 99
	invalids.append(bad)
	bad = current.duplicate(true)
	bad.layout.containers[partial_id].contents["map"] = 999
	invalids.append(bad)
	bad = current.duplicate(true)
	bad.players.owner.erase("input")
	invalids.append(bad)
	bad = current.duplicate(true)
	bad.version = 3.5
	invalids.append(bad)
	var rejected := 0
	for index in range(invalids.size()):
		_write(path, invalids[index])
		if restored.load_from(path) == ERR_INVALID_DATA and JSON.stringify(restored.to_dict(), "", true, true) == before:
			rejected += 1
		else:
			print("INVALID LEGACY ACCEPTED ", index)
	check(rejected == invalids.size(), "altered legacy geometry/loot, unknown keys, invented materials, malformed maps and non-strict current schema reject atomically through full JSON")
	DirAccess.remove_absolute(path)
	DirAccess.remove_absolute(upgraded)

func _test_map_lifecycle(script: GDScript) -> void:
	var c = script.new()
	c.setup(812)
	var a: Dictionary = c.add_player("owner")
	var b: Dictionary = c.add_player("ally")
	_empty(a.session)
	a.session.inventory.map = 1
	var id: String = c.containers.keys()[0]
	c.set_position("owner", c.containers[id].position)
	c.loot("owner", id)
	var building: Dictionary = c.layout.buildings[0]
	a.map.visit(c.layout.room_position(building, building.rooms[0]))
	a.map.add_waypoint(Vector2(100, 100))
	a.map.add_waypoint(Vector2(200, 200))
	a.map.set_active_destination(0)
	var knowledge: Dictionary = a.map.to_dict()
	check(not a.map.visited.is_empty() and not a.map.discovered.is_empty() and not a.map.rooms.is_empty() and a.map.active_destination == 0, "map lifecycle fixture owns explored cells, POIs, rooms, loot and an explicit selected waypoint")
	c.threat_at = func(_position: Vector3) -> bool: return true
	c.damage("owner", 200.0)
	check(a.status == "downed" and a.session.has_map() and a.map.to_dict() == knowledge and c.bags.is_empty(), "ordinary downing preserves the carried map and all personal map knowledge during rescue")
	c.tick(15.0)
	check(a.status == "waiting" and not a.session.has_map() and c.bags.size() == 1 and a.map.to_dict() == knowledge, "full ordinary death drops the physical map but preserves explored areas, POIs, active destination and waypoints on the character")
	var bag_id: String = c.bags.keys()[0]
	check(c.bags[bag_id].contents.map == 1 and not c.bags[bag_id].has("map"), "death bag contains one physical map item, never the owner's knowledge record")
	var path := "user://physical_map_lifecycle_checks.json"
	var restored = script.new()
	check(c.save_to(path) == OK and restored.load_from(path) == OK and restored.players.owner.status == "waiting" and restored._equivalent(restored.players.owner.map.to_dict(), knowledge) and restored.bags[bag_id].contents.map == 1, "actual JSON roundtrip keeps map knowledge independent of a map lying in the death bag")
	c.set_position("ally", c.bags[bag_id].position)
	_empty(b.session)
	c.recover_bag("ally", bag_id)
	check(b.session.has_map() and b.map.visited.is_empty() and b.map.discovered.is_empty() and b.map.waypoints.is_empty() and b.map.active_destination == -1 and a.map.to_dict() == knowledge, "ally recovering the map acquires access but never copies its original owner's discoveries or route")
	c.threat_at = Callable()
	check(c.respawn("owner") and a.status == "active" and not a.session.has_map() and a.map.to_dict() == knowledge, "ordinary respawn neither grants a free map nor erases remembered cartography")
	c.set_position("ally", a.position)
	check(c.transfer("ally", "owner", "map", 1) == 1 and a.session.has_map() and not b.session.has_map() and a.map.to_dict() == knowledge, "recovering physical ownership restores access to the same character's unchanged knowledge")
	check(c.save_to(path) == OK and restored.load_from(path) == OK and restored.players.owner.session.has_map() and restored._equivalent(restored.players.owner.map.to_dict(), knowledge), "respawn and recovered-map ownership persist with the exact explored map and selected route")
	a.session.infection = 99.99
	c.tick(1.0)
	check(a.status == "dead" and not c.respawn("owner") and c.add_player("owner").map == a.map and a.map.to_dict() == knowledge, "terminal death cannot respawn or replace the permanently lost character's retained map record")
	c.setup(813)
	a = c.add_player("owner")
	check(not a.session.has_map() and a.map.visited.is_empty() and a.map.discovered.is_empty() and a.map.rooms.is_empty() and a.map.containers.is_empty() and a.map.waypoints.is_empty() and a.map.active_destination == -1 and c.bags.is_empty(), "explicit new campaign alone starts with blank individual cartography and no carried map")
	DirAccess.remove_absolute(path)
