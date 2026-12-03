extends SceneTree
## State-only personal loot contract; all fixture files live in the isolated copy.
var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, label: String) -> void:
	print(("PASS " if ok else "FAIL ") + label)
	(passed if ok else failed).append(label)

func _empty(session) -> void:
	for kind in session.inventory:
		session.inventory[kind] = 0

func _run() -> void:
	create_timer(45).timeout.connect(func(): push_error("PERSONAL LOOT TIMEOUT"); quit(1))
	var script: GDScript = load("res://codigo/sistema/campaign_state.gd")
	_test_isolation(script)
	_test_first_map_loot(script)
	_test_refill(script)
	_test_persistence(script)
	_test_migration(script)
	_test_building_refill(script)
	_test_snapshot_apply(script)
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _test_isolation(script: GDScript) -> void:
	var c = script.new()
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var id: String = c.containers.keys()[0]
	var original: Dictionary = c.containers[id].contents.duplicate(true)
	for identity in ["a", "b"]:
		_empty(c.players[identity].session)
		c.players[identity].session.inventory.map = 1
		c.set_position(identity, c.containers[id].position)
	var legacy: Dictionary = c.containers[id].remaining.duplicate(true)
	check(c.loot("a", id).taken == original and c.loot("a", id).taken.is_empty(), "actor consumes their own container exactly once")
	check(c.loot("b", id).taken == original and c.loot("b", id).taken.is_empty(), "ally independently receives original loot once, never the actor's leftovers")
	check(c.containers[id].remaining == legacy, "personal harvest never consumes shared definitions or legacy host stock")
	check(a.map.containers[id].looted and b.map.containers[id].looted, "each completed personal harvest records its owner's empty observation")
	check(c.has_method("container_for") and c.has_method("containers_for"), "presentation has explicit identity-scoped container and list APIs")
	check(c.has_method("get_personal_container") and (not c.has_method("get_personal_container") or c.get_personal_container("a", id) == c.container_for("a", id)), "runtime-compatible personal-container API returns the same detached owner view")
	if not c.has_method("container_for") or not c.has_method("containers_for"):
		return
	var view: Dictionary = c.container_for("a", id)
	check(view.remaining.is_empty() and view.open and not view.has("players"), "empty personal container exposes open state without another player's ledger")
	view.remaining.food = 999
	view.position = Vector3.ZERO
	var list: Dictionary = c.containers_for("b")
	list[id].remaining.food = 999
	list.erase(id)
	check(c.container_for("a", id).remaining.is_empty() and c.container_for("b", id).remaining.is_empty() and c.containers_for("b").size() == c.containers.size(), "mutating nested API snapshots cannot mutate either authority or its inventory")
	check(c.container_for("missing", id).is_empty() and c.container_for("a", "fake").is_empty() and c.containers_for("missing").is_empty(), "unknown identities and containers never fall back to somebody else's state")
	var old_session = a.session
	c.set_connected("a", false)
	check(c.loot("a", id).taken.is_empty() and c.add_player("a").session == old_session and c.container_for("a", id).open, "disconnect and reconnect preserve personal depletion without permitting disconnected harvest")
	c.setup(813)
	c.add_player("a")
	var new_id: String = c.containers.keys()[0]
	check(not c.container_for("a", new_id).open and not c.container_for("a", new_id).remaining.is_empty(), "explicit new campaign resets the personal loot lifecycle")

func _test_first_map_loot(script: GDScript) -> void:
	var c = script.new()
	c.setup(812)
	var id: String = ""
	for stock: Dictionary in c.layout.containers.values():
		if stock.contents.has("paper") and stock.contents.has("pencil") and int(stock.contents.get("scrap", 0)) >= 2:
			id = stock.id
			break
	check(not id.is_empty(), "seed offers a real toolbox competing for the starter bag's three free slots")
	if id.is_empty():
		return
	var start := Vector3(c.layout.returns[0])
	var a: Dictionary = c.add_player("first")
	var b: Dictionary = c.add_player("owner")
	var partial: Dictionary = c.add_player("has-paper")
	var tight: Dictionary = c.add_player("one-slot")
	var original: Dictionary = c.container_for("first", id).remaining
	check(c.loot("first", id).taken.is_empty() and a.position == start, "distant survivor cannot reserve map ingredients")
	for identity: String in c.players:
		c.set_position(identity, c.layout.containers[id].position)
	var found: Dictionary = c.loot("first", id)
	check(found.taken == {"paper": 1, "pencil": 1, "scrap": 1} and a.session.bag_count() == 12, "first search reserves one complete map recipe before collecting scrap")
	check(not a.session.has_map() and a.session.craft_map() and a.session.has_map() and a.session.bag_count() == 11, "craft action consumes the found recipe and frees one slot")
	check(int(found.remaining.get("scrap", 0)) + 1 == int(original.scrap) and c.container_for("owner", id).remaining == original, "priority preserves leftover stock and the other player's cache")
	b.session.add_item("map")
	b.session.add_item("food")
	check(c.loot("owner", id).taken == {"scrap": 1}, "survivor who carries a map keeps the standard loot order")
	partial.session.add_item("paper")
	partial.session.add_item("food")
	check(c.loot("has-paper", id).taken == {"pencil": 1} and partial.session.craft_map(), "last free slot goes to the one missing ingredient of a complete recipe")
	tight.session.add_item("food", 2)
	check(c.loot("one-slot", id).taken == {"scrap": 1} and not tight.session.can_craft_map(), "a recipe that cannot fit keeps the standard one-slot loot order")
	c.setup(812)
	var fresh: Dictionary = c.add_player("first")
	check(not fresh.session.has_map() and c.container_for("first", id).remaining == original, "new campaign restores the same unclaimed toolbox and starter inventory")

func _test_refill(script: GDScript) -> void:
	var c = script.new()
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	if not a.has("loot"):
		check(false, "player owns a personal loot ledger")
		return
	var id: String = c.containers.keys()[0]
	var position: Vector3 = c.containers[id].position
	for identity in ["a", "b"]:
		_empty(c.players[identity].session)
		c.players[identity].session.inventory.map = 1
		c.set_position(identity, position)
	a.session.inventory.ammo = a.session.capacity - 2
	var original: Dictionary = c.container_for("a", id).remaining
	var first: Dictionary = c.loot("a", id)
	check(not first.taken.is_empty() and not first.remaining.is_empty() and not c.container_for("a", id).open and c.container_for("b", id).remaining == original, "partial harvest and bag overflow leave only this player's container closed with conserved leftovers")
	var total := 0
	for kind in original:
		total += int(first.taken.get(kind, 0)) + int(first.remaining.get(kind, 0)) - int(original[kind])
	check(total == 0, "partial inventory transfer conserves every original item count")
	_empty(a.session)
	a.session.inventory.map = 1
	c.loot("a", id)
	c.loot("b", id)
	var b_before: Dictionary = b.map.to_dict()
	var observed: float = a.map.containers[id].minute
	# Deliberately stagger authority-owned deadlines to expose accidental global
	# notifications. Existing interval values remain untouched.
	a.loot[id].next_refill = 1.5
	b.loot[id].next_refill = 3.0
	c.containers[id].next_refill = 1.5
	c.tick(1.01)
	check(not c.container_for("a", id).open and c.container_for("b", id).open and a.loot[id].cycle == 1 and b.loot[id].cycle == 0, "a due personal timer closes only its own empty container with new-cycle loot")
	check(not a.map.containers[id].looted and a.map.containers[id].minute == observed and b.map.to_dict() == b_before, "personal refill notifies only its owner's prior map observation and preserves timestamps")
	c.set_connected("b", false)
	c.tick(1.01)
	check(not c.container_for("b", id).open and not b.map.containers[id].looted and b.loot[id].cycle == 1, "disconnected personal ledger refills while the campaign remains active")
	var paused: float = c.elapsed_minutes
	c.set_connected("a", false)
	c.tick(100.0)
	check(c.elapsed_minutes == paused, "personal timers pause with the existing zero-connected campaign clock")
	c.add_player("a")
	_empty(a.session)
	c.loot("a", id)
	a.loot[id].next_refill = c.elapsed_minutes + 1.5
	c.tick(1.01)
	check(a.loot[id].cycle == 2 and not c.container_for("a", id).open and c.container_for("a", id).remaining == c.layout.refill_contents(id, 2), "repeated personal refill advances deterministic loot cycle without a one-shot latch")
	var unknown: Dictionary = c.add_player("no-map")
	_empty(unknown.session)
	c.set_position("no-map", position)
	c.loot("no-map", id)
	unknown.loot[id].next_refill = c.elapsed_minutes + 1.5
	c.tick(1.01)
	check(unknown.map.containers.is_empty() and not c.container_for("no-map", id).open, "physical empty-open/refill-close works without a map and never creates map observations")

func _test_persistence(script: GDScript) -> void:
	var c = script.new()
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var id: String = c.containers.keys()[0]
	_empty(a.session)
	a.session.inventory.map = 1
	c.set_position("a", c.containers[id].position)
	c.loot("a", id)
	c.tick(0.123456789)
	var document: Dictionary = c.to_dict()
	check(document.version == 6 and document.players.a.has("loot") and document.players.b.has("loot"), "strict campaign v6 serializes every player's complete personal loot ledger")
	var path := "res://output/validation/personal-loot.json"
	var restored = script.new()
	check(c.save_to(path) == OK and restored.load_from(path) == OK, "personal loot saves and loads through a real full-precision JSON file")
	if not restored.players.has("a") or not restored.players.a.has("loot"):
		check(false, "file reload restores personal loot rather than silently losing it")
		return
	check(restored.container_for("a", id).open and not restored.container_for("b", id).open and restored.players.a.loot[id].cycle == 0 and restored.players.a.loot[id].next_refill == a.loot[id].next_refill, "file roundtrip preserves divergent player stock, cycle, timer and empty-open state")
	check(restored._equivalent(restored.to_dict(), document), "entire campaign JSON roundtrip retains fractional clock and per-player map data")
	var detached: Dictionary = c.to_dict()
	detached.players.a.loot[id].remaining.food = 999
	detached.players.b.loot.erase(id)
	check(c.container_for("a", id).open and c.containers_for("b").size() == c.containers.size(), "serialization is deeply detached from all personal ledgers")
	var before: String = JSON.stringify(restored.to_dict(), "", true, true)
	var invalids: Array[Dictionary] = []
	var bad: Dictionary = document.duplicate(true)
	bad.players.a.erase("loot")
	invalids.append(bad)
	bad = document.duplicate(true)
	bad.players.a.loot.erase(id)
	invalids.append(bad)
	bad = document.duplicate(true)
	bad.players.a.loot["invented"] = bad.players.a.loot[id].duplicate(true)
	invalids.append(bad)
	for field in ["cycle", "next_refill", "remaining", "extra"]:
		bad = document.duplicate(true)
		bad.players.a.loot[id][field] = -1 if field != "remaining" else {"food": 999}
		invalids.append(bad)
	bad = document.duplicate(true)
	bad.players.a.loot[id].cycle = 0.5
	invalids.append(bad)
	bad = document.duplicate(true)
	bad.players.a.loot[id].next_refill = NAN
	invalids.append(bad)
	bad = document.duplicate(true)
	bad.players.a.loot[id].next_refill += 0.01
	invalids.append(bad)
	bad = document.duplicate(true)
	bad.players.a.loot[id].remaining = {"map": 1}
	invalids.append(bad)
	bad = document.duplicate(true)
	bad.players.a.loot[id].remaining = {"food": 0}
	invalids.append(bad)
	var rejected := 0
	for invalid: Dictionary in invalids:
		if restored.apply_dict(invalid) == ERR_INVALID_DATA and JSON.stringify(restored.to_dict(), "", true, true) == before:
			rejected += 1
	check(rejected == invalids.size(), "missing extra malformed overflowing fractional and inconsistent personal states reject atomically")
	var disk_before: String = FileAccess.get_file_as_string(path)
	c.players.a.loot[id].remaining = {"food": -1}
	check(c.save_to(path) == ERR_INVALID_DATA and FileAccess.get_file_as_string(path) == disk_before, "invalid personal state cannot overwrite the last valid checkpoint")

func _write(path: String, document: Dictionary) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		push_error("Cannot create isolated personal-loot fixture")
		quit(1)
		return
	file.store_string(JSON.stringify(document, "", true, true))
	file.close()

func _test_migration(script: GDScript) -> void:
	var c = script.new()
	c.setup(812)
	c.add_player("a")
	c.add_player("b")
	var old: Dictionary = c.to_dict()
	old.version = 4
	# Actual pre-bed/pre-inspection shape, not a current document with an old label.
	for field: String in ["beds", "construction_rules", "site_storage_levels"]: old.erase(field)
	for record: Dictionary in old.players.values():
		record.erase("loot")
		record.erase("inspected_rooms")
		record.session.version = 4
		for field: String in ["inventory", "stash"]: record.session.state[field].erase("bed")
	var id: String = old.containers.keys()[0]
	old.containers[id].remaining = {}
	var partial_id: String = old.containers.keys()[1]
	var kind: String = old.containers[partial_id].remaining.keys()[0]
	old.containers[partial_id].remaining = {kind: 1}
	var path := "res://output/validation/personal-loot-v4.json"
	_write(path, old)
	var original: String = FileAccess.get_file_as_string(path)
	var pristine: Dictionary = old.duplicate(true)
	var restored = script.new()
	var error: Error = restored.load_from(path)
	check(error == OK, "strict v4 campaign file migrates legacy shared stock to per-player v6")
	if error != OK:
		return
	check(restored.container_for("a", id).open and restored.container_for("b", id).open and restored.container_for("a", partial_id).remaining == {kind: 1}, "legacy empty and partial stock stay depleted for every existing player without inventing loot")
	check(restored.players.a.loot[partial_id].cycle == old.containers[partial_id].cycle and restored.players.b.loot[partial_id].next_refill == old.containers[partial_id].next_refill, "legacy refill cycle and deadline migrate exactly for both independent owners")
	restored.players.a.loot[partial_id].remaining.clear()
	check(restored.container_for("b", partial_id).remaining == {kind: 1} and restored.containers[partial_id].remaining == {kind: 1}, "migrated personal dictionaries never alias each other or the retained legacy host ledger")
	check(old == pristine and FileAccess.get_file_as_string(path) == original, "migration preserves the exact original dictionary and historical file")
	var upgraded := "res://output/validation/personal-loot-upgraded.json"
	check(restored.save_to(upgraded) == OK and c.load_from(upgraded) == OK and c.to_dict().version == 6 and c.container_for("a", partial_id).open and not c.container_for("b", partial_id).open, "separate upgraded v6 file roundtrip keeps diverging migrated loot")
	var before: Dictionary = c.to_dict()
	var bad: Dictionary = old.duplicate(true)
	bad.players.a.loot = {}
	check(c.apply_dict(bad) == ERR_INVALID_DATA and c.to_dict() == before, "legacy version cannot smuggle a personal ledger or bypass strict schema validation")
	bad = old.duplicate(true)
	bad.players.a["unknown"] = true
	check(c.apply_dict(bad) == ERR_INVALID_DATA and c.to_dict() == before, "migration never strips unknown player fields to force old data valid")

func _jump(c, deadline: float) -> void:
	c.elapsed_minutes = deadline - 0.15
	c.minute = fposmod(960.0 + c.elapsed_minutes, 1440.0)
	for record: Dictionary in c.players.values():
		record.session.minute = c.minute
		record.session.elapsed_minutes = c.elapsed_minutes
	c.tick(0.11)

func _test_building_refill(script: GDScript) -> void:
	var c = script.new()
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var building: Dictionary = c.layout.buildings[0]
	var ids: Array[String] = []
	for id: String in c.containers:
		if c.containers[id].building == building.id:
			ids.append(id)
	check(ids.size() > 1, "building fixture uses multiple real associated containers with existing intervals")
	if ids.size() < 2:
		return
	a.map.visit(c.layout.room_position(building, building.rooms[0]))
	b.map.visit(c.layout.room_position(building, building.rooms[0]))
	for id: String in ids:
		_empty(a.session)
		a.session.inventory.map = 1
		c.set_position("a", c.containers[id].position)
		c.loot("a", id)
	check(a.map.get_discovered_pois()[building.id].looted and not b.map.get_discovered_pois()[building.id].looted, "all personally empty containers fade only that owner's discovered building")
	var first := INF
	var last := 0.0
	for id: String in ids:
		first = minf(first, a.loot[id].next_refill)
		last = maxf(last, a.loot[id].next_refill)
	check(first < last, "building refill fixture retains naturally different authored container deadlines")
	c.set_connected("a", false)
	_jump(c, first)
	var open_count := 0
	for id: String in ids:
		if c.container_for("a", id).open:
			open_count += 1
	check(open_count > 0 and open_count < ids.size() and a.map.get_discovered_pois()[building.id].looted, "partial personal refill closes only due lids while the entire building remains faded")
	var path := "res://output/validation/personal-loot-partial.json"
	var restored = script.new()
	var saved: bool = c.save_to(path) == OK and restored.load_from(path) == OK
	check(saved and restored.players.a.map.get_discovered_pois()[building.id].looted, "partial-refill building fade and individual timers survive an actual campaign file roundtrip")
	if not saved:
		return
	_jump(restored, last)
	var all_closed := true
	for id: String in ids:
		all_closed = all_closed and not restored.container_for("a", id).open
	check(all_closed and not restored.players.a.map.get_discovered_pois()[building.id].looted and not restored.players.b.map.get_discovered_pois()[building.id].looted, "normal building appearance returns only when every associated personal container has new loot")

func _test_snapshot_apply(script: GDScript) -> void:
	var c = script.new()
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	c.add_player("b")
	check(c.has_method("validate_personal_loot") and c.has_method("apply_personal_loot"), "snapshot recipient can validate and atomically replace only its owner ledger")
	if not c.has_method("validate_personal_loot") or not c.has_method("apply_personal_loot"):
		return
	var incoming: Dictionary = a.loot.duplicate(true)
	var id: String = incoming.keys()[0]
	incoming[id].remaining = {}
	var other_before: Dictionary = c.players.b.loot.duplicate(true)
	check(c.validate_personal_loot(incoming) and c.apply_personal_loot("a", incoming) == OK and c.container_for("a", id).open and c.players.b.loot == other_before, "valid owner snapshot applies without consuming or replacing another player's stock")
	incoming[id].remaining.food = 999
	check(c.container_for("a", id).open, "applied snapshot never aliases the network payload's nested dictionaries")
	var before: Dictionary = c.to_dict()
	check(not c.validate_personal_loot(incoming) and c.apply_personal_loot("a", incoming) == ERR_INVALID_DATA and c.to_dict() == before, "invalid personal snapshot rejects transactionally without replacing the live ledger")
	check(c.apply_personal_loot("unknown", other_before) == ERR_INVALID_PARAMETER and c.to_dict() == before, "network loot application cannot manufacture a player identity")
	var decoded: Dictionary = JSON.parse_string(JSON.stringify(other_before, "", true, true))
	check(c.apply_personal_loot("a", decoded) == OK and typeof(c.players.a.loot[id].cycle) == TYPE_INT and typeof(c.players.a.loot[id].remaining.values()[0]) == TYPE_INT, "snapshot API accepts JSON numeric fields and normalizes authoritative item counts and cycles")
	var subset: Dictionary = {id: decoded[id].duplicate(true)}
	subset[id].remaining = {}
	var second_id: String = decoded.keys()[1]
	var untouched: Dictionary = c.players.a.loot[second_id].duplicate(true)
	check(c.validate_personal_loot(subset, 0.0) and c.apply_personal_loot("a", subset, 0.0) == OK and c.container_for("a", id).open and c.players.a.loot[second_id] == untouched and c.players.a.loot.size() == c.containers.size(), "bounded nearby snapshot validates and atomically merges a subset without erasing distant owner state")
	before = c.to_dict()
	subset[second_id] = {"remaining": {}, "cycle": -1, "next_refill": 1}
	check(c.apply_personal_loot("a", subset, 0.0) == ERR_INVALID_DATA and c.to_dict() == before, "one invalid nearby entry prevents every entry of a partial snapshot from applying")
	subset.erase(second_id)
	var interval: float = c.layout.containers[id].interval
	subset[id].cycle = 1
	subset[id].next_refill = interval * 2.0
	subset[id].remaining = c.layout.refill_contents(id, 1)
	check(not c.validate_personal_loot(subset, 0.0) and c.validate_personal_loot(subset, interval + 0.1) and c.apply_personal_loot("a", subset, interval + 0.1) == OK and c.elapsed_minutes == 0.0 and c.players.a.loot[id].cycle == 1, "incoming snapshot elapsed validates new-cycle deadlines independently of stale local campaign clock")
	before = c.to_dict()
	check(not c.validate_personal_loot(subset, NAN) and c.apply_personal_loot("a", subset, NAN) == ERR_INVALID_DATA and c.to_dict() == before, "nonfinite snapshot elapsed cannot bypass partial-ledger validation")
