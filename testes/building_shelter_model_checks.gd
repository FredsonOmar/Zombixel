extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []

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
	create_timer(90.0).timeout.connect(func() -> void: quit(1))
	var c = load("res://codigo/sistema/campaign_state.gd").new()
	c.setup(812)
	var args: PackedStringArray = OS.get_cmdline_user_args()
	# Explicit shards for machines with a short external execution limit.
	# With no shard argument, the original complete suite still runs.
	if args.has("--shelter-travel-only"):
		_run_travel_checks(c)
		_finish()
		return
	if args.has("--shelter-late-core-only"):
		_run_late_checks(c, false, false)
		_finish()
		return
	if args.has("--shelter-persistence-only"):
		_run_persistence_checks(c)
		_finish()
		return
	if args.has("--shelter-late-no-persistence"):
		_run_late_checks(c, false)
		_finish()
		return
	if args.has("--shelter-late-only"):
		_run_late_checks(c)
		_finish()
		return
	# Two independent early shards retain the default full-suite order.
	var early_a: bool = not args.has("--shelter-early-b-only")
	var early_b: bool = not args.has("--shelter-early-a-only")
	if not c.has_method("shelter_status"):
		check(false, "room inspection and shared building shelter authority exists")
	else:
		if early_a:
			_test_inspection(c)
		if not c.has_method("place_bed"):
			check(false, "placed bed and authoritative cleared-building activation exists")
		elif early_a:
			_test_activation(c)
		if not c.has_method("abandon_shelter") or not c.has_method("repair_barricade"):
			check(false, "atomic abandonment pickup and configured quiet repair exists")
		else:
			if early_a:
				_test_abandon_repair(c)
				_test_entry_authority(c)
				_test_progressive_repair(c)
				_test_dynamic_security(c)
				_test_construction_space(c)
				_test_fortification_integrity(c)
				_test_shared_storage(c)
				_test_shelter_invasion(c)
				_test_relocation_plan(c)
				_test_structural_wear(c)
				_test_maintenance_plan(c)
				_test_reinspection(c)
			if early_b:
				_test_evacuation(c)
				_test_provision_forecast(c)
				_test_expedition_plan(c)
				_test_team_expedition(c)
				_test_expedition_reserves(c)
				_test_emergency_report(c)
				_test_recovery_plan(c)
				_test_site_comparison(c)
				_test_space_planning(c)
				_test_bed_move(c)
				_test_team_maintenance(c)
				_test_resilience(c)
		if not args.has("--shelter-early-only") and early_a and early_b:
			_run_late_checks(c)
	_finish()

func _run_late_checks(c, include_persistence: bool = true, include_travel: bool = true) -> void:
	_test_egress(c)
	_test_team_egress(c)
	_test_rally(c)
	_test_contingency(c)
	_test_contingency_provisions(c)
	_test_contingency_redistribution(c)
	_test_contingency_rest_guard(c)
	_test_contingency_watch(c)
	_test_contingency_watch_posts(c)
	_test_contingency_post_sleep(c)
	_test_contingency_watch_handoff(c)
	_test_contingency_watch_reserves(c)
	_test_contingency_emergency(c)
	_test_contingency_rally(c)
	if include_travel:
		_run_travel_checks(c)
	if include_persistence:
		_run_persistence_checks(c)

func _run_travel_checks(c) -> void:
	_test_contingency_withdrawal(c)
	_test_contingency_itinerary(c)
	_test_contingency_replan(c)
	_test_contingency_resupply(c)
	_test_contingency_collection(c)
	_test_contingency_collection_optimization(c)
	_test_contingency_collection_redistribution(c)
	_test_contingency_team_collection_optimization(c)
	_test_contingency_interleaved_collection(c)
	_test_refuge_graph_paths(c)
	_test_refuge_terrain_corridors(c)

func _run_persistence_checks(c) -> void:
	if c.to_dict().version != 6:
		check(false, "strict v6 persistence migrates legacy ground shelters losslessly")
	else:
		_test_persistence(c)

func _finish() -> void:
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _test_inspection(c) -> void:
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	check(c.shelter_status("a", id).checked == 0 and c.shelter_status("a", id).total == building.rooms.size(), "new player has no invented inspections")
	c.set_position("a", p)
	c.set_position("a", p)
	check(c.shelter_status("a", id).checked == 1 and c.shelter_status("b", id).checked == 0 and a.map.rooms.is_empty(), "actual room visit counts once for actor without a physical map")
	c.damage("a", 200.0)
	c.set_position("a", c.layout.room_position(building, building.rooms[1]))
	check(c.shelter_status("a", id).checked == 1, "downed survivor cannot inspect a room")
	for room: Dictionary in building.rooms:
		c.set_position("b", c.layout.room_position(building, room))
	check(c.shelter_status("b", id).checked == building.rooms.size() and not c.shelter_status("b", id).can_activate, "complete room inspection alone cannot activate shelter")
	c.setup(813)
	c.add_player("b")
	check(c.players.b.inspected_rooms.is_empty(), "explicit new campaign clears room inspection progression")

func _empty(session) -> void:
	for kind in session.inventory:
		session.inventory[kind] = 0

func _inspect(c, identity: String, building: Dictionary) -> void:
	for room: Dictionary in building.rooms:
		c.set_position(identity, c.layout.room_position(building, room))

func _test_activation(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	_empty(a.session)
	a.session.inventory.bed = 2
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	c.set_position("a", p)
	check(not c.place_bed("a", p + Vector3(4, 0, 0)) and a.session.inventory.bed == 2, "distant bed placement consumes nothing")
	var wall: Dictionary = building.walls[0]
	var center: Vector2 = wall.rect.get_center()
	var wp: Vector3 = building.position + Vector3(center.x, wall.floor * 3.2, center.y)
	c.set_position("a", wp + Vector3(0, 0, 1.2))
	check(not c.place_bed("a", wp), "bed footprint cannot occupy authored walls")
	var outside: Vector3 = building.position + Vector3(building.size.x * 0.5 - 0.2, 0, 0)
	c.set_position("a", outside)
	check(not c.place_bed("a", outside), "bed center near edge cannot put footprint outside building")
	c.set_position("a", p)
	check(c.place_bed("a", p) and a.session.inventory.bed == 1 and c.beds[id].owner == "a" and not c.place_bed("a", p), "valid bed placement consumes exactly one and cannot duplicate same site")
	check(not c.activate_shelter("a", id), "bed does not bypass unchecked rooms or authoritative threat")
	_inspect(c, "a", building)
	c.set_position("a", p)
	check(not c.activate_shelter("a", id), "activation fails closed without live-infected callback")
	c.building_threat = func(_id: String) -> bool: return true
	check(c.shelter_status("a", id).infected and not c.activate_shelter("a", id), "any live infected in building denies activation")
	c.building_threat = func(_id: String) -> Variant: return null
	check(not c.activate_shelter("a", id), "malformed threat result fails closed")
	c.building_threat = func(_id: String) -> bool: return false
	check(not c.activate_shelter("b", id), "ally cannot borrow owner's personal room inspections")
	check(c.shelter_status("a", id).can_activate and c.activate_shelter("a", id), "all own room visits plus bed plus authoritative clearance activate")
	check(c.shelter.building == id and not c.shelter.legacy and a.session.shelter_built and b.session.shelter_built and not c.activate_shelter("a", id), "one active shared shelter binds all current sessions")
	a.session.stash.scrap = 3
	check(b.session.stash.scrap == 3 and c.shelter.stash.scrap == 3 and c.add_player("new").session.stash.scrap == 3, "depot has one shared owner including new teammates")
	c.set_position("b", c.layout.room_position(building, building.rooms[-1]))
	check(c.enter_shelter("b"), "active shelter access follows whole building not bed radius")
	c.set_position("b", c.layout.room_position(building, building.rooms[0]))
	check(b.session.in_shelter, "moving between rooms retains sheltered access")
	c.set_position("b", building.position + Vector3(building.size.x + 10, 0, 0))
	check(not b.session.in_shelter and not c.enter_shelter("b"), "leaving footprint revokes shared depot access")
	c.damage("b", 200.0)
	c.tick(15.0)
	check(b.status == "active" and b.position == p and c.shelter.stash.scrap == 3 and c.beds.has(id), "ordinary death respawns at shared bed without deleting depot or placed bed")
	a.session.infection = 99.99
	c.tick(1.0)
	check(a.status == "dead" and not c.shelter.is_empty() and b.session.shelter_built and c.beds[id].owner == "a", "bed-owner permanent death preserves team shelter and existing ownership receipt")
	check(not c.build_shelter("a", c.layout.returns[0]), "compatibility wrapper never creates a ground shelter")

func _test_abandon_repair(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	_empty(a.session)
	a.session.inventory.bed = 1
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	c.set_position("a", p)
	c.place_bed("a", p)
	a.session.inventory.ammo = 12
	check(not c.pickup_bed("a", id) and c.beds.has(id), "pickup capacity is checked before removing bed")
	a.session.inventory.ammo = 0
	check(c.pickup_bed("a", id) and a.session.inventory.bed == 1 and not c.beds.has(id) and not c.pickup_bed("a", id), "inactive site pickup returns one existing bed without duplication")
	c.place_bed("a", p)
	_inspect(c, "a", building)
	c.set_position("a", p)
	c.building_threat = func(_id: String) -> bool: return false
	c.activate_shelter("a", id)
	c.enter_shelter("a")
	c.set_position("b", p)
	c.enter_shelter("b")
	a.session.stash.scrap = 8
	a.session.expand_storage()
	c.tick(0.01)
	check(not c.pickup_bed("a", id) and c.shelter.storage_level == 1, "active bed requires abandonment and real storage upgrade is shared")
	a.session.stash.food = 1
	check(not c.abandon_shelter("a") and c.beds.has(id) and a.session.in_shelter and b.session.in_shelter, "nonempty depot blocks abandonment without partial mutations")
	a.session.stash.food = 0
	a.session.inventory.ammo = 12
	check(not c.abandon_shelter("a") and not c.shelter.is_empty(), "full bag blocks abandonment before losing active site")
	a.session.inventory.ammo = 0
	c.set_position("a", p + Vector3(20, 0, 0))
	check(not c.abandon_shelter("a"), "abandonment requires proximity to actual bed")
	c.set_position("a", building.entrance)
	a.session.inventory.scrap = 1
	c.set_barricade("a", id, building.entrance)
	c.set_position("a", p)
	check(c.abandon_shelter("a") and c.shelter.is_empty() and not c.beds.has(id) and a.session.inventory.bed == 1 and c.barricades.has(id), "abandon returns existing bed leaves barricade and removes active shelter")
	check(not a.session.shelter_built and not b.session.in_shelter and a.session.storage_level == 0 and b.session.stash_capacity() == 0 and c.site_storage_levels[id] == 1, "abandon resets all sessions while retaining site upgrade investment")
	c.place_bed("a", p)
	check(c.activate_shelter("a", id) and c.shelter.storage_level == 1, "reactivating abandoned site restores paid storage level")
	c.set_position("a", building.entrance)
	c.damage_barricade(id, 25.0)
	a.session.inventory.scrap = 4
	c.construction_rules.repair = {}
	check(not c.repair_barricade("a", id) and c.barricades[id].health == 75.0, "pending repair cost never means free repair")
	c.construction_rules.repair = {"scrap": 2} # Fixture-only cost, not a gameplay default.
	check(not c.repair_barricade("a", id), "invalid repair threat callback fails closed")
	c.entry_under_attack = func(_id: String) -> bool: return true
	check(not c.repair_barricade("a", id) and a.session.inventory.scrap == 4, "attack engagement blocks repair without consuming resources")
	c.entry_under_attack = func(_id: String) -> Variant: return 0
	check(not c.repair_barricade("a", id), "malformed attack callback result cannot authorize repair")
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.construction_rules.repair = {"scrap": 0}
	check(not c.repair_barricade("a", id), "zero configured cost is invalid not a free repair")
	c.construction_rules.repair = {"scrap": 2}
	c.set_position("a", building.entrance + Vector3(0, 3.2, 0))
	check(not c.repair_barricade("a", id), "repair validates entry proximity and floor")
	c.set_position("a", building.entrance)
	check(c.repair_barricade("a", id) and c.barricades[id].health == 100.0 and a.session.inventory.scrap == 2 and not c.repair_barricade("a", id), "quiet damaged barricade consumes configured cost once and restores100")
	c.damage_barricade(id, 100.0)
	check(not c.repair_barricade("a", id), "destroyed barricade cannot be recreated by repair")
	c.set_entry_closed("a", id, building.entrance, true)
	c.damage_barricade(id, 10.0)
	check(not c.repair_barricade("a", id), "unreinforced ordinary door is not a repairable barricade")

func _test_entry_authority(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var entry: Vector3 = building.entrance
	var room: Vector3 = c.layout.room_position(building, building.rooms[0])
	c.set_connected("a", false)
	c.set_position("a", room)
	check(a.inspected_rooms.is_empty(), "disconnected survivor cannot earn room inspection")
	c.set_connected("a", true)
	c.set_position("a", room)
	check(a.inspected_rooms.size() == 1, "reconnected survivor can inspect actual room")
	c.set_position("a", entry)
	a.sleeping = true
	check(not c.set_entry_closed("a", id, entry, true) and not c.barricades.has(id), "sleeping survivor cannot operate entry")
	a.sleeping = false
	a.session.health = 0.0
	check(not c.set_entry_closed("a", id, entry, true) and not c.barricades.has(id), "zero-health survivor cannot operate entry")
	a.session.health = 100.0
	var offset := entry + Vector3(0.1, 0, 0)
	check(c.set_entry_closed("a", id, offset, true) and c.barricades[id].position == entry, "door snaps tolerated interaction offset to authored entry")
	a.session.inventory.scrap = 1
	var heard: Array[Vector3] = []
	c.noise = func(p: Vector3, _radius: float) -> void: heard.append(p)
	check(c.set_barricade("a", id, offset) and c.barricades[id].position == entry and heard == [entry], "reinforcement and noise use canonical entrance")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.barricades[id].position == entry, "canonical barricade survives checkpoint roundtrip")
	c.setup(812)
	check(c.barricades.is_empty(), "new campaign clears entry changes")

func _test_progressive_repair(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	_empty(a.session)
	_empty(b.session)
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var entry: Vector3 = building.entrance
	c.set_position("a", entry)
	c.set_position("b", entry)
	c.construction_rules.repair = {"scrap": 1}
	c.entry_under_attack = func(_id: String) -> bool: return false
	a.session.inventory.scrap = 2
	b.session.inventory.scrap = 1
	c.set_barricade("a", id, entry)
	c.damage_barricade(id, 80.0)
	check(c.barricades[id].health == 20.0, "heavy damage accumulates without resetting integrity")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.barricades[id].health == 20.0, "heavy damage persists across checkpoint")
	check(c.repair_barricade("a", id) and c.barricades[id].health == 55.0 and a.session.inventory.scrap == 0, "one repair batch restores at most 35 integrity")
	check(not c.repair_barricade("a", id) and c.barricades[id].health == 55.0, "insufficient materials leave partial repair untouched")
	check(c.repair_barricade("b", id) and c.barricades[id].health == 90.0 and b.session.inventory.scrap == 0, "teammate can continue same partial repair with own resources")
	b.session.inventory.scrap = 2
	check(c.repair_barricade("b", id) and c.barricades[id].health == 100.0 and b.session.inventory.scrap == 1, "final repair caps at full integrity")
	check(not c.repair_barricade("b", id) and b.session.inventory.scrap == 1, "full barricade does not waste materials")
	c.damage_barricade(id, NAN)
	c.damage_barricade(id, INF)
	c.damage_barricade(id, -1.0)
	check(c.barricades[id].health == 100.0, "invalid damage never changes barricade integrity")
	c.damage_barricade(id, 99.99999995)
	check(not c.barricades.has(id), "sub-save-precision residual integrity is destroyed")
	c.set_entry_closed("a", id, entry, false)
	c.damage_barricade(id, 10.0)
	check(c.barricades.get(id, {}).get("health", -1.0) == 30.0, "open door does not absorb obstruction damage")
	c.set_entry_closed("a", id, entry, true)
	c.damage_barricade(id, 10.0)
	check(c.barricades.get(id, {}).get("health", -1.0) == 20.0, "closed ordinary door takes obstruction damage")
	c.setup(812)
	check(c.barricades.is_empty(), "new campaign resets partial damage and repairs")

func _test_dynamic_security(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	_empty(a.session)
	a.session.inventory.bed = 1
	a.session.inventory.scrap = 2
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	_inspect(c, "a", building)
	c.set_position("a", p)
	c.place_bed("a", p)
	var threats := {"inside": false, "attack": false}
	c.building_threat = func(_id: String) -> bool: return threats.inside
	c.entry_under_attack = func(_id: String) -> bool: return threats.attack
	c.activate_shelter("a", id)
	c.enter_shelter("a")
	c.set_position("b", p)
	c.enter_shelter("b")
	if not c.has_method("shelter_security"):
		check(false, "live building security report exists")
		return
	check(c.shelter_status("a", id).security.entry_state == "open", "active unfortified shelter reports exposed entrance")
	check(c.start_sleep("a") and is_equal_approx(c.sleep_exposure("a"), 0.35), "unfortified shelter has ordinary indoor exposure")
	c.stop_sleep("a")
	c.set_position("a", building.entrance)
	c.set_entry_closed("a", id, building.entrance, true)
	check(c.shelter_security(id).entry_state == "door", "closed ordinary door reports distinct defense")
	c.set_barricade("a", id, building.entrance)
	c.set_position("a", p)
	c.enter_shelter("a")
	check(c.shelter_security(id).entry_state == "reinforced" and c.start_sleep("a") and is_equal_approx(c.sleep_exposure("a"), 0.15), "intact reinforcement grants best sleeping concealment")
	c.damage_barricade(id, 80.0)
	check(c.shelter_security(id).entry_state == "critical" and is_equal_approx(c.sleep_exposure("a"), 0.35), "critical reinforcement loses concealment without destroying base")
	c.start_sleep("b")
	threats.attack = true
	var before: float = c.elapsed_minutes
	c.tick(0.1)
	check(not a.sleeping and not b.sleeping and is_equal_approx(c.elapsed_minutes - before, 0.15), "entrance assault wakes all sheltered sleepers before acceleration")
	check(c.shelter_security(id).alert == "under_attack" and not c.start_sleep("a"), "ongoing assault prevents rest")
	threats.attack = false
	threats.inside = true
	check(c.shelter_security(id).alert == "infected" and not c.start_sleep("a"), "interior threat prevents rest even far from bed")
	threats.inside = false
	check(c.start_sleep("a") and c.start_sleep("b"), "cleared threat permits rest again")
	c.damage_barricade(id, 20.0)
	check(not a.sleeping and not b.sleeping and c.shelter_security(id).entry_state == "open", "destroyed defense immediately wakes sheltered team")
	check(c.shelter.building == id and a.session.in_shelter and b.session.in_shelter, "breach preserves base and shared storage access")
	c.building_threat = func(_id: String) -> Variant: return null
	check(c.shelter_security(id).alert == "unknown" and not c.start_sleep("a"), "unknown building threat cannot authorize safe rest")
	c.building_threat = func(_id: String) -> bool: return false
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.shelter_security(id).entry_state == "open" and restored.shelter_security(id).alert == "unknown", "checkpoint derives current defense without serializing stale threat")
	check(c.shelter_security("missing").entry_state == "unknown", "invented building has no claimed protection")

func _test_construction_space(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	_empty(a.session)
	a.session.inventory.bed = 1
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	if not c.has_method("bed_placement_status"):
		check(false, "construction placement reports exact rejection reason")
		return
	var entry: Vector3 = building.entrance - Vector3(0, 0, 1.3)
	c.set_position("a", entry)
	check(c._bed_fits(entry, building) and c.bed_placement_status("a", entry) == "reserved_passage", "previously legal entrance footprint is now reserved")
	check(not c.place_bed("a", entry) and a.session.inventory.bed == 1, "blocked entrance placement consumes no bed")
	var back: Rect2 = building.rooms[1].rect
	var door: Vector3 = building.position + Vector3(back.get_center().x, 0, back.end.y)
	c.set_position("a", door)
	check(c._bed_fits(door, building) and c.bed_placement_status("a", door) == "reserved_passage", "interior authored doorway remains walkable")
	c.set_position("a", p)
	check(c.bed_placement_status("a", p + Vector3(4, 0, 0)) == "too_far", "placement preview rejects distant target")
	var fixture: Dictionary = building.duplicate(true)
	fixture.slabs = []
	check(c._construction_space(p, fixture, Vector2(1, 2)) == "unsupported_floor", "construction requires authored floor support")
	var local := Vector2(p.x - building.position.x, p.z - building.position.z)
	fixture.slabs = [{"floor": 0, "rect": Rect2(local - Vector2(0.5, 1.0), Vector2(0.5, 2.0))}]
	check(c._construction_space(p, fixture, Vector2(1, 2)) == "unsupported_floor", "partial slab cannot support entire footprint")
	fixture.slabs.append({"floor": 0, "rect": Rect2(local - Vector2(0, 1.0), Vector2(0.5, 2.0))})
	check(c._construction_space(p, fixture, Vector2(1, 2)) == "ready", "adjacent authored slabs support complete footprint")
	check(c.bed_placement_status("a", p) == "ready" and c.place_bed("a", p) and a.session.inventory.bed == 0, "valid placement preview agrees with authoritative commit")
	check(c.bed_placement_status("a", p) == "bed_exists", "existing bed blocks duplicate placement")
	var document: Dictionary = c.to_dict()
	document.beds[id].position = [entry.x, entry.y, entry.z]
	var restored = c.get_script().new()
	check(restored.apply_dict(document) == OK and restored.beds[id].position == entry, "previously legal saved bed stays loadable without relocation")
	check(c.pickup_bed("a", id) and c.bed_placement_status("a", p) == "ready", "pickup frees the site for valid replacement")
	c.setup(812)
	check(c.beds.is_empty(), "new campaign clears construction occupancy")

func _test_fortification_integrity(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	_empty(a.session)
	a.session.inventory.scrap = 3
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var entry: Vector3 = building.entrance
	c.set_position("a", entry)
	c.set_entry_closed("a", id, entry, true)
	c.damage_barricade(id, 24.0)
	var status: Dictionary = c.shelter_security(id)
	check(status.entry_state == "critical" and status.get("max_integrity", 0) == 30.0 and is_equal_approx(float(status.get("integrity_ratio", -1)), 0.2), "damaged ordinary door reports critical normalized integrity")
	check(c.set_entry_closed("a", id, entry, false) and c.set_entry_closed("a", id, entry, true) and c.barricades[id].health == 6.0, "opening and reclosing preserves structural damage")
	check(c.set_barricade("a", id, entry) and c.barricades[id].health == 76.0 and a.session.inventory.scrap == 2, "reinforcement adds 70 points without healing existing door damage")
	status = c.shelter_security(id)
	check(status.get("max_integrity", 0) == 100.0 and is_equal_approx(float(status.get("integrity_ratio", -1)), 0.76), "reinforcement reports actual rather than nominal integrity")
	check(not c.set_barricade("a", id, entry) and a.session.inventory.scrap == 2, "repeated reinforcement cannot erase damage or spend more")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.barricades[id].health == 76.0, "upgraded damaged structure persists unchanged in checkpoint")
	c.construction_rules.repair = {"scrap": 1}
	c.entry_under_attack = func(_id: String) -> bool: return false
	check(c.repair_barricade("a", id) and c.barricades[id].health == 100.0 and a.session.inventory.scrap == 1, "paid repair restores remaining structural damage")
	c.ended = true
	c.damage_barricade(id, 20.0)
	check(c.barricades[id].health == 100.0, "finished campaign freezes defense integrity")
	c.setup(812)
	check(c.barricades.is_empty(), "new campaign clears fortifications")

func _test_shared_storage(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	_empty(a.session)
	_empty(b.session)
	a.session.inventory.bed = 1
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	_inspect(c, "a", building)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.building_threat = func(_id: String) -> bool: return false
	c.activate_shelter("a", id)
	c.enter_shelter("a")
	c.set_position("b", p)
	c.enter_shelter("b")
	if not c.has_method("shelter_storage_status"):
		check(false, "shared storage capacity and abandonment report exists")
		return
	var status: Dictionary = c.shelter_storage_status("a")
	check(status.capacity == 24 and status.used == 0 and status.free == 24 and status.can_access and status.can_abandon, "empty active depot reports real capacity and eligibility")
	a.session.stash.scrap = 20
	a.session.inventory.food = 4
	b.session.inventory.water = 4
	var review: Dictionary = b.session.preview_deposit({"water": 4})
	a.session.confirm_deposit({"food": 4})
	check(review.accepted.water == 4 and b.session.confirm_deposit({"water": 4}).accepted.is_empty() and b.session.inventory.water == 4, "stale simultaneous deposit cannot overfill shared capacity")
	status = c.shelter_storage_status("b")
	check(status.used == 24 and status.free == 0 and status.abandon_reason == "stash_not_empty", "full depot exposes exact abandonment blocker")
	c.set_connected("b", false)
	check(not b.session.in_shelter and b.session.withdraw_item("food", 1) == 0 and c.shelter.stash.food == 4, "disconnection revokes depot access without losing resources")
	c.set_connected("b", true)
	check(not c.shelter_storage_status("b").can_access and c.enter_shelter("b"), "reconnection requires reopening depot access")
	check(a.session.expand_storage(), "shared depot can spend its stored scrap on upgrade")
	c.tick(0.01)
	status = c.shelter_storage_status("b")
	check(status.capacity == 40 and status.used == 16 and status.free == 24 and c.site_storage_levels.get(id, 0) == 1, "paid capacity investment is recorded immediately for the site")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.shelter_storage_status("b").capacity == 40 and restored.shelter_storage_status("b").used == 16, "checkpoint preserves real capacity and shared stock")
	check(not c.abandon_shelter("a") and c.shelter_storage_status("a").abandon_reason == "stash_not_empty", "abandonment and report use same stock guard")
	_empty(a.session)
	_empty(b.session)
	a.session.withdraw_item("scrap", 12)
	b.session.withdraw_item("food", 4)
	check(c.shelter_storage_status("a").abandon_reason == "bag_full", "empty depot still requires room for recovered bed")
	check(c.shelter_storage_status("b").can_abandon and c.abandon_shelter("b"), "teammate with room can safely recover bed after evacuation")
	check(c.shelter.is_empty() and a.session.inventory.scrap == 12 and b.session.inventory.food == 4 and b.session.inventory.bed == 1 and c.site_storage_levels[id] == 1, "relocation preserves carried supplies and site investment")
	check(c.shelter_storage_status("b").capacity == 0 and not c.shelter_storage_status("b").can_access, "no active base exposes zero storage")
	c.setup(812)
	check(c.site_storage_levels.is_empty(), "new campaign resets site investments")

func _test_shelter_invasion(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var scout: Dictionary = c.add_player("scout")
	_empty(a.session)
	a.session.inventory.bed = 1
	a.session.inventory.scrap = 1
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	var threats := {"inside": false, "attack": false}
	c.building_threat = func(_id: String) -> bool: return threats.inside
	c.entry_under_attack = func(_id: String) -> bool: return threats.attack
	c.threat_at = func(_p: Vector3) -> bool: return false
	_inspect(c, "a", building)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", id)
	c.set_position("a", building.entrance)
	c.set_barricade("a", id, building.entrance)
	c.set_position("a", p)
	c.enter_shelter("a")
	c.set_position("b", p)
	c.shelter.stash.food = 5
	check(c.start_sleep("a") and c.start_sleep("b") and not b.session.in_shelter, "physical occupant can camp without opening shared stock")
	var outside: Vector3 = scout.position
	check(c.start_sleep("scout"), "remote survivor can camp independently")
	threats.attack = true
	var before: float = c.elapsed_minutes
	c.tick(0.1)
	check(not a.sleeping and not b.sleeping and scout.sleeping and is_equal_approx(c.elapsed_minutes - before, 0.15), "assault wakes physical occupants but not remote camper before time skip")
	check(not c.start_sleep("b"), "closing stock menu cannot bypass shelter assault guard")
	c.damage("b", 200.0)
	c.tick(15.0)
	check(b.status == "waiting" and not c.respawn("b") and not c.ended, "assault blocks respawn even when bed itself has no nearby enemy")
	var bag_count: int = c.bags.size()
	threats.attack = false
	threats.inside = true
	c.damage_barricade(id, 100.0)
	check(c.shelter_security(id).entry_state == "open" and not c.respawn("b"), "breached occupied building blocks return after assault ends")
	check(c.shelter.stash.food == 5 and c.beds.has(id) and c.bags.size() == bag_count, "invasion preserves depot bed and dropped supplies")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and not restored.respawn("b"), "restored waiting survivor cannot return before fresh clearance")
	restored.building_threat = func(_id: String) -> bool: return false
	check(restored.respawn("b") and restored.players.b.position == p, "fresh clear observation permits saved survivor to return")
	threats.inside = false
	check(c.respawn("b") and b.position == p and scout.position == outside, "cleared base resumes normal shared-bed return without moving scout")
	c.stop_sleep("scout")
	c.set_position("a", building.entrance)
	a.session.inventory.scrap = 1
	c.set_barricade("a", id, building.entrance)
	c.set_position("a", p)
	check(c.start_sleep("a") and c.start_sleep("b"), "secured site allows both occupants to rest again")
	c.damage_barricade(id, 100.0)
	check(not a.sleeping and not b.sleeping, "destruction immediately wakes occupants even without depot access")
	c.setup(812)
	check(c.shelter.is_empty() and c.bags.is_empty(), "new campaign clears invasion consequences")

func _test_relocation_plan(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var scout: Dictionary = c.add_player("scout")
	_empty(a.session)
	_empty(b.session)
	a.session.inventory.bed = 1
	b.session.inventory.bed = 1
	var source: Dictionary = c.layout.buildings[0]
	var target: Dictionary = c.layout.buildings[1]
	var source_id: String = source.id
	var target_id: String = target.id
	var p: Vector3 = c.layout.room_position(source, source.rooms[0])
	var q: Vector3 = c.layout.room_position(target, target.rooms[0])
	var threats := {"target": false}
	c.building_threat = func(id: String) -> bool: return id == target_id and threats.target
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_p: Vector3) -> bool: return false
	_inspect(c, "a", source)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", source_id)
	c.enter_shelter("a")
	c.shelter.stash.scrap = 8
	a.session.expand_storage()
	c.tick(0.01)
	if not c.has_method("shelter_relocation_status"):
		check(false, "relocation planning report exists")
		return
	var plan: Dictionary = c.shelter_relocation_status("b", target_id)
	check(plan.destination_reason == "rooms_unchecked" and plan.source_id == source_id and plan.source_storage.capacity == 40, "uninspected destination reports preparation gap and source investment")
	_inspect(c, "b", target)
	c.set_position("b", q)
	check(c.shelter_relocation_status("b", target_id).destination_reason == "bed_required", "inspected candidate still needs a physical bed")
	check(c.place_bed("b", q), "second site can be staged without deactivating current base")
	var before: Dictionary = c.to_dict()
	plan = c.shelter_relocation_status("b", target_id)
	check(plan.destination_prepared and plan.near_destination and not plan.can_activate_now and plan.destination_capacity == 24 and plan.source_storage.abandon_reason == "too_far", "prepared candidate reports independent readiness without moving base")
	check(c.to_dict() == before, "relocation query never mutates campaign or inventory")
	check(c.shelter_relocation_status("a", target_id).destination_reason == "rooms_unchecked", "candidate preparation cannot borrow teammate room inspections")
	threats.target = true
	check(c.shelter_relocation_status("b", target_id).destination_reason == "infected", "new infestation invalidates candidate readiness")
	threats.target = false
	check(c.shelter_relocation_status("a", source_id).same_site and c.shelter_relocation_status("a", "missing").destination_reason == "invalid_building", "current and invalid destinations distinguished")
	check(c.start_sleep("scout"), "distant camper can rest during base transfer")
	var sleep_target: float = scout.sleep_target
	c.shelter.stash.food = 1
	check(not c.abandon_shelter("a") and c.shelter_relocation_status("a", target_id).source_storage.abandon_reason == "stash_not_empty", "relocation report preserves stock guard")
	a.session.withdraw_item("food")
	check(c.abandon_shelter("a") and scout.sleeping and scout.sleep_target == sleep_target, "abandonment does not interrupt remote camping")
	check(c.shelter_relocation_status("b", target_id).can_activate_now and c.activate_shelter("b", target_id), "prepared destination becomes available after old site is abandoned")
	check(c.shelter.building == target_id and c.shelter.storage_level == 0 and c.site_storage_levels[source_id] == 1 and a.session.inventory.food == 1 and a.session.inventory.bed == 1, "new site inherits neither old capacity nor stock while old investment survives")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.shelter.building == target_id and restored.site_storage_levels[source_id] == 1 and restored.players.scout.sleeping, "relocation and independent camping persist in checkpoint")

func _test_structural_wear(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	_empty(a.session)
	a.session.inventory.bed = 1
	a.session.inventory.scrap = 3
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	c.building_threat = func(_id: String) -> bool: return false
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_p: Vector3) -> bool: return false
	c.construction_rules.repair = {"scrap": 1}
	_inspect(c, "a", building)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", id)
	c.set_position("a", building.entrance)
	check(c.shelter_security(id).get("condition", "") == "absent", "unbuilt obstruction has absent condition")
	c.set_entry_closed("a", id, building.entrance, true)
	var state: Dictionary = c.shelter_security(id)
	check(state.get("condition", "") == "intact" and is_equal_approx(float(state.get("sleep_exposure", -1)), 0.25), "intact ordinary door retains established exposure")
	c.damage_barricade(id, 6.0)
	state = c.shelter_security(id)
	check(state.get("condition", "") == "worn" and state.get("sleep_exposure", -1) > 0.25 and state.get("sleep_exposure", -1) < 0.35, "ordinary door wear progressively reduces concealment")
	c.set_entry_closed("a", id, building.entrance, false)
	state = c.shelter_security(id)
	check(state.get("condition", "") == "worn" and is_equal_approx(float(state.get("sleep_exposure", -1)), 0.35), "open door retains wear but grants no concealment")
	c.set_barricade("a", id, building.entrance)
	c.set_position("b", p)
	c.enter_shelter("b")
	c.start_sleep("b")
	var previous: float = c.sleep_exposure("b")
	check(is_equal_approx(previous, 0.35 - 0.2 * (0.94 - 0.3) / 0.7), "reinforcement retains previous door wear in actual AI exposure")
	c.damage_barricade(id, 19.0)
	state = c.shelter_security(id)
	check(state.get("condition", "") == "worn" and is_equal_approx(float(state.integrity_ratio), 0.75) and c.sleep_exposure("b") > previous, "75 percent boundary remains worn with smoothly increasing exposure")
	previous = c.sleep_exposure("b")
	c.damage_barricade(id, 25.0)
	state = c.shelter_security(id)
	check(state.get("condition", "") == "damaged" and c.sleep_exposure("b") > previous and is_equal_approx(c.sleep_exposure("b"), float(state.sleep_exposure)), "half integrity weakens actual concealment and matches status report")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.shelter_security(id).get("condition", "") == "damaged" and is_equal_approx(restored.sleep_exposure("b"), c.sleep_exposure("b")), "condition and concealment derive identically after checkpoint")
	c.damage_barricade(id, 20.0)
	check(c.shelter_security(id).get("condition", "") == "critical" and is_equal_approx(c.sleep_exposure("b"), 0.35), "30 percent boundary reaches critical concealment limit")
	check(c.repair_barricade("a", id) and c.shelter_security(id).get("condition", "") == "damaged" and c.sleep_exposure("b") < 0.35, "paid repair progressively restores concealment")
	check(c.repair_barricade("a", id) and c.shelter_security(id).get("condition", "") == "intact" and is_equal_approx(c.sleep_exposure("b"), 0.15), "full repair restores intact protection")
	c.stop_sleep("b")
	c.tick(0.1)
	check(c.barricades[id].health == 100.0, "quiet passage of time does not invent damage")
	c.damage_barricade(id, 100.0)
	check(c.shelter_security(id).get("condition", "") == "absent" and is_equal_approx(float(c.shelter_security(id).sleep_exposure), 0.35), "destroyed defense loses material and concealment")

func _test_maintenance_plan(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	_empty(a.session)
	_empty(b.session)
	a.session.inventory.scrap = 5
	a.session.inventory.paper = 1
	b.session.inventory.scrap = 4
	b.session.inventory.paper = 2
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = building.entrance
	c.set_position("a", p)
	c.set_position("b", p)
	if not c.has_method("barricade_maintenance_status"):
		check(false, "maintenance estimate exists")
		return
	check(c.barricade_maintenance_status("a", "missing").reason == "invalid_building" and c.barricade_maintenance_status("a", id).reason == "no_barricade", "maintenance distinguishes invalid site and missing structure")
	c.set_entry_closed("a", id, p, true)
	check(c.barricade_maintenance_status("a", id).reason == "not_reinforced", "ordinary door requires reinforcement rather than barricade repair")
	c.set_barricade("a", id, p)
	c.damage_barricade(id, 80.0)
	c.construction_rules.repair = {}
	var status: Dictionary = c.barricade_maintenance_status("a", id)
	check(status.reason == "recipe_pending" and not status.recipe_known and status.batches == 3 and status.total_cost.is_empty() and status.projected_integrity == 20.0, "pending recipe reports damage without inventing free materials")
	# Multi-material recipe only in this test fixture.
	c.construction_rules.repair = {"scrap": 2, "paper": 1}
	var threats := {"attack": false}
	c.entry_under_attack = func(_id: String) -> bool: return threats.attack
	var before: Dictionary = c.to_dict()
	status = c.barricade_maintenance_status("a", id)
	check(status.can_repair and status.missing_integrity == 80.0 and status.next_gain == 35.0 and status.batches == 3 and status.affordable_batches == 1 and status.projected_integrity == 55.0, "maintenance estimates repair batches limited by scarcest carried material")
	check(status.total_cost == {"scrap": 6, "paper": 3} and status.missing_materials == {"scrap": 2, "paper": 2}, "full restoration reports precise resource shortfalls")
	status.batch_cost.scrap = 99
	check(c.to_dict() == before and c.construction_rules.repair.scrap == 2, "maintenance preview is detached and read-only")
	c.set_position("a", p + Vector3(5, 0, 0))
	check(c.barricade_maintenance_status("a", id).reason == "too_far" and not c.repair_barricade("a", id), "remote diagnosis cannot execute a repair")
	c.set_position("a", p)
	threats.attack = true
	check(c.barricade_maintenance_status("a", id).reason == "under_attack" and not c.repair_barricade("a", id) and a.session.inventory.scrap == 4, "fresh attack invalidates previously ready estimate without spending")
	threats.attack = false
	c.entry_under_attack = func(_id: String) -> Variant: return null
	check(c.barricade_maintenance_status("a", id).reason == "attack_unknown" and not c.repair_barricade("a", id), "unknown threat blocks maintenance")
	c.entry_under_attack = func(_id: String) -> bool: return false
	check(c.repair_barricade("a", id) and c.barricades[id].health == 55.0 and a.session.inventory.paper == 0 and c.barricade_maintenance_status("a", id).reason == "materials_required", "actual repair matches projection and recalculates remaining budget")
	status = c.barricade_maintenance_status("b", id)
	check(status.batches == 2 and status.affordable_batches == 2 and status.missing_materials.is_empty() and status.projected_integrity == 100.0, "teammate sees independently affordable remaining repairs")
	check(c.repair_barricade("b", id) and c.barricade_maintenance_status("b", id).next_gain == 10.0 and c.repair_barricade("b", id), "final partial batch forecasts exact remaining gain")
	check(c.barricade_maintenance_status("b", id).reason == "full_integrity" and not c.repair_barricade("b", id) and b.session.inventory.scrap == 0, "fully restored structure requires no extra materials")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.barricade_maintenance_status("a", id).reason == "full_integrity", "checkpoint reconstructs maintenance diagnosis without stale forecasts")
	c.damage_barricade(id, 100.0)
	check(c.barricade_maintenance_status("a", id).reason == "no_barricade", "destroyed defense requires rebuilding rather than maintenance")

func _test_reinspection(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	_empty(a.session)
	a.session.inventory.bed = 1
	a.session.inventory.scrap = 2
	var building: Dictionary = c.layout.buildings[0]
	var other: Dictionary = c.layout.buildings[1]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	var threats := {"attack": false}
	c.building_threat = func(_id: String) -> bool: return false
	c.entry_under_attack = func(_id: String) -> bool: return threats.attack
	c.threat_at = func(_p: Vector3) -> bool: return false
	_inspect(c, "a", other)
	_inspect(c, "a", building)
	_inspect(c, "b", building)
	c.set_position("a", p)
	c.place_bed("a", p)
	if not c.has_method("shelter_room_status"):
		check(false, "per-room inspection report exists")
		return
	var status: Dictionary = c.shelter_room_status("a", id)
	check(status.valid and status.complete and status.rooms.size() == building.rooms.size() and status.rooms[0].id == building.rooms[0].id and status.rooms[0].floor == int(building.rooms[0].floor), "inspection report lists actual room identifiers and floors")
	status.rooms[0].checked = false
	check(c.shelter_room_status("a", id).rooms[0].checked and not c.shelter_room_status("missing", id).valid, "room report is detached and rejects unknown actors")
	c.set_position("a", building.entrance)
	c.set_barricade("a", id, building.entrance)
	c.set_position("a", p)
	threats.attack = true
	check(c.shelter_status("a", id).reason == "under_attack" and not c.activate_shelter("a", id), "confirmed assault prevents initial activation despite full inspections")
	threats.attack = false
	check(c.activate_shelter("a", id), "cleared entry allows prepared base activation")
	c.enter_shelter("a")
	c.shelter.stash.food = 2
	c.set_connected("b", false)
	c.damage_barricade(id, 50.0)
	check(c.shelter_room_status("a", id).complete and c.shelter_room_status("b", id).complete, "nonfatal defense damage preserves room checks")
	c.damage_barricade(id, 50.0)
	check(c.shelter_room_status("a", id).checked == 0 and c.shelter_room_status("b", id).checked == 0, "breach invalidates every teammate inspection including offline survivors")
	check(c.shelter_room_status("a", other.id).complete and c.shelter.stash.food == 2 and c.beds.has(id), "breach leaves unrelated inspections and physical resources untouched")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.shelter_room_status("a", id).checked == 0 and restored.shelter_room_status("a", other.id).complete, "invalidated inspections persist without new save fields")
	c.set_position("a", p)
	check(c.shelter_room_status("a", id).checked == 1 and c.shelter_room_status("b", id).checked == 0, "physical revisit restores only the actual visitor's room check")
	a.session.withdraw_item("food", 2)
	check(c.abandon_shelter("a") and c.place_bed("a", p) and c.shelter_status("a", id).reason == "rooms_unchecked", "breached site cannot be reactivated using obsolete inspections")
	_inspect(c, "a", building)
	c.set_position("a", p)
	check(c.shelter_room_status("a", id).complete and c.activate_shelter("a", id), "complete fresh inspection and clearance enable reactivation")
	var hospital: Dictionary = c.layout.hospital
	var upper: Dictionary = {}
	for room: Dictionary in hospital.rooms:
		if room.floor == 1:
			upper = room
			break
	c.set_position("a", c.layout.room_position(hospital, upper))
	status = c.shelter_room_status("a", hospital.id)
	var checked_floors: Array = []
	for room: Dictionary in status.rooms:
		if room.checked:
			checked_floors.append(room.floor)
	check(checked_floors == [1], "inspection report distinguishes identical room types on different floors")

func _test_evacuation(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var scout: Dictionary = c.add_player("scout")
	_empty(a.session)
	_empty(b.session)
	_empty(scout.session)
	a.session.inventory.bed = 1
	a.session.inventory.ammo = 2
	b.session.inventory.water = 3
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	c.building_threat = func(_id: String) -> bool: return false
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_p: Vector3) -> bool: return false
	_inspect(c, "a", building)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", id)
	c.enter_shelter("a")
	c.set_position("b", p)
	c.enter_shelter("b")
	c.shelter.stash.food = 8
	c.shelter.stash.scrap = 12
	if not c.has_method("shelter_evacuation_status"):
		check(false, "evacuation logistics report exists")
		return
	var before: Dictionary = c.to_dict()
	var plan: Dictionary = c.shelter_evacuation_status()
	check(plan.active and plan.stored == 20 and plan.transport_slots == 18 and plan.bed_required and plan.bed_carrier == "a", "evacuation reserves bed slot before calculating available team cargo")
	check(plan.allocations == {"a": {"food": 8, "scrap": 1}, "b": {"scrap": 9}} and plan.remaining == {"scrap": 2} and not plan.can_empty_in_one_load, "deterministic allocation identifies supplies that need another load")
	plan.allocations.a.food = 0
	check(c.to_dict() == before and c.shelter_evacuation_status().allocations.a.food == 8, "evacuation plan never moves or reserves actual supplies")
	c.set_connected("b", false)
	check(c.shelter_evacuation_status().transport_slots == 9 and c.withdraw_shelter_supplies("b", {"scrap": 1}).reason == "access_denied", "offline teammates contribute no capacity and cannot execute loads")
	c.set_connected("b", true)
	c.enter_shelter("b")
	c.set_position("scout", p)
	plan = c.shelter_evacuation_status()
	check(plan.bed_carrier == "scout" and plan.transport_slots == 19 and plan.remaining_count == 1, "nearby bed carrier without depot access frees a cargo slot")
	c.enter_shelter("scout")
	plan = c.shelter_evacuation_status()
	check(plan.transport_slots == 30 and plan.can_empty_in_one_load and plan.can_abandon_after_load, "additional accessible teammate makes complete evacuation feasible")
	check(c.shelter_relocation_status("a", c.layout.buildings[1].id).evacuation == plan, "relocation report includes live evacuation capacity")
	before = c.to_dict()
	check(c.withdraw_shelter_supplies("a", {"food": 1, "scrap": -1}).reason == "invalid_selection" and c.to_dict() == before, "invalid batch withdrawal is rejected before any mutation")
	check(c.withdraw_shelter_supplies("a", {"food": 1.5}).reason == "invalid_selection", "fractional resource withdrawal is rejected")
	var stale: Dictionary = plan.allocations.b.duplicate()
	var moved: Dictionary = c.withdraw_shelter_supplies("scout", {"scrap": 5})
	check(moved.taken == {"scrap": 5}, "authorized survivor can withdraw multiple actual units")
	moved = c.withdraw_shelter_supplies("a", plan.allocations.a)
	check(moved.taken == plan.allocations.a and a.session.bag_count() == 11, "planned load preserves reserved space for bed")
	moved = c.withdraw_shelter_supplies("b", stale)
	check(moved.taken == {"scrap": 6} and moved.excess == {"scrap": 3} and c.shelter.stash.scrap == 0, "stale allocation recalculates available stock without duplication")
	check(c.shelter_evacuation_status().stored == 0 and c.abandon_shelter("a") and a.session.inventory.bed == 1, "empty depot and reserved backpack slot permit physical recovery of bed")
	check(a.session.inventory.food + b.session.inventory.food + scout.session.inventory.food == 8 and a.session.inventory.scrap + b.session.inventory.scrap + scout.session.inventory.scrap == 12, "evacuation conserves every transferred resource")
	check(not c.shelter_evacuation_status().active and c.withdraw_shelter_supplies("a", {"food": 1}).reason == "no_shelter", "deactivated base cannot provide phantom supplies")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.players.a.session.inventory.bed == 1 and restored.players.b.session.inventory.scrap == 6, "evacuated physical inventories survive checkpoint")

func _test_provision_forecast(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var scout: Dictionary = c.add_player("scout")
	var offline: Dictionary = c.add_player("offline")
	_empty(a.session)
	_empty(b.session)
	_empty(scout.session)
	a.session.inventory.bed = 1
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	c.building_threat = func(_id: String) -> bool: return false
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_p: Vector3) -> bool: return false
	_inspect(c, "a", building)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", id)
	c.enter_shelter("a")
	c.set_position("b", p)
	c.enter_shelter("b")
	c.set_connected("offline", false)
	a.session.hunger = 20.0
	a.session.thirst = 20.0
	b.session.hunger = 20.0
	b.session.thirst = 20.0
	b.session.xp = 8
	b.session.buy_skill("survival_1")
	a.session.inventory.food = 1
	b.session.inventory.water = 1
	c.shelter.stash.food = 1
	c.shelter.stash.water = 2
	var before: Dictionary = c.to_dict()
	var report: Dictionary = c.shelter_provision_status(600.0)
	check(report.valid and report.reserve == 20.0 and report.excluded == ["offline"], "provision forecast covers connected active survivors with explicit reserve")
	check(report.survivors.a.food.required == 2 and report.survivors.a.water.required == 2 and report.survivors.b.food.required == 1 and report.survivors.b.water.required == 2, "forecast accounts for personal hunger thirst and survival skill")
	check(report.survivors.a.food.from_bag == 1 and report.survivors.a.food.from_depot == 1 and report.survivors.b.water.from_bag == 1, "carried provisions take precedence over shared stock")
	check(report.unallocated == {"food": 0, "water": 0} and report.shortfall == {"food": 1, "water": 1} and not report.covered, "shared provisions are allocated only once across teammates")
	check(not report.survivors.scout.depot_access and report.survivors.scout.food.required == 0 and report.survivors.scout.water.required == 0, "remote survivor uses only portable provisions and current needs")
	report.stored.food = 99
	check(c.to_dict() == before and c.shelter.stash.food == 1, "provision forecast is read-only and detached")
	check(is_equal_approx(float(report.survivors.a.food.portable_minutes_to_empty), 825.0) and is_equal_approx(float(report.survivors.a.water.portable_minutes_to_empty), 187.5), "portable autonomy uses world minutes and actual consumption gains")
	var fixture = load("res://codigo/sistema/full_session.gd").new()
	fixture.hunger = 20.0
	fixture.thirst = 20.0
	fixture.inventory.food = 1
	fixture.inventory.water = 1
	check(fixture.consume("food") and fixture.consume("water") and fixture.hunger == 55.0 and fixture.thirst == 60.0, "forecast gain constants agree with actual consumption")
	fixture.tick(60.0)
	check(is_equal_approx(fixture.hunger, 49.0) and is_equal_approx(fixture.thirst, 50.4) and is_equal_approx(fixture.elapsed_minutes, 90.0), "forecast rates agree with actual awake simulation")
	c.shelter.stash.food += 1
	c.shelter.stash.water += 1
	check(c.shelter_provision_status(600.0).covered, "replenishing identified shortfalls covers planned horizon")
	scout.session.thirst = 20.0
	check(c.shelter_provision_status(600.0).survivors.scout.water.shortfall == 2, "remote shortage cannot borrow inaccessible depot supplies")
	check(not c.shelter_provision_status(NAN).valid and not c.shelter_provision_status(-1.0).valid and not c.shelter_provision_status(10081.0).valid, "invalid forecast horizons are rejected")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.shelter_provision_status(600.0) == c.shelter_provision_status(600.0), "provision forecasts derive identically after checkpoint")
	c.setup(812)
	check(c.shelter_provision_status(600.0).valid and not c.shelter_provision_status(600.0).covered, "empty campaign does not report vacuous supply coverage")

func _test_expedition_plan(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	_empty(a.session)
	_empty(b.session)
	a.session.inventory.bed = 1
	a.session.inventory.food = 1
	a.session.inventory.water = 1
	a.session.inventory.ammo = 3
	a.session.hunger = 60.0
	a.session.thirst = 60.0
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	c.building_threat = func(_id: String) -> bool: return false
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_p: Vector3) -> bool: return false
	_inspect(c, "a", building)
	c.set_position("a", p)
	c.place_bed("a", p)
	check(c.shelter_expedition_status("a", 300.0, 300.0, 600.0).reason == "no_shelter", "expedition requires an active source base")
	c.activate_shelter("a", id)
	c.enter_shelter("a")
	c.set_position("b", p)
	c.enter_shelter("b")
	c.shelter.stash.food = 3
	c.shelter.stash.water = 3
	c.shelter.stash.scrap = 18
	var before: Dictionary = c.to_dict()
	var plan: Dictionary = c.shelter_expedition_status("a", 300.0, 300.0, 600.0)
	check(plan.valid and plan.can_depart and plan.total_minutes == 1200.0 and plan.required == {"food": 2, "water": 3}, "round trip includes search time and return provisions")
	check(plan.load_from_depot == {"food": 1, "water": 2} and plan.departure_free == 4, "departure load accounts for carried items and backpack space")
	check(plan.consumed_before_pickup == {"food": 0, "water": 1} and plan.pickup_free == 5, "pickup capacity credits only planned consumption before return")
	check(plan.deposit_free == 3 and plan.deliverable == 3, "return delivery is capped by actual destination depot capacity")
	check(c.to_dict() == before, "expedition preview makes no reservation and moves no resources")
	check(not c.shelter_expedition_status("a", -1.0, 300.0, 600.0).valid and not c.shelter_expedition_status("a", NAN, 0.0, 1.0).valid and not c.shelter_expedition_status("a", 10000.0, 80.0, 1.0).valid and not c.shelter_expedition_status("a", 0.0, 0.0, 0.0).valid, "invalid round trip durations cannot produce a departure plan")
	c.set_connected("a", false)
	check(c.shelter_expedition_status("a", 300.0, 300.0, 600.0).reason == "invalid_actor", "disconnected survivor cannot start expedition")
	c.set_connected("a", true)
	check(c.shelter_expedition_status("a", 300.0, 300.0, 600.0).reason == "access_denied", "departure loading requires current access to depot")
	c.enter_shelter("a")
	b.session.withdraw_item("water", 2)
	plan = c.shelter_expedition_status("a", 300.0, 300.0, 600.0)
	check(not plan.can_depart and plan.reason == "supplies_required" and plan.missing.water == 1, "teammate withdrawal invalidates previously feasible trip")
	b.session.confirm_deposit({"water": 2})
	a.session.inventory.ammo = 8
	check(c.shelter_expedition_status("a", 300.0, 300.0, 600.0).reason == "bag_full", "adequate depot supplies cannot bypass departure capacity")
	a.session.inventory.ammo = 3
	plan = c.shelter_expedition_status("a", 300.0, 300.0, 600.0)
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.shelter_expedition_status("a", 300.0, 300.0, 600.0) == plan, "expedition estimate reconstructs from saved supplies and survivor state")
	var loaded: Dictionary = c.withdraw_shelter_supplies("a", plan.load_from_depot)
	check(loaded.taken == plan.load_from_depot and a.session.capacity - a.session.bag_count() == plan.departure_free, "actual departure loading agrees with forecast")
	# Independent session executes the planned timely consumption without changing campaign time.
	var fixture = load("res://codigo/sistema/full_session.gd").new()
	fixture.apply_dict(a.session.to_dict())
	check(fixture.consume("water"), "planned first leg drink is available")
	fixture.tick(400.0)
	check(is_equal_approx(fixture.hunger, 20.0) and is_equal_approx(fixture.thirst, 36.0) and fixture.capacity - fixture.bag_count() == plan.pickup_free, "actual first leg confirms reserve and pickup capacity")
	check(fixture.add_item("scrap", plan.deliverable) == plan.deliverable, "planned cargo fits backpack after first leg")
	fixture.consume("food")
	fixture.consume("water")
	fixture.tick(225.0)
	fixture.consume("food")
	fixture.consume("water")
	fixture.tick(175.0)
	check(fixture.hunger >= 20.0 and fixture.thirst >= 20.0 and fixture.inventory.scrap == plan.deliverable, "return trip preserves planned reserve and collected cargo")

func _test_team_expedition(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var scout: Dictionary = c.add_player("scout")
	_empty(a.session)
	_empty(b.session)
	_empty(scout.session)
	a.session.inventory.bed = 1
	for record: Dictionary in [a, b]:
		record.session.hunger = 60.0
		record.session.thirst = 60.0
		record.session.inventory.food = 1
		record.session.inventory.water = 1
	a.session.inventory.ammo = 3
	b.session.inventory.ammo = 1
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	c.building_threat = func(_id: String) -> bool: return false
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_p: Vector3) -> bool: return false
	_inspect(c, "a", building)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", id)
	c.enter_shelter("a")
	c.set_position("b", p)
	c.enter_shelter("b")
	c.shelter.stash.food = 3
	c.shelter.stash.water = 3
	c.shelter.stash.scrap = 18
	var before: Dictionary = c.to_dict()
	var plan: Dictionary = c.shelter_team_expedition_status(["b", "a"], 300.0, 300.0, 600.0)
	check(plan.valid and plan.members.a.can_depart and plan.members.b.can_depart and not plan.can_depart, "individually feasible expeditions may exceed shared stock together")
	check(plan.load_from_depot == {"food": 2, "water": 4} and plan.shared_missing == {"food": 0, "water": 1} and plan.reason == "supplies_required", "cooperative expedition counts each shared provision only once")
	check(plan.deliverable == 0 and c.to_dict() == before, "infeasible team preview does not reserve cargo or mutate stock")
	c.shelter.stash.water += 1
	c.shelter.stash.scrap -= 1
	plan = c.shelter_team_expedition_status(["b", "a"], 300.0, 300.0, 600.0)
	check(plan.can_depart and plan.total_minutes == 1200.0 and plan.departure_free == 10 and plan.pickup_free == 12, "team combines personal departure and pickup capacities")
	check(plan.deposit_free == 6 and plan.deliverable == 6 and plan.delivery_allocations == {"a": 5, "b": 1}, "team delivery cannot double count shared depot space")
	check(c.shelter_team_expedition_status(["a", "b"], 300.0, 300.0, 600.0) == plan, "team allocation is deterministic regardless of participant order")
	check(not c.shelter_team_expedition_status([], 300.0, 300.0, 600.0).valid and not c.shelter_team_expedition_status(["a", "a"], 300.0, 300.0, 600.0).valid and not c.shelter_team_expedition_status(["a", 1], 300.0, 300.0, 600.0).valid, "empty duplicate and malformed teams are rejected")
	check(c.shelter_team_expedition_status(["a", "missing"], 300.0, 300.0, 600.0).reason == "invalid_actor" and c.shelter_team_expedition_status(["a", "scout"], 300.0, 300.0, 600.0).reason == "access_denied", "unknown and remote members cannot contribute expedition capacity")
	check(c.shelter_team_expedition_status(["a", "b"], NAN, 0.0, 1.0).reason == "invalid_duration", "team validates shared itinerary duration")
	c.set_connected("b", false)
	check(not c.shelter_team_expedition_status(["a", "b"], 300.0, 300.0, 600.0).can_depart, "disconnected participant invalidates team departure")
	c.set_connected("b", true)
	c.enter_shelter("b")
	b.session.inventory.ammo = 10
	var blocked: Dictionary = c.shelter_team_expedition_status(["a", "b"], 300.0, 300.0, 600.0)
	check(blocked.reason == "member_blocked" and blocked.blocked_members.b == "bag_full" and blocked.deliverable == 0, "one overfull backpack prevents collective departure")
	b.session.inventory.ammo = 1
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.shelter_team_expedition_status(["a", "b"], 300.0, 300.0, 600.0) == plan, "cooperative forecast reconstructs from checkpoint")
	var load_a: Dictionary = c.withdraw_shelter_supplies("a", plan.members.a.load_from_depot)
	var load_b: Dictionary = c.withdraw_shelter_supplies("b", plan.members.b.load_from_depot)
	check(load_a.taken == plan.members.a.load_from_depot and load_b.taken == plan.members.b.load_from_depot and c.shelter.stash.water == 0, "each member loads only their own supplies from shared stock")
	var loaded_plan: Dictionary = c.shelter_team_expedition_status(["a", "b"], 300.0, 300.0, 600.0)
	check(loaded_plan.can_depart and loaded_plan.load_from_depot == {"food": 0, "water": 0} and loaded_plan.pickup_free == plan.pickup_free and loaded_plan.deliverable == plan.deliverable, "loading actual provisions preserves collective capacity estimate")
	a.session.consume("water")
	b.session.consume("water")
	check(a.session.add_item("scrap", plan.delivery_allocations.a) == 5 and b.session.add_item("scrap", plan.delivery_allocations.b) == 1, "assigned return cargo fits each physical backpack")
	check(a.session.confirm_deposit({"scrap": 5}).accepted == {"scrap": 5} and b.session.confirm_deposit({"scrap": 1}).accepted == {"scrap": 1} and a.session.stash_count() == 24, "planned collective delivery fills depot without overflow")

func _test_expedition_reserves(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var scout: Dictionary = c.add_player("scout")
	var offline: Dictionary = c.add_player("offline")
	for record: Dictionary in [a, b, scout, offline]:
		_empty(record.session)
		record.session.hunger = 60.0
		record.session.thirst = 60.0
		record.session.inventory.food = 1
		record.session.inventory.water = 1
	a.session.inventory.bed = 1
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	c.building_threat = func(_id: String) -> bool: return false
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_p: Vector3) -> bool: return false
	_inspect(c, "a", building)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", id)
	c.enter_shelter("a")
	c.set_position("b", p)
	c.set_position("offline", p)
	c.set_connected("offline", false)
	c.shelter.stash.food = 2
	c.shelter.stash.water = 3
	var before: Dictionary = c.to_dict()
	var report: Dictionary = c.shelter_expedition_reserve_status(["a"], 300.0, 300.0, 600.0)
	check(report.valid and report.expedition.can_depart and not report.can_depart and report.reason == "base_reserve_required", "feasible expedition cannot be recommended if resident reserve is insufficient")
	check(report.residents.keys() == ["b"] and report.excluded == ["offline", "scout"], "reserve covers present connected residents without counting expedition or remote members")
	check(report.reserve_required == {"food": 1, "water": 2} and report.available_for_expedition == {"food": 1, "water": 1}, "resident carried provisions reduce required shared reserve")
	check(report.base_shortfall_after_departure == {"food": 0, "water": 1} and report.total_shortfall == {"food": 0, "water": 1}, "forecast identifies water shortage caused by departure")
	check(c.to_dict() == before, "reserve review changes no inventory or depot stock")
	c.shelter.stash.water += 1
	report = c.shelter_expedition_reserve_status(["a"], 300.0, 300.0, 600.0)
	check(report.can_depart and report.reason == "ready" and report.total_shortfall == {"food": 0, "water": 0}, "one extra water covers both resident and expedition")
	var delayed: Dictionary = c.shelter_expedition_reserve_status(["a"], 300.0, 300.0, 600.0, 600.0)
	check(delayed.horizon_minutes == 1800.0 and delayed.reserve_required == {"food": 2, "water": 3} and delayed.total_shortfall == {"food": 1, "water": 1}, "optional delay increases resident provision budget")
	check(not c.shelter_expedition_reserve_status(["a"], 300.0, 300.0, 600.0, -1.0).valid and not c.shelter_expedition_reserve_status(["a"], 300.0, 300.0, 600.0, NAN).valid and not c.shelter_expedition_reserve_status(["a"], 300.0, 300.0, 600.0, 10080.0).valid, "invalid delay horizons are rejected")
	c.enter_shelter("b")
	c.start_sleep("b")
	check(c.shelter_expedition_reserve_status(["a"], 300.0, 300.0, 600.0).reserve_required == report.reserve_required, "sleeping resident retains conservative awake-time reserve")
	c.stop_sleep("b")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.shelter_expedition_reserve_status(["a"], 300.0, 300.0, 600.0) == report, "strategic reserve is derived from checkpoint without new saved state")
	var loaded: Dictionary = c.withdraw_shelter_supplies("a", report.expedition.members.a.load_from_depot)
	check(loaded.taken == {"food": 1, "water": 2} and c.shelter.stash.food == 1 and c.shelter.stash.water == 2, "actual expedition loading leaves exactly the resident reserve")
	check(c.shelter_expedition_reserve_status(["a"], 300.0, 300.0, 600.0).can_depart, "loaded provisions are not charged against reserve a second time")
	c.set_position("b", p + Vector3(100.0, 0.0, 0.0))
	check(c.shelter_expedition_reserve_status(["a"], 300.0, 300.0, 600.0).reserve_required == {"food": 0, "water": 0}, "resident departure removes them from physical base reserve")

func _test_emergency_report(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var scout: Dictionary = c.add_player("scout")
	_empty(a.session)
	_empty(b.session)
	_empty(scout.session)
	a.session.inventory.bed = 1
	a.session.inventory.scrap = 3
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	var threats := {"inside": false, "attack": false}
	c.building_threat = func(_id: String) -> bool: return threats.inside
	c.entry_under_attack = func(_id: String) -> bool: return threats.attack
	c.threat_at = func(_p: Vector3) -> bool: return false
	check(c.shelter_emergency_status("a").reason == "no_shelter", "emergency report requires active shelter")
	_inspect(c, "a", building)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", id)
	c.enter_shelter("a")
	c.set_position("b", p)
	c.enter_shelter("b")
	check(c.shelter_emergency_status("a").priority == "entry_exposed", "open entrance receives urgent defense priority")
	c.set_position("a", building.entrance)
	c.set_barricade("a", id, building.entrance)
	c.set_position("a", p)
	c.enter_shelter("a")
	c.construction_rules.repair = {"scrap": 1}
	scout.session.thirst = 0.0
	var report: Dictionary = c.shelter_emergency_status("a")
	check(report.valid and report.severity == "stable" and report.occupants == ["a", "b"] and report.provisions.shortfall.water > 0, "remote shortage does not misclassify physically stable base")
	check(not c.shelter_emergency_status("missing").valid and not c.shelter_emergency_status("a", NAN).valid, "emergency report rejects invalid actor and horizon")
	c.damage_barricade(id, 20.0)
	report = c.shelter_emergency_status("a")
	check(report.severity == "warning" and report.priority == "defense_worn" and report.maintenance.next_gain == 20.0, "worn defense includes actual maintenance estimate")
	b.session.thirst = 20.0
	report = c.shelter_emergency_status("a")
	check(report.severity == "urgent" and report.priority == "water_shortage" and report.issues[0].amount == 1, "local water shortage outranks noncritical maintenance")
	c.damage_barricade(id, 60.0)
	threats.attack = true
	threats.inside = true
	c.damage("b", 200.0)
	var before: Dictionary = c.to_dict()
	report = c.shelter_emergency_status("a")
	check(report.severity == "emergency" and report.priority == "interior_threat" and report.issues[1].code == "entry_assault" and report.issues[2].code == "survivor_downed", "simultaneous threats and casualty retain deterministic emergency priorities")
	check(report.issues[3].code == "defense_critical" and report.maintenance.reason != "ready", "critical defense remains visible behind immediate emergencies")
	report.issues[0].code = "changed"
	check(c.to_dict() == before and c.shelter_emergency_status("a").priority == "interior_threat", "emergency diagnosis is detached and read-only")
	threats.inside = false
	threats.attack = false
	check(c.shelter_emergency_status("a").priority == "survivor_downed", "cleared attack leaves casualty as first priority")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.shelter_emergency_status("a").security.alert == "unknown", "restored emergency report never assumes previous threat clearance")
	c.damage_barricade(id, 20.0)
	check(c.shelter_emergency_status("a").security.entry_state == "open" and c.beds.has(id), "breach diagnosis preserves physical base")
	c.setup(812)
	check(not c.shelter_emergency_status("a").valid, "new campaign resets emergency diagnosis")

func _test_recovery_plan(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	_empty(a.session)
	_empty(b.session)
	a.session.inventory.bed = 1
	a.session.inventory.scrap = 1
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	var threats := {"inside": false, "attack": false}
	c.building_threat = func(_id: String) -> bool: return threats.inside
	c.entry_under_attack = func(_id: String) -> bool: return threats.attack
	c.threat_at = func(_p: Vector3) -> bool: return false
	check(c.shelter_recovery_status("a").reason == "no_shelter", "recovery report requires a physical active base")
	_inspect(c, "a", building)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", id)
	c.set_position("a", building.entrance)
	var quote: Dictionary = c.barricade_construction_status("a", id, building.entrance)
	check(quote.can_build and quote.cost == {"scrap": 1} and quote.projected_integrity == 100.0, "construction quote matches configured reinforcement recipe")
	check(c.set_barricade("a", id, building.entrance) and c.barricades[id].health == quote.projected_integrity and a.session.inventory.scrap == 0, "actual reinforcement consumes quoted materials and achieves quoted integrity")
	c.set_position("a", p)
	c.enter_shelter("a")
	c.set_position("b", p)
	c.enter_shelter("b")
	check(c.shelter_recovery_status("a").ready, "intact inspected provisioned base meets recovery target")
	threats.inside = true
	c.damage_barricade(id, 100.0)
	b.session.thirst = 0.0
	var before: Dictionary = c.to_dict()
	var report: Dictionary = c.shelter_recovery_status("a")
	check(report.stage == "clear_threats" and report.remaining_rooms.size() == building.rooms.size() and report.defense_action == "reinforce", "breach recovery prioritizes live threat and invalidated inspections")
	check(not report.steps[1].complete and report.construction.missing_materials == {"scrap": 1} and report.resupply.water > 0, "recovery exposes casualty construction and provision needs together")
	check(c.to_dict() == before, "recovery checklist does not consume or move resources")
	threats.inside = false
	check(c.shelter_recovery_status("a").stage == "stabilize_survivors", "clearing threats exposes next urgent survivor need")
	b.session.inventory.water = 1
	b.session.consume("water")
	check(c.shelter_recovery_status("a").stage == "restore_defense", "stabilized survivor allows defense recovery planning")
	c.set_position("a", building.entrance)
	c.set_entry_closed("a", id, building.entrance, true)
	c.damage_barricade(id, 24.0)
	a.session.inventory.scrap = 1
	quote = c.barricade_construction_status("a", id, building.entrance)
	check(quote.can_build and quote.projected_integrity == 76.0, "reconstruction quote preserves ordinary door damage")
	c.set_barricade("a", id, building.entrance)
	c.construction_rules.repair = {}
	report = c.shelter_recovery_status("a")
	check(report.stage == "restore_defense" and report.defense_action == "repair" and report.maintenance.missing_integrity == 24.0 and not report.maintenance.recipe_known, "partially damaged reinforcement still requires configured maintenance")
	c.construction_rules.repair = {"scrap": 1}
	a.session.inventory.scrap = 1
	check(c.repair_barricade("a", id) and c.shelter_recovery_status("a").stage == "reinspect_rooms", "completed physical repair advances recovery to room inspection")
	_inspect(c, "a", building)
	c.set_position("a", p)
	c.enter_shelter("a")
	b.session.thirst = 20.0
	report = c.shelter_recovery_status("a")
	check(report.stage == "replenish_supplies" and report.remaining_rooms.is_empty() and report.resupply.water == 1, "fresh inspections expose remaining local water shortfall")
	c.shelter.stash.water = 1
	check(c.shelter_recovery_status("a").ready and c.shelter_recovery_status("a").stage == "operational", "replenishment completes the recovery checklist")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.shelter_recovery_status("a").stage == "clear_threats", "saved recovery requires fresh live clearance")
	restored.building_threat = func(_id: String) -> bool: return false
	restored.entry_under_attack = func(_id: String) -> bool: return false
	check(restored.shelter_recovery_status("a").ready, "restored recovery derives from physical state without saved completion flag")

func _test_site_comparison(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	_empty(a.session)
	a.session.inventory.bed = 1
	a.session.inventory.scrap = 1
	var home: Dictionary = c.layout.buildings[0]
	var hospital: Dictionary = c.layout.hospital
	var id: String = home.id
	var hid: String = hospital.id
	var p: Vector3 = c.layout.room_position(home, home.rooms[0])
	var threats := {"hospital": true}
	c.building_threat = func(site: String) -> bool: return site == hid and threats.hospital
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_p: Vector3) -> bool: return false
	var profile: Dictionary = c.shelter_site_profile("a", id)
	check(profile.valid and profile.type == home.type and profile.footprint_area == home.size.x * home.size.y and profile.room_count == home.rooms.size(), "site profile uses actual generated building geometry")
	var medical: Dictionary = c.shelter_site_profile("a", hid)
	check(medical.floors == 3 and medical.room_count == 15 and medical.stair_count == 2 and medical.authored_slab_area == 6592.0, "hospital slab area excludes authored stairwell voids")
	check(medical.bed_candidate_centres > 0 and medical.bed_candidate_centres <= medical.room_count and medical.modeled_entries == 1, "site samples legal bed centres without inventing extra modeled entrances")
	check(medical.storage_capacity == profile.storage_capacity and medical.storage_max == 96 and medical.expansion_scrap == 48, "larger geometry does not grant invented storage upgrades")
	check(profile.vulnerabilities.has("entry_exposed") and profile.vulnerabilities.has("bed_required") and medical.vulnerabilities.has("security_infected"), "profile separates known threats and preparation gaps")
	var comparison: Dictionary = c.shelter_compare_sites("a", [hid, id], "security")
	check(comparison.valid and comparison.sites[0].id == id, "security comparison prefers confirmed clear site over infected larger building")
	check(c.shelter_compare_sites("a", [id, hid], "space").sites[0].id == hid, "space criterion compares actual authored slabs independently of security")
	_inspect(c, "a", home)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", id)
	c.enter_shelter("a")
	c.shelter.stash.scrap = 8
	a.session.expand_storage()
	profile = c.shelter_site_profile("a", id)
	check(profile.active and profile.prepared and profile.storage_capacity == 40 and profile.expansion_scrap == 40, "site profile includes active pending paid upgrade without changing geometry")
	check(c.shelter_compare_sites("a", [hid, id], "storage").sites[0].id == id, "storage comparison uses real installed capacity")
	c.set_position("a", home.entrance)
	c.set_barricade("a", id, home.entrance)
	threats.hospital = false
	check(c.shelter_compare_sites("a", [hid, id], "security").sites[0].id == id, "intact reinforced entry outranks exposed clear site")
	c.damage_barricade(id, 100.0)
	profile = c.shelter_site_profile("a", id)
	check(profile.unchecked_rooms == home.rooms.size() and profile.vulnerabilities.has("entry_exposed") and not profile.prepared, "breach immediately updates comparison readiness")
	c.building_threat = func(_id: String) -> Variant: return null
	check(c.shelter_site_profile("a", hid).vulnerabilities.has("security_unknown"), "unknown threat is not classified as cleared")
	var before: Dictionary = c.to_dict()
	comparison = c.shelter_compare_sites("a", [hid, "missing", id], "space")
	comparison.sites[0].vulnerabilities.clear()
	check(comparison.rejected == ["missing"] and c.to_dict() == before, "comparison rejects unknown sites and leaves campaign unchanged")
	check(not c.shelter_compare_sites("a", [id, id]).valid and not c.shelter_compare_sites("a", [id], "arbitrary").valid and not c.shelter_compare_sites("missing", [id]).valid, "malformed comparison requests are rejected")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.shelter_site_profile("a", id).storage_capacity == 40 and restored.shelter_site_profile("a", id).unchecked_rooms == home.rooms.size(), "site comparison reconstructs paid upgrades and inspection state after checkpoint")

func _test_space_planning(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	_empty(a.session)
	a.session.inventory.bed = 1
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var centre: Vector3 = c.layout.room_position(building, building.rooms[0])
	c.set_position("a", centre)
	var before: Dictionary = c.to_dict()
	var report: Dictionary = c.shelter_space_status("a", id, 0)
	check(report.valid and report.rooms.size() == building.rooms.size() and report.candidate_count > building.rooms.size(), "room space planner samples alternatives beyond room centres")
	check(report.sampled >= report.candidate_count and report.can_place_now and report.recommended_position == centre, "space planner recommends nearest valid point")
	var all_valid := true
	var accepted := 0
	var sampled := 0
	for room: Dictionary in report.rooms:
		accepted += int(room.candidate_count)
		sampled += int(room.sampled)
		var rejected := 0
		for count: int in room.rejected.values():
			rejected += count
		all_valid = all_valid and rejected + room.candidate_count == room.sampled
		if room.suggestion != null:
			var local := Vector2(room.suggestion.x - building.position.x, room.suggestion.z - building.position.z)
			all_valid = all_valid and room.rect.encloses(Rect2(local - Vector2(0.5, 1.0), Vector2(1, 2)).grow(0.25))
			all_valid = all_valid and c._construction_space(room.suggestion, building, Vector2(1, 2)) == "ready"
	check(all_valid and accepted == report.candidate_count and sampled == report.sampled, "every room recommendation and rejection count agrees with spatial validation")
	report.rooms.clear()
	check(c.to_dict() == before and not c.shelter_space_status("a", id, 0).rooms.is_empty(), "space plan is detached and never places or reserves furniture")
	var fixture_walls: Array = building.walls.duplicate(true)
	var local_centre := Vector2(centre.x - building.position.x, centre.z - building.position.z)
	building.walls.append({"floor": 0, "rect": Rect2(local_centre - Vector2(0.2, 0.2), Vector2(0.4, 0.4))})
	report = c.shelter_space_status("a", id, 0)
	check(report.rooms[0].candidate_count > 0 and report.rooms[0].suggestion != centre and report.rooms[0].rejected.get("obstructed", 0) > 0, "blocked room centre still permits alternative positions")
	building.walls = fixture_walls
	var hospital: Dictionary = c.layout.hospital
	report = c.shelter_space_status("a", hospital.id, 1)
	var upper_valid := true
	var hall_reserved := false
	for room: Dictionary in report.rooms:
		if room.id.begins_with("hall"):
			hall_reserved = room.reason == "circulation_reserved" and room.suggestion == null and room.sampled == 0
		elif room.suggestion != null:
			upper_valid = upper_valid and is_equal_approx(room.suggestion.y, hospital.position.y + 3.2)
			upper_valid = upper_valid and c._construction_space(room.suggestion, hospital, Vector2(1, 2)) == "ready"
	check(report.valid and report.rooms.size() == 5 and report.candidate_count > 0 and upper_valid and hall_reserved, "upper floor planning preserves hospital circulation and stair support")
	check(not report.can_place_now and report.reason == "too_far", "remote geometry suggestions do not authorize construction")
	check(not c.shelter_space_status("a", id, -1).valid and not c.shelter_space_status("a", hospital.id, 3).valid and not c.shelter_space_status("a", "missing", 0).valid and not c.shelter_space_status("missing", id, 0).valid, "invalid building actor and floor requests are rejected")
	a.session.inventory.bed = 0
	check(c.shelter_space_status("a", id, 0).reason == "bed_required", "valid geometry alone cannot bypass inventory requirements")
	a.session.inventory.bed = 1
	report = c.shelter_space_status("a", id, 0)
	check(c.place_bed("a", report.recommended_position) and a.session.inventory.bed == 0, "authoritative placement accepts the recommended nearby position")
	report = c.shelter_space_status("a", id, 0)
	check(report.bed_exists and report.bed_position == centre and report.existing_bed_space == "ready" and not report.can_place_now and report.reason == "bed_exists", "existing bed remains visible without allowing duplicate construction")
	var restored = c.get_script().new()
	var document: Dictionary = c.to_dict()
	check(restored.apply_dict(document) == OK and restored.shelter_space_status("a", id, 0) == report, "space plan derives identically from saved geometry and occupancy")
	var old_entry: Vector3 = building.entrance - Vector3(0, 0, 1.3)
	document.beds[id].position = [old_entry.x, old_entry.y, old_entry.z]
	check(restored.apply_dict(document) == OK and restored.shelter_space_status("a", id, 0).existing_bed_space == "reserved_passage", "legacy bed remains loadable but spatial plan identifies obstructed circulation")
	check(c.pickup_bed("a", id) and c.shelter_space_status("a", id, 0).can_place_now, "pickup restores valid placement alternatives")

func _test_bed_move(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var scout: Dictionary = c.add_player("scout")
	_empty(a.session)
	_empty(b.session)
	a.session.inventory.bed = 1
	a.session.inventory.scrap = 1
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	var target: Vector3 = p + Vector3(2.0, 0, 0)
	var threats := {"inside": false, "attack": false, "local": false}
	c.building_threat = func(_id: String) -> bool: return threats.inside
	c.entry_under_attack = func(_id: String) -> bool: return threats.attack
	c.threat_at = func(_p: Vector3) -> bool: return threats.local
	c.set_position("a", p)
	check(c.bed_move_status("a", id, target).reason == "no_bed", "bed move requires an installed bed")
	_inspect(c, "a", building)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", id)
	c.set_position("a", building.entrance)
	c.set_barricade("a", id, building.entrance)
	c.set_position("a", p)
	c.enter_shelter("a")
	c.set_position("b", p - Vector3(2, 0, 0))
	c.enter_shelter("b")
	c.shelter.stash.scrap = 8
	c.shelter.stash.food = 4
	a.session.expand_storage()
	c.tick(0.01)
	# A full backpack must not prevent shifting an already installed bed.
	a.session.inventory.ammo = 12
	var before: Dictionary = c.to_dict()
	var preview: Dictionary = c.bed_move_status("a", id, target)
	check(preview.can_move and preview.active and preview.source == p and c.to_dict() == before, "bed move preview is detached and requires no free inventory slot")
	check(c.bed_move_status("a", id, p).reason == "unchanged" and c.bed_move_status("a", id, p + Vector3(0, 3.2, 0)).reason == "different_floor" and c.bed_move_status("a", id, p + Vector3(5, 0, 0)).reason == "too_far", "bed moves are local same floor and nontrivial")
	check(c.bed_move_status("a", id, Vector3(NAN, 0, 0)).reason == "invalid_position", "nonfinite bed destination rejected")
	var middle := Vector2(p.x - building.position.x + 1.0, p.z - building.position.z)
	building.walls.append({"floor": 0, "rect": Rect2(middle - Vector2(0.1, 0.1), Vector2(0.2, 0.2))})
	check(c._construction_space(target, building, Vector2(1, 2)) == "ready" and c.bed_move_status("a", id, target).reason == "path_obstructed", "intermediate obstruction blocks move between valid endpoints")
	building.walls.pop_back()
	c.set_position("b", target)
	check(c.bed_move_status("a", id, target).reason == "destination_occupied" and not c.move_bed("a", id, target), "occupied destination blocks physical bed relocation")
	c.set_position("b", p - Vector3(2, 0, 0))
	check(c.start_sleep("b") and c.bed_move_status("a", id, target).reason == "sleepers_present", "local sleeping teammate prevents renovation")
	c.stop_sleep("b")
	threats.attack = true
	check(c.bed_move_status("a", id, target).reason == "security_under_attack" and not c.move_bed("a", id, target), "live assault invalidates previously valid move")
	threats.attack = false
	threats.local = true
	check(c.bed_move_status("a", id, target).reason == "local_threat", "nearby threat prevents moving return point")
	threats.local = false
	c.building_threat = Callable()
	check(c.bed_move_status("a", id, target).reason == "security_unknown", "unknown building safety prevents renovation")
	c.building_threat = func(_id: String) -> bool: return threats.inside
	check(c.start_sleep("scout") and c.move_bed("a", id, target), "remote camping does not block local renovation")
	check(c.beds[id].position == target and c.shelter.position == target and c.beds[id].owner == "a", "bed and active base anchor update together preserving ownership")
	check(a.session.inventory.ammo == 12 and a.session.inventory.bed == 0 and a.position == p and scout.sleeping and a.session.in_shelter and b.session.in_shelter, "renovation spends no items moves no actors and preserves access")
	check(c.shelter.stash.food == 4 and c.shelter.storage_level == 1 and c.site_storage_levels[id] == 1 and c.barricades[id].health == 100.0, "renovation preserves stored goods paid upgrades and fortification")
	b.session.stash.food += 1
	check(c.shelter.stash.food == 5 and a.session.stash.food == 5, "renovated base retains shared inventory alias")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.shelter.position == target and restored.beds[id].position == target and restored.shelter.stash.food == 5, "moved bed and unchanged depot persist in existing checkpoint schema")
	c.stop_sleep("scout")
	threats.inside = true
	c.damage("b", 200.0)
	c.tick(15.0)
	check(b.status == "waiting" and not c.respawn("b"), "renovated return point remains subject to invasion guard")
	threats.inside = false
	check(c.respawn("b") and b.position == target, "future respawn resolves relocated bed instead of original position")

func _test_team_maintenance(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var scout: Dictionary = c.add_player("scout")
	for record: Dictionary in [a, b, scout]:
		_empty(record.session)
	a.session.inventory.bed = 1
	a.session.inventory.scrap = 1
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	var near_entry: Vector3 = building.entrance - Vector3(0, 0, 1.0)
	var threats := {"attack": false}
	c.building_threat = func(_id: String) -> bool: return false
	c.entry_under_attack = func(_id: String) -> bool: return threats.attack
	c.threat_at = func(_p: Vector3) -> bool: return false
	check(c.barricade_team_maintenance_status(["a", "b"], id).reason == "reinforcement_required", "team repair needs existing reinforcement")
	_inspect(c, "a", building)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", id)
	c.set_position("a", near_entry)
	c.set_barricade("a", id, building.entrance)
	c.enter_shelter("a")
	c.set_position("b", near_entry)
	c.enter_shelter("b")
	check(c.barricade_team_maintenance_status(["a"], id).reason == "full_integrity", "team repair does not spend materials on intact defense")
	c.damage_barricade(id, 85.0)
	c.construction_rules.repair = {}
	check(c.barricade_team_maintenance_status(["a"], id).reason == "recipe_pending", "cooperative maintenance respects pending recipe")
	c.construction_rules.repair = {"scrap": 2, "paper": 1}
	a.session.inventory.scrap = 4
	a.session.inventory.paper = 1
	a.session.inventory.ammo = 7
	b.session.inventory.scrap = 1
	b.session.inventory.paper = 1
	scout.session.inventory.scrap = 6
	scout.session.inventory.paper = 3
	c.shelter.stash.scrap = 1
	c.shelter.stash.paper = 1
	var before: Dictionary = c.to_dict()
	var report: Dictionary = c.barricade_team_maintenance_status(["b", "a", "scout"], id)
	check(report.valid and report.required_batches == 3 and report.carried_batches == 1 and report.planned_batches == 3 and report.can_restore, "cooperative plan combines carried and depot-assisted repair batches")
	check(report.steps == [{"identity": "a", "withdraw": {}, "gain": 35.0}, {"identity": "a", "withdraw": {"paper": 1}, "gain": 35.0}, {"identity": "b", "withdraw": {"scrap": 1}, "gain": 15.0}], "staged plan frees backpack space before withdrawing complete recipes")
	check(report.depot_load == {"scrap": 1, "paper": 1} and report.projected_integrity == 100.0 and report.members.scout.reason == "too_far", "shared materials counted once and remote inventory excluded")
	check(c.to_dict() == before and c.barricade_team_maintenance_status(["scout", "a", "b"], id) == report, "maintenance forecast is read-only and deterministic")
	check(not c.barricade_team_maintenance_status(["a", "a"], id).valid and not c.barricade_team_maintenance_status(["a", "missing"], id).valid and not c.barricade_team_maintenance_status([], id).valid, "invalid cooperative maintenance teams rejected")
	threats.attack = true
	check(c.barricade_team_maintenance_status(["a", "b"], id).reason == "under_attack" and not c.repair_barricade("a", id), "live assault invalidates cooperative repair forecast")
	threats.attack = false
	c.entry_under_attack = func(_id: String) -> Variant: return null
	check(c.barricade_team_maintenance_status(["a", "b"], id).reason == "attack_unknown", "unknown entry threat blocks cooperative repair")
	c.entry_under_attack = func(_id: String) -> bool: return threats.attack
	c.set_connected("b", false)
	var partial: Dictionary = c.barricade_team_maintenance_status(["a", "b"], id)
	check(partial.remaining_batches == 1 and partial.projected_integrity == 85.0 and partial.members.b.reason == "invalid_actor", "disconnected teammate contributes no repair capacity")
	c.set_connected("b", true)
	c.enter_shelter("b")
	c.leave_shelter("a")
	partial = c.barricade_team_maintenance_status(["a", "b"], id)
	check(partial.carried_batches == 1 and partial.remaining_batches == 1 and not partial.members.a.depot_access, "closing depot access removes assisted loads but not carried repairs")
	c.enter_shelter("a")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK, "cooperative maintenance scenario survives checkpoint")
	restored.entry_under_attack = func(_id: String) -> bool: return false
	check(restored.barricade_team_maintenance_status(["a", "b", "scout"], id) == report, "restored maintenance plan uses live observation and saved resources")
	var executed := true
	for step: Dictionary in report.steps:
		if not step.withdraw.is_empty():
			var load: Dictionary = c.withdraw_shelter_supplies(step.identity, step.withdraw)
			executed = executed and load.taken == step.withdraw
		executed = executed and c.repair_barricade(step.identity, id)
	check(executed and c.barricades[id].health == report.projected_integrity, "individual authoritative actions achieve cooperative integrity estimate")
	check(a.session.inventory.ammo == 7 and a.session.inventory.scrap == 0 and b.session.inventory.scrap == 0 and c.shelter.stash.scrap == 0 and c.shelter.stash.paper == 0 and scout.session.inventory.scrap == 6, "repair sequence conserves unrelated inventories and consumes exact assigned materials")
	check(not c.repair_barricade("a", id) and c.barricade_team_maintenance_status(["a", "b"], id).steps.is_empty(), "completed repair cannot consume another batch")
	c.damage_barricade(id, 100.0)
	check(c.barricade_team_maintenance_status(["a", "b"], id).reason == "reinforcement_required", "destroyed defense requires reconstruction instead of stale repair plan")

func _test_resilience(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	_empty(a.session)
	a.session.inventory.bed = 1
	a.session.inventory.scrap = 1
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	c.building_threat = func(_id: String) -> bool: return false
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_p: Vector3) -> bool: return false
	_inspect(c, "a", building)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", id)
	c.set_position("a", building.entrance - Vector3(0, 0, 1.0))
	c.enter_shelter("a")
	var report: Dictionary = c.barricade_resilience_status("a", id, 1, 0, 3.0)
	check(report.valid and not report.survives and report.time_to_breach_seconds == 0.0 and report.preparation.action == "reinforce" and report.preparation.target_attainable, "exposed entry has no resistance but reinforcement can prepare it")
	c.set_entry_closed("a", id, building.entrance, true)
	report = c.barricade_resilience_status("a", id, 1, 0, 2.0)
	check(report.max_integrity == 30.0 and report.projected_integrity == 6.0 and report.survives and is_equal_approx(report.time_to_breach_seconds, 2.5), "ordinary door forecast uses actual 30 point strength")
	c.set_entry_closed("a", id, building.entrance, false)
	report = c.barricade_resilience_status("a", id, 1, 1, 3.0)
	check(not report.survives and report.projected_integrity == 30.0 and report.time_to_breach_seconds == 0.0, "open door preserves material but provides no resistance")
	c.set_barricade("a", id, building.entrance)
	c.damage_barricade(id, 45.0)
	c.construction_rules.repair = {"scrap": 2, "paper": 1}
	a.session.inventory.scrap = 1
	a.session.inventory.paper = 1
	c.shelter.stash.scrap = 2
	c.shelter.stash.paper = 1
	var before: Dictionary = c.to_dict()
	report = c.barricade_resilience_status("a", id, 1, 1, 1.0)
	check(report.damage_per_second == 32.0 and report.damage == 32.0 and report.projected_integrity == 23.0, "mixed sustained attack adds existing ordinary and special rates")
	check(is_equal_approx(report.time_to_critical_seconds, 25.0 / 32.0) and is_equal_approx(report.time_to_breach_seconds, 55.0 / 32.0), "resilience estimates time to critical threshold and breach")
	check(report.preparation.batches == 1 and report.preparation.target_integrity == 62.0 and report.preparation.projected_integrity == 90.0 and report.preparation.after_attack == 58.0, "preventive repair rounds up to actual repair batches")
	check(report.preparation.materials.required == {"scrap": 2, "paper": 1} and report.preparation.materials.missing.is_empty(), "preventive budget includes carried and local stored materials")
	check(report.recovery.batches == 3 and report.recovery.materials.missing == {"scrap": 3, "paper": 1}, "postattack recovery reserve is independent of preventive plan")
	check(c.to_dict() == before, "resilience estimate changes no inventory or defense")
	var severe: Dictionary = c.barricade_resilience_status("a", id, 1, 1, 4.0)
	check(not severe.intact_survives and not severe.preparation.target_attainable and severe.recovery.action == "reinforce", "overwhelming attack exceeds even fully repaired defense")
	var idle: Dictionary = c.barricade_resilience_status("a", id, 0, 0, 100.0)
	check(idle.time_to_breach_seconds == null and idle.time_to_critical_seconds == null and idle.projected_integrity == 55.0, "zero attackers do not imply finite breach or passive wear")
	check(not c.barricade_resilience_status("a", id, -1, 0, 1.0).valid and not c.barricade_resilience_status("a", id, 0.5, 0, 1.0).valid and not c.barricade_resilience_status("a", id, true, 0, 1.0).valid and not c.barricade_resilience_status("a", id, 1, 0, NAN).valid, "malformed scenario parameters are rejected")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.barricade_resilience_status("a", id, 1, 1, 1.0) == report, "resilience scenario derives from checkpoint without live enemy claims")
	c.damage_barricade(id, 12.0)
	c.damage_barricade(id, 20.0)
	check(c.barricades[id].health == report.projected_integrity and c._entry_defense(id) == "critical", "actual combined damage agrees with hypothetical forecast")
	report = c.barricade_resilience_status("a", id, 1, 0, 23.0 / 12.0)
	c.damage_barricade(id, 23.0)
	check(not report.survives and report.projected_integrity == 0.0 and not c.barricades.has(id) and report.recovery.materials.required == {"scrap": 1}, "exact breach predicts reconstruction rather than repair")
	c.construction_rules.repair = {}
	c.set_entry_closed("a", id, building.entrance, true)
	c.set_barricade("a", id, building.entrance)
	c.damage_barricade(id, 80.0)
	report = c.barricade_resilience_status("a", id, 1, 0, 1.0)
	check(not report.preparation.materials.recipe_known and report.preparation.materials.required.is_empty(), "unknown repair recipe is not invented or treated as free")

func _test_egress(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	_empty(a.session)
	a.session.inventory.bed = 1
	a.session.inventory.scrap = 1
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[1])
	var threats := {"inside": false, "attack": false}
	c.building_threat = func(_id: String) -> bool: return threats.inside
	c.entry_under_attack = func(_id: String) -> bool: return threats.attack
	c.threat_at = func(_p: Vector3) -> bool: return false
	check(c.shelter_return_access_status(id).reason == "no_bed", "return access requires an installed bed")
	var before: Dictionary = c.to_dict()
	var report: Dictionary = c.shelter_egress_status(id, p)
	check(report.valid and report.geometry_reachable and report.can_exit_now and report.waypoints[0] == p and report.stairs_used == 0, "egress survey connects rear room to open ground entrance")
	var route_valid := true
	var measured := 0.0
	for i: int in range(1, report.waypoints.size()):
		var prev: Vector3 = report.waypoints[i - 1] - building.position
		var next: Vector3 = report.waypoints[i] - building.position
		route_valid = route_valid and c._egress_segment_clear(building, 0, Vector2(prev.x, prev.z), Vector2(next.x, next.z))
		measured += prev.distance_to(next)
	check(route_valid and is_equal_approx(measured, report.distance), "reported route segments respect walls slabs and clearance")
	check(c.to_dict() == before and c.shelter_egress_status(id, p) == report, "egress survey is deterministic and read-only")
	check(not c.shelter_egress_status(id, Vector3(NAN, 0, 0)).valid and not c.shelter_egress_status(id, p + Vector3(0, 3.2, 0)).valid and not c.shelter_egress_status("missing", p).valid, "egress rejects invalid origin floor and building")
	_inspect(c, "a", building)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", id)
	check(c.shelter_return_access_status(id) == report, "installed return point uses the same route geometry")
	c.set_position("a", building.entrance)
	c.set_entry_closed("a", id, building.entrance, true)
	report = c.shelter_return_access_status(id)
	check(report.geometry_reachable and not report.can_exit_now and report.entry_action == "open_door", "closed ordinary door requires opening despite reachable interior route")
	c.set_barricade("a", id, building.entrance)
	report = c.shelter_return_access_status(id)
	check(report.geometry_reachable and not report.can_exit_now and report.entry_action == "remove_reinforcement", "reinforced entry is not mistaken for a freely openable door")
	threats.attack = true
	check(c.shelter_return_access_status(id).reason == "security_under_attack", "live attack blocks clear exit recommendation")
	threats.attack = false
	c.damage_barricade(id, 100.0)
	check(c.shelter_return_access_status(id).can_exit_now, "breached entry restores geometric exit when threats clear")
	var half: Vector2 = building.size * 0.5
	building.walls.append({"floor": 0, "rect": Rect2(-half.x, 0.0, building.size.x, 0.3)})
	report = c.shelter_return_access_status(id)
	check(report.valid and not report.geometry_reachable and report.reason == "no_sampled_route", "continuous interior obstruction disconnects bed from entrance")
	building.walls.pop_back()
	var hospital: Dictionary = c.layout.hospital
	var top_room: Dictionary = hospital.rooms[10]
	var upper: Vector3 = c.layout.room_position(hospital, top_room)
	report = c.shelter_egress_status(hospital.id, upper)
	check(report.geometry_reachable and report.stairs_used == 2 and report.waypoints[-1].y == hospital.position.y, "hospital egress connects upper floor through both authored stairs")
	var stairs: Array = hospital.stairs.duplicate(true)
	hospital.stairs.pop_back()
	check(not c.shelter_egress_status(hospital.id, upper).geometry_reachable, "missing stair link isolates upper floor")
	hospital.stairs = stairs
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.shelter_return_access_status(id).geometry_reachable and not restored.shelter_return_access_status(id).can_exit_now, "checkpoint restores geometry but not previously confirmed clearance")
	restored.building_threat = func(_id: String) -> bool: return false
	check(restored.shelter_return_access_status(id).can_exit_now, "fresh clearance restores open entry recommendation")

func _test_team_egress(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var d: Dictionary = c.add_player("d")
	var scout: Dictionary = c.add_player("scout")
	_empty(a.session)
	a.session.inventory.bed = 1
	a.session.inventory.medicine = 1
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	var rear: Vector3 = c.layout.room_position(building, building.rooms[1])
	c.building_threat = func(_id: String) -> bool: return false
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_p: Vector3) -> bool: return false
	check(c.shelter_team_egress_status().reason == "no_shelter", "team egress requires active base")
	_inspect(c, "a", building)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", id)
	c.enter_shelter("a")
	c.set_position("b", p + Vector3(1, 0, 0))
	c.set_position("d", p - Vector3(1, 0, 0))
	var before: Dictionary = c.to_dict()
	var report: Dictionary = c.shelter_team_egress_status()
	check(report.valid and report.can_exit_now and report.members.size() == 3 and report.outside == ["scout"], "team survey distinguishes occupants from remote scout")
	check(report.all_routes_found and report.cargo == c.shelter_evacuation_status() and c.to_dict() == before, "people and cargo reports remain distinct and read-only")
	c.set_position("b", rear)
	var half: Vector2 = building.size * 0.5
	building.walls.append({"floor": 0, "rect": Rect2(-half.x, 0.0, building.size.x, 0.3)})
	report = c.shelter_team_egress_status()
	check(report.isolated == ["b"] and not report.all_routes_found and not report.can_exit_now and report.members.a.route.geometry_reachable, "team survey identifies isolated rear room without blocking unaffected occupants")
	building.walls.pop_back()
	c.set_position("b", p + Vector3(1, 0, 0))
	c.start_sleep("b")
	c.set_connected("d", false)
	report = c.shelter_team_egress_status()
	check(report.needs_wake == ["b"] and report.disconnected == ["d"] and report.all_routes_found and not report.can_exit_now, "sleep and disconnection remain blockers even with valid geometry")
	c.stop_sleep("b")
	c.set_connected("d", true)
	c.damage("b", 200.0)
	report = c.shelter_team_egress_status()
	check(report.needs_assistance == ["b"] and report.assistance.b == {"helper": "a", "action": "revive"} and not report.can_exit_now, "nearby medic is suggested for downed occupant")
	c.damage("d", 200.0)
	c.tick(1.0)
	b.down_remaining = 2.0
	report = c.shelter_team_egress_status()
	check(report.assistance.b == {"helper": "a", "action": "carry"} and report.unassigned == ["d"], "shorter casualty timer gets priority without duplicating helper")
	check(c.carry("a", "b"), "suggested immediate carry agrees with authoritative action")
	report = c.shelter_team_egress_status()
	check(report.members.b.status == "carried" and report.members.a.carrying == "b" and report.unassigned == ["d"], "already occupied carrier cannot assist another casualty")
	c.drop_carried("a")
	c.set_position("a", rear)
	report = c.shelter_team_egress_status()
	check(report.assistance.is_empty() and report.unassigned == ["b", "d"], "remote helper cannot be assigned immediate rescue")
	c.set_position("a", p)
	c.set_position("a", building.entrance)
	c.set_entry_closed("a", id, building.entrance, true)
	c.set_position("a", p)
	report = c.shelter_team_egress_status()
	check(report.all_routes_found and not report.can_exit_now and report.members.a.route.entry_action == "open_door", "closed entrance blocks team readiness independently of individual routes")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.shelter_team_egress_status().members.b.status == "needs_assistance", "team egress reconstructs casualties after checkpoint")
	restored.building_threat = func(_id: String) -> bool: return false
	restored.entry_under_attack = func(_id: String) -> bool: return false
	check(restored.shelter_team_egress_status() == report, "fresh clearance reproduces collective plan without saved reservations")
	c.setup(812)
	check(not c.shelter_team_egress_status().valid, "new campaign clears collective evacuation context")

func _test_rally(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var scout: Dictionary = c.add_player("scout")
	_empty(a.session)
	a.session.inventory.bed = 1
	a.session.inventory.scrap = 1
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[0])
	var threats := {"inside": false, "local": false, "bed": false}
	c.building_threat = func(_id: String) -> bool: return threats.inside
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(pos: Vector3) -> bool: return threats.local or (threats.bed and pos.distance_to(p) < 0.5)
	check(c.shelter_rally_status(["a"]).reason == "no_shelter", "rally requires active base")
	_inspect(c, "a", building)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", id)
	c.enter_shelter("a")
	var before: Dictionary = c.to_dict()
	var report: Dictionary = c.shelter_rally_status(["b", "a"])
	check(report.valid and report.candidates.size() == 6 and report.selected_index >= 0 and report.reason == "clear", "rally selects an exterior candidate with clear sampled approach")
	if report.selected_index < 0:
		return
	var point: Vector3 = report.point
	var index: int = report.selected_index
	check(report.missing == ["a", "b"] and report.members.a.inside and not report.members.has("scout") and report.return_reason == "team_not_gathered", "rally tracks selected survivors without including remote scout")
	check(c.to_dict() == before and c.shelter_rally_status(["a", "b"]) == report, "rally forecast is deterministic and read-only")
	check(not c.shelter_rally_status(["a", "a"]).valid and not c.shelter_rally_status(["missing"]).valid and not c.shelter_rally_status(["a"], 6).valid, "invalid rally selection rejected")
	c.set_position("a", point)
	c.set_position("b", point + Vector3(1, 0, 0))
	report = c.shelter_rally_status(["a", "b"], index)
	check(report.all_gathered and report.can_return and report.return_reason == "ready", "gathered active survivors have a clear sampled return")
	c.set_connected("b", false)
	check(c.shelter_rally_status(["a", "b"], index).return_reason == "member_unavailable", "disconnected member at rally prevents group return")
	c.set_connected("b", true)
	c.damage("b", 200.0)
	report = c.shelter_rally_status(["a", "b"], index)
	check(report.all_gathered and report.needs_assistance == ["b"] and report.return_reason == "assistance_required", "downed member counts as present but requires assistance")
	a.session.inventory.medicine = 1
	c.begin_revive("a", "b")
	check(c.hold_revive("a", "b", 3.0) and c.shelter_rally_status(["a", "b"], index).can_return, "actual revival resolves rally assistance blocker")
	threats.local = true
	report = c.shelter_rally_status(["a", "b"], index)
	check(report.point == point and report.reason == "local_threat" and not report.can_return and c.shelter_rally_status(["a", "b"]).selected_index == -1, "selected rally remains stable when approach becomes threatened")
	threats.local = false
	threats.inside = true
	check(c.shelter_rally_status(["a", "b"], index).return_reason == "security_infected", "interior infection blocks return despite clear exterior")
	threats.inside = false
	threats.bed = true
	check(c.shelter_rally_status(["a", "b"], index).return_reason == "local_threat", "return point threat independently blocks return")
	threats.bed = false
	c.set_position("a", building.entrance)
	c.set_entry_closed("a", id, building.entrance, true)
	c.set_position("a", point)
	check(c.shelter_rally_status(["a", "b"], index).return_reason == "open_door", "closed door requires action before return")
	c.set_position("a", building.entrance)
	c.set_entry_closed("a", id, building.entrance, false)
	c.set_position("a", point)
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.shelter_rally_status(["a", "b"], index).return_reason == "threat_unknown", "restored rally never assumes previous exterior clearance")
	restored.threat_at = func(_pos: Vector3) -> bool: return false
	restored.building_threat = func(_id: String) -> bool: return false
	check(restored.shelter_rally_status(["a", "b"], index) == c.shelter_rally_status(["a", "b"], index), "fresh observations reconstruct rally without persistent selection")
	var obstacle := Rect2(Vector2(building.entrance.x - 2.0, building.entrance.z + 1.0), Vector2(4.0, 4.0))
	c.layout.cliffs.append(obstacle)
	check(c.shelter_rally_status(["a", "b"], index).reason == "approach_obstructed", "terrain obstacle invalidates sampled exterior approach")
	c.layout.cliffs.pop_back()

func _test_contingency(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	_empty(a.session)
	_empty(b.session)
	a.session.inventory.bed = 1
	b.session.inventory.scrap = 1
	var primary: Dictionary = c.layout.buildings[0]
	var alternate: Dictionary = c.layout.buildings[1]
	var other: Dictionary = c.layout.buildings[2]
	var id: String = primary.id
	var aid: String = alternate.id
	var p: Vector3 = c.layout.room_position(primary, primary.rooms[0])
	var q: Vector3 = c.layout.room_position(alternate, alternate.rooms[0])
	var threats := {"primary": true, "alternate": false, "local": false}
	c.building_threat = func(site: String) -> bool: return threats.primary if site == id else threats.alternate if site == aid else true
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_p: Vector3) -> bool: return threats.local
	check(c.shelter_contingency_site_status("b", aid).reason == "no_primary_shelter", "contingency requires primary base")
	threats.primary = false
	_inspect(c, "a", primary)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", id)
	c.enter_shelter("a")
	c.shelter.stash.food = 5
	threats.primary = true
	check(c.shelter_contingency_site_status("b", id).reason == "primary_shelter" and c.shelter_contingency_site_status("b", aid).reason == "rooms_unchecked", "temporary refuge excludes primary and requires personal inspection")
	_inspect(c, "b", alternate)
	c.set_position("b", p)
	var before: Dictionary = c.to_dict()
	var plan: Dictionary = c.shelter_contingency_status("b", [other.id, aid, id, "missing"])
	check(plan.valid and plan.recommended_id == aid and plan.sites[0].recommended and plan.sites[0].reason == "travel_required", "contingency recommends inspected alternative despite primary invasion")
	check(plan.sites[1].reason == "security_infected" and plan.rejected.size() == 2 and c.to_dict() == before, "infected and invalid alternatives are excluded without campaign changes")
	check(not c.start_contingency_sleep("b", aid) and not c.shelter_contingency_status("b", [aid, aid]).valid, "remote or malformed contingency cannot authorize sleep")
	c.set_position("b", q)
	var report: Dictionary = c.shelter_contingency_site_status("b", aid)
	check(report.can_rest_now and report.point == q and report.route.geometry_reachable and not c.beds.has(aid), "inspected indoor refuge works without a second installed bed")
	check(c.shelter_contingency_site_status("a", aid).reason == "rooms_unchecked", "inspection evidence is personal to survivor")
	threats.alternate = true
	check(not c.start_contingency_sleep("b", aid) and c.shelter_contingency_site_status("b", aid).reason == "security_infected", "new infection invalidates refuge recommendation")
	threats.alternate = false
	threats.local = true
	check(c.shelter_contingency_site_status("b", aid).reason == "local_threat" and not c.start_contingency_sleep("b", aid), "local threat blocks contingency rest")
	threats.local = false
	c.threat_at = Callable()
	check(c.shelter_contingency_site_status("b", aid).reason == "threat_unknown", "missing local observation is not clearance")
	c.threat_at = func(_p: Vector3) -> bool: return threats.local
	c.set_position("b", alternate.entrance)
	c.set_entry_closed("b", aid, alternate.entrance, true)
	c.set_barricade("b", aid, alternate.entrance)
	c.set_position("b", q)
	check(c.shelter_contingency_site_status("b", aid).reason == "reinforced_exit", "refuge with reinforced exit needs removal before recommendation")
	c.damage_barricade(aid, 100.0)
	check(c.shelter_contingency_site_status("b", aid).reason == "rooms_unchecked", "breach invalidates temporary refuge inspection")
	_inspect(c, "b", alternate)
	c.set_position("b", q)
	check(c.start_contingency_sleep("b", aid) and b.sleeping and not b.session.in_shelter, "guarded contingency starts ordinary indoor camping")
	check(c.shelter.get("building", "") == id and c.shelter.position == p and c.shelter.stash.food == 5 and c.beds.size() == 1 and c.sleep_exposure("b") == 0.35, "temporary rest preserves primary depot bed and return anchor")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and not restored.players.b.sleeping and b.sleeping and restored.shelter.position == p and restored.shelter.stash.food == 5, "guarded refuge checkpoint resumes awake without new save state or base changes")
	threats.local = true
	c.tick(0.1)
	check(not b.sleeping, "local threat wakes temporary camper through existing sleep rules")

func _test_contingency_provisions(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var scout: Dictionary = c.add_player("scout")
	_empty(a.session)
	_empty(b.session)
	_empty(scout.session)
	a.session.inventory.bed = 1
	var primary: Dictionary = c.layout.buildings[0]
	var alternative: Dictionary = c.layout.buildings[1]
	var aid: String = alternative.id
	var p: Vector3 = c.layout.room_position(primary, primary.rooms[0])
	var q: Vector3 = c.layout.room_position(alternative, alternative.rooms[0])
	c.building_threat = func(_id: String) -> bool: return false
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_p: Vector3) -> bool: return false
	check(c.shelter_contingency_provision_status(["a"], aid, 0, 60, 0).reason == "no_primary_shelter", "portable contingency requires primary base context")
	_inspect(c, "a", primary)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", primary.id)
	c.enter_shelter("a")
	_inspect(c, "b", alternative)
	c.set_position("b", q)
	for session in [a.session, b.session]:
		session.hunger = 20.0
		session.thirst = 20.0
	a.session.inventory.food = 3
	a.session.inventory.water = 3
	b.session.inventory.food = 2
	b.session.inventory.water = 1
	b.session.xp = 8
	b.session.buy_skill("survival_1")
	c.shelter.stash.food = 10
	c.shelter.stash.water = 10
	var before: Dictionary = c.to_dict()
	var plan: Dictionary = c.shelter_contingency_provision_status(["b", "a"], aid, 60, 300, 90, 30)
	check(plan.valid and plan.total_minutes == 480 and plan.travel_and_buffer_minutes == 180 and plan.reserve == 20, "portable contingency budgets all travel stay and delay minutes")
	check(plan.members.a.water.required == 2 and plan.members.b.water.required == 2 and plan.members.b.food.required == 1, "portable contingency uses actual consumption and survival skill")
	check(plan.carried.water == 4 and plan.required.water == 4 and plan.shortfall.water == 1 and not plan.covered, "portable contingency rejects pooled surplus and ignores primary stock")
	check(plan.return_covered and plan.reason == "stay_shortfall" and is_equal_approx(plan.max_stay_minutes, 288.75) and plan.limiting_members == ["b"] and plan.members.b.limiting_kind == "water", "portable contingency identifies weakest survivor and sustainable stay")
	check(c.to_dict() == before and c.shelter_contingency_provision_status(["a", "b"], aid, 60, 300, 90, 30) == plan, "portable contingency is deterministic and read-only")
	check(not plan.members.has("scout"), "portable contingency excludes unselected survivors")
	check(c.shelter_contingency_provision_status(["a", "b"], aid, 60, 288, 90, 30).covered, "shortening stay preserves return reserve")
	var stranded: Dictionary = c.shelter_contingency_provision_status(["a", "b"], aid, 0, 0, 480, 0)
	check(not stranded.return_covered and stranded.max_stay_minutes == 0.0 and stranded.reason == "travel_reserve_shortfall", "portable contingency distinguishes insufficient return reserve")
	a.session.inventory.water -= 1
	b.session.inventory.water += 1
	var supplied: Dictionary = c.shelter_contingency_provision_status(["a", "b"], aid, 60, 300, 90, 30)
	check(supplied.covered and supplied.reason == "ready" and supplied.max_stay_minutes > 300.0 and supplied.limiting_members == ["a"], "actual redistribution resolves portable shortfall")
	check(not c.shelter_contingency_provision_status(["a", "a"], aid, 0, 60, 0).valid and not c.shelter_contingency_provision_status(["missing"], aid, 0, 60, 0).valid and not c.shelter_contingency_provision_status([], aid, 0, 60, 0).valid, "portable contingency rejects malformed team")
	check(not c.shelter_contingency_provision_status(["a"], primary.id, 0, 60, 0).valid and not c.shelter_contingency_provision_status(["a"], "missing", 0, 60, 0).valid, "portable contingency rejects invalid refuge")
	check(not c.shelter_contingency_provision_status(["a"], aid, NAN, 60, 0).valid and not c.shelter_contingency_provision_status(["a"], aid, 0, -1, 0).valid and not c.shelter_contingency_provision_status(["a"], aid, 1, 10080, 0).valid, "portable contingency rejects invalid durations")
	c.set_connected("b", false)
	var offline: Dictionary = c.shelter_contingency_provision_status(["a", "b"], aid, 0, 60, 0)
	check(not offline.valid and offline.blocked_members == ["b"], "portable contingency refuses silently dropping offline member")
	c.set_connected("b", true)
	check(c.start_contingency_sleep("b", aid), "portable contingency fixture starts temporary camping")
	var asleep: Dictionary = c.shelter_contingency_provision_status(["b"], aid, 0, 60, 0)
	check(asleep.valid and asleep.members.b.sleeping and asleep.members.b.water.required == 1, "temporary sleeping still needs portable water")
	var thirst_before: float = b.session.thirst
	var time_before: float = b.session.elapsed_minutes
	c.tick(1.0)
	var minutes: float = b.session.elapsed_minutes - time_before
	check(minutes > 0 and is_equal_approx(b.session.thirst, thirst_before - minutes * 0.16 * b.session.needs_drain_scale() / b.session.GAME_MINUTES_PER_SECOND), "temporary camping consumption matches forecast")
	c.stop_sleep("b")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK, "portable contingency checkpoint restores")
	restored.building_threat = func(_id: String) -> bool: return false
	check(restored.shelter_contingency_provision_status(["a", "b"], aid, 60, 300, 90, 30) == c.shelter_contingency_provision_status(["a", "b"], aid, 60, 300, 90, 30), "portable contingency forecast reconstructs from saved inventories")
	c.damage("b", 200.0)
	check(c.shelter_contingency_provision_status(["a", "b"], aid, 0, 60, 0).blocked_members == ["b"], "portable contingency flags downed members")

func _test_contingency_redistribution(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var scout: Dictionary = c.add_player("scout")
	_empty(a.session)
	_empty(b.session)
	_empty(scout.session)
	a.session.inventory.bed = 1
	var primary: Dictionary = c.layout.buildings[0]
	var alternate: Dictionary = c.layout.buildings[1]
	var aid: String = alternate.id
	var p: Vector3 = c.layout.room_position(primary, primary.rooms[0])
	var q: Vector3 = c.layout.room_position(alternate, alternate.rooms[0])
	c.building_threat = func(_id: String) -> bool: return false
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_p: Vector3) -> bool: return false
	_inspect(c, "a", primary)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", primary.id)
	_inspect(c, "b", alternate)
	for who: String in ["a", "b", "scout"]:
		c.set_position(who, q)
		c.players[who].session.hunger = 20.0
		c.players[who].session.thirst = 20.0
	a.session.inventory.food = 3
	a.session.inventory.water = 4
	scout.session.inventory.food = 2
	scout.session.inventory.water = 2
	c.shelter.stash.food = 10
	c.shelter.stash.water = 10
	var before: Dictionary = c.to_dict()
	var plan: Dictionary = c.shelter_contingency_redistribution_status(["scout", "b", "a"], aid, 60, 300, 90, 30)
	check(plan.valid and not plan.baseline.covered and plan.covered and plan.return_covered, "redistribution resolves portable supply gaps")
	check(plan.steps.size() == 3 and plan.steps[0] == {"sender": "a", "receiver": "b", "kind": "food", "count": 1} and plan.steps[1].kind == "water" and plan.steps[1].count == 1 and plan.steps[2].kind == "water" and plan.steps[2].count == 1, "redistribution prioritizes travel reserve before stay")
	check(plan.members.a.food == 2 and plan.members.a.water == 2 and plan.members.b.food == 1 and plan.members.b.water == 2, "redistribution preserves donor requirement")
	check(plan.moved == {"food": 1, "water": 2} and plan.members.scout.food == 2 and plan.members.scout.water == 2, "redistribution conserves provisions without unnecessary transfers")
	check(is_equal_approx(plan.max_stay_minutes, 345.0) and plan.max_stay_minutes > plan.baseline.max_stay_minutes, "redistribution improves collective autonomy")
	check(c.to_dict() == before and c.shelter_contingency_redistribution_status(["a", "b", "scout"], aid, 60, 300, 90, 30) == plan, "redistribution is deterministic and read-only")
	c.set_position("a", p)
	var remote: Dictionary = c.shelter_contingency_redistribution_status(["a", "b"], aid, 60, 300, 90, 30)
	check(remote.steps.is_empty() and not remote.covered and remote.shortfall.water == 2, "redistribution cannot transfer remotely or use depot")
	c.set_position("a", q)
	b.session.inventory.scrap = b.session.capacity
	var full: Dictionary = c.shelter_contingency_redistribution_status(["a", "b"], aid, 60, 300, 90, 30)
	check(full.steps.is_empty() and full.members.b.free == 0 and not full.covered, "redistribution respects full receiver capacity")
	b.session.inventory.scrap -= 2
	var partial: Dictionary = c.shelter_contingency_redistribution_status(["a", "b"], aid, 60, 300, 90, 30)
	check(partial.moved == {"food": 1, "water": 1} and partial.return_covered and not partial.covered and partial.members.b.free == 0, "redistribution spends limited slots on return first")
	b.session.inventory.scrap = 0
	check(c.start_contingency_sleep("b", aid), "redistribution fixture starts sleeping recipient")
	var asleep: Dictionary = c.shelter_contingency_redistribution_status(["a", "b"], aid, 60, 300, 90, 30)
	check(asleep.valid and not asleep.members.b.ready and asleep.steps.is_empty(), "redistribution does not plan transfers to sleeping survivors")
	c.stop_sleep("b")
	c.set_connected("b", false)
	check(not c.shelter_contingency_redistribution_status(["a", "b"], aid, 60, 300, 90, 30).valid, "redistribution rejects unavailable team members")
	c.set_connected("b", true)
	check(not c.shelter_contingency_redistribution_status(["a", "a"], aid, 0, 60, 0).valid and not c.shelter_contingency_redistribution_status(["a"], aid, NAN, 60, 0).valid, "redistribution inherits team and duration validation")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK, "redistribution checkpoint restores")
	restored.building_threat = func(_id: String) -> bool: return false
	check(restored.shelter_contingency_redistribution_status(["a", "b", "scout"], aid, 60, 300, 90, 30) == plan, "redistribution reconstructs from saved inventory and positions")
	var applied := true
	for step: Dictionary in plan.steps:
		applied = c.transfer(step.sender, step.receiver, step.kind, step.count) == step.count and applied
	check(applied and c.shelter.stash.food == 10 and c.shelter.stash.water == 10, "redistribution steps execute with existing transfer authority")
	var after: Dictionary = c.shelter_contingency_provision_status(["a", "b", "scout"], aid, 60, 300, 90, 30)
	check(after.covered and is_equal_approx(after.max_stay_minutes, plan.max_stay_minutes) and after.carried == plan.baseline.carried, "redistribution projection agrees with executed transfers")
	var settled: Dictionary = c.shelter_contingency_redistribution_status(["a", "b", "scout"], aid, 60, 300, 90, 30)
	check(settled.covered and settled.steps.is_empty(), "redistribution does not move supplies after needs are covered")
	a.session.inventory.water = 2
	b.session.inventory.water = 0
	scout.session.inventory.water = 2
	var scarce: Dictionary = c.shelter_contingency_redistribution_status(["a", "b", "scout"], aid, 60, 300, 90, 30)
	check(scarce.steps.is_empty() and scarce.shortfall.water == 2 and not scarce.return_covered, "redistribution reports scarcity rather than consuming donor reserve")

func _test_contingency_rest_guard(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	_empty(a.session)
	_empty(b.session)
	a.session.inventory.bed = 1
	a.session.inventory.scrap = 1
	var primary: Dictionary = c.layout.buildings[0]
	var alternate: Dictionary = c.layout.buildings[1]
	var aid: String = alternate.id
	var p: Vector3 = c.layout.room_position(primary, primary.rooms[0])
	var q: Vector3 = c.layout.room_position(alternate, alternate.rooms[0])
	var threats := {"primary": false, "refuge": false, "attack": false, "local": false}
	c.building_threat = func(site: String) -> bool: return threats.refuge if site == aid else threats.primary
	c.entry_under_attack = func(site: String) -> bool: return site == aid and threats.attack
	c.threat_at = func(_p: Vector3) -> bool: return threats.local
	_inspect(c, "a", primary)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", primary.id)
	_inspect(c, "b", alternate)
	c.set_position("b", q)
	var ready: Dictionary = c.shelter_contingency_rest_status("b", aid)
	check(ready.valid and ready.safe_to_rest and ready.can_exit_now and not ready.guarded, "refuge rest assessment confirms actual clear route")
	check(c.start_contingency_sleep("b", aid) and c.shelter_contingency_rest_status("b", aid).guarded, "refuge guard is enabled by explicit rest")
	threats.primary = true
	c.tick(0.1)
	check(b.sleeping, "refuge guard is independent of primary invasion")
	c.set_position("a", q)
	check(c.start_sleep("a"), "refuge guard fixture starts ordinary camper")
	threats.refuge = true
	var unsafe: Dictionary = c.shelter_contingency_rest_status("b", aid)
	check(unsafe.must_wake and unsafe.reason == "security_infected" and unsafe.route.geometry_reachable and not unsafe.can_exit_now, "refuge invasion reports evacuation geometry but no safe exit")
	var before_time: float = c.elapsed_minutes
	c.tick(0.1)
	check(not b.sleeping and a.sleeping and is_equal_approx(c.elapsed_minutes - before_time, 0.15), "refuge invasion wakes guarded sleeper before acceleration without changing ordinary camping")
	check(not b.has("contingency_sleep") and not c.start_contingency_sleep("b", aid), "refuge guard clears on wake and rejects unsafe restart")
	threats.refuge = false
	check(c.start_contingency_sleep("b", aid), "refuge guard allows fresh clearance")
	var checkpoint: Dictionary = c.to_dict()
	var restored = c.get_script().new()
	check(checkpoint.version == 6 and restored.apply_dict(checkpoint) == OK and restored.players.a.sleeping and not restored.players.b.sleeping and b.sleeping, "refuge guard checkpoint wakes only guarded sleeper on reload")
	check(not restored.start_contingency_sleep("b", aid), "refuge guard reload requires fresh callbacks")
	restored.building_threat = func(_id: String) -> bool: return false
	restored.threat_at = func(_p: Vector3) -> bool: return false
	check(restored.start_contingency_sleep("b", aid), "refuge guard can be reauthorized after reload")
	c.building_threat = Callable()
	c.tick(0.1)
	check(not b.sleeping and a.sleeping, "refuge guard wakes when building observation disappears")
	c.building_threat = func(site: String) -> bool: return threats.refuge if site == aid else threats.primary
	check(c.start_contingency_sleep("b", aid), "refuge guard restarts with known building state")
	c.threat_at = Callable()
	c.tick(0.1)
	check(not b.sleeping and a.sleeping, "refuge guard wakes when local observation disappears")
	c.threat_at = func(_p: Vector3) -> bool: return threats.local
	c.stop_sleep("a")
	c.set_position("a", alternate.entrance)
	check(c.set_entry_closed("a", aid, alternate.entrance, true) and c.start_contingency_sleep("b", aid), "refuge guard permits ordinary closed door")
	var closed: Dictionary = c.shelter_contingency_rest_status("b", aid)
	check(closed.safe_to_rest and closed.route.entry_action == "open_door" and not closed.can_exit_now, "refuge evacuation identifies door opening requirement")
	threats.attack = true
	c.tick(0.1)
	check(not b.sleeping and c.shelter_contingency_rest_status("b", aid).reason == "security_under_attack", "refuge guard wakes during entrance assault")
	threats.attack = false
	check(c.start_contingency_sleep("b", aid) and c.set_barricade("a", aid, alternate.entrance), "refuge guard fixture reinforces occupied exit")
	c.tick(0.1)
	check(not b.sleeping and c.shelter_contingency_rest_status("b", aid).route.entry_action == "remove_reinforcement", "refuge guard wakes if reinforcement blocks exit")
	c.damage_barricade(aid, 100.0)
	_inspect(c, "b", alternate)
	c.set_position("b", q)
	check(c.set_entry_closed("a", aid, alternate.entrance, true) and c.start_contingency_sleep("b", aid), "refuge guard fixture restores inspectable refuge")
	c.damage_barricade(aid, 30.0)
	check(not b.sleeping and not b.has("contingency_sleep") and c.shelter_contingency_rest_status("b", aid).reason == "rooms_unchecked", "refuge breach immediately wakes guarded sleeper and invalidates inspection")
	_inspect(c, "b", alternate)
	c.set_position("b", q)
	check(c.start_contingency_sleep("b", aid), "refuge guard can resume after reinspection")
	threats.local = true
	var local: Dictionary = c.shelter_contingency_rest_status("b", aid)
	c.tick(0.1)
	check(local.must_wake and local.reason == "local_threat" and not local.can_exit_now and not b.sleeping, "refuge guard handles local threat without claiming safe escape")
	threats.local = false
	check(c.start_contingency_sleep("b", aid), "refuge guard starts for disconnect fixture")
	c.set_connected("b", false)
	check(not b.sleeping and not b.has("contingency_sleep"), "refuge guard clears on disconnect")
	c.set_connected("b", true)
	check(c.start_contingency_sleep("b", aid), "refuge guard starts for movement fixture")
	c.set_position("b", p)
	check(not b.sleeping and not b.has("contingency_sleep") and not c.shelter_contingency_rest_status("b", aid).valid, "refuge guard clears on movement and rejects remote route")

func _test_contingency_watch(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var scout: Dictionary = c.add_player("scout")
	_empty(a.session)
	_empty(b.session)
	_empty(scout.session)
	a.session.inventory.bed = 1
	var primary: Dictionary = c.layout.buildings[0]
	var alternate: Dictionary = c.layout.buildings[1]
	var aid: String = alternate.id
	var p: Vector3 = c.layout.room_position(primary, primary.rooms[0])
	var q: Vector3 = c.layout.room_position(alternate, alternate.rooms[0])
	var threats := {"refuge": false}
	c.building_threat = func(site: String) -> bool: return site == aid and threats.refuge
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_p: Vector3) -> bool: return false
	_inspect(c, "a", primary)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", primary.id)
	for who: String in ["a", "b", "scout"]:
		_inspect(c, who, alternate)
		c.set_position(who, q)
		c.players[who].session.hunger = 20.0
		c.players[who].session.thirst = 20.0
		c.players[who].session.inventory.food = 2
		c.players[who].session.inventory.water = 2
	var before: Dictionary = c.to_dict()
	var plan: Dictionary = c.shelter_contingency_watch_status(["scout", "b", "a"], aid, 60.0)
	check(plan.valid and plan.all_ready and plan.cycle_covered and plan.cycle_minutes == 180.0 and plan.reason == "ready", "watch rotation budgets entire cycle")
	check(plan.shifts == [{"watcher": "a", "sleepers": ["b", "scout"], "start_offset_minutes": 0.0, "end_offset_minutes": 60.0}, {"watcher": "b", "sleepers": ["a", "scout"], "start_offset_minutes": 60.0, "end_offset_minutes": 120.0}, {"watcher": "scout", "sleepers": ["a", "b"], "start_offset_minutes": 120.0, "end_offset_minutes": 180.0}], "watch rotation assigns one awake survivor in each shift")
	check(plan.members.a.watch_minutes == 60.0 and plan.members.b.rest_minutes == 120.0 and plan.members.scout.rest_minutes == 120.0, "watch rotation gives equal scheduled rest")
	check(c.to_dict() == before and c.shelter_contingency_watch_status(["a", "b", "scout"], aid, 60.0) == plan, "watch rotation deterministic and read-only")
	check(not c.shelter_contingency_watch_status(["a"], aid, 60.0).valid and not c.shelter_contingency_watch_status(["a", "a"], aid, 60.0).valid and not c.shelter_contingency_watch_status(["a", "b"], aid, NAN).valid and not c.shelter_contingency_watch_status(["a", "b"], aid, 361.0).valid, "watch rotation rejects invalid teams and shifts")
	b.session.inventory.water = 0
	var scarce: Dictionary = c.shelter_contingency_watch_status(["a", "b", "scout"], aid, 60.0)
	check(scarce.all_ready and not scarce.cycle_covered and scarce.reason == "supplies_required", "watch rotation reports supply shortage separately from readiness")
	b.session.inventory.water = 2
	c.set_position("a", p)
	var remote: Dictionary = c.shelter_contingency_watch_status(["a", "b"], aid, 60.0)
	check(remote.valid and not remote.all_ready and remote.shifts.is_empty() and remote.blocked_members.has("a"), "watch rotation blocks remote member")
	check(not c.start_contingency_watch_sleep("b", "a", aid, 60.0) and not c.start_contingency_watch_sleep("b", "b", aid, 60.0), "watch sleep rejects remote or self watcher")
	c.set_position("a", q)
	check(c.start_contingency_watch_sleep("b", "a", aid, 1.5) and c.start_contingency_watch_sleep("scout", "a", aid, 1.5), "watch sleep starts individual timed shifts")
	var report: Dictionary = c.shelter_contingency_rest_status("b", aid)
	check(report.guarded and report.watcher == "a" and report.watcher_ready and not a.sleeping and not report.must_wake, "watch sleep keeps watcher awake without commanding watcher")
	var target: float = b.sleep_target
	check(not c.start_sleep("b") and b.sleep_target == target, "watch sleep cannot be extended by ordinary sleep")
	var current: float = c.elapsed_minutes
	c.tick(0.5)
	check(b.sleeping and scout.sleeping and is_equal_approx(c.elapsed_minutes - current, 0.75), "watch sleep uses normal time with awake watcher")
	c.tick(0.5)
	check(not b.sleeping and not scout.sleeping and not b.has("contingency_watcher") and is_equal_approx(c.elapsed_minutes, target), "watch sleep expires exactly and clears watcher binding")
	check(c.start_contingency_watch_sleep("a", "b", aid, 60.0), "watch sleep supports explicit handoff")
	c.set_position("b", p)
	var lost: Dictionary = c.shelter_contingency_rest_status("a", aid)
	c.tick(0.1)
	check(lost.must_wake and lost.reason == "watcher_unavailable" and not a.sleeping, "watch sleep interrupted when watcher leaves refuge")
	c.set_position("b", q)
	check(c.start_contingency_watch_sleep("a", "b", aid, 60.0) and c.start_sleep("b"), "watch sleep fixture allows watcher to choose sleep")
	c.tick(0.1)
	check(not a.sleeping and b.sleeping, "watch sleep wakes dependent when watcher sleeps")
	c.stop_sleep("b")
	check(c.start_contingency_watch_sleep("a", "b", aid, 60.0), "watch sleep starts for checkpoint fixture")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and not restored.players.a.sleeping and not restored.players.a.has("contingency_watcher") and a.sleeping, "watch sleep checkpoint preserves v6 and requires new shift")
	c.set_connected("b", false)
	c.tick(0.1)
	check(not a.sleeping and not a.has("contingency_watcher"), "watch sleep wakes when watcher disconnects")
	c.set_connected("b", true)
	check(c.start_contingency_watch_sleep("a", "b", aid, 60.0), "watch sleep starts after watcher reconnects")
	threats.refuge = true
	c.tick(0.1)
	check(not a.sleeping and not c.start_contingency_watch_sleep("a", "b", aid, 60.0), "watch sleep respects live refuge invasion")
	threats.refuge = false
	check(c.start_contingency_watch_sleep("a", "b", aid, 60.0), "watch sleep starts after fresh clearance")
	c.damage("b", 200.0)
	c.tick(0.1)
	check(not a.sleeping and b.status == "downed", "watch sleep wakes when watcher is downed")

func _test_contingency_watch_posts(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	_empty(a.session)
	_empty(b.session)
	a.session.inventory.bed = 1
	a.session.inventory.scrap = 1
	var primary: Dictionary = c.layout.buildings[0]
	var alternate: Dictionary = c.layout.buildings[1]
	var aid: String = alternate.id
	var p: Vector3 = c.layout.room_position(primary, primary.rooms[0])
	var q: Vector3 = c.layout.room_position(alternate, alternate.rooms[0])
	var threats := {"refuge": false, "attack": false, "local": false}
	c.building_threat = func(site: String) -> bool: return site == aid and threats.refuge
	c.entry_under_attack = func(site: String) -> bool: return site == aid and threats.attack
	c.threat_at = func(_point: Vector3) -> bool: return threats.local
	check(not c.shelter_contingency_watch_posts("b", aid).valid, "watch posts require alternate refuge context")
	_inspect(c, "a", primary)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", primary.id)
	check(c.shelter_contingency_watch_posts("b", aid).reason == "rooms_unchecked", "watch posts require personal room inspection")
	_inspect(c, "b", alternate)
	c.set_position("b", p)
	var before: Dictionary = c.to_dict()
	var plan: Dictionary = c.shelter_contingency_watch_posts("b", aid)
	check(plan.valid and plan.reason == "ready" and plan.candidates.size() == 6 and plan.recommended_index >= 0, "watch posts survey six bounded entry positions")
	if plan.recommended_index < 0:
		return
	var post: Dictionary = plan.candidates[plan.recommended_index]
	var point: Vector3 = post.position
	check(post.recommended and post.visible_samples == 3 and post.blind_samples.is_empty() and post.route.geometry_reachable, "watch post needs three clear interior samples and retreat geometry")
	check(not plan.can_watch_here and plan.modeled_entries == 1 and not plan.exterior_assessed, "remote watch preview does not claim actual or exterior coverage")
	check(c.to_dict() == before and c.shelter_contingency_watch_posts("b", aid) == plan, "watch posts deterministic and read-only")
	check(not c.shelter_contingency_watch_posts("missing", aid).valid and not c.shelter_contingency_watch_posts("b", primary.id).valid and not c.shelter_contingency_watch_posts("b", "missing").valid, "watch posts reject invalid actor and site")
	c.set_position("b", point)
	var present: Dictionary = c.shelter_contingency_watch_posts("b", aid)
	check(present.can_watch_here and present.current.position == point and present.point == point, "watch posts recognize actual position and nearest candidate")
	threats.local = true
	var local: Dictionary = c.shelter_contingency_watch_posts("b", aid)
	check(not local.can_watch_here and local.current.reason == "local_threat" and local.recommended_index == -1, "watch posts reject live local threat")
	threats.local = false
	c.threat_at = Callable()
	check(c.shelter_contingency_watch_posts("b", aid).current.reason == "threat_unknown", "watch posts require fresh local observation")
	c.threat_at = func(_point: Vector3) -> bool: return threats.local
	threats.refuge = true
	check(c.shelter_contingency_watch_posts("b", aid).current.reason == "security_infected" and not c.shelter_contingency_watch_posts("b", aid).can_watch_here, "watch posts distinguish geometry from live infection")
	threats.refuge = false
	c.set_position("a", alternate.entrance)
	check(c.set_entry_closed("a", aid, alternate.entrance, true), "watch posts fixture closes ordinary door")
	var closed: Dictionary = c.shelter_contingency_watch_posts("b", aid)
	check(closed.can_watch_here and closed.door_blocks_exterior and not closed.exterior_assessed and closed.current.route.entry_action == "open_door", "watch posts flag door obstruction and opening requirement")
	threats.attack = true
	check(c.shelter_contingency_watch_posts("b", aid).current.reason == "security_under_attack", "watch posts reject entrance under attack")
	threats.attack = false
	check(c.set_barricade("a", aid, alternate.entrance), "watch posts fixture reinforces entry")
	check(c.shelter_contingency_watch_posts("b", aid).current.reason == "reinforced_exit", "watch posts reject exit requiring reinforcement removal")
	c.damage_barricade(aid, 100.0)
	_inspect(c, "b", alternate)
	c.set_position("b", point)
	var origin: Vector3 = alternate.position
	var entry: Vector3 = alternate.entrance
	var sample_z: float = entry.z - origin.z - 0.5
	alternate.walls.append({"floor": 0, "rect": Rect2(-1.1, sample_z - 0.1, 0.2, 0.2)})
	var blind: Dictionary = c.shelter_contingency_watch_posts("b", aid)
	check(blind.current.visible_samples == 2 and blind.current.blind_samples.size() == 1 and blind.current.reason == "partial_coverage" and not blind.can_watch_here, "watch posts detect individual blind entrance sample")
	alternate.walls.pop_back()
	var local_point := Vector2(point.x - origin.x, point.z - origin.z)
	alternate.walls.append({"floor": 0, "rect": Rect2(local_point - Vector2(0.1, 0.1), Vector2(0.2, 0.2))})
	check(c.shelter_contingency_watch_posts("b", aid).current.reason == "obstructed", "watch posts reject occupied wall footprint")
	alternate.walls.pop_back()
	alternate.walls.append({"floor": 0, "rect": Rect2(-alternate.size.x * 0.5, sample_z - 1.0, alternate.size.x, 0.3)})
	check(c.shelter_contingency_watch_posts("b", aid).current.reason == "no_escape_route", "watch posts reject disconnected retreat")
	alternate.walls.pop_back()
	b.session.inventory.bed = 1
	check(c.place_bed("b", point), "watch posts fixture installs alternate bed")
	check(c.shelter_contingency_watch_posts("b", aid).current.reason == "bed_obstructed", "watch posts do not occupy installed bed")
	check(c.pickup_bed("b", aid), "watch posts fixture removes alternate bed")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK, "watch posts checkpoint restores")
	restored.building_threat = func(_id: String) -> bool: return false
	restored.threat_at = func(_point: Vector3) -> bool: return false
	check(restored.shelter_contingency_watch_posts("b", aid) == c.shelter_contingency_watch_posts("b", aid), "watch posts reconstruct from checkpoint without new state")
	c.set_position("b", q)
	check(c.start_contingency_sleep("b", aid) and not c.shelter_contingency_watch_posts("b", aid).valid, "watch posts reject sleeping actor")
	c.stop_sleep("b")

func _test_contingency_post_sleep(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var scout: Dictionary = c.add_player("scout")
	_empty(a.session)
	_empty(b.session)
	_empty(scout.session)
	a.session.inventory.bed = 1
	var primary: Dictionary = c.layout.buildings[0]
	var alternate: Dictionary = c.layout.buildings[1]
	var aid: String = alternate.id
	var p: Vector3 = c.layout.room_position(primary, primary.rooms[0])
	var q: Vector3 = c.layout.room_position(alternate, alternate.rooms[0])
	c.building_threat = func(_id: String) -> bool: return false
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_point: Vector3) -> bool: return false
	_inspect(c, "a", primary)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", primary.id)
	for who: String in ["a", "b", "scout"]:
		_inspect(c, who, alternate)
		c.set_position(who, q)
	var plan: Dictionary = c.shelter_contingency_watch_posts("a", aid)
	check(plan.recommended_index >= 0, "post sleep fixture finds surveyed post")
	if plan.recommended_index < 0:
		return
	var index: int = plan.recommended_index
	var point: Vector3 = plan.point
	c.set_position("a", p)
	var before: Dictionary = c.to_dict()
	check(not c.start_contingency_post_sleep("b", "a", aid, 60.0, index) and c.to_dict() == before, "post sleep rejects remote watcher without mutation")
	c.set_position("a", point)
	check(not c.start_contingency_post_sleep("b", "a", aid, 60.0, -1) and not c.start_contingency_post_sleep("b", "a", aid, 60.0, 6) and not c.start_contingency_post_sleep("b", "a", aid, NAN, index) and not c.start_contingency_post_sleep("a", "a", aid, 60.0, index), "post sleep rejects invalid index duration and self watch")
	check(c.start_contingency_post_sleep("b", "a", aid, 60.0, index) and c.start_contingency_watch_sleep("scout", "a", aid, 60.0), "post sleep supports explicit binding alongside ordinary watch")
	var report: Dictionary = c.shelter_contingency_rest_status("b", aid)
	check(report.watch_post_index == index and report.watch_post_reason == "ready" and report.watcher_ready and report.safe_to_rest and a.position == point and not a.sleeping, "post sleep reports binding without moving or locking watcher")
	check(c.shelter_contingency_rest_status("scout", aid).watch_post_index == -1, "post sleep leaves ordinary watch unbound")
	c.set_position("a", point + Vector3(0.1, 0, 0))
	c.tick(0.1)
	check(b.sleeping and scout.sleeping, "post sleep tolerates small movement with intact coverage")
	var other: Vector3 = point + Vector3(0, 0, -1.0)
	c.set_position("a", other)
	var lost: Dictionary = c.shelter_contingency_rest_status("b", aid)
	check(lost.must_wake and lost.watch_post_reason == "watcher_off_post" and not lost.watcher_ready, "post sleep detects watcher beyond post tolerance")
	var time_before: float = c.elapsed_minutes
	c.tick(0.1)
	check(not b.sleeping and scout.sleeping and not b.has("contingency_watch_post") and is_equal_approx(c.elapsed_minutes - time_before, 0.15), "post sleep wakes only dependent bound to abandoned post")
	check(not c.start_contingency_post_sleep("b", "a", aid, 60.0, index), "post sleep cannot restart while watcher remains off post")
	c.set_position("a", point)
	check(c.start_contingency_post_sleep("b", "a", aid, 60.0, index), "post sleep accepts watcher returning to surveyed post")
	var sample_z: float = alternate.entrance.z - alternate.position.z - 0.5
	alternate.walls.append({"floor": 0, "rect": Rect2(-1.1, sample_z - 0.1, 0.2, 0.2)})
	var blind: Dictionary = c.shelter_contingency_rest_status("b", aid)
	check(blind.must_wake and blind.watch_post_reason == "partial_coverage", "post sleep detects lost sight sample during shift")
	c.tick(0.1)
	check(not b.sleeping and scout.sleeping and not c.start_contingency_post_sleep("b", "a", aid, 60.0, index), "post sleep interrupts blind watch and rejects stale preview")
	alternate.walls.pop_back()
	c.stop_sleep("scout")
	check(c.start_contingency_post_sleep("b", "a", aid, 60.0, index), "post sleep starts after restored coverage")
	scout.session.inventory.bed = 1
	c.set_position("scout", point)
	check(c.place_bed("scout", point), "post sleep fixture places new obstruction")
	var obstructed: Dictionary = c.shelter_contingency_rest_status("b", aid)
	c.tick(0.1)
	check(obstructed.must_wake and obstructed.watch_post_reason == "bed_obstructed" and not b.sleeping, "post sleep wakes when bed obstructs watch position")
	check(c.pickup_bed("scout", aid), "post sleep fixture clears obstruction")
	c.set_position("scout", q)
	check(c.start_contingency_post_sleep("b", "a", aid, 60.0, index), "post sleep starts after obstacle removed")
	c.threat_at = func(at: Vector3) -> bool: return at.is_equal_approx(point)
	c.tick(0.1)
	check(not b.sleeping and not a.sleeping, "post sleep wakes when watcher alone faces local threat")
	c.threat_at = func(_point: Vector3) -> bool: return false
	check(c.start_contingency_post_sleep("b", "a", aid, 1.5, index), "post sleep starts short timed shift")
	var target: float = b.sleep_target
	var saved: Dictionary = c.to_dict()
	var restored = c.get_script().new()
	check(saved.version == 6 and restored.apply_dict(saved) == OK and not restored.players.b.sleeping and not restored.players.b.has("contingency_watch_post") and b.sleeping, "post sleep retains v6 checkpoint contract")
	c.tick(1.0)
	check(not b.sleeping and not b.has("contingency_watch_post") and is_equal_approx(c.elapsed_minutes, target), "post sleep expires and clears binding")
	check(c.start_contingency_post_sleep("b", "a", aid, 60.0, index), "post sleep starts for disconnect fixture")
	c.set_connected("a", false)
	c.tick(0.1)
	check(not b.sleeping and not b.has("contingency_watch_post"), "post sleep wakes when bound watcher disconnects")

func _test_contingency_watch_handoff(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var relief: Dictionary = c.add_player("relief")
	var scout: Dictionary = c.add_player("scout")
	var other: Dictionary = c.add_player("other")
	var camper: Dictionary = c.add_player("camper")
	for record: Dictionary in [a, b, relief, scout, other, camper]:
		_empty(record.session)
	a.session.inventory.bed = 1
	var primary: Dictionary = c.layout.buildings[0]
	var alternate: Dictionary = c.layout.buildings[1]
	var aid: String = alternate.id
	var p: Vector3 = c.layout.room_position(primary, primary.rooms[0])
	var q: Vector3 = c.layout.room_position(alternate, alternate.rooms[0])
	var threats := {"refuge": false}
	c.building_threat = func(site: String) -> bool: return site == aid and threats.refuge
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_point: Vector3) -> bool: return false
	_inspect(c, "a", primary)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", primary.id)
	for who: String in ["a", "b", "relief", "scout", "other", "camper"]:
		_inspect(c, who, alternate)
		c.set_position(who, q)
	var posts: Dictionary = c.shelter_contingency_watch_posts("a", aid)
	check(posts.recommended_index >= 0, "watch handoff fixture finds surveyed post")
	if posts.recommended_index < 0:
		return
	var index: int = posts.recommended_index
	var point: Vector3 = posts.point
	c.set_position("a", point)
	c.set_position("relief", point)
	check(c.shelter_contingency_handoff_status("a", "relief", aid).reason == "no_dependents", "watch handoff requires active dependents")
	check(not c.shelter_contingency_handoff_status("a", "a", aid).valid and not c.shelter_contingency_handoff_status("a", "missing", aid).valid and not c.shelter_contingency_handoff_status("a", "relief", primary.id).valid, "watch handoff rejects invalid watchers and refuge")
	check(c.start_contingency_post_sleep("b", "a", aid, 60.0, index) and c.start_contingency_watch_sleep("scout", "a", aid, 90.0) and c.start_contingency_watch_sleep("camper", "other", aid, 120.0), "watch handoff fixture starts mixed dependent shifts")
	c.tick(1.0)
	var before: Dictionary = c.to_dict()
	var status: Dictionary = c.shelter_contingency_handoff_status("a", "relief", aid)
	check(status.valid and status.can_handoff and status.dependents.size() == 2 and status.dependents[0].identity == "b" and status.dependents[1].identity == "scout", "watch handoff selects only outgoing watcher dependents")
	check(status.dependents[0].post_index == index and status.dependents[1].post_index == -1 and is_equal_approx(status.dependents[0].remaining_minutes, 58.5) and is_equal_approx(status.dependents[1].remaining_minutes, 88.5), "watch handoff reports original posts and remaining durations")
	check(c.to_dict() == before and b.contingency_watcher == "a" and scout.contingency_watcher == "a", "watch handoff preview is read-only")
	c.set_position("relief", point + Vector3(0, 0, -1.0))
	var off_post: Dictionary = c.shelter_contingency_handoff_status("a", "relief", aid)
	check(not off_post.can_handoff and off_post.blocked.get("b") == "incoming_watcher_off_post", "watch handoff rejects substitute outside bound post")
	check(not c.handoff_contingency_watch("a", "relief", aid) and b.contingency_watcher == "a" and scout.contingency_watcher == "a", "watch handoff failure leaves entire group unchanged")
	c.set_position("relief", point)
	var sample_z: float = alternate.entrance.z - alternate.position.z - 0.5
	alternate.walls.append({"floor": 0, "rect": Rect2(-1.1, sample_z - 0.1, 0.2, 0.2)})
	check(not c.handoff_contingency_watch("a", "relief", aid) and b.contingency_watcher == "a", "watch handoff revalidates sight coverage before transfer")
	alternate.walls.pop_back()
	c.set_connected("relief", false)
	check(c.shelter_contingency_handoff_status("a", "relief", aid).reason == "incoming_unavailable", "watch handoff rejects disconnected substitute")
	c.set_connected("relief", true)
	check(not c.handoff_contingency_watch("a", "b", aid), "watch handoff cannot assign sleeping dependent as watcher")
	threats.refuge = true
	check(not c.handoff_contingency_watch("a", "relief", aid) and b.contingency_watcher == "a", "watch handoff rejects live refuge invasion")
	threats.refuge = false
	c.set_position("a", point + Vector3(0, 0, -1.0))
	check(c.shelter_contingency_handoff_status("a", "relief", aid).blocked.get("b") == "outgoing_watcher_off_post", "watch handoff cannot retrospectively repair lost coverage")
	c.set_position("a", point)
	var b_target: float = b.sleep_target
	var scout_target: float = scout.sleep_target
	var camper_target: float = camper.sleep_target
	var at: float = c.elapsed_minutes
	check(c.handoff_contingency_watch("a", "relief", aid), "watch handoff applies complete validated group")
	check(b.sleeping and scout.sleeping and b.contingency_watcher == "relief" and scout.contingency_watcher == "relief" and b.contingency_watch_post == index and not scout.has("contingency_watch_post"), "watch handoff preserves post binding and ordinary watch mode")
	check(b.sleep_target == b_target and scout.sleep_target == scout_target and c.elapsed_minutes == at and camper.contingency_watcher == "other" and camper.sleep_target == camper_target, "watch handoff preserves deadlines time and unrelated dependents")
	check(c.shelter_contingency_handoff_status("a", "relief", aid).reason == "no_dependents" and not c.handoff_contingency_watch("a", "relief", aid), "watch handoff cannot replay completed transfer")
	c.set_position("a", p)
	c.tick(0.1)
	check(b.sleeping and scout.sleeping and camper.sleeping, "watch handoff permits outgoing watcher to depart without waking team")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and not restored.players.b.sleeping and not restored.players.scout.sleeping and not restored.players.b.has("contingency_watcher"), "watch handoff keeps existing transient checkpoint contract")
	c.set_connected("relief", false)
	c.tick(0.1)
	check(not b.sleeping and not scout.sleeping and camper.sleeping, "watch handoff transfers live wake responsibility to replacement only")
	c.stop_sleep("camper")

func _test_contingency_watch_reserves(c) -> void:
	c.setup(812)
	for who: String in ["a", "b", "other", "camper", "r1", "r2", "solo"]:
		var record: Dictionary = c.add_player(who)
		_empty(record.session)
	var a: Dictionary = c.players.a
	var b: Dictionary = c.players.b
	var camper: Dictionary = c.players.camper
	a.session.inventory.bed = 1
	var primary: Dictionary = c.layout.buildings[0]
	var alternate: Dictionary = c.layout.buildings[1]
	var aid: String = alternate.id
	var p: Vector3 = c.layout.room_position(primary, primary.rooms[0])
	var q: Vector3 = c.layout.room_position(alternate, alternate.rooms[0])
	var rear: Vector3 = c.layout.room_position(alternate, alternate.rooms[1])
	var threats := {"refuge": false}
	c.building_threat = func(site: String) -> bool: return site == aid and threats.refuge
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_point: Vector3) -> bool: return false
	check(not c.shelter_contingency_watch_reserve_status(aid).valid, "watch reserve survey requires primary base")
	_inspect(c, "a", primary)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", primary.id)
	check(c.shelter_contingency_watch_reserve_status(aid).reason == "no_active_watch" and not c.shelter_contingency_watch_reserve_status(aid).all_currently_covered, "watch reserve survey avoids vacuous coverage")
	check(not c.shelter_contingency_watch_reserve_status(primary.id).valid and not c.shelter_contingency_watch_reserve_status("missing").valid, "watch reserve survey rejects invalid refuge")
	for who: String in ["a", "b", "other", "camper", "r1", "r2", "solo"]:
		_inspect(c, who, alternate)
		c.set_position(who, q)
	var posts: Dictionary = c.shelter_contingency_watch_posts("other", aid)
	check(posts.recommended_index >= 0, "watch reserve fixture finds surveyed post")
	if posts.recommended_index < 0:
		return
	var index: int = posts.recommended_index
	var point: Vector3 = posts.point
	c.set_position("other", point)
	c.set_position("r1", point)
	c.set_position("r2", p)
	c.set_position("solo", p)
	check(c.start_contingency_watch_sleep("b", "a", aid, 60.0) and c.start_contingency_post_sleep("camper", "other", aid, 90.0, index), "watch reserve fixture starts two active groups")
	var scarce: Dictionary = c.shelter_contingency_watch_reserve_status(aid)
	check(scarce.all_currently_covered and scarce.groups.size() == 2 and scarce.groups.a.dependents == ["b"] and scarce.groups.other.dependents == ["camper"], "watch reserve groups reflect active dependencies")
	check(scarce.groups.a.idle_candidates == ["r1"] and scarce.groups.other.idle_candidates == ["r1"] and scarce.groups.a.shared_candidates == ["other"], "watch reserve separates idle and already committed watchers")
	check(scarce.without_idle_reserve.is_empty() and scarce.unmatched_groups.size() == 1 and scarce.independent_assignments.size() == 1 and scarce.reason == "reserve_shortfall", "watch reserve cannot double count a shared idle substitute")
	check(not scarce.all_independently_replaceable and scarce.groups.a.rejected.has("b") and scarce.groups.other.rejected.has("r2"), "watch reserve rejects sleeping and remote replacements")
	c.set_position("r2", rear)
	var before: Dictionary = c.to_dict()
	var full: Dictionary = c.shelter_contingency_watch_reserve_status(aid)
	check(full.all_independently_replaceable and full.reason == "ready" and full.groups.a.idle_candidates == ["r1", "r2"] and full.groups.other.idle_candidates == ["r1"], "watch reserve distinguishes flexible and constrained groups")
	check(full.independent_assignments == {"a": "r2", "other": "r1"} and full.groups.a.assigned_reserve == "r2" and full.groups.other.assigned_reserve == "r1", "watch reserve matching reallocates flexible group to preserve scarce post coverage")
	check(c.to_dict() == before and c.shelter_contingency_watch_reserve_status(aid) == full and b.contingency_watcher == "a" and camper.contingency_watcher == "other", "watch reserve report is deterministic and read-only")
	c.set_connected("r1", false)
	var disconnected: Dictionary = c.shelter_contingency_watch_reserve_status(aid)
	check(disconnected.all_currently_covered and disconnected.without_idle_reserve == ["other"] and not disconnected.all_independently_replaceable, "watch reserve flags sole post substitute becoming unavailable")
	c.set_connected("r1", true)
	c.set_position("solo", q)
	check(c.start_contingency_sleep("solo", aid), "watch reserve fixture starts unassigned guarded sleeper")
	var unwatched: Dictionary = c.shelter_contingency_watch_reserve_status(aid)
	check(unwatched.unwatched_sleepers == ["solo"] and not unwatched.all_currently_covered and unwatched.reason == "coverage_degraded", "watch reserve does not mistake guarded camping for assigned watch")
	c.stop_sleep("solo")
	c.set_position("solo", p)
	c.set_position("other", point + Vector3(0, 0, -1.0))
	var lost: Dictionary = c.shelter_contingency_watch_reserve_status(aid)
	check(lost.degraded_groups == ["other"] and lost.groups.other.blocked.get("camper") == "watcher_off_post" and not lost.independent_assignments.has("other"), "watch reserve detects actual lost coverage without promising retroactive rescue")
	c.set_position("other", point)
	threats.refuge = true
	var invaded: Dictionary = c.shelter_contingency_watch_reserve_status(aid)
	check(invaded.degraded_groups == ["a", "other"] and invaded.independent_assignments.is_empty(), "watch reserve detects common refuge failure")
	threats.refuge = false
	check(c.handoff_contingency_watch("a", "r2", aid) and c.handoff_contingency_watch("other", "r1", aid), "watch reserve independent assignments execute through existing handoff authority")
	check(b.sleeping and camper.sleeping and b.contingency_watcher == "r2" and camper.contingency_watcher == "r1", "watch reserve transfer preserves active rest")
	var changed: Dictionary = c.shelter_contingency_watch_reserve_status(aid)
	check(changed.all_independently_replaceable and changed.groups.has("r1") and changed.groups.has("r2") and not changed.groups.has("a"), "watch reserve recomputes roles after handoff")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.shelter_contingency_watch_reserve_status(aid).reason == "no_active_watch", "watch reserve needs no persistent reservations")
	c.stop_sleep("b")
	c.stop_sleep("camper")

func _test_contingency_emergency(c) -> void:
	c.setup(812)
	for who: String in ["a", "b", "camper", "d", "remote", "scout", "offline"]:
		var record: Dictionary = c.add_player(who)
		_empty(record.session)
	var a: Dictionary = c.players.a
	var b: Dictionary = c.players.b
	var camper: Dictionary = c.players.camper
	var d: Dictionary = c.players.d
	a.session.inventory.bed = 1
	a.session.inventory.medicine = 1
	var primary: Dictionary = c.layout.buildings[0]
	var alternate: Dictionary = c.layout.buildings[1]
	var third: Dictionary = c.layout.buildings[2]
	var aid: String = alternate.id
	var p: Vector3 = c.layout.room_position(primary, primary.rooms[0])
	var q: Vector3 = c.layout.room_position(alternate, alternate.rooms[0])
	var r: Vector3 = c.layout.room_position(third, third.rooms[0])
	var rear: Vector3 = c.layout.room_position(alternate, alternate.rooms[1])
	var threats := {"refuge": false, "attack": false, "local": false}
	c.building_threat = func(site: String) -> bool: return site == aid and threats.refuge
	c.entry_under_attack = func(site: String) -> bool: return site == aid and threats.attack
	c.threat_at = func(point: Vector3) -> bool: return threats.local and point.distance_to(q) < 2.0
	check(not c.shelter_contingency_emergency_status(aid).valid and not c.raise_contingency_alarm("a", aid).valid, "refuge emergency requires active primary context")
	_inspect(c, "a", primary)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", primary.id)
	check(c.shelter_contingency_emergency_status(aid).reason == "no_occupants" and not c.shelter_contingency_emergency_status(aid).can_exit_now, "refuge emergency does not infer readiness from empty site")
	check(not c.shelter_contingency_emergency_status(primary.id).valid and not c.raise_contingency_alarm("a", primary.id).valid and not c.shelter_contingency_emergency_status("missing").valid, "refuge emergency excludes primary and invalid sites")
	for who: String in ["a", "b", "camper", "d", "offline"]:
		_inspect(c, who, alternate)
		c.set_position(who, q)
	c.set_position("d", q + Vector3(1, 0, 0))
	c.set_position("remote", p)
	_inspect(c, "scout", third)
	c.set_position("scout", r)
	check(c.start_contingency_watch_sleep("b", "a", aid, 60.0) and c.start_sleep("camper") and c.start_sleep("remote") and c.start_contingency_sleep("scout", third.id), "refuge emergency fixture starts distinct sleeping groups")
	c.set_connected("offline", false)
	c.damage("d", 200.0)
	var before: Dictionary = c.to_dict()
	var report: Dictionary = c.shelter_contingency_emergency_status(aid)
	check(report.valid and report.severity == "emergency" and report.team.members.size() == 5 and report.team.outside == ["remote", "scout"], "refuge emergency surveys only physical occupants")
	check(report.team.needs_wake == ["b", "camper"] and report.team.needs_assistance == ["d"] and report.team.disconnected == ["offline"], "refuge emergency identifies wake rescue and accountability needs")
	check(report.priorities == ["wake_occupants", "assist_casualties", "account_for_disconnected"] and report.team.assistance.d == {"helper": "a", "action": "revive"}, "refuge emergency prioritizes local aid and available medic")
	check(report.team.cargo.is_empty() and not report.can_exit_now and c.to_dict() == before and b.sleeping and camper.sleeping, "refuge emergency preview is read-only and excludes primary depot")
	check(not c.raise_contingency_alarm("b", aid).valid and not c.raise_contingency_alarm("missing", aid).valid and not c.raise_contingency_alarm("offline", aid).valid, "refuge alarm rejects unavailable issuer")
	c.stop_sleep("remote")
	check(c.raise_contingency_alarm("remote", aid).reason == "outside_refuge" and b.sleeping, "refuge alarm rejects remote issuer")
	c.start_sleep("remote")
	threats.refuge = true
	var alarm: Dictionary = c.raise_contingency_alarm("a", aid)
	check(alarm.valid and alarm.reason == "alarm_raised" and alarm.woken == ["b", "camper"], "refuge alarm wakes every local sleeper during invasion")
	check(not b.sleeping and not b.has("contingency_watcher") and not camper.sleeping and c.players.remote.sleeping and c.players.scout.sleeping, "refuge alarm clears local watch only and preserves remote rest")
	check(a.position == q and d.status == "downed" and c.shelter.building == primary.id and a.session.inventory.medicine == 1, "refuge alarm does not move heal or relocate anyone")
	check(c.raise_contingency_alarm("a", aid).reason == "no_sleepers", "refuge alarm is idempotent")
	report = c.shelter_contingency_emergency_status(aid)
	check(report.security.alert == "infected" and report.team.all_routes_found and not report.can_exit_now and report.priorities.has("verify_threats"), "refuge emergency separates geometric escape from infection clearance")
	threats.refuge = false
	c.set_connected("offline", true)
	check(c.carry("a", "d"), "refuge emergency fixture executes local carry")
	report = c.shelter_contingency_emergency_status(aid)
	check(report.can_exit_now and report.severity == "clear" and report.team.members.d.status == "carried" and report.priorities == ["regroup_outside"], "refuge emergency recognizes ready carrier and cleared exit")
	threats.local = true
	report = c.shelter_contingency_emergency_status(aid)
	check(report.local_threats.has("a") and report.severity == "emergency" and not report.can_exit_now and report.team.all_routes_found, "refuge emergency blocks local threat despite geometric clearance")
	threats.local = false
	c.threat_at = Callable()
	report = c.shelter_contingency_emergency_status(aid)
	check(report.unknown_observations.size() == 5 and report.severity == "attention" and not report.can_exit_now, "refuge emergency requires actual local observation")
	c.threat_at = func(_point: Vector3) -> bool: return false
	c.set_position("b", alternate.entrance)
	check(c.set_entry_closed("b", aid, alternate.entrance, true), "refuge emergency fixture closes entry")
	c.set_position("b", q)
	report = c.shelter_contingency_emergency_status(aid)
	check(report.priorities.has("assess_entry") and not report.can_exit_now and report.team.members.b.route.entry_action == "open_door", "refuge emergency identifies action needed at closed entry")
	threats.attack = true
	check(c.shelter_contingency_emergency_status(aid).severity == "emergency", "refuge emergency escalates attack on entrance")
	threats.attack = false
	c.set_position("b", alternate.entrance)
	c.set_entry_closed("b", aid, alternate.entrance, false)
	c.set_position("b", rear)
	var half: Vector2 = alternate.size * 0.5
	alternate.walls.append({"floor": 0, "rect": Rect2(-half.x, 0.0, alternate.size.x, 0.3)})
	report = c.shelter_contingency_emergency_status(aid)
	check(report.team.isolated.has("b") and report.priorities.has("verify_escape_routes") and not report.can_exit_now, "refuge emergency identifies isolated survivor")
	alternate.walls.pop_back()
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.shelter.building == primary.id and restored.players.remote.sleeping, "refuge emergency preserves existing checkpoint contract")
	c.stop_sleep("remote")
	c.stop_sleep("scout")

func _test_contingency_rally(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var scout: Dictionary = c.add_player("scout")
	_empty(a.session)
	_empty(b.session)
	_empty(scout.session)
	a.session.inventory.bed = 1
	a.session.inventory.medicine = 1
	var primary: Dictionary = c.layout.buildings[0]
	var alternate: Dictionary = c.layout.buildings[1]
	var aid: String = alternate.id
	var p: Vector3 = c.layout.room_position(primary, primary.rooms[0])
	var q: Vector3 = c.layout.room_position(alternate, alternate.rooms[0])
	var threats := {"inside": false, "outside": false, "destinations": false, "member": false}
	var origin: Vector3 = alternate.position
	var footprint := Rect2(Vector2(origin.x, origin.z) - alternate.size * 0.5, alternate.size)
	c.building_threat = func(site: String) -> bool: return site == aid and threats.inside
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(pos: Vector3) -> bool:
		return threats.outside or (threats.destinations and footprint.has_point(Vector2(pos.x, pos.z))) or (threats.member and pos.distance_to(threats.get("member_point", Vector3.ZERO)) < 0.1)
	check(not c.shelter_contingency_rally_status(["a"], aid).valid, "refuge rally requires primary context")
	_inspect(c, "a", primary)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", primary.id)
	_inspect(c, "a", alternate)
	c.set_position("a", q)
	_inspect(c, "b", alternate)
	c.set_position("b", q)
	c.set_position("scout", q)
	var before: Dictionary = c.to_dict()
	var plan: Dictionary = c.shelter_contingency_rally_status(["b", "a"], aid)
	check(plan.valid and plan.candidates.size() == 6 and plan.selected_index >= 0 and plan.reason == "clear", "refuge rally surveys bounded exterior candidates")
	if plan.selected_index < 0:
		return
	var index: int = plan.selected_index
	var point: Vector3 = plan.point
	check(plan.remaining_inside == ["a", "b", "scout"] and plan.unlisted_occupants == ["scout"] and not plan.building_evacuated and plan.missing == ["a", "b"], "refuge rally distinguishes roster from physical occupants")
	check(c.to_dict() == before and c.shelter_contingency_rally_status(["a", "b"], aid) == plan, "refuge rally preview is deterministic and read-only")
	check(not c.shelter_contingency_rally_status(["a", "a"], aid).valid and not c.shelter_contingency_rally_status(["missing"], aid).valid and not c.shelter_contingency_rally_status(["a"], aid, 6).valid and not c.shelter_contingency_rally_status(["a"], primary.id).valid, "refuge rally rejects invalid team candidate and site")
	c.set_position("a", point)
	c.set_position("b", point)
	var gathered: Dictionary = c.shelter_contingency_rally_status(["a", "b"], aid, index)
	check(gathered.all_gathered and gathered.can_return and not gathered.building_evacuated and gathered.unlisted_occupants == ["scout"], "refuge rally does not equate gathered roster with complete evacuation")
	check(gathered.return_sites.a.recommended and gathered.return_sites.b.recommended and not c.beds.has(aid) and c.shelter.position == p, "refuge rally return uses inspected alternate rooms without a second bed")
	c.set_position("scout", p)
	check(c.shelter_contingency_rally_status(["a", "b"], aid, index).building_evacuated, "refuge rally confirms empty building after omitted occupant leaves")
	c.set_connected("b", false)
	check(c.shelter_contingency_rally_status(["a", "b"], aid, index).blocked_members.get("b") == "member_unavailable", "refuge rally blocks disconnected survivor")
	c.set_connected("b", true)
	c.damage("b", 200.0)
	var downed: Dictionary = c.shelter_contingency_rally_status(["a", "b"], aid, index)
	check(downed.all_gathered and downed.needs_assistance == ["b"] and downed.return_reason == "assistance_required", "refuge rally counts downed survivor but blocks unassisted return")
	c.begin_revive("a", "b")
	check(c.hold_revive("a", "b", 3.0) and c.shelter_contingency_rally_status(["a", "b"], aid, index).can_return, "refuge rally revalidates after actual revival")
	var member_point: Vector3 = point + Vector3(0.3, 0, 0)
	c.set_position("b", member_point)
	threats.member_point = member_point
	threats.member = true
	var local: Dictionary = c.shelter_contingency_rally_status(["a", "b"], aid, index)
	check(local.reason == "clear" and local.blocked_members.get("b") == "local_threat" and not local.can_return, "refuge rally checks actual member position separately from sampled path")
	threats.member = false
	c.set_position("b", point)
	threats.outside = true
	var danger: Dictionary = c.shelter_contingency_rally_status(["a", "b"], aid, index)
	check(danger.point == point and danger.reason == "local_threat" and not danger.can_return and c.shelter_contingency_rally_status(["a", "b"], aid).selected_index == -1, "refuge rally keeps explicit point stable when approach becomes unsafe")
	threats.outside = false
	threats.inside = true
	check(c.shelter_contingency_rally_status(["a", "b"], aid, index).return_reason == "security_infected", "refuge rally rejects infected interior")
	threats.inside = false
	threats.destinations = true
	var destinations: Dictionary = c.shelter_contingency_rally_status(["a", "b"], aid, index)
	check(destinations.return_reason == "refuge_not_ready" and destinations.blocked_members.get("a") == "local_threat", "refuge rally requires clear personal return point")
	threats.destinations = false
	check(c.shelter_contingency_rally_status(["a", "b"], aid, index).can_return, "refuge rally restores readiness with fresh clearance")
	c.set_position("a", alternate.entrance)
	check(c.set_entry_closed("a", aid, alternate.entrance, true), "refuge rally fixture closes entry")
	c.set_position("a", point)
	check(c.shelter_contingency_rally_status(["a", "b"], aid, index).return_reason == "open_door", "refuge rally closed door needs explicit opening")
	c.damage_barricade(aid, 30.0)
	var breached: Dictionary = c.shelter_contingency_rally_status(["a", "b"], aid, index)
	check(breached.return_reason == "refuge_not_ready" and breached.blocked_members == {"a": "rooms_unchecked", "b": "rooms_unchecked"}, "refuge rally requires reinspection after breach")
	for who: String in ["a", "b"]:
		_inspect(c, who, alternate)
		c.set_position(who, point)
	check(c.shelter_contingency_rally_status(["a", "b"], aid, index).can_return, "refuge rally permits return after fresh personal inspection")
	var obstacle := Rect2(Vector2(alternate.entrance.x - 2.0, alternate.entrance.z + 1.0), Vector2(4.0, 4.0))
	c.layout.cliffs.append(obstacle)
	check(c.shelter_contingency_rally_status(["a", "b"], aid, index).reason == "approach_obstructed", "refuge rally rejects blocked exterior terrain")
	c.layout.cliffs.pop_back()
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and restored.shelter_contingency_rally_status(["a", "b"], aid, index).return_reason == "threat_unknown", "refuge rally checkpoint requires new observation")
	restored.threat_at = func(_pos: Vector3) -> bool: return false
	restored.building_threat = func(_id: String) -> bool: return false
	check(restored.shelter_contingency_rally_status(["a", "b"], aid, index) == c.shelter_contingency_rally_status(["a", "b"], aid, index), "refuge rally reconstructs without persistent rally state")

func _test_contingency_withdrawal(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var scout: Dictionary = c.add_player("scout")
	for record: Dictionary in [a, b, scout]:
		_empty(record.session)
	a.session.inventory.bed = 1
	var primary: Dictionary = c.layout.buildings[0]
	var source: Dictionary = c.layout.buildings[1]
	var alternate: Dictionary = c.layout.buildings[2]
	var pid: String = primary.id
	var sid: String = source.id
	var aid: String = alternate.id
	var p: Vector3 = c.layout.room_position(primary, primary.rooms[0])
	var q: Vector3 = c.layout.room_position(source, source.rooms[0])
	var threats := {"primary": false, "source": false, "alternate": false, "bed": false, "local": false}
	c.building_threat = func(site: String) -> bool:
		return threats.primary if site == pid else threats.source if site == sid else threats.alternate if site == aid else false
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(pos: Vector3) -> bool: return threats.local or (threats.bed and pos.distance_to(p) < 0.1)
	var options: Array = [{"id": pid, "travel_minutes": 180.0}, {"id": aid, "travel_minutes": 90.0}]
	check(not c.shelter_contingency_withdrawal_status(["a"], sid, 0, options).valid, "refuge withdrawal requires active primary")
	_inspect(c, "a", primary)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", pid)
	_inspect(c, "a", alternate)
	for who: String in ["a", "b"]:
		_inspect(c, who, source)
		c.set_position(who, q)
		var session = c.players[who].session
		session.hunger = 20.0
		session.thirst = 20.0
		session.inventory.food = 2
		session.inventory.water = 2
	c.shelter.stash.food = 10
	c.shelter.stash.water = 10
	c.set_position("scout", p)
	var rally: Dictionary = c.shelter_contingency_rally_status(["a", "b"], sid)
	check(rally.selected_index >= 0, "refuge withdrawal fixture finds local regrouping point")
	if rally.selected_index < 0:
		return
	var index: int = rally.selected_index
	var point: Vector3 = rally.point
	var initial: Dictionary = c.shelter_contingency_withdrawal_status(["b", "a"], sid, index, options, 60, 30)
	check(initial.valid and initial.recommended_id == pid and not initial.departure_ready and initial.departure_reason == "team_not_gathered", "refuge withdrawal compares destinations before departure")
	check(initial.destinations[0].primary and initial.destinations[1].members.b.reason == "rooms_unchecked", "refuge withdrawal distinguishes primary bed and personal alternate inspection")
	check(not initial.journey_assessed and not initial.can_depart, "refuge withdrawal never assumes intersite route clearance")
	_inspect(c, "b", alternate)
	c.set_position("a", point)
	c.set_position("b", point)
	var before: Dictionary = c.to_dict()
	var plan: Dictionary = c.shelter_contingency_withdrawal_status(["a", "b"], sid, index, options, 60, 30)
	check(plan.can_depart and plan.departure_ready and plan.recommended_id == aid and plan.destinations[0].destination_ready, "refuge withdrawal prioritizes shorter supplied journey among ready destinations")
	check(plan.destinations[0].provisions.total_minutes == 180.0 and plan.destinations[0].provisions.required == {"food": 2, "water": 2} and plan.destinations[0].provisions.carried == {"food": 4, "water": 4}, "refuge withdrawal budgets one-way travel arrival and delay without depot")
	check(plan.destinations[0].arrival.selected_index >= 0 and plan.destinations[0].members.a.recommended and not c.beds.has(aid), "refuge withdrawal requires sampled arrival approach and usable alternate rooms")
	check(c.to_dict() == before and c.shelter_contingency_withdrawal_status(["b", "a"], sid, index, [options[1], options[0]], 60, 30) == plan, "refuge withdrawal deterministic and read-only")
	c.set_position("scout", q)
	check(c.shelter_contingency_withdrawal_status(["a", "b"], sid, index, options, 60, 30).departure_reason == "occupants_remaining", "refuge withdrawal blocks leaving unlisted occupant behind")
	c.set_position("scout", p)
	threats.source = true
	check(c.shelter_contingency_withdrawal_status(["a", "b"], sid, index, options, 60, 30).can_depart, "refuge withdrawal does not require infected source to be safe for reentry")
	threats.alternate = true
	var fallback: Dictionary = c.shelter_contingency_withdrawal_status(["a", "b"], sid, index, options, 60, 30)
	check(fallback.recommended_id == pid and fallback.destinations[1].reason == "security_infected", "refuge withdrawal falls back to clear primary if alternate infected")
	threats.bed = true
	check(c.shelter_contingency_withdrawal_status(["a", "b"], sid, index, options, 60, 30).recommended_id.is_empty(), "refuge withdrawal rejects primary local bed threat")
	threats.bed = false
	threats.alternate = false
	b.session.inventory.water = 0
	var scarce: Dictionary = c.shelter_contingency_withdrawal_status(["a", "b"], sid, index, options, 60, 30)
	check(scarce.departure_ready and not scarce.can_depart and scarce.recommended_id.is_empty() and scarce.destinations[0].reason == "supplies_required" and scarce.destinations[0].provisions.shortfall.water == 1, "refuge withdrawal does not spend another survivor's or depot water")
	b.session.inventory.water = 2
	var long_trip: Dictionary = c.shelter_contingency_withdrawal_status(["a", "b"], sid, index, [{"id": aid, "travel_minutes": 900.0}], 60, 30)
	check(long_trip.departure_ready and not long_trip.can_depart and long_trip.destinations[0].destination_ready and long_trip.destinations[0].provisions.shortfall.water == 2, "refuge withdrawal distinguishes destination clearance from insufficient journey budget")
	c.set_connected("b", false)
	check(not c.shelter_contingency_withdrawal_status(["a", "b"], sid, index, options, 60, 30).can_depart, "refuge withdrawal blocks disconnected team member")
	c.set_connected("b", true)
	var obstacle := Rect2(Vector2(alternate.entrance.x - 2.0, alternate.entrance.z + 1.0), Vector2(4.0, 4.0))
	c.layout.cliffs.append(obstacle)
	var blocked: Dictionary = c.shelter_contingency_withdrawal_status(["a", "b"], sid, index, options, 60, 30)
	check(blocked.recommended_id == pid and blocked.destinations[1].reason == "arrival_approach_unconfirmed", "refuge withdrawal rejects obstructed arrival even with clear interior")
	c.layout.cliffs.pop_back()
	c.set_position("a", alternate.entrance)
	check(c.set_entry_closed("a", aid, alternate.entrance, true), "refuge withdrawal fixture closes destination entry")
	c.set_position("a", point)
	check(c.shelter_contingency_withdrawal_status(["a", "b"], sid, index, options, 60, 30).destinations[1].reason == "open_door", "refuge withdrawal requires destination door action")
	c.set_position("a", alternate.entrance)
	c.set_entry_closed("a", aid, alternate.entrance, false)
	c.set_position("a", point)
	threats.local = true
	check(not c.shelter_contingency_withdrawal_status(["a", "b"], sid, index, options, 60, 30).departure_ready, "refuge withdrawal rejects threatened source rally")
	threats.local = false
	check(not c.shelter_contingency_withdrawal_status(["a"], sid, index, [options[0], options[0]]).valid and not c.shelter_contingency_withdrawal_status(["a"], sid, index, [{"id": sid, "travel_minutes": 60}]).valid and not c.shelter_contingency_withdrawal_status(["a"], sid, -1, options).valid, "refuge withdrawal rejects duplicate source and unspecified candidate")
	check(not c.shelter_contingency_withdrawal_status(["a"], sid, index, [{"id": aid, "travel_minutes": NAN}]).valid and not c.shelter_contingency_withdrawal_status(["a"], sid, index, options, 10080, 30).valid and not c.shelter_contingency_withdrawal_status(["a"], sid, index, [null]).valid, "refuge withdrawal rejects malformed durations and destination record")
	check(c.shelter.position == p and c.shelter.stash.water == 10 and c.shelter.stash.food == 10, "refuge withdrawal preserves primary anchor and stock")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and not restored.shelter_contingency_withdrawal_status(["a", "b"], sid, index, options, 60, 30).can_depart, "refuge withdrawal reload requires live observations")
	restored.threat_at = func(_pos: Vector3) -> bool: return false
	restored.building_threat = func(site: String) -> bool: return site == sid
	check(restored.shelter_contingency_withdrawal_status(["a", "b"], sid, index, options, 60, 30) == c.shelter_contingency_withdrawal_status(["a", "b"], sid, index, options, 60, 30), "refuge withdrawal reconstructs without persistent plan")

func _test_contingency_itinerary(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	_empty(a.session)
	_empty(b.session)
	a.session.inventory.bed = 1
	var primary: Dictionary = c.layout.buildings[0]
	var source: Dictionary = c.layout.buildings[1]
	var alternate: Dictionary = c.layout.buildings[2]
	var pid: String = primary.id
	var sid: String = source.id
	var aid: String = alternate.id
	var p: Vector3 = c.layout.room_position(primary, primary.rooms[0])
	var q: Vector3 = c.layout.room_position(source, source.rooms[0])
	var threats := {"alternate": false, "primary": false}
	c.building_threat = func(site: String) -> bool: return (site == aid and threats.alternate) or (site == pid and threats.primary)
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_pos: Vector3) -> bool: return false
	var stops: Array = [{"id": aid, "travel_minutes": 90.0, "rest_minutes": 120.0}, {"id": pid, "travel_minutes": 150.0, "rest_minutes": 60.0}]
	check(not c.shelter_contingency_itinerary_status(["a"], sid, 0, stops, 30).valid, "refuge itinerary requires primary context")
	_inspect(c, "a", primary)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", pid)
	for who: String in ["a", "b"]:
		_inspect(c, who, alternate)
		_inspect(c, who, source)
		c.set_position(who, q)
		var session = c.players[who].session
		session.hunger = 20.0
		session.thirst = 20.0
		session.inventory.food = 2
		session.inventory.water = 2
	c.shelter.stash.water = 10
	c.shelter.stash.food = 10
	var rally: Dictionary = c.shelter_contingency_rally_status(["a", "b"], sid)
	check(rally.selected_index >= 0, "refuge itinerary fixture finds source rally")
	if rally.selected_index < 0:
		return
	var index: int = rally.selected_index
	var point: Vector3 = rally.point
	var preview: Dictionary = c.shelter_contingency_itinerary_status(["a", "b"], sid, index, stops, 30)
	check(preview.valid and preview.all_stages_ready and not preview.can_plan_departure and preview.reason == "team_not_gathered", "refuge itinerary separates stage forecast from actual departure")
	c.set_position("a", point)
	c.set_position("b", point)
	var before: Dictionary = c.to_dict()
	var plan: Dictionary = c.shelter_contingency_itinerary_status(["b", "a"], sid, index, stops, 30)
	check(plan.valid and plan.can_plan_departure and plan.reachable_prefix == 2 and plan.first_blocked_index == -1 and not plan.journey_assessed, "refuge itinerary validates local stages without claiming journey clearance")
	check(plan.stages[0].id == aid and plan.stages[1].id == pid and plan.stages[0].arrival_offset_minutes == 90 and plan.stages[0].finish_offset_minutes == 210 and plan.stages[1].arrival_offset_minutes == 360 and plan.total_minutes == 420, "refuge itinerary preserves order and cumulative rest time")
	check(plan.stages[0].arrival_budget.total_minutes == 120 and plan.stages[0].finish_budget.total_minutes == 240 and plan.stages[1].arrival_budget.total_minutes == 390 and plan.stages[1].finish_budget.total_minutes == 450, "refuge itinerary reserves buffer once per cumulative checkpoint")
	check(plan.stages[0].finish_budget.required == {"food": 2, "water": 2} and plan.stages[1].finish_budget.required == {"food": 2, "water": 4} and plan.stages[1].incremental_required == {"food": 0, "water": 2}, "refuge itinerary accumulates resource needs without rounding each leg separately")
	check(plan.stages[0].members.a.recommended and plan.stages[1].access.can_exit_now and not c.beds.has(aid), "refuge itinerary surveys alternate rest rooms and primary anchor independently")
	check(c.to_dict() == before and c.shelter_contingency_itinerary_status(["a", "b"], sid, index, stops, 30) == plan, "refuge itinerary deterministic and read-only")
	b.session.inventory.water = 1
	var scarce: Dictionary = c.shelter_contingency_itinerary_status(["a", "b"], sid, index, stops, 30)
	check(scarce.reachable_prefix == 1 and scarce.first_blocked_index == 1 and scarce.stages[1].reason == "arrival_shortfall" and not scarce.can_plan_departure, "refuge itinerary detects shortage before second arrival")
	check(scarce.stages[1].arrival_budget.shortfall.water == 1 and scarce.stages[1].finish_budget.carried.water == 3, "refuge itinerary cannot reuse consumed provisions or primary stock")
	var long_rest: Array = [{"id": aid, "travel_minutes": 90.0, "rest_minutes": 300.0}, stops[1]]
	var rest_gap: Dictionary = c.shelter_contingency_itinerary_status(["a", "b"], sid, index, long_rest, 30)
	check(rest_gap.first_blocked_index == 0 and rest_gap.stages[0].arrival_budget.covered and rest_gap.stages[0].reason == "rest_shortfall" and rest_gap.reachable_prefix == 0, "refuge itinerary distinguishes reaching a stop from sustaining its rest")
	b.session.inventory.water = 2
	threats.alternate = true
	var blocked: Dictionary = c.shelter_contingency_itinerary_status(["a", "b"], sid, index, stops, 30)
	check(blocked.stages[0].reason == "security_infected" and blocked.stages[1].reason == "ready" and not blocked.stages[1].prefix_ready and blocked.reachable_prefix == 0, "refuge itinerary does not skip failed mandatory stage")
	threats.alternate = false
	threats.primary = true
	var final_blocked: Dictionary = c.shelter_contingency_itinerary_status(["a", "b"], sid, index, stops, 30)
	check(final_blocked.first_blocked_index == 1 and final_blocked.reachable_prefix == 1 and final_blocked.stages[1].reason == "security_infected", "refuge itinerary identifies viable prefix when final destination fails")
	threats.primary = false
	c.set_connected("b", false)
	check(not c.shelter_contingency_itinerary_status(["a", "b"], sid, index, stops, 30).can_plan_departure, "refuge itinerary rejects unavailable team")
	c.set_connected("b", true)
	check(c.shelter_contingency_itinerary_status(["a", "b"], sid, index, [stops[1], stops[0]], 30).reason == "primary_must_be_final", "refuge itinerary does not assume midroute depot resupply")
	check(not c.shelter_contingency_itinerary_status(["a"], sid, index, [stops[0], stops[0]], 30).valid and not c.shelter_contingency_itinerary_status(["a"], sid, index, [], 30).valid and not c.shelter_contingency_itinerary_status(["a"], sid, index, [{"id": sid, "travel_minutes": 90, "rest_minutes": 0}], 30).valid, "refuge itinerary rejects empty cyclic and source stops")
	check(not c.shelter_contingency_itinerary_status(["a"], sid, index, [{"id": aid, "travel_minutes": 0, "rest_minutes": 0}], 30).valid and not c.shelter_contingency_itinerary_status(["a"], sid, index, [{"id": aid, "travel_minutes": 90, "rest_minutes": NAN}], 30).valid and not c.shelter_contingency_itinerary_status(["a"], sid, index, stops, 10080).valid, "refuge itinerary rejects malformed durations and excessive horizon")
	check(not c.shelter_contingency_itinerary_status(["a"], sid, index, [null], 30).valid and not c.shelter_contingency_itinerary_status(["a"], sid, -1, stops, 30).valid, "refuge itinerary rejects malformed stop and unstated rally")
	check(c.shelter.stash.water == 10 and c.shelter.stash.food == 10 and c.shelter.position == p, "refuge itinerary preserves base stock and anchor")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and not restored.shelter_contingency_itinerary_status(["a", "b"], sid, index, stops, 30).can_plan_departure, "refuge itinerary reload requires live observations")
	restored.threat_at = func(_pos: Vector3) -> bool: return false
	restored.building_threat = func(_site: String) -> bool: return false
	check(restored.shelter_contingency_itinerary_status(["a", "b"], sid, index, stops, 30) == c.shelter_contingency_itinerary_status(["a", "b"], sid, index, stops, 30), "refuge itinerary reconstructs without persistent state")

func _test_contingency_replan(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	_empty(a.session)
	_empty(b.session)
	a.session.inventory.bed = 1
	var primary: Dictionary = c.layout.buildings[0]
	var source: Dictionary = c.layout.buildings[1]
	var alternate: Dictionary = c.layout.buildings[2]
	var pid: String = primary.id
	var sid: String = source.id
	var aid: String = alternate.id
	var p: Vector3 = c.layout.room_position(primary, primary.rooms[0])
	var q: Vector3 = c.layout.room_position(source, source.rooms[0])
	var threats := {"alternate": false, "primary": false}
	c.building_threat = func(site: String) -> bool: return (site == aid and threats.alternate) or (site == pid and threats.primary)
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_pos: Vector3) -> bool: return false
	var options: Array = [{"id": "short", "stops": [{"id": aid, "travel_minutes": 90.0, "rest_minutes": 150.0}]}, {"id": "long", "stops": [{"id": pid, "travel_minutes": 330.0, "rest_minutes": 0.0}]}]
	check(not c.shelter_contingency_replan_status(["a"], sid, 0, options).valid, "refuge replan requires primary context")
	_inspect(c, "a", primary)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", pid)
	for who: String in ["a", "b"]:
		_inspect(c, who, alternate)
		_inspect(c, who, source)
		c.set_position(who, q)
		var session = c.players[who].session
		session.hunger = 20.0
		session.thirst = 20.0
		session.inventory.food = 2
		session.inventory.water = 1
	c.shelter.stash.water = 10
	var rally: Dictionary = c.shelter_contingency_rally_status(["a", "b"], sid)
	check(rally.selected_index >= 0, "refuge replan fixture finds actual departure rally")
	if rally.selected_index < 0:
		return
	var index: int = rally.selected_index
	var point: Vector3 = rally.point
	var preview: Dictionary = c.shelter_contingency_replan_status(["a", "b"], sid, index, options, 0, 30)
	check(preview.valid and preview.recommended_option == "short" and not preview.can_plan_departure and preview.reason == "team_not_gathered", "refuge replan previews alternatives without authorizing premature departure")
	c.set_position("a", point)
	c.set_position("b", point)
	var before: Dictionary = c.to_dict()
	var initial: Dictionary = c.shelter_contingency_replan_status(["b", "a"], sid, index, options, 0, 30)
	check(initial.can_plan_departure and initial.recommended_option == "short" and initial.alternatives[1].eligible and not initial.journey_assessed, "refuge replan prefers shorter complete feasible suffix")
	check(is_equal_approx(initial.alternatives[0].additional_delay_margin, 105.0) and is_equal_approx(initial.alternatives[1].additional_delay_margin, 15.0), "refuge replan reports individual limiting delay reserve")
	check(c.to_dict() == before and c.shelter_contingency_replan_status(["a", "b"], sid, index, [options[1], options[0]], 0, 30) == initial, "refuge replan deterministic and read-only")
	threats.alternate = true
	var fallback: Dictionary = c.shelter_contingency_replan_status(["a", "b"], sid, index, options, 0, 30)
	check(fallback.recommended_option == "long" and fallback.can_plan_departure and fallback.alternatives[1].plan.stages[0].reason == "security_infected", "refuge replan replaces compromised destination with feasible fallback")
	threats.alternate = false
	check(a.session.consume("water") and b.session.consume("water"), "refuge replan fixture consumes carried supplies")
	var at: float = c.elapsed_minutes
	c.tick(40.0)
	check(is_equal_approx(c.elapsed_minutes - at, 60.0) and a.session.inventory.water == 0 and is_equal_approx(a.session.thirst, 53.6), "refuge replan fixture advances actual delay and needs")
	var delayed: Dictionary = c.shelter_contingency_replan_status(["a", "b"], sid, index, options, 0, 30)
	check(delayed.can_plan_departure and delayed.recommended_option == "short" and not delayed.alternatives[1].eligible and delayed.alternatives[1].plan.stages[0].reason == "arrival_shortfall", "refuge replan recomputes from actual remaining needs after elapsed delay")
	check(is_equal_approx(delayed.alternatives[0].additional_delay_margin, 45.0) and delayed.alternatives[0].plan.stages[0].finish_budget.carried.water == 0 and delayed.alternatives[0].budget_minutes == 270.0, "refuge replan never charges elapsed time twice or restores consumed inventory")
	var pending: Dictionary = c.shelter_contingency_replan_status(["a", "b"], sid, index, options, 30, 30)
	check(pending.can_plan_departure and pending.alternatives[0].remaining_minutes == 270.0 and pending.alternatives[0].budget_minutes == 300.0 and is_equal_approx(pending.alternatives[0].additional_delay_margin, 15.0), "refuge replan adds only future delay to preserved contingency reserve")
	var exhausted: Dictionary = c.shelter_contingency_replan_status(["a", "b"], sid, index, options, 60, 30)
	check(not exhausted.can_plan_departure and exhausted.recommended_option.is_empty() and exhausted.reason == "no_ready_alternative", "refuge replan rejects all alternatives when delay exhausts autonomy")
	threats.alternate = true
	check(c.shelter_contingency_replan_status(["a", "b"], sid, index, options, 0, 30).recommended_option.is_empty(), "refuge replan cannot recommend safe but underfunded fallback")
	threats.alternate = false
	var malformed: Array = [{"id": "bad", "stops": [null]}, options[0]]
	var isolated: Dictionary = c.shelter_contingency_replan_status(["a", "b"], sid, index, malformed, 0, 30)
	check(isolated.valid and isolated.recommended_option == "short" and not isolated.alternatives[1].plan.valid, "refuge replan isolates malformed individual suffix")
	check(not c.shelter_contingency_replan_status(["a"], sid, index, [options[0], options[0]]).valid and not c.shelter_contingency_replan_status(["a"], sid, index, [null]).valid and not c.shelter_contingency_replan_status(["a"], sid, index, options, NAN, 30).valid, "refuge replan rejects duplicate malformed and nonfinite options")
	c.set_connected("b", false)
	check(not c.shelter_contingency_replan_status(["a", "b"], sid, index, options, 0, 30).can_plan_departure, "refuge replan blocks unavailable member")
	c.set_connected("b", true)
	check(c.shelter.stash.water == 10 and c.shelter.position == p, "refuge replan preserves depot and primary anchor")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and not restored.shelter_contingency_replan_status(["a", "b"], sid, index, options, 0, 30).can_plan_departure, "refuge replan reload requires fresh evidence")
	restored.threat_at = func(_pos: Vector3) -> bool: return false
	restored.building_threat = func(_site: String) -> bool: return false
	check(restored.shelter_contingency_replan_status(["a", "b"], sid, index, options, 0, 30) == c.shelter_contingency_replan_status(["a", "b"], sid, index, options, 0, 30), "refuge replan reconstructs from actual checkpoint")

func _test_contingency_resupply(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	_empty(a.session)
	_empty(b.session)
	a.session.inventory.bed = 1
	var primary: Dictionary = c.layout.buildings[0]
	var pid: String = primary.id
	var p: Vector3 = c.layout.room_position(primary, primary.rooms[0])
	var box_id := ""
	for id: String in c.layout.containers:
		var box: Dictionary = c.layout.containers[id]
		if box.building != pid and not str(box.building).is_empty() and box.kind == "pantry" and int(box.contents.get("food", 0)) > 0 and int(box.contents.get("water", 0)) > 0:
			box_id = id
			break
	check(not box_id.is_empty(), "refuge resupply fixture finds authored pantry")
	if box_id.is_empty():
		return
	var box: Dictionary = c.layout.containers[box_id]
	var aid: String = box.building
	var point: Vector3 = box.position
	var threats := {"inside": false, "local": false}
	c.building_threat = func(site: String) -> bool: return site == aid and threats.inside
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_pos: Vector3) -> bool: return threats.local
	check(not c.shelter_contingency_resupply_status("a", aid, [box_id], 120, 30).valid, "refuge resupply requires primary context")
	_inspect(c, "a", primary)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", pid)
	for record: Dictionary in [a, b]:
		record.session.hunger = 20.0
		record.session.thirst = 20.0
	c.shelter.stash.water = 10
	c.shelter.stash.food = 10
	var remote: Dictionary = c.shelter_contingency_resupply_status("a", aid, [box_id], 120, 30)
	check(remote.valid and not remote.can_collect_now and remote.candidates[0].reason == "out_of_reach" and remote.candidates[0].taken.is_empty() and not remote.candidates[0].assessed, "refuge resupply does not reveal remote personal stock")
	c.set_position("a", point)
	c.set_position("b", point)
	var before: Dictionary = c.to_dict()
	var other_before: Dictionary = c.container_for("b", box_id)
	var plan: Dictionary = c.shelter_contingency_resupply_status("a", aid, [box_id], 120, 30)
	check(plan.valid and plan.can_collect_now and plan.recommended_id == box_id and plan.candidates[0].covered, "refuge resupply forecasts local pantry resolving needs")
	check(plan.baseline.shortfall == {"food": 1, "water": 1} and plan.candidates[0].projected_shortfall == {"food": 0, "water": 0}, "refuge resupply separates carried baseline from projected collection")
	check(c.to_dict() == before and c.container_for("b", box_id) == other_before and c.shelter_contingency_resupply_status("a", aid, [box_id], 120, 30) == plan, "refuge resupply preview is deterministic and read-only")
	threats.inside = true
	check(c.shelter_contingency_resupply_status("a", aid, [box_id], 120, 30).candidates[0].reason == "security_infected", "refuge resupply rejects infected site")
	threats.inside = false
	threats.local = true
	check(c.shelter_contingency_resupply_status("a", aid, [box_id], 120, 30).candidates[0].reason == "local_threat", "refuge resupply rejects local threat")
	threats.local = false
	c.threat_at = Callable()
	check(c.shelter_contingency_resupply_status("a", aid, [box_id], 120, 30).candidates[0].reason == "threat_unknown", "refuge resupply requires live observation")
	c.threat_at = func(_pos: Vector3) -> bool: return false
	c.set_position("a", point + Vector3(0, 3.2, 0))
	check(c.shelter_contingency_resupply_status("a", aid, [box_id], 120, 30).candidates[0].reason == "out_of_reach", "refuge resupply rejects different floor")
	c.set_position("a", point)
	check(not c.shelter_contingency_resupply_status("a", aid, [box_id, box_id], 120, 30).valid and not c.shelter_contingency_resupply_status("a", aid, ["missing"], 120, 30).valid and not c.shelter_contingency_resupply_status("a", aid, [box_id], NAN, 30).valid, "refuge resupply rejects malformed selections")
	var taken: Dictionary = c.loot("a", box_id).taken
	check(taken == plan.candidates[0].taken and c.container_for("b", box_id) == other_before, "refuge resupply projection agrees with actual personal loot")
	var actual: Dictionary = c.shelter_contingency_provision_status(["a"], aid, 0, 120, 0, 30)
	check(actual.covered and actual.shortfall == plan.candidates[0].projected_shortfall and is_equal_approx(actual.max_stay_minutes - 120.0, plan.candidates[0].projected_margin_minutes), "refuge resupply projected autonomy matches actual provisions")
	_empty(a.session)
	var depleted: Dictionary = c.shelter_contingency_resupply_status("a", aid, [box_id], 120, 30)
	check(not depleted.can_collect_now and depleted.candidates[0].taken.is_empty() and depleted.reason == "no_local_resupply", "refuge resupply does not invent depleted stock or future refill")
	b.session.inventory.scrap = b.session.capacity
	var full: Dictionary = c.shelter_contingency_resupply_status("b", aid, [box_id], 120, 30)
	check(full.candidates[0].assessed and full.candidates[0].taken.is_empty() and not full.can_collect_now, "refuge resupply respects full backpack")
	b.session.inventory.scrap -= 3
	var limited: Dictionary = c.shelter_contingency_resupply_status("b", aid, [box_id], 120, 30)
	check(limited.candidates[0].taken == c.loot("b", box_id).taken and b.session.bag_count() <= b.session.capacity, "refuge resupply respects competing items and first map priority")
	c.set_connected("b", false)
	check(not c.shelter_contingency_resupply_status("b", aid, [box_id], 120, 30).valid, "refuge resupply rejects disconnected actor")
	c.set_connected("b", true)
	check(c.shelter.stash.water == 10 and c.shelter.stash.food == 10 and c.shelter.position == p, "refuge resupply never uses primary depot")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and not restored.shelter_contingency_resupply_status("a", aid, [box_id], 120, 30).can_collect_now, "refuge resupply restores personal depletion without live clearance")
	restored.threat_at = func(_pos: Vector3) -> bool: return false
	restored.building_threat = func(_site: String) -> bool: return false
	check(restored.shelter_contingency_resupply_status("a", aid, [box_id], 120, 30) == c.shelter_contingency_resupply_status("a", aid, [box_id], 120, 30), "refuge resupply reconstructs from existing save")

func _test_contingency_collection(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	_empty(a.session)
	_empty(b.session)
	a.session.inventory.bed = 1
	var primary: Dictionary = c.layout.buildings[0]
	var pid: String = primary.id
	var p: Vector3 = c.layout.room_position(primary, primary.rooms[0])
	var first := ""
	var second := ""
	for id: String in c.layout.containers:
		var box: Dictionary = c.layout.containers[id]
		if box.building == pid or str(box.building).is_empty() or box.kind != "pantry":
			continue
		for other: String in c.layout.containers:
			if other != id and c.layout.containers[other].building == box.building:
				first = id
				second = other
				break
		if not first.is_empty():
			break
	check(not first.is_empty() and not second.is_empty(), "refuge collection fixture finds two authored same-site containers")
	if first.is_empty() or second.is_empty():
		return
	var aid: String = c.layout.containers[first].building
	var point: Vector3 = c.layout.containers[first].position
	var original: Vector3 = c.layout.containers[second].position
	var threats := {"local": false}
	c.building_threat = func(_id: String) -> bool: return false
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_pos: Vector3) -> bool: return threats.local
	var steps: Array = [{"identity": "a", "container_id": first}, {"identity": "a", "container_id": second}, {"identity": "b", "container_id": first}]
	check(not c.shelter_contingency_collection_status(["a", "b"], aid, steps, 120, 30).valid, "refuge collection requires primary context")
	_inspect(c, "a", primary)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", pid)
	for who: String in ["a", "b"]:
		c.set_position(who, point)
		c.players[who].session.hunger = 20.0
		c.players[who].session.thirst = 20.0
	c.shelter.stash.water = 10
	c.shelter.stash.food = 10
	# Fixture-only adjacent containers, preserving actual generated stock.
	c.layout.containers[second].position = point
	var before: Dictionary = c.to_dict()
	var plan: Dictionary = c.shelter_contingency_collection_status(["b", "a"], aid, steps, 120, 30)
	check(plan.valid and plan.all_steps_ready and plan.covered and plan.steps.size() == 3, "refuge collection previews complete ordered team sequence")
	check(plan.baseline.shortfall == {"food": 2, "water": 2} and plan.projected_shortfall == {"food": 0, "water": 0}, "refuge collection accounts for each survivor's individual needs")
	check(plan.steps[0].taken == plan.steps[2].taken and not plan.steps[0].taken.is_empty(), "refuge collection respects independent owner ledgers for same container")
	check(plan.steps[1].free_after <= plan.steps[0].free_after and plan.steps[2].free_after == plan.steps[0].free_after, "refuge collection carries forward only each actor's own remaining capacity")
	check(c.to_dict() == before and c.shelter_contingency_collection_status(["a", "b"], aid, steps, 120, 30) == plan, "refuge collection deterministic and read-only")
	check(not c.shelter_contingency_collection_status(["a", "b"], aid, [steps[0], steps[0]], 120, 30).valid and not c.shelter_contingency_collection_status(["a"], aid, steps, 120, 30).valid and not c.shelter_contingency_collection_status(["a"], aid, [null], 120, 30).valid, "refuge collection rejects duplicate owner-container and malformed steps")
	c.set_position("b", p)
	var remote: Dictionary = c.shelter_contingency_collection_status(["a", "b"], aid, steps, 120, 30)
	check(remote.valid and remote.blocked_steps == [2] and not remote.all_steps_ready and remote.steps[0].taken.is_empty() and remote.steps[2].taken.is_empty(), "refuge collection blocks entire preview for inaccessible step without exposing remote stock")
	c.set_position("b", point)
	threats.local = true
	check(c.shelter_contingency_collection_status(["a", "b"], aid, steps, 120, 30).blocked_steps == [0, 1, 2], "refuge collection rejects live local danger")
	threats.local = false
	a.session.inventory.scrap = a.session.capacity - 3
	var tight: Dictionary = c.shelter_contingency_collection_status(["a", "b"], aid, steps, 120, 30)
	check(tight.all_steps_ready and tight.steps[0].free_after == 0 and tight.steps[1].taken.is_empty() and tight.members.a.free == 0, "refuge collection prevents sequential capacity reuse")
	for step: Dictionary in tight.steps:
		check(c.loot(step.identity, step.container_id).taken == step.taken, "refuge collection matches actual ordered loot step " + str(step.index))
	var actual: Dictionary = c.shelter_contingency_provision_status(["a", "b"], aid, 0, 120, 0, 30)
	check(actual.covered == tight.covered and actual.shortfall == tight.projected_shortfall and is_equal_approx(maxf(0.0, actual.max_stay_minutes - 120.0), tight.projected_margin_minutes), "refuge collection collective autonomy matches real inventory after execution")
	_empty(b.session)
	var depleted: Dictionary = c.shelter_contingency_collection_status(["b"], aid, [steps[2]], 120, 30)
	check(depleted.all_steps_ready and not depleted.covered and depleted.steps[0].taken.is_empty(), "refuge collection never assumes future refill")
	c.set_connected("b", false)
	check(not c.shelter_contingency_collection_status(["a", "b"], aid, steps, 120, 30).valid, "refuge collection rejects disconnected member")
	c.set_connected("b", true)
	check(c.shelter.stash.water == 10 and c.shelter.stash.food == 10 and c.shelter.position == p, "refuge collection preserves primary stock and anchor")
	c.layout.containers[second].position = original
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and not restored.shelter_contingency_collection_status(["b"], aid, [steps[2]], 120, 30).all_steps_ready, "refuge collection checkpoint requires fresh observations")
	restored.threat_at = func(_pos: Vector3) -> bool: return false
	restored.building_threat = func(_id: String) -> bool: return false
	check(restored.shelter_contingency_collection_status(["b"], aid, [steps[2]], 120, 30) == c.shelter_contingency_collection_status(["b"], aid, [steps[2]], 120, 30), "refuge collection reconstructs personal depletion without persistent plan")

func _test_contingency_collection_optimization(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	_empty(a.session)
	_empty(b.session)
	a.session.inventory.bed = 1
	var primary: Dictionary = c.layout.buildings[0]
	var pid: String = primary.id
	var p: Vector3 = c.layout.room_position(primary, primary.rooms[0])
	var first := ""
	var second := ""
	for id: String in c.layout.containers:
		var box: Dictionary = c.layout.containers[id]
		if box.building == pid or str(box.building).is_empty() or box.kind != "pantry":
			continue
		for other: String in c.layout.containers:
			if other != id and c.layout.containers[other].building == box.building:
				first = id
				second = other
				break
		if not first.is_empty():
			break
	check(not first.is_empty() and not second.is_empty(), "collection optimizer fixture finds same-site containers")
	if first.is_empty() or second.is_empty():
		return
	var aid: String = c.layout.containers[first].building
	var point: Vector3 = c.layout.containers[first].position
	var original_point: Vector3 = c.layout.containers[second].position
	var threats := {"local": false}
	c.building_threat = func(_id: String) -> bool: return false
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_pos: Vector3) -> bool: return threats.local
	var boxes: Array = [first, second]
	check(not c.shelter_contingency_collection_optimization(["a"], aid, boxes, 120, 30).valid, "collection optimizer requires primary context")
	_inspect(c, "a", primary)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", pid)
	c.set_position("a", point)
	c.set_position("b", point)
	a.session.hunger = 20.0
	a.session.thirst = 20.0
	b.session.hunger = 100.0
	b.session.thirst = 20.0
	a.session.inventory.scrap = a.session.capacity - 2
	b.session.inventory.scrap = b.session.capacity - 1
	c.shelter.stash.food = 10
	c.shelter.stash.water = 10
	# Controlled counterexample: taking food first fills the bag with junk.
	# Fixture stock and position are restored before the persistence check.
	var original_a: Dictionary = a.loot.duplicate(true)
	var original_b: Dictionary = b.loot.duplicate(true)
	c.layout.containers[second].position = point
	for record: Dictionary in [a, b]:
		record.loot[first].remaining = {"food": 1, "scrap": 2}
		record.loot[second].remaining = {"water": 1}
	var bad_steps: Array = [{"identity": "a", "container_id": first}, {"identity": "a", "container_id": second}, {"identity": "b", "container_id": second}]
	var bad: Dictionary = c.shelter_contingency_collection_status(["a", "b"], aid, bad_steps, 120, 30)
	check(bad.all_steps_ready and not bad.covered and bad.projected_shortfall.water == 1, "collection optimizer counterexample loses water with wrong order")
	var before: Dictionary = c.to_dict()
	var best: Dictionary = c.shelter_contingency_collection_optimization(["b", "a"], aid, boxes, 120, 30)
	var expected: Array = [{"identity": "a", "container_id": second}, {"identity": "a", "container_id": first}, {"identity": "b", "container_id": second}]
	check(best.valid and best.covered and best.can_collect_now and best.steps == expected, "collection optimizer finds complete order instead of greedy food first")
	check(best.members.a.selected == [second, first] and best.members.b.selected == [second] and best.members.a.free_after == 0 and best.members.b.free_after == 0, "collection optimizer prioritizes individual deficiencies and capacity")
	check(best.projected_shortfall == {"food": 0, "water": 0} and best.collection.steps[1].taken == {"food": 1}, "collection optimizer forecasts actual accepted items not all stock")
	check(c.to_dict() == before and c.shelter_contingency_collection_optimization(["a", "b"], aid, [second, first], 120, 30) == best, "collection optimizer is deterministic and read-only")
	var team: Dictionary = c.shelter_contingency_team_collection_optimization(["a", "b"], aid, boxes, 120, 30)
	check(team.covered and team.steps == expected and not team.globally_optimal, "team collection optimizer preserves non-greedy personal order")
	var interleaved: Dictionary = c.shelter_contingency_interleaved_collection_optimization(["a", "b"], aid, boxes, 120, 30)
	check(interleaved.covered and interleaved.steps.size() == 3 and interleaved.steps.find(expected[0]) < interleaved.steps.find(expected[1]) and interleaved.steps.has(expected[2]), "interleaved optimizer finds water-first capacity counterexample")
	check(interleaved.plan.actions.size() == 3 and interleaved.projected_shortfall == {"food": 0, "water": 0}, "interleaved optimizer avoids unnecessary transfers")
	check(not c.shelter_contingency_collection_optimization(["a"], aid, [first, first], 120, 30).valid and not c.shelter_contingency_collection_optimization(["a"], aid, [], 120, 30).valid and not c.shelter_contingency_collection_optimization(["a"], aid, boxes, NAN, 30).valid, "collection optimizer rejects invalid selections and duration")
	c.set_position("b", p)
	var remote: Dictionary = c.shelter_contingency_collection_optimization(["a", "b"], aid, boxes, 120, 30)
	check(remote.can_collect_now and not remote.covered and remote.members.b.selected.is_empty() and remote.members.b.rejected == {first: "out_of_reach", second: "out_of_reach"} and remote.projected_shortfall.water == 1, "collection optimizer omits inaccessible owner without pooling surplus")
	c.set_position("b", point)
	threats.local = true
	var danger: Dictionary = c.shelter_contingency_collection_optimization(["a", "b"], aid, boxes, 120, 30)
	check(danger.valid and not danger.can_collect_now and danger.steps.is_empty() and danger.members.a.rejected[first] == "local_threat", "collection optimizer refuses unsafe interactions")
	threats.local = false
	a.session.inventory.scrap += 1
	var tight: Dictionary = c.shelter_contingency_collection_optimization(["a", "b"], aid, boxes, 120, 30)
	check(tight.can_collect_now and not tight.covered and tight.members.a.selected.size() == 1 and tight.members.a.missing_units == 1, "collection optimizer minimizes unresolved shortage without inventing slots")
	a.session.inventory.scrap -= 1
	for step: Dictionary in best.collection.steps:
		check(c.loot(step.identity, step.container_id).taken == step.taken, "collection optimizer matches executed step " + str(step.index))
	var actual: Dictionary = c.shelter_contingency_provision_status(["a", "b"], aid, 0, 120, 0, 30)
	check(actual.covered and actual.shortfall == best.projected_shortfall and is_equal_approx(actual.max_stay_minutes - 120.0, best.projected_margin_minutes), "collection optimizer matches actual collective autonomy")
	var enough: Dictionary = c.shelter_contingency_collection_optimization(["a", "b"], aid, boxes, 120, 30)
	check(enough.covered and enough.reason == "already_covered" and enough.steps.is_empty() and not enough.can_collect_now, "collection optimizer stops when requested reserve is covered")
	_empty(a.session)
	var depleted: Dictionary = c.shelter_contingency_collection_optimization(["a"], aid, boxes, 120, 30)
	check(not depleted.covered and depleted.reason == "no_local_improvement" and depleted.steps.is_empty(), "collection optimizer never collects irrelevant junk or predicts future refill")
	c.set_connected("b", false)
	check(not c.shelter_contingency_collection_optimization(["a", "b"], aid, boxes, 120, 30).valid, "collection optimizer rejects unavailable team member")
	c.set_connected("b", true)
	check(c.shelter.stash.food == 10 and c.shelter.stash.water == 10 and c.shelter.position == p, "collection optimizer preserves depot and base")
	a.loot = original_a
	b.loot = original_b
	c.layout.containers[second].position = original_point
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and not restored.shelter_contingency_collection_optimization(["a"], aid, boxes, 120, 30).can_collect_now, "collection optimizer reload requires fresh observations")
	restored.threat_at = func(_pos: Vector3) -> bool: return false
	restored.building_threat = func(_id: String) -> bool: return false
	check(restored.shelter_contingency_collection_optimization(["a"], aid, boxes, 120, 30) == c.shelter_contingency_collection_optimization(["a"], aid, boxes, 120, 30), "collection optimizer reconstructs without new persistent state")

func _test_contingency_collection_redistribution(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	_empty(a.session)
	_empty(b.session)
	a.session.inventory.bed = 1
	var primary: Dictionary = c.layout.buildings[0]
	var pid: String = primary.id
	var p: Vector3 = c.layout.room_position(primary, primary.rooms[0])
	var box_id := ""
	for id: String in c.layout.containers:
		var box: Dictionary = c.layout.containers[id]
		if box.building != pid and not str(box.building).is_empty() and box.kind == "pantry" and int(box.contents.get("food", 0)) > 0 and int(box.contents.get("water", 0)) > 0:
			box_id = id
			break
	check(not box_id.is_empty(), "collection redistribution fixture finds pantry")
	if box_id.is_empty():
		return
	var aid: String = c.layout.containers[box_id].building
	var point: Vector3 = c.layout.containers[box_id].position
	var threats := {"inside": false, "local": false}
	c.building_threat = func(site: String) -> bool: return site == aid and threats.inside
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_pos: Vector3) -> bool: return threats.local
	var steps: Array = [{"identity": "a", "container_id": box_id}]
	check(not c.shelter_contingency_collection_redistribution_status(["a", "b"], aid, steps, 120, 30).valid, "collection redistribution requires primary context")
	_inspect(c, "a", primary)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", pid)
	for who: String in ["a", "b"]:
		c.set_position(who, point)
		c.players[who].session.hunger = 20.0
		c.players[who].session.thirst = 20.0
	a.session.inventory.food = 1
	a.session.inventory.water = 1
	c.shelter.stash.food = 10
	c.shelter.stash.water = 10
	var baseline: Dictionary = c.shelter_contingency_collection_redistribution_status(["a", "b"], aid, [], 120, 30)
	check(baseline.valid and not baseline.can_plan and not baseline.covered and baseline.projected_shortfall == {"food": 1, "water": 1}, "collection redistribution preserves donor reserve before collection")
	var before: Dictionary = c.to_dict()
	var plan: Dictionary = c.shelter_contingency_collection_redistribution_status(["b", "a"], aid, steps, 120, 30)
	check(plan.valid and plan.can_plan and plan.covered and not plan.collection.covered, "collection redistribution covers team only after sharing collected surplus")
	check(plan.redistribution.steps == [{"sender": "a", "receiver": "b", "kind": "food", "count": 1}, {"sender": "a", "receiver": "b", "kind": "water", "count": 1}], "collection redistribution plans exact donor receiver and amounts")
	check(plan.redistribution.members.a.food >= 1 and plan.redistribution.members.a.water >= 1 and plan.projected_shortfall == {"food": 0, "water": 0}, "collection redistribution retains full donor requirement")
	check(c.to_dict() == before and c.shelter_contingency_collection_redistribution_status(["a", "b"], aid, steps, 120, 30) == plan, "collection redistribution deterministic and read-only")
	check(not c.shelter_contingency_collection_redistribution_status(["a", "b"], aid, [steps[0], steps[0]], 120, 30).valid and not c.shelter_contingency_collection_redistribution_status(["a"], aid, [null], 120, 30).valid and not c.shelter_contingency_collection_redistribution_status(["a", "b"], aid, steps, NAN, 30).valid, "collection redistribution rejects malformed sequences and horizons")
	b.session.inventory.scrap = b.session.capacity - 1
	var tight: Dictionary = c.shelter_contingency_collection_redistribution_status(["a", "b"], aid, steps, 120, 30)
	check(tight.can_plan and not tight.covered and tight.redistribution.members.b.free == 0 and tight.projected_shortfall.food + tight.projected_shortfall.water == 1 and tight.redistribution.steps.size() == 1, "collection redistribution respects receiver remaining capacity")
	_empty(b.session)
	c.set_position("b", p)
	var remote: Dictionary = c.shelter_contingency_collection_redistribution_status(["a", "b"], aid, steps, 120, 30)
	check(remote.can_plan and not remote.covered and remote.blocked_members.b == "outside_refuge" and remote.redistribution.steps.is_empty(), "collection redistribution refuses remote transfers")
	c.set_position("b", point)
	threats.inside = true
	var infected: Dictionary = c.shelter_contingency_collection_redistribution_status(["a", "b"], aid, steps, 120, 30)
	check(infected.valid and not infected.can_plan and infected.reason == "step_blocked" and infected.redistribution.is_empty(), "collection redistribution stops when collection loses security")
	threats.inside = false
	threats.local = true
	check(not c.shelter_contingency_collection_redistribution_status(["a", "b"], aid, steps, 120, 30).can_plan, "collection redistribution refuses threatened collection")
	threats.local = false
	c.set_connected("b", false)
	check(not c.shelter_contingency_collection_redistribution_status(["a", "b"], aid, steps, 120, 30).valid, "collection redistribution rejects disconnected member")
	c.set_connected("b", true)
	check(c.loot("a", box_id).taken == plan.collection.steps[0].taken, "collection redistribution matches actual collection")
	var sharing: Dictionary = c.shelter_contingency_collection_redistribution_status(["a", "b"], aid, [], 120, 30)
	check(sharing.redistribution.steps == plan.redistribution.steps and sharing.covered, "collection redistribution matches fresh transfer-only forecast after loot")
	c.threat_at = Callable()
	var unknown: Dictionary = c.shelter_contingency_collection_redistribution_status(["a", "b"], aid, [], 120, 30)
	check(not unknown.can_plan and not unknown.covered and unknown.blocked_members == {"a": "threat_unknown", "b": "threat_unknown"}, "collection redistribution requires fresh transfer observations")
	c.threat_at = func(_pos: Vector3) -> bool: return false
	for step: Dictionary in sharing.redistribution.steps:
		check(c.transfer(step.sender, step.receiver, step.kind, step.count) == step.count, "collection redistribution matches executed transfer " + step.kind)
	var actual: Dictionary = c.shelter_contingency_provision_status(["a", "b"], aid, 0, 120, 0, 30)
	check(actual.covered and actual.shortfall == plan.projected_shortfall and is_equal_approx(actual.max_stay_minutes - 120.0, plan.projected_margin_minutes), "collection redistribution matches actual team autonomy")
	check(c.shelter_contingency_collection_redistribution_status(["a", "b"], aid, steps, 120, 30).covered and not c.shelter_contingency_collection_redistribution_status(["a", "b"], aid, steps, 120, 30).can_plan, "collection redistribution avoids duplicate actions on depleted stock")
	check(c.shelter.stash.food == 10 and c.shelter.stash.water == 10 and c.shelter.position == p, "collection redistribution preserves primary base and depot")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and not restored.shelter_contingency_collection_redistribution_status(["a", "b"], aid, [], 120, 30).can_plan, "collection redistribution checkpoint preserves actual inventory")
	restored.threat_at = func(_pos: Vector3) -> bool: return false
	restored.building_threat = func(_id: String) -> bool: return false
	check(restored.shelter_contingency_collection_redistribution_status(["a", "b"], aid, [], 120, 30) == c.shelter_contingency_collection_redistribution_status(["a", "b"], aid, [], 120, 30), "collection redistribution reconstructs without persistent plans")

func _test_contingency_team_collection_optimization(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	_empty(a.session)
	_empty(b.session)
	a.session.inventory.bed = 1
	var primary: Dictionary = c.layout.buildings[0]
	var pid: String = primary.id
	var p: Vector3 = c.layout.room_position(primary, primary.rooms[0])
	var box_id := ""
	for id: String in c.layout.containers:
		var box: Dictionary = c.layout.containers[id]
		if box.building != pid and not str(box.building).is_empty() and box.kind == "pantry" and int(box.contents.get("food", 0)) > 0 and int(box.contents.get("water", 0)) > 0:
			box_id = id
			break
	check(not box_id.is_empty(), "team collection optimizer fixture finds pantry")
	if box_id.is_empty():
		return
	var aid: String = c.layout.containers[box_id].building
	var point: Vector3 = c.layout.containers[box_id].position
	var threats := {"local": false, "inside": false}
	c.building_threat = func(site: String) -> bool: return site == aid and threats.inside
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_pos: Vector3) -> bool: return threats.local
	var boxes: Array = [box_id]
	check(not c.shelter_contingency_team_collection_optimization(["a", "b"], aid, boxes, 120, 30).valid, "team collection optimizer requires primary context")
	_inspect(c, "a", primary)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", pid)
	for who: String in ["a", "b"]:
		c.set_position(who, point)
		c.players[who].session.hunger = 20.0
		c.players[who].session.thirst = 20.0
	check(not c.loot("b", box_id).taken.is_empty() and c.container_for("b", box_id).open, "team collection optimizer fixture depletes receiver's personal stock")
	_empty(b.session)
	a.session.inventory.food = 1
	a.session.inventory.water = 1
	c.shelter.stash.food = 10
	c.shelter.stash.water = 10
	var personal: Dictionary = c.shelter_contingency_collection_optimization(["a", "b"], aid, boxes, 120, 30)
	check(not personal.can_collect_now and not personal.covered, "team collection optimizer counterexample cannot be solved by personal-only optimization")
	var before: Dictionary = c.to_dict()
	var best: Dictionary = c.shelter_contingency_team_collection_optimization(["b", "a"], aid, boxes, 120, 30)
	check(best.valid and best.can_plan and best.covered and best.steps == [{"identity": "a", "container_id": box_id}], "team collection optimizer selects already supplied collector to help ally")
	check(best.plan.redistribution.steps.size() == 2 and best.projected_shortfall == {"food": 0, "water": 0} and best.evaluated >= 2 and not best.globally_optimal, "team collection optimizer scores combined forecast and discloses bounded search")
	check(c.to_dict() == before and c.shelter_contingency_team_collection_optimization(["a", "b"], aid, boxes, 120, 30) == best, "team collection optimizer is deterministic and read-only")
	check(not c.shelter_contingency_team_collection_optimization(["a"], aid, [box_id, box_id], 120, 30).valid and not c.shelter_contingency_team_collection_optimization(["a"], aid, [], 120, 30).valid and not c.shelter_contingency_team_collection_optimization(["a"], aid, boxes, NAN, 30).valid, "team collection optimizer rejects invalid inputs")
	b.session.inventory.scrap = b.session.capacity - 1
	var tight: Dictionary = c.shelter_contingency_team_collection_optimization(["a", "b"], aid, boxes, 120, 30)
	check(tight.can_plan and not tight.covered and tight.projected_shortfall.food + tight.projected_shortfall.water == 1 and tight.plan.redistribution.members.b.free == 0, "team collection optimizer minimizes shortage under receiver capacity limit")
	b.session.inventory.scrap += 1
	var full: Dictionary = c.shelter_contingency_team_collection_optimization(["a", "b"], aid, boxes, 120, 30)
	check(not full.can_plan and full.steps.is_empty() and full.reason == "no_local_improvement", "team collection optimizer omits futile collection when receiver is full")
	_empty(b.session)
	c.set_position("b", p)
	var remote: Dictionary = c.shelter_contingency_team_collection_optimization(["a", "b"], aid, boxes, 120, 30)
	check(not remote.can_plan and remote.rejected.b[box_id] == "out_of_reach" and remote.projected_shortfall == {"food": 1, "water": 1}, "team collection optimizer never assumes remote sharing")
	c.set_position("b", point)
	threats.local = true
	var danger: Dictionary = c.shelter_contingency_team_collection_optimization(["a", "b"], aid, boxes, 120, 30)
	check(not danger.can_plan and danger.rejected.a[box_id] == "local_threat" and danger.steps.is_empty(), "team collection optimizer rejects threatened collectors")
	threats.local = false
	threats.inside = true
	check(not c.shelter_contingency_team_collection_optimization(["a", "b"], aid, boxes, 120, 30).can_plan, "team collection optimizer rejects infected refuge")
	threats.inside = false
	a.session.inventory.food = 2
	a.session.inventory.water = 2
	var sharing: Dictionary = c.shelter_contingency_team_collection_optimization(["a", "b"], aid, boxes, 120, 30)
	check(sharing.covered and sharing.can_plan and sharing.steps.is_empty() and sharing.evaluated == 1 and sharing.plan.redistribution.steps.size() == 2, "team collection optimizer prefers transfer-only when sufficient")
	a.session.inventory.food = 1
	a.session.inventory.water = 1
	for step: Dictionary in best.plan.collection.steps:
		check(c.loot(step.identity, step.container_id).taken == step.taken, "team collection optimizer actual collection matches forecast")
	for step: Dictionary in best.plan.redistribution.steps:
		check(c.transfer(step.sender, step.receiver, step.kind, step.count) == step.count, "team collection optimizer actual transfer matches forecast " + step.kind)
	var actual: Dictionary = c.shelter_contingency_provision_status(["a", "b"], aid, 0, 120, 0, 30)
	check(actual.covered and actual.shortfall == best.projected_shortfall and is_equal_approx(actual.max_stay_minutes - 120.0, best.projected_margin_minutes), "team collection optimizer matches final actual autonomy")
	var enough: Dictionary = c.shelter_contingency_team_collection_optimization(["a", "b"], aid, boxes, 120, 30)
	check(enough.covered and not enough.can_plan and enough.steps.is_empty() and enough.reason == "already_covered", "team collection optimizer stops once team reserve is satisfied")
	c.set_connected("b", false)
	check(not c.shelter_contingency_team_collection_optimization(["a", "b"], aid, boxes, 120, 30).valid, "team collection optimizer rejects unavailable roster")
	c.set_connected("b", true)
	check(c.shelter.stash.food == 10 and c.shelter.stash.water == 10 and c.shelter.position == p, "team collection optimizer preserves depot and anchor")
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and not restored.shelter_contingency_team_collection_optimization(["a", "b"], aid, boxes, 120, 30).can_plan, "team collection optimizer checkpoint preserves consumed stock")
	restored.threat_at = func(_pos: Vector3) -> bool: return false
	restored.building_threat = func(_id: String) -> bool: return false
	check(restored.shelter_contingency_team_collection_optimization(["a", "b"], aid, boxes, 120, 30) == c.shelter_contingency_team_collection_optimization(["a", "b"], aid, boxes, 120, 30), "team collection optimizer reconstructs without persistent plan")

func _test_contingency_interleaved_collection(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var scout: Dictionary = c.add_player("scout")
	for record: Dictionary in [a, b, scout]:
		_empty(record.session)
	a.session.inventory.bed = 1
	var primary: Dictionary = c.layout.buildings[0]
	var pid: String = primary.id
	var p: Vector3 = c.layout.room_position(primary, primary.rooms[0])
	var first := ""
	var second := ""
	for id: String in c.layout.containers:
		var box: Dictionary = c.layout.containers[id]
		if box.building == pid or str(box.building).is_empty() or box.kind != "pantry":
			continue
		for other: String in c.layout.containers:
			if other != id and c.layout.containers[other].building == box.building:
				first = id
				second = other
				break
		if not first.is_empty():
			break
	check(not first.is_empty() and not second.is_empty(), "interleaved collection fixture finds same-site containers")
	if first.is_empty() or second.is_empty():
		return
	var aid: String = c.layout.containers[first].building
	var point: Vector3 = c.layout.containers[first].position
	var original_point: Vector3 = c.layout.containers[second].position
	var original_loot: Dictionary = a.loot.duplicate(true)
	var threats := {"local": false, "inside": false}
	c.building_threat = func(site: String) -> bool: return site == aid and threats.inside
	c.entry_under_attack = func(_id: String) -> bool: return false
	c.threat_at = func(_pos: Vector3) -> bool: return threats.local
	var roster: Array = ["a", "b", "scout"]
	var steps: Array = [{"identity": "a", "container_id": first}, {"identity": "a", "container_id": second}]
	check(not c.shelter_contingency_interleaved_collection_status(roster, aid, steps, 120, 30).valid, "interleaved collection requires primary context")
	_inspect(c, "a", primary)
	c.set_position("a", p)
	c.place_bed("a", p)
	c.activate_shelter("a", pid)
	for who: String in roster:
		c.set_position(who, point)
		c.players[who].session.hunger = 20.0
		c.players[who].session.thirst = 20.0
	a.session.inventory.food = 2
	a.session.inventory.water = 1
	a.session.inventory.scrap = a.session.capacity - 3
	scout.session.inventory.food = 1
	c.shelter.stash.food = 10
	c.shelter.stash.water = 10
	# Fixture: adjacent containers each offer one water. Restore the
	# generated stocks and geometry before checking persistence.
	c.layout.containers[second].position = point
	a.loot[first].remaining = {"water": 1}
	a.loot[second].remaining = {"water": 1}
	var batch: Dictionary = c.shelter_contingency_collection_redistribution_status(roster, aid, steps, 120, 30)
	check(batch.valid and not batch.covered and batch.projected_shortfall == {"food": 0, "water": 2} and batch.collection.steps[0].taken.is_empty() and batch.collection.steps[1].taken.is_empty(), "interleaved collection counterexample blocks batch loot with full donor bag")
	var before: Dictionary = c.to_dict()
	var plan: Dictionary = c.shelter_contingency_interleaved_collection_status(roster, aid, steps, 120, 30)
	check(plan.valid and plan.can_plan and plan.covered and plan.projected_shortfall == {"food": 0, "water": 0}, "interleaved collection recovers capacity and fully covers team")
	check(plan.actions.size() == 5 and plan.actions[0] == {"action": "transfer", "sender": "a", "receiver": "b", "kind": "food", "count": 1} and plan.actions[1].action == "loot" and plan.actions[2].action == "transfer" and plan.actions[3].action == "loot" and plan.actions[4].action == "transfer", "interleaved collection orders transfer loot transfer loot transfer")
	check(plan.actions[1].free_before == 1 and plan.actions[1].free_after == 0 and plan.actions[3].free_before == 1 and plan.actions[3].free_after == 0, "interleaved collection reuses only genuinely freed slots")
	check(plan.rounds.size() == 3 and plan.rounds[0].shortfall.water == 2 and plan.rounds[1].shortfall.water == 1 and plan.rounds[2].shortfall.water == 0, "interleaved collection reports progressive shortage recovery")
	check(plan.final_sharing.members.a.food == 1 and plan.final_sharing.members.a.water == 1 and plan.final_sharing.members.a.free == 1, "interleaved collection preserves donor's full reserve")
	check(c.to_dict() == before and c.shelter_contingency_interleaved_collection_status(["scout", "b", "a"], aid, steps, 120, 30) == plan, "interleaved collection is deterministic and read-only")
	# Restrict the controlled optimizer counterexample to the donor's stock.
	var original_b: Dictionary = b.loot.duplicate(true)
	var original_scout: Dictionary = scout.loot.duplicate(true)
	for record: Dictionary in [b, scout]:
		record.loot[first].remaining = {}
		record.loot[second].remaining = {}
	var boxes: Array = [first, second]
	var optimizer_before: Dictionary = c.to_dict()
	var optimized: Dictionary = c.shelter_contingency_interleaved_collection_optimization(roster, aid, boxes, 120, 30)
	check(c.to_dict() == optimizer_before and c.shelter_contingency_interleaved_collection_optimization(["scout", "b", "a"], aid, [second, first], 120, 30) == optimized, "interleaved optimizer deterministic and read-only")
	var withdrawal_options: Array = [{"id": pid, "travel_minutes": 60.0}]
	var intermediate: Dictionary = {}
	for building: Dictionary in c.layout.buildings:
		if building.id == pid or building.id == aid:
			continue
		intermediate = building
		break
	check(not intermediate.is_empty(), "prepared itinerary fixture finds intermediate refuge")
	if intermediate.is_empty():
		return
	for who: String in roster:
		_inspect(c, who, intermediate)
		c.set_position(who, point)
	optimizer_before = c.to_dict()
	var itinerary: Array = [{"id": intermediate.id, "travel_minutes": 40.0, "rest_minutes": 20.0}, {"id": pid, "travel_minutes": 30.0, "rest_minutes": 30.0}]
	var rally: Dictionary = c.shelter_contingency_rally_status(roster, aid)
	check(rally.selected_index >= 0, "prepared withdrawal fixture finds local regrouping point")
	var rally_index: int = maxi(0, rally.selected_index)
	var staged: Dictionary = c.shelter_contingency_prepared_itinerary_status(roster, aid, rally_index, itinerary, boxes, 30, 30)
	check(staged.valid and staged.can_prepare and not staged.can_depart_now and staged.reason == "preparation_required", "prepared itinerary separates projected readiness from actual departure")
	check(staged.projected_all_stages_ready and staged.projected_reachable_prefix == 2 and staged.first_projected_blocked_index == -1 and not staged.current.all_stages_ready, "prepared itinerary recovers all cumulative checkpoints")
	check(staged.projected_total_minutes == 180.0 and staged.preparation.baseline.total_minutes == 180.0 and staged.stages[0].arrival.total_minutes == 100.0 and staged.stages[0].finish.total_minutes == 120.0 and staged.stages[1].arrival.total_minutes == 150.0 and staged.stages[1].finish.total_minutes == 180.0, "prepared itinerary charges preparation travel rest and reserve once")
	check(staged.stages[0].finish.carried == {"food": 3, "water": 3} and staged.stages[1].finish.carried == staged.stages[0].finish.carried and staged.stages[1].finish.shortfall == {"food": 0, "water": 0}, "prepared itinerary shares one hypothetical inventory across all cumulative budgets")
	check(staged.stages[0].arrival_offset_minutes == 70.0 and staged.stages[1].finish_offset_minutes == 150.0 and staged.requires_fresh_departure_check and not staged.journey_assessed, "prepared itinerary distinguishes elapsed offsets from buffered budget")
	check(c.to_dict() == optimizer_before and c.shelter_contingency_prepared_itinerary_status(["scout", "b", "a"], aid, rally_index, itinerary, [second, first], 30, 30) == staged, "prepared itinerary deterministic and read-only")
	var direct: Array = [{"id": pid, "travel_minutes": 60.0, "rest_minutes": 0.0}]
	var alternatives: Array = [{"id": "via", "stops": itinerary}, {"id": "direct", "stops": direct}, {"id": "invalid", "stops": []}]
	var comparison: Dictionary = c.shelter_contingency_prepared_replan_status(roster, aid, rally_index, alternatives, boxes, 30, 30)
	check(comparison.valid and comparison.can_prepare and not comparison.can_depart_now and comparison.recommended_option == "direct" and comparison.reason == "preparation_required", "prepared replan chooses shortest feasible preparation alternative")
	check(comparison.alternatives[0].budget_minutes == 120.0 and comparison.alternatives[0].remaining_minutes == 90.0 and comparison.alternatives[1].budget_minutes == 180.0, "prepared replan includes preparation and single contingency reserve")
	check(comparison.alternatives[0].rank == 1 and comparison.alternatives[0].preparation_actions == 5 and comparison.alternatives[0].additional_delay_margin > comparison.alternatives[1].additional_delay_margin, "prepared replan compares actual action counts and projected autonomy")
	check(comparison.alternatives[1].plan == staged and not comparison.alternatives[2].eligible and not comparison.alternatives[2].plan.valid, "prepared replan isolates malformed alternative without sharing hypothetical stock")
	check(c.to_dict() == optimizer_before and c.shelter_contingency_prepared_replan_status(["scout", "b", "a"], aid, rally_index, [alternatives[2], alternatives[1], alternatives[0]], [second, first], 30, 30) == comparison, "prepared replan deterministic and read-only")
	var ties: Dictionary = c.shelter_contingency_prepared_replan_status(roster, aid, rally_index, [{"id": "z", "stops": direct}, {"id": "a", "stops": direct}], boxes, 30, 30)
	check(ties.recommended_option == "a", "prepared replan stable identifier tie break")
	var start: Vector3 = rally.point
	var target: Vector3 = primary.entrance
	var waypoint: Vector3 = intermediate.entrance
	var d0: float = Vector2(start.x, start.z).distance_to(Vector2(target.x, target.z))
	var d1: float = Vector2(start.x, start.z).distance_to(Vector2(waypoint.x, waypoint.z))
	var d2: float = Vector2(waypoint.x, waypoint.z).distance_to(Vector2(target.x, target.z))
	var speed: float = maxf(1.0, (d1 + d2) / 60.0)
	var limit: float = maxf(d0, maxf(d1, d2)) + 1.0
	var via_id: String = "via:" + str(intermediate.id)
	var generated: Dictionary = c.shelter_contingency_generated_itinerary_status(roster, aid, rally_index, pid, [intermediate.id], boxes, speed, limit, 10, 30, 30)
	check(generated.valid and generated.generated.size() == 2 and generated.excluded.is_empty() and generated.recommended_option == "direct" and generated.can_prepare and not generated.can_depart_now, "generated itinerary compares direct and one-stop preparation candidates")
	check(generated.generated[0].legs[0].distance == d0 and generated.generated[0].stops[0].travel_minutes == maxf(1.0, ceilf(d0 / speed)), "generated itinerary estimates direct travel from actual rally point")
	check(generated.generated[1].id == via_id and generated.generated[1].legs[0].distance == d1 and generated.generated[1].legs[1].distance == d2 and generated.generated[1].stops[0].rest_minutes == 10 and generated.generated[1].stops[1].rest_minutes == 0, "generated itinerary budgets each leg and intermediate rest")
	check(generated.generated[1].estimated_minutes == maxf(1.0, ceilf(d1 / speed)) + maxf(1.0, ceilf(d2 / speed)) + 10, "generated itinerary rounds travel durations upward")
	var explicit_options: Array = []
	for item: Dictionary in generated.generated:
		explicit_options.append({"id": item.id, "stops": item.stops})
	check(generated.comparison == c.shelter_contingency_prepared_replan_status(roster, aid, rally_index, explicit_options, boxes, 30, 30), "generated itinerary reuses authoritative prepared comparison")
	check(generated.distance_basis == "planar_estimate" and not generated.journey_assessed and not generated.comparison.journey_assessed, "generated itinerary never claims navigable path or actual travel time")
	check(c.to_dict() == optimizer_before and c.shelter_contingency_generated_itinerary_status(["scout", "b", "a"], aid, rally_index, pid, [intermediate.id], [second, first], speed, limit, 10, 30, 30) == generated, "generated itinerary deterministic and read-only")
	var short_limit: Dictionary = c.shelter_contingency_generated_itinerary_status(roster, aid, rally_index, pid, [intermediate.id], boxes, speed, 0.01, 10, 30, 30)
	check(short_limit.valid and short_limit.generated.is_empty() and short_limit.excluded.size() == 2 and short_limit.excluded[0].reason == "leg_limit" and short_limit.reason == "no_candidate_within_limits", "generated itinerary excludes legs exceeding explicit distance limit")
	var long_duration: Dictionary = c.shelter_contingency_generated_itinerary_status(roster, aid, rally_index, pid, [intermediate.id], boxes, speed, limit, 10, 10050, 30)
	check(long_duration.valid and long_duration.generated.is_empty() and long_duration.excluded[1].reason == "duration_limit", "generated itinerary rejects combined duration above supported horizon")
	check(not c.shelter_contingency_generated_itinerary_status(roster, aid, rally_index, pid, [intermediate.id, intermediate.id], boxes, speed, limit, 10, 30, 30).valid and not c.shelter_contingency_generated_itinerary_status(roster, aid, rally_index, pid, [pid], boxes, speed, limit, 10, 30, 30).valid and not c.shelter_contingency_generated_itinerary_status(roster, aid, rally_index, pid, [], boxes, NAN, limit, 10, 30, 30).valid, "generated itinerary rejects repeated stops and nonfinite speed")
	var direct_only: Dictionary = c.shelter_contingency_generated_itinerary_status(roster, aid, rally_index, pid, [], boxes, speed, limit, 10, 30, 30)
	check(direct_only.valid and direct_only.generated.size() == 1 and direct_only.recommended_option == "direct", "generated itinerary supports direct-only pool")
	c.building_threat = func(site: String) -> bool: return site == intermediate.id
	var unsafe_via: Dictionary = c.shelter_contingency_generated_itinerary_status(roster, aid, rally_index, pid, [intermediate.id], boxes, speed, limit, 10, 30, 30)
	check(unsafe_via.recommended_option == "direct" and unsafe_via.comparison.alternatives[1].id == via_id and not unsafe_via.comparison.alternatives[1].eligible, "generated itinerary excludes unsafe intermediate from recommendation")
	var graph_unsafe: Dictionary = c.shelter_contingency_graph_itinerary_status(roster, aid, rally_index, pid, [intermediate.id], boxes, speed, limit, 10, 30, 30)
	check(graph_unsafe.valid and graph_unsafe.rejected[intermediate.id] == "security_infected" and graph_unsafe.generated.size() == 1 and graph_unsafe.recommended_option == "direct", "refuge graph excludes infected node before enumerating routes")
	c.building_threat = func(site: String) -> bool: return site == aid and threats.inside
	var graph: Dictionary = c.shelter_contingency_graph_itinerary_status(roster, aid, rally_index, pid, [intermediate.id], boxes, speed, limit, 10, 30, 30)
	check(graph.valid and graph.nodes.size() == 3 and graph.edge_count == 3 and graph.candidate_count == 2 and graph.generated.size() == 2 and graph.recommended_option == "direct" and graph.can_prepare and not graph.can_depart_now, "refuge graph connects surveyed refuge nodes and compares preparation")
	check(graph.generated[0].stops == generated.generated[0].stops and graph.generated[1].stops == generated.generated[1].stops and not graph.search_truncated and not graph.journey_assessed, "refuge graph preserves planar estimates and exposes candidate bounds")
	check(c.to_dict() == optimizer_before and c.shelter_contingency_graph_itinerary_status(["scout", "b", "a"], aid, rally_index, pid, [intermediate.id], [second, first], speed, limit, 10, 30, 30) == graph, "refuge graph deterministic and read-only")
	var terrain_graph: Dictionary = c.shelter_contingency_graph_itinerary_status(roster, aid, rally_index, pid, [intermediate.id], boxes, speed, limit, 10, 30, 30, true)
	check(terrain_graph.valid and terrain_graph.distance_basis == "sampled_terrain_corridors" and terrain_graph.surveyed_corridors > 0 and terrain_graph.edge_count <= graph.edge_count and not terrain_graph.journey_assessed, "terrain corridor graph integrates real map without claiming journey clearance")
	check(c.to_dict() == optimizer_before, "terrain corridor graph preserves campaign state")
	var detour_graph: Dictionary = c.shelter_contingency_graph_itinerary_status(roster, aid, rally_index, pid, [intermediate.id], boxes, speed, limit, 10, 30, 30, false, true)
	check(detour_graph.valid and detour_graph.distance_basis == "sampled_terrain_detours" and detour_graph.has("detour_search_truncated") and detour_graph.edge_count >= terrain_graph.edge_count and not detour_graph.journey_assessed, "terrain detour public graph enables surveyed recovery without claiming journey clearance")
	check(c.to_dict() == optimizer_before, "terrain detour public graph preserves campaign state")
	var risk_graph: Dictionary = c.shelter_contingency_graph_itinerary_status(roster, aid, rally_index, pid, [intermediate.id], boxes, speed, limit, 10, 30, 30, false, false, true)
	check(risk_graph.valid and risk_graph.threat_assessment == "local_snapshot" and risk_graph.observation_radius == 12.0 and risk_graph.threat_sample_spacing == 4.0 and not risk_graph.journey_assessed, "corridor risk public graph reports local observation limits")
	check(c.to_dict() == optimizer_before, "corridor risk public graph is read-only")
	var recon_graph: Dictionary = c.shelter_contingency_graph_itinerary_status(roster, aid, rally_index, pid, [intermediate.id], boxes, speed, limit, 10, 30, 30, false, false, false, true)
	check(recon_graph.valid and recon_graph.threat_assessment == "local_and_recent_recon" and recon_graph.recon_ttl_minutes == 15.0 and recon_graph.generated == risk_graph.generated and not recon_graph.journey_assessed, "progressive recon public graph integrates optional historical survey")
	check(c.to_dict() == optimizer_before and c._refuge_recon.is_empty(), "progressive recon graph preview does not record observations")
	var disconnected_graph: Dictionary = c.shelter_contingency_graph_itinerary_status(roster, aid, rally_index, pid, [intermediate.id], boxes, speed, 0.01, 10, 30, 30)
	check(disconnected_graph.valid and disconnected_graph.reason == "no_candidate_within_limits" and disconnected_graph.generated.is_empty(), "refuge graph does not fabricate links across distance limit")
	c.building_threat = func(site: String) -> bool: return site == pid
	var graph_blocked: Dictionary = c.shelter_contingency_graph_itinerary_status(roster, aid, rally_index, pid, [intermediate.id], boxes, speed, limit, 10, 30, 30)
	check(graph_blocked.valid and graph_blocked.reason == "destination_not_ready" and graph_blocked.rejected[pid] == "security_infected" and graph_blocked.comparison.is_empty(), "refuge graph rejects blocked terminal before expensive search")
	c.building_threat = func(site: String) -> bool: return site == aid and threats.inside
	check(not c.shelter_contingency_graph_itinerary_status(roster, aid, rally_index, pid, [intermediate.id, intermediate.id], boxes, speed, limit, 10, 30, 30).valid and not c.shelter_contingency_graph_itinerary_status(roster, aid, rally_index, pid, [pid], boxes, speed, limit, 10, 30, 30).valid and not c.shelter_contingency_graph_itinerary_status(roster, aid, rally_index, pid, [], boxes, NAN, limit, 10, 30, 30).valid, "refuge graph rejects repeated vertices and invalid speed")
	check(not c.shelter_contingency_prepared_replan_status(roster, aid, rally_index, [alternatives[0], alternatives[0]], boxes, 30, 30).valid and not c.shelter_contingency_prepared_replan_status(roster, aid, rally_index, alternatives, [first, first], 30, 30).valid and not c.shelter_contingency_prepared_replan_status(roster, aid, rally_index, alternatives, boxes, NAN, 30).valid, "prepared replan rejects invalid shared selection")
	# Both allies are supplied for a short trip but not a longer rest.
	b.session.inventory.food = 1
	b.session.inventory.water = 1
	scout.session.inventory.water = 1
	var longer: Array = [{"id": pid, "travel_minutes": 60.0, "rest_minutes": 300.0}]
	var mixed: Dictionary = c.shelter_contingency_prepared_replan_status(roster, aid, rally_index, [{"id": "long", "stops": longer}, {"id": "direct", "stops": direct}], boxes, 30, 30)
	check(mixed.recommended_option == "direct" and mixed.alternatives[0].rank == 0 and not mixed.can_prepare and mixed.alternatives[0].preparation_actions == 0 and mixed.alternatives[0].budget_minutes == 90.0, "prepared replan prefers already funded route without extra preparation")
	b.session.inventory.food = 0
	b.session.inventory.water = 0
	scout.session.inventory.water = 0
	c.building_threat = func(site: String) -> bool: return site == intermediate.id
	var fallback: Dictionary = c.shelter_contingency_prepared_replan_status(roster, aid, rally_index, alternatives, boxes, 30, 30)
	check(fallback.recommended_option == "direct" and fallback.alternatives[1].rank == 2 and fallback.alternatives[2].rank == 2, "prepared replan excludes infected intermediate stop")
	c.building_threat = func(site: String) -> bool: return site == pid
	var blocked: Dictionary = c.shelter_contingency_prepared_replan_status(roster, aid, rally_index, alternatives, boxes, 30, 30)
	check(blocked.valid and blocked.recommended_option.is_empty() and not blocked.can_prepare and not blocked.can_depart_now and blocked.reason == "no_ready_alternative", "prepared replan refuses all blocked alternatives")
	c.building_threat = func(site: String) -> bool: return site == aid and threats.inside
	c.set_connected("scout", false)
	check(not c.shelter_contingency_prepared_replan_status(roster, aid, rally_index, alternatives, boxes, 30, 30).valid, "prepared replan rejects unavailable common roster")
	c.set_connected("scout", true)
	optimizer_before = c.to_dict()
	var prolonged: Array = itinerary.duplicate(true)
	prolonged[1].rest_minutes = 330.0
	var insufficient: Dictionary = c.shelter_contingency_prepared_itinerary_status(roster, aid, rally_index, prolonged, boxes, 30, 30)
	check(insufficient.valid and not insufficient.can_prepare and not insufficient.projected_all_stages_ready and insufficient.first_projected_blocked_index == 0 and insufficient.projected_reachable_prefix == 0 and insufficient.stages[0].reason == "arrival_shortfall", "prepared itinerary preserves donor reserve for entire long journey even when early arrival remains underfunded")
	# Already carried provisions can cover the first stop while still
	# being insufficient for the final extended rest.
	b.session.inventory.food = 1
	b.session.inventory.water = 1
	scout.session.inventory.water = 1
	var partial: Dictionary = c.shelter_contingency_prepared_itinerary_status(roster, aid, rally_index, prolonged, boxes, 30, 30)
	check(partial.valid and not partial.can_prepare and not partial.projected_all_stages_ready and partial.first_projected_blocked_index == 1 and partial.projected_reachable_prefix == 1 and partial.stages[1].reason == "rest_shortfall", "prepared itinerary detects accumulated rest shortage without inventing resupply")
	b.session.inventory.food = 0
	b.session.inventory.water = 0
	scout.session.inventory.water = 0
	c.building_threat = func(site: String) -> bool: return site == intermediate.id
	var interrupted: Dictionary = c.shelter_contingency_prepared_itinerary_status(roster, aid, rally_index, itinerary, boxes, 30, 30)
	check(interrupted.valid and not interrupted.can_prepare and interrupted.preparation.is_empty() and not interrupted.projected_all_stages_ready, "prepared itinerary does not collect for an unsafe mandatory stop")
	c.building_threat = func(site: String) -> bool: return site == aid and threats.inside
	check(not c.shelter_contingency_prepared_itinerary_status(roster, aid, rally_index, itinerary, boxes, 10080, 30).valid and not c.shelter_contingency_prepared_itinerary_status(roster, aid, rally_index, itinerary, [first, first], 30, 30).valid and not c.shelter_contingency_prepared_itinerary_status(roster, aid, rally_index, [itinerary[1], itinerary[0]], boxes, 30, 30).valid, "prepared itinerary rejects excess horizon duplicate stock and premature primary stop")
	var prepared: Dictionary = c.shelter_contingency_prepared_withdrawal_status(roster, aid, rally_index, withdrawal_options, boxes, 30, 30, 30)
	check(prepared.valid and prepared.can_prepare and not prepared.can_depart_now and prepared.recommended_id == pid and prepared.reason == "preparation_required", "prepared withdrawal distinguishes conditional preparation from actual departure")
	check(prepared.destinations[0].current.provisions.total_minutes == 120.0 and prepared.destinations[0].total_minutes == 150.0 and prepared.destinations[0].preparation.baseline.total_minutes == 150.0, "prepared withdrawal includes preparation travel arrival and buffer exactly once")
	check(prepared.destinations[0].current.provisions.shortfall == {"food": 1, "water": 2} and prepared.destinations[0].projected_shortfall == {"food": 0, "water": 0} and prepared.destinations[0].preparation == optimized, "prepared withdrawal evaluates recovery using the real collection optimizer")
	check(not prepared.withdrawal.can_depart and prepared.withdrawal.recommended_id.is_empty() and prepared.requires_fresh_departure_check and not prepared.journey_assessed, "prepared withdrawal never substitutes hypothetical inventory into live departure clearance")
	check(c.to_dict() == optimizer_before and c.shelter_contingency_prepared_withdrawal_status(["scout", "b", "a"], aid, rally_index, withdrawal_options, [second, first], 30, 30, 30) == prepared, "prepared withdrawal deterministic and read-only")
	var too_long: Dictionary = c.shelter_contingency_prepared_withdrawal_status(roster, aid, rally_index, withdrawal_options, boxes, 330, 30, 30)
	check(too_long.valid and not too_long.can_prepare and too_long.recommended_id.is_empty() and not too_long.destinations[0].projected_covered, "prepared withdrawal rejects preparation exceeding available autonomy")
	threats.inside = true
	var infected_preparation: Dictionary = c.shelter_contingency_prepared_withdrawal_status(roster, aid, rally_index, withdrawal_options, boxes, 30, 30, 30)
	check(infected_preparation.valid and not infected_preparation.can_prepare and not infected_preparation.can_depart_now, "prepared withdrawal never recommends collecting inside infected source")
	threats.inside = false
	c.building_threat = func(site: String) -> bool: return site == pid
	var infected_destination: Dictionary = c.shelter_contingency_prepared_withdrawal_status(roster, aid, rally_index, withdrawal_options, boxes, 30, 30, 30)
	check(infected_destination.valid and not infected_destination.can_prepare and infected_destination.destinations[0].preparation.is_empty() and infected_destination.destinations[0].reason == "security_infected", "prepared withdrawal avoids preparation for blocked destination")
	c.building_threat = func(site: String) -> bool: return site == aid and threats.inside
	check(not c.shelter_contingency_prepared_withdrawal_status(roster, aid, rally_index, withdrawal_options, [first, first], 30, 30, 30).valid and not c.shelter_contingency_prepared_withdrawal_status(roster, aid, rally_index, withdrawal_options, boxes, NAN, 30, 30).valid and not c.shelter_contingency_prepared_withdrawal_status(roster, aid, rally_index, withdrawal_options, boxes, 10080, 30, 30).valid, "prepared withdrawal rejects invalid candidates and combined horizon")
	check(not c.shelter_contingency_prepared_withdrawal_status(roster, aid, rally_index, [withdrawal_options[0], withdrawal_options[0]], boxes, 30, 30, 30).valid, "prepared withdrawal rejects duplicate destinations")
	var next_transfer: Dictionary = plan.actions[0]
	var next_loot: Dictionary = plan.actions[1]
	var ready: Dictionary = c.shelter_contingency_resume_collection_status(roster, aid, next_transfer, boxes, 120, 30)
	check(ready.valid and ready.can_continue and not ready.can_replace and ready.replacement.is_empty(), "collection execution keeps valid action without expensive replanning")
	var stale: Dictionary = c.shelter_contingency_resume_collection_status(roster, aid, next_loot, boxes, 120, 30)
	check(stale.valid and not stale.can_continue and stale.reason == "loot_changed" and stale.can_replace and stale.replacement == optimized, "collection execution replans from live inventory when loot is premature")
	check(c.to_dict() == optimizer_before, "collection execution checks and replanning are read-only")
	check(c.shelter_contingency_next_action_status(roster, aid, null, 120, 30).reason == "plan_exhausted", "collection execution recognizes incomplete exhausted plan")
	var malformed: Dictionary = next_transfer.duplicate()
	malformed.count = 0.5
	check(not c.shelter_contingency_next_action_status(roster, aid, malformed, 120, 30).valid and not c.shelter_contingency_next_action_status(roster, aid, {"action": []}, 120, 30).valid and not c.shelter_contingency_next_action_status(roster, aid, 9, 120, 30).valid, "collection execution rejects malformed actions")
	malformed = next_loot.duplicate(true)
	malformed.free_after = 1
	check(not c.shelter_contingency_next_action_status(roster, aid, malformed, 120, 30).valid, "collection execution rejects inconsistent expected loot counts")
	check(c.shelter_contingency_next_action_status(roster, aid, next_transfer, 600, 30).reason == "donor_reserve_changed", "collection execution recomputes donor reserve for changed horizon")
	b.session.hunger = 100.0
	check(c.shelter_contingency_next_action_status(roster, aid, next_transfer, 120, 30).reason == "receiver_needs_changed", "collection execution detects changed recipient needs")
	b.session.hunger = 20.0
	b.session.inventory.scrap = b.session.capacity
	check(c.shelter_contingency_next_action_status(roster, aid, next_transfer, 120, 30).reason == "capacity_changed", "collection execution detects full recipient bag")
	_empty(b.session)
	c.set_position("b", p)
	check(c.shelter_contingency_next_action_status(roster, aid, next_transfer, 120, 30).reason == "outside_refuge", "collection execution rejects unavailable local recipient")
	c.set_position("b", point)
	threats.local = true
	var unsafe: Dictionary = c.shelter_contingency_resume_collection_status(roster, aid, next_transfer, boxes, 120, 30)
	check(unsafe.reason == "local_threat" and not unsafe.can_continue and not unsafe.can_replace, "collection execution refuses continuation and unsafe replacements")
	threats.local = false
	threats.inside = true
	check(c.shelter_contingency_next_action_status(roster, aid, next_loot, 120, 30).reason == "security_infected", "collection execution rechecks building infection")
	threats.inside = false
	c.threat_at = Callable()
	check(c.shelter_contingency_next_action_status(roster, aid, next_transfer, 120, 30).reason == "threat_unknown", "collection execution requires live observations")
	c.threat_at = func(_pos: Vector3) -> bool: return threats.local
	c.set_connected("scout", false)
	var unavailable: Dictionary = c.shelter_contingency_resume_collection_status(roster, aid, next_transfer, boxes, 120, 30)
	check(not unavailable.valid and unavailable.reason == "member_unavailable" and unavailable.replacement.is_empty(), "collection execution never silently drops unavailable roster member")
	c.set_connected("scout", true)
	check(optimized.valid and optimized.covered and optimized.can_plan and optimized.steps.size() == 2 and optimized.steps.has(steps[0]) and optimized.steps.has(steps[1]), "interleaved optimizer discovers donor collection after capacity release")
	check(optimized.plan.actions.size() == 5 and optimized.projected_shortfall == {"food": 0, "water": 0} and optimized.plan.final_sharing.members.a.free == 1, "interleaved optimizer preserves reserve and uses five real interactions")
	check(optimized.plan == c.shelter_contingency_interleaved_collection_status(roster, aid, optimized.steps, 120, 30), "interleaved optimizer output matches explicit ordered preview")
	check(optimized.evaluated > 1 and optimized.evaluated <= optimized.evaluation_limit and optimized.beam_width == 4 and optimized.depth_limit == 8 and not optimized.globally_optimal, "interleaved optimizer discloses bounded search")
	check(not c.shelter_contingency_interleaved_collection_optimization(roster, aid, [first, first], 120, 30).valid and not c.shelter_contingency_interleaved_collection_optimization(roster, aid, [], 120, 30).valid and not c.shelter_contingency_interleaved_collection_optimization(roster, aid, boxes, NAN, 30).valid, "interleaved optimizer rejects malformed input")
	c.set_position("scout", p)
	var absent_opt: Dictionary = c.shelter_contingency_interleaved_collection_optimization(roster, aid, boxes, 120, 30)
	check(absent_opt.can_plan and not absent_opt.covered and absent_opt.projected_shortfall.water == 1 and absent_opt.rejected.scout[first] == "out_of_reach", "interleaved optimizer omits inaccessible members and cannot share remotely")
	c.set_position("scout", point)
	threats.local = true
	var danger_opt: Dictionary = c.shelter_contingency_interleaved_collection_optimization(roster, aid, boxes, 120, 30)
	check(not danger_opt.can_plan and danger_opt.evaluated == 1 and danger_opt.steps.is_empty() and danger_opt.rejected.a[first] == "local_threat", "interleaved optimizer refuses threatened interactions")
	threats.local = false
	c.set_connected("scout", false)
	check(not c.shelter_contingency_interleaved_collection_optimization(roster, aid, boxes, 120, 30).valid, "interleaved optimizer rejects unavailable roster")
	c.set_connected("scout", true)
	# Four yielding branches at the first depth produce more than four
	# prefixes at the next depth. The high horizon prevents early coverage.
	for record: Dictionary in [b, scout]:
		record.loot[first].remaining = {"water": 1}
		record.loot[second].remaining = {"water": 1}
	var limited: Dictionary = c.shelter_contingency_interleaved_collection_optimization(roster, aid, boxes, 900, 30)
	check(limited.valid and limited.search_truncated and not limited.covered and limited.evaluated <= limited.evaluation_limit, "interleaved optimizer reports pruning rather than claiming exhaustive search")
	b.loot = original_b
	scout.loot = original_scout
	check(not c.shelter_contingency_interleaved_collection_status(roster, aid, [steps[0], steps[0]], 120, 30).valid and not c.shelter_contingency_interleaved_collection_status(roster, aid, [null], 120, 30).valid and not c.shelter_contingency_interleaved_collection_status(roster, aid, steps, NAN, 30).valid, "interleaved collection rejects invalid selections")
	var transfer_only: Dictionary = c.shelter_contingency_interleaved_collection_status(roster, aid, [], 120, 30)
	check(transfer_only.valid and transfer_only.actions.size() == 1 and transfer_only.projected_shortfall == batch.projected_shortfall, "interleaved collection supports existing-stock redistribution")
	c.set_position("a", p)
	var remote: Dictionary = c.shelter_contingency_interleaved_collection_status(roster, aid, steps, 120, 30)
	check(remote.valid and not remote.can_plan and remote.actions.is_empty() and remote.blocked_steps.size() == 2 and remote.blocked_steps[0].reason == "out_of_reach", "interleaved collection validates all interactions before revealing stock")
	c.set_position("a", point)
	c.set_position("scout", p)
	var absent: Dictionary = c.shelter_contingency_interleaved_collection_status(roster, aid, steps, 120, 30)
	check(absent.can_plan and not absent.covered and absent.blocked_members.scout == "outside_refuge" and absent.projected_shortfall.water == 1, "interleaved collection never shares remotely")
	c.set_position("scout", point)
	b.session.inventory.scrap = b.session.capacity
	var tight: Dictionary = c.shelter_contingency_interleaved_collection_status(roster, aid, steps, 120, 30)
	check(not tight.can_plan and not tight.covered and tight.actions[0].taken.is_empty() and tight.actions[1].taken.is_empty(), "interleaved collection never invents capacity when receiver cannot accept surplus")
	_empty(b.session)
	threats.local = true
	check(not c.shelter_contingency_interleaved_collection_status(roster, aid, steps, 120, 30).can_plan, "interleaved collection rejects local danger")
	threats.local = false
	threats.inside = true
	check(c.shelter_contingency_interleaved_collection_status(roster, aid, steps, 120, 30).blocked_steps[0].reason == "security_infected", "interleaved collection rejects infected site")
	threats.inside = false
	c.set_connected("scout", false)
	check(not c.shelter_contingency_interleaved_collection_status(roster, aid, steps, 120, 30).valid, "interleaved collection rejects disconnected roster")
	c.set_connected("scout", true)
	for i: int in range(plan.actions.size()):
		var action: Dictionary = plan.actions[i]
		var snapshot: Dictionary = c.to_dict()
		var verification: Dictionary = c.shelter_contingency_next_action_status(roster, aid, action, 120, 30)
		check(verification.can_execute and not verification.replan_required and c.to_dict() == snapshot, "collection execution validates live action " + str(i))
		if i == 1:
			a.session.inventory.scrap -= 1
			check(c.shelter_contingency_next_action_status(roster, aid, action, 120, 30).reason == "capacity_changed", "collection execution detects changed free slots even with same loot")
			a.session.inventory.scrap += 1
			a.loot[first].remaining = {}
			var changed: Dictionary = c.shelter_contingency_resume_collection_status(roster, aid, action, boxes, 120, 30)
			check(changed.reason == "loot_changed" and not changed.can_continue and changed.can_replace and not changed.replacement.steps.has(steps[0]), "collection execution detects stock depletion and offers current-stock alternative")
			a.loot[first].remaining = {"water": 1}
		var matched: bool = false
		if action.action == "transfer":
			matched = c.transfer(action.sender, action.receiver, action.kind, action.count) == action.count
		else:
			matched = c.loot(action.identity, action.container_id).taken == action.taken
		check(matched, "interleaved collection matches actual action " + str(i))
		if i == 1:
			check(c.shelter_contingency_next_action_status(roster, aid, action, 120, 30).reason == "loot_changed", "collection execution rejects replay of consumed loot")
	var actual: Dictionary = c.shelter_contingency_provision_status(roster, aid, 0, 120, 0, 30)
	check(actual.covered and actual.shortfall == plan.projected_shortfall and is_equal_approx(actual.max_stay_minutes - 120.0, plan.projected_margin_minutes), "interleaved collection matches actual team autonomy")
	check(actual.shortfall == optimized.projected_shortfall and is_equal_approx(actual.max_stay_minutes - 120.0, optimized.projected_margin_minutes), "interleaved optimizer matches final executed autonomy")
	var enough: Dictionary = c.shelter_contingency_interleaved_collection_optimization(roster, aid, boxes, 120, 30)
	check(enough.covered and not enough.can_plan and enough.evaluated == 1 and enough.steps.is_empty() and enough.reason == "already_covered", "interleaved optimizer stops when reserves are satisfied")
	var complete: Dictionary = c.shelter_contingency_resume_collection_status(roster, aid, null, boxes, 120, 30)
	check(complete.valid and complete.reason == "already_covered" and not complete.can_continue and not complete.can_replace and complete.replacement.is_empty(), "collection execution stops when actual needs are covered")
	var supplied: Dictionary = c.shelter_contingency_prepared_withdrawal_status(roster, aid, rally_index, withdrawal_options, boxes, 30, 30, 30)
	check(supplied.valid and not supplied.can_prepare and not supplied.can_depart_now and supplied.destinations[0].reason == "carried_ready" and supplied.destinations[0].preparation.is_empty() and supplied.destinations[0].total_minutes == 120.0, "prepared withdrawal recognizes collected supplies but still requires regrouping")
	if rally.selected_index >= 0:
		for who: String in roster:
			c.set_position(who, rally.point)
		var staged_departure: Dictionary = c.shelter_contingency_prepared_itinerary_status(roster, aid, rally_index, itinerary, boxes, 30, 30)
		check(staged_departure.can_depart_now and staged_departure.projected_all_stages_ready and not staged_departure.can_prepare and staged_departure.preparation.is_empty() and staged_departure.projected_total_minutes == 150.0, "prepared itinerary becomes actually ready without charging hypothetical preparation twice")
		var live_comparison: Dictionary = c.shelter_contingency_prepared_replan_status(roster, aid, rally_index, alternatives, boxes, 30, 30)
		check(live_comparison.can_depart_now and not live_comparison.can_prepare and live_comparison.recommended_option == "direct" and live_comparison.alternatives[0].rank == 0 and live_comparison.alternatives[0].budget_minutes == 90.0, "prepared replan reclassifies actual departure after collection and regrouping")
		check(live_comparison.requires_fresh_departure_check and not live_comparison.journey_assessed, "prepared replan does not claim journey clearance")
		var live_generated: Dictionary = c.shelter_contingency_generated_itinerary_status(roster, aid, rally_index, pid, [intermediate.id], boxes, speed, limit, 10, 30, 30)
		check(live_generated.can_depart_now and not live_generated.can_prepare and live_generated.recommended_option == "direct", "generated itinerary updates actual readiness after regrouping")
		var live_graph: Dictionary = c.shelter_contingency_graph_itinerary_status(roster, aid, rally_index, pid, [intermediate.id], boxes, speed, limit, 10, 30, 30)
		check(live_graph.can_depart_now and not live_graph.can_prepare and live_graph.recommended_option == "direct", "refuge graph updates actual departure after regrouping")
		_test_refuge_scout_planning(c, roster, aid, rally_index, rally.point)
		var departure: Dictionary = c.shelter_contingency_prepared_withdrawal_status(roster, aid, rally_index, withdrawal_options, boxes, 30, 30, 30)
		check(departure.can_depart_now and departure.withdrawal.can_depart and not departure.can_prepare and departure.recommended_id == pid, "prepared withdrawal becomes actually ready only after execution and regrouping")
		check(not departure.withdrawal.rally.can_return and departure.withdrawal.rally.return_reason == "refuge_not_ready" and not departure.withdrawal.rally.blocked_members.is_empty() and departure.withdrawal.departure_ready, "prepared withdrawal distinguishes missing source inspection from actual departure readiness")
		threats.inside = true
		check(c.shelter_contingency_prepared_withdrawal_status(roster, aid, rally_index, withdrawal_options, boxes, 30, 30, 30).can_depart_now, "prepared withdrawal does not require returning to infected source once ready")
		threats.inside = false
		for who: String in roster:
			c.set_position(who, point)
	var depleted: Dictionary = c.shelter_contingency_interleaved_collection_status(roster, aid, steps, 120, 30)
	check(depleted.covered and not depleted.can_plan and depleted.actions.size() == 2 and depleted.actions[0].taken.is_empty() and depleted.actions[1].taken.is_empty(), "interleaved collection never reuses depleted stock")
	check(c.shelter.stash.food == 10 and c.shelter.stash.water == 10 and c.shelter.position == p, "interleaved collection preserves depot and anchor")
	a.loot = original_loot
	c.layout.containers[second].position = original_point
	var restored = c.get_script().new()
	check(restored.apply_dict(c.to_dict()) == OK and not restored.shelter_contingency_interleaved_collection_status(roster, aid, [], 120, 30).can_plan, "interleaved collection checkpoint preserves real inventory")
	restored.threat_at = func(_pos: Vector3) -> bool: return false
	restored.building_threat = func(_id: String) -> bool: return false
	check(restored.shelter_contingency_interleaved_collection_status(roster, aid, [], 120, 30) == c.shelter_contingency_interleaved_collection_status(roster, aid, [], 120, 30), "interleaved collection reconstructs without persistent plan")
	check(restored.shelter_contingency_interleaved_collection_optimization(roster, aid, boxes, 120, 30) == c.shelter_contingency_interleaved_collection_optimization(roster, aid, boxes, 120, 30), "interleaved optimizer reconstructs without persistent state")

func _test_refuge_scout_planning(c, roster: Array, aid: String, rally_index: int, rally_point: Vector3) -> void:
	var origin := Vector2(rally_point.x, rally_point.z)
	var waypoints: Array = []
	for offset: Vector2 in [Vector2(0, 24), Vector2(24, 0), Vector2(-24, 0), Vector2(0, -24), Vector2(20, 20), Vector2(-20, 20)]:
		if c._refuge_terrain_leg(origin, origin + offset).ready:
			waypoints = [origin, origin + offset]
			break
	check(not waypoints.is_empty(), "scout planning fixture finds exterior corridor")
	if waypoints.is_empty():
		return
	var snapshot: Dictionary = c.to_dict()
	var plan: Dictionary = c.shelter_contingency_scout_status(roster, aid, rally_index, waypoints, 4.0, 3.0, 120.0, 30.0)
	check(plan.valid and plan.can_plan and plan.reason == "conditional_recon" and plan.candidates.size() == roster.size() and not plan.recommended_scout.is_empty(), "scout planning recommends funded conditional reconnaissance")
	if not plan.can_plan:
		print("SCOUT DIAGNOSTIC ", plan.reason)
		return
	var selected: Dictionary = plan.candidates[0]
	check(plan.target_kind == "unknown" and plan.target.distance_to(origin) > 12.0 and plan.station.distance_to(plan.target) <= 8.01 and plan.station.distance_to(origin) < plan.target.distance_to(origin), "scout planning investigates first unknown from preceding station")
	check(selected.outbound[0] == origin and selected.outbound[-1] == plan.station and selected.return_path[0] == plan.station and selected.return_path[-1] == origin, "scout planning gives actual outbound and return waypoints")
	check(selected.excursion_minutes == ceilf(selected.distance / 4.0) * 2.0 + 3.0 and selected.budget_minutes == selected.excursion_minutes + 150.0 and selected.budget.total_minutes == selected.budget_minutes, "scout planning charges roundtrip inspection remaining travel and reserve once")
	check(selected.budget.members.size() == roster.size() and selected.budget.covered and selected.budget.members.values().all(func(member: Dictionary) -> bool: return member.covered), "scout planning budgets waiting team as well as explorer")
	check(c.to_dict() == snapshot and c._refuge_recon.is_empty() and c.shelter_contingency_scout_status(["scout", "b", "a"], aid, rally_index, waypoints, 4.0, 3.0, 120.0, 30.0) == plan and not plan.journey_assessed and plan.requires_fresh_observation, "scout planning deterministic and never moves or records")
	var short_route: Array = [origin, origin.lerp(waypoints[-1], 0.25)]
	check(c.shelter_contingency_scout_status(roster, aid, rally_index, short_route, 4.0, 3.0, 120.0, 30.0).reason == "already_observed", "scout planning avoids unnecessary excursion")
	var expensive: Dictionary = c.shelter_contingency_scout_status(roster, aid, rally_index, waypoints, 0.01, 3.0, 120.0, 30.0)
	check(expensive.valid and not expensive.can_plan and expensive.reason == "no_funded_scout", "scout planning rejects unaffordable excursion")
	var previous_threat: Callable = c.threat_at
	var dangerous: Vector2 = origin.lerp(waypoints[-1], 2.0 / ceilf(origin.distance_to(waypoints[-1]) / 4.0))
	c.threat_at = func(pos: Vector3) -> bool: return Vector2(pos.x, pos.z).distance_to(dangerous) < 1.5
	var danger: Dictionary = c.shelter_contingency_scout_status(roster, aid, rally_index, waypoints, 4.0, 3.0, 120.0, 30.0)
	check(danger.valid and not danger.can_plan and danger.reason == "local_threat", "scout planning refuses known threat before station")
	c.threat_at = previous_threat
	var scout_id: String = plan.recommended_scout
	_test_refuge_scout_steps(c, roster, aid, rally_index, rally_point, plan)
	_test_refuge_scout_rescue(c, roster, aid, rally_index, rally_point, plan)
	c.set_position(scout_id, Vector3(plan.station.x, c.layout.height_at(plan.station), plan.station.y))
	var actual: Dictionary = c.shelter_contingency_record_recon(scout_id, waypoints)
	check(actual.recorded > 0 and c._refuge_recon[scout_id].has(plan.target), "scout planning station enables real reconnaissance of target")
	check(c.shelter_contingency_scout_status(roster, aid, rally_index, waypoints, 4.0, 3.0, 120.0, 30.0).reason == "regrouping_required", "scout planning waits for explorer to regroup")
	c.set_position(scout_id, rally_point)
	var refreshed: Dictionary = c.shelter_contingency_scout_status(roster, aid, rally_index, waypoints, 4.0, 3.0, 120.0, 30.0)
	check(refreshed.valid and refreshed.can_plan and refreshed.target_kind == "unknown" and refreshed.target.distance_to(origin) > plan.target.distance_to(origin) and refreshed.risk.historical > 0, "scout planning advances beyond recently observed target")
	check(refreshed.requires_approach_refresh and refreshed.approach_risk.tier == 1 and refreshed.requires_fresh_observation and not refreshed.journey_assessed, "scout planning marks historical approach as conditional on fresh checks")
	var progress: bool = true
	var rounds: int = 0
	while refreshed.can_plan and rounds < 4:
		var next_id: String = refreshed.recommended_scout
		var old_target: Vector2 = refreshed.target
		c.set_position(next_id, Vector3(refreshed.station.x, c.layout.height_at(refreshed.station), refreshed.station.y))
		c.shelter_contingency_record_recon(next_id, waypoints)
		c.set_position(next_id, rally_point)
		refreshed = c.shelter_contingency_scout_status(roster, aid, rally_index, waypoints, 4.0, 3.0, 120.0, 30.0)
		if refreshed.can_plan and refreshed.target.distance_to(origin) <= old_target.distance_to(origin):
			progress = false
		rounds += 1
	check(progress and rounds > 0 and not refreshed.can_plan and refreshed.reason == "recon_complete_refresh_required" and refreshed.risk.unknown == 0 and refreshed.risk.historical > 0, "scout planning completes progressive reconnaissance without repeated excursions or departure authorization")
	var before_expiry: float = c.elapsed_minutes
	c.elapsed_minutes += 15.0
	var expired: Dictionary = c.shelter_contingency_scout_status(roster, aid, rally_index, waypoints, 4.0, 3.0, 120.0, 30.0)
	check(expired.can_plan and expired.target == plan.target and expired.risk.historical == 0, "scout planning resumes earlier target when history expires")
	c.elapsed_minutes = before_expiry
	c._refuge_recon.clear()
	check(not c.shelter_contingency_scout_status(["a"], aid, rally_index, waypoints, 4.0, 3.0, 120.0, 30.0).valid and not c.shelter_contingency_scout_status(roster, aid, rally_index, waypoints, NAN, 3.0, 120.0, 30.0).valid and not c.shelter_contingency_scout_status(roster, aid, rally_index, [waypoints[-1], origin], 4.0, 3.0, 120.0, 30.0).valid, "scout planning rejects singleton invalid speed and reversed origin")

func _test_refuge_scout_steps(c, roster: Array, aid: String, rally_index: int, rally_point: Vector3, plan: Dictionary) -> void:
	var scout_id: String = plan.recommended_scout
	var path: Array = plan.candidates[0].outbound
	var target: Vector2 = plan.target
	var last: int = path.size() - 1
	var snapshot: Dictionary = c.to_dict()
	var initial: Dictionary = c.shelter_contingency_scout_step_status(roster, aid, rally_index, scout_id, path, 0, "outbound", target, 4.0, 3.0, 120.0, 30.0)
	check(initial.valid and initial.can_advance and initial.next_index == 1 and initial.budget.total_minutes == plan.candidates[0].budget_minutes, "scout step validates start and complete remaining budget")
	check(c.to_dict() == snapshot and c._refuge_recon.is_empty() and not initial.journey_assessed, "scout step preview is read-only")
	check(not c.shelter_contingency_scout_step_status(roster, aid, rally_index, scout_id, path, last, "inspect", target, 4.0, 3.0, 120.0, 30.0).valid, "scout step rejects premature inspection")
	var midpoint: Vector2 = path[last - 1].lerp(path[last], 0.5)
	c.set_position(scout_id, Vector3(midpoint.x, c.layout.height_at(midpoint), midpoint.y))
	var midstep: Dictionary = c.shelter_contingency_scout_step_status(roster, aid, rally_index, scout_id, path, last - 1, "outbound", target, 4.0, 3.0, 120.0, 30.0)
	check(midstep.valid and midstep.can_advance and midstep.next_point == path[last] and midstep.return_path[0] == midpoint and midstep.return_path[1] == path[last - 1] and midstep.can_return_step, "scout step computes retreat from actual mid-segment position")
	var point: Vector2 = path[last]
	c.set_position(scout_id, Vector3(point.x, c.layout.height_at(point), point.y))
	var ready: Dictionary = c.shelter_contingency_scout_step_status(roster, aid, rally_index, scout_id, path, last, "inspect", target, 4.0, 3.0, 120.0, 30.0)
	check(ready.valid and ready.can_inspect and not ready.can_advance and ready.reason == "inspection_ready" and ready.return_minutes > 0, "scout step validates actual station and target observation")
	check(ready.remaining_minutes == ready.return_minutes + 3.0 and ready.budget.total_minutes == ready.remaining_minutes + 150.0, "scout step excludes elapsed outward travel from remaining budget")
	var previous: Callable = c.threat_at
	c.threat_at = func(pos: Vector3) -> bool: return Vector2(pos.x, pos.z).distance_to(target) < 0.5
	var threatened: Dictionary = c.shelter_contingency_scout_step_status(roster, aid, rally_index, scout_id, path, last, "inspect", target, 4.0, 3.0, 120.0, 30.0)
	check(threatened.valid and threatened.abort_recommended and not threatened.can_inspect and threatened.reason == "local_threat" and threatened.can_return_step, "scout step aborts threatened inspection while retreat remains clear")
	c.threat_at = previous
	var shortage: Dictionary = c.shelter_contingency_scout_step_status(roster, aid, rally_index, scout_id, path, last, "inspect", target, 4.0, 3.0, 9000.0, 30.0)
	check(shortage.abort_recommended and shortage.reason == "mission_reserve_shortfall" and not shortage.budget.covered and shortage.scout_return_budget.covered and shortage.can_return_step, "scout step separates withdrawal deficit from affordable retreat")
	var session = c.players[scout_id].session
	var old_hunger: float = session.hunger
	var old_thirst: float = session.thirst
	var old_inventory: Dictionary = session.inventory.duplicate()
	session.hunger = 1.0
	session.thirst = 1.0
	session.inventory.food = 0
	session.inventory.water = 0
	var depleted: Dictionary = c.shelter_contingency_scout_step_status(roster, aid, rally_index, scout_id, path, last, "inspect", target, 4.0, 3.0, 120.0, 30.0)
	check(depleted.abort_recommended and depleted.reason == "mission_reserve_shortfall" and not depleted.scout_return_budget.covered and depleted.can_return_step, "scout step reports depleted return reserve without suppressing clear emergency retreat")
	session.hunger = old_hunger
	session.thirst = old_thirst
	session.inventory = old_inventory
	var blocked_point: Vector2 = path[last - 1]
	c.threat_at = func(pos: Vector3) -> bool: return Vector2(pos.x, pos.z).distance_to(blocked_point) < 0.5
	var blocked_retreat: Dictionary = c.shelter_contingency_scout_step_status(roster, aid, rally_index, scout_id, path, last, "return", target, 4.0, 0.0, 120.0, 30.0)
	check(blocked_retreat.valid and not blocked_retreat.can_return_step and blocked_retreat.reason == "return_blocked" and blocked_retreat.return_risk.rank == 2, "scout step refuses threatened return segment")
	c.threat_at = previous
	var waiter: String = roster[0] if roster[0] != scout_id else roster[1]
	c.set_connected(waiter, false)
	var disconnected: Dictionary = c.shelter_contingency_scout_step_status(roster, aid, rally_index, scout_id, path, last, "inspect", target, 4.0, 3.0, 120.0, 30.0)
	check(disconnected.valid and disconnected.abort_recommended and disconnected.reason == "waiting_team_changed" and disconnected.scout_return_budget.valid and not disconnected.return_budget.valid, "scout step detects disconnected waiting member and retains individual return budget")
	c.set_connected(waiter, true)
	var cursor: int = last
	var returned: bool = true
	while cursor > 0:
		var retreat: Dictionary = c.shelter_contingency_scout_step_status(roster, aid, rally_index, scout_id, path, cursor, "return", target, 4.0, 0.0, 120.0, 30.0)
		if not retreat.can_return_step or retreat.next_index != cursor - 1 or retreat.next_point != path[cursor - 1]:
			returned = false
			break
		cursor = retreat.next_index
		point = path[cursor]
		c.set_position(scout_id, Vector3(point.x, c.layout.height_at(point), point.y))
	var complete: Dictionary = c.shelter_contingency_scout_step_status(roster, aid, rally_index, scout_id, path, 0, "return", target, 4.0, 0.0, 120.0, 30.0)
	check(returned and complete.regrouped and complete.reason == "regrouped" and not complete.can_return_step, "scout step validates reverse waypoint sequence and actual regrouping")
	c.set_position(scout_id, rally_point)
	check(not c.shelter_contingency_scout_step_status(roster, aid, rally_index, scout_id, [path[0], target], 0, "outbound", target, 4.0, 3.0, 120.0, 30.0).valid, "scout step rejects skipped corridor segments")

func _test_refuge_scout_rescue(c, roster: Array, aid: String, rally_index: int, rally_point: Vector3, plan: Dictionary) -> void:
	var scout_id: String = plan.recommended_scout
	var station: Vector2 = plan.station
	var origin := Vector2(rally_point.x, rally_point.z)
	var scout_position := Vector3(station.x, c.layout.height_at(station), station.y)
	c.set_position(scout_id, scout_position)
	var snapshot: Dictionary = c.to_dict()
	var direct: Dictionary = c.shelter_contingency_scout_rescue_status(roster, aid, rally_index, scout_id, 4.0, 40.0, 1.0, 30.0)
	check(direct.valid and direct.can_plan and direct.recommended_action == "self_return" and direct.helpers.is_empty() and direct.self_return.route.risk.tier == 0, "scout rescue prefers funded independent return")
	check(c.to_dict() == snapshot and direct.requires_fresh_checks and not direct.journey_assessed, "scout rescue preview does not alter campaign")
	var midpoint: Vector2 = station.lerp(origin, 0.5)
	var previous: Callable = c.threat_at
	c.threat_at = func(pos: Vector3) -> bool: return Vector2(pos.x, pos.z).distance_to(midpoint) < 0.5
	var alternative: Dictionary = c.shelter_contingency_scout_rescue_status(roster, aid, rally_index, scout_id, 4.0, 40.0, 1.0, 30.0)
	check(alternative.valid and alternative.can_plan and alternative.recommended_action == "self_return" and alternative.self_return.route.detour and alternative.self_return.route.distance > direct.self_return.route.distance, "scout rescue recovers alternative return around detected threat")
	c.threat_at = previous
	var too_short: Dictionary = c.shelter_contingency_scout_rescue_status(roster, aid, rally_index, scout_id, 4.0, 0.5, 1.0, 30.0)
	check(too_short.valid and not too_short.can_plan and too_short.recommended_action.is_empty(), "scout rescue rejects routes beyond explicit distance limit")
	var saved: Dictionary = {}
	var helpers: Array = []
	for who: String in roster:
		var session = c.players[who].session
		saved[who] = {"inventory": session.inventory.duplicate(), "hunger": session.hunger, "thirst": session.thirst, "health": session.health}
		session.hunger = 20.0
		session.thirst = 20.0
		_empty(session)
		if who != scout_id:
			helpers.append(who)
			session.inventory.food = 3
			session.inventory.water = 3
	helpers.sort()
	var donor: String = helpers[0]
	var rescue: Dictionary = c.shelter_contingency_scout_rescue_status(roster, aid, rally_index, scout_id, 4.0, 40.0, 1.0, 30.0)
	check(rescue.valid and rescue.can_plan and rescue.recommended_action == "resupply" and rescue.recommended_helper == donor and rescue.helpers[0].transfers == {"food": 1, "water": 1}, "scout rescue plans emergency resupply from actual donor surplus")
	check(rescue.helpers[0].minutes == rescue.helpers[0].arrival_minutes * 2.0 + 1.0 and rescue.helpers[0].budget.members.size() == roster.size() and rescue.helpers[0].budget.members[donor].covered, "scout rescue budgets helper roundtrip and waiting team")
	check(c.players[scout_id].session.inventory.food == 0 and c.players[donor].session.inventory.food == 3, "scout rescue does not reserve or transfer supplies")
	var pair: Dictionary = c.shelter_contingency_scout_rescue_status([scout_id, donor], aid, rally_index, scout_id, 4.0, 40.0, 1.0, 30.0)
	check(pair.valid and not pair.can_plan and pair.reason == "no_spare_helper", "scout rescue leaves one ready member at rally")
	c.players[scout_id].session.inventory.scrap = c.players[scout_id].session.capacity - 1
	var partial: Dictionary = c.shelter_contingency_scout_rescue_status(roster, aid, rally_index, scout_id, 4.0, 40.0, 1.0, 30.0)
	check(partial.valid and not partial.can_plan and not partial.helpers.is_empty() and partial.helpers.all(func(row: Dictionary) -> bool: return row.reason == "resupply_unavailable" and row.transfers.is_empty()), "scout rescue omits partial transfers when only one of two supplies fits")
	c.players[scout_id].session.inventory.scrap = c.players[scout_id].session.capacity
	check(not c.shelter_contingency_scout_rescue_status(roster, aid, rally_index, scout_id, 4.0, 40.0, 1.0, 30.0).can_plan, "scout rescue respects recipient capacity")
	c.players[scout_id].session.inventory.scrap = 0
	c.damage(scout_id, 1000.0)
	var no_medicine: Dictionary = c.shelter_contingency_scout_rescue_status(roster, aid, rally_index, scout_id, 4.0, 40.0, 1.0, 30.0)
	check(no_medicine.valid and not no_medicine.can_plan and no_medicine.helpers.all(func(row: Dictionary) -> bool: return row.reason == "medicine_required"), "scout rescue does not promise revival without medicine")
	c.players[donor].session.inventory.medicine = 1
	var revive: Dictionary = c.shelter_contingency_scout_rescue_status(roster, aid, rally_index, scout_id, 4.0, 40.0, 1.0, 30.0)
	check(revive.valid and revive.can_plan and revive.recommended_action == "revive" and revive.recommended_helper == donor and revive.helpers[0].medicine == 1 and revive.helpers[0].requires_post_revive_replan, "scout rescue identifies timely revival and requires fresh post-revival plan")
	check(revive.helpers[0].minutes == revive.helpers[0].arrival_minutes * 2.0 + 1.0 + 4.5 and c.players[donor].session.inventory.medicine == 1 and c.players[scout_id].status == "downed", "scout rescue charges three simulation seconds without executing revival")
	c.players[scout_id].down_remaining = 3.0
	var late: Dictionary = c.shelter_contingency_scout_rescue_status(roster, aid, rally_index, scout_id, 4.0, 40.0, 1.0, 30.0)
	check(late.valid and not late.can_plan and late.helpers.any(func(row: Dictionary) -> bool: return row.reason == "revive_deadline"), "scout rescue rejects revival beyond downed deadline")
	c.players[scout_id].status = "active"
	c.players[scout_id].down_remaining = 0.0
	for who: String in roster:
		var session = c.players[who].session
		session.inventory = saved[who].inventory
		session.hunger = saved[who].hunger
		session.thirst = saved[who].thirst
		session.health = saved[who].health
	c.set_position(scout_id, rally_point)
	check(c.shelter_contingency_scout_rescue_status(roster, aid, rally_index, scout_id, 4.0, 40.0, 1.0, 30.0).reason == "already_regrouped", "scout rescue stops after actual regrouping")

func _test_refuge_graph_paths(c) -> void:
	# Isolated geometry counterexample: two intermediate stops are
	# mandatory; no direct or single-stop path can meet the leg limit.
	var points := {"source": Vector2(0, 0), "a": Vector2(30, 0), "b": Vector2(60, 0), "destination": Vector2(90, 0)}
	var graph: Dictionary = c._refuge_graph_candidates(points, "source", "destination", 3.0, 35.0, 5.0, 40.0)
	check(graph.paths.size() == 1 and graph.paths[0].stops.size() == 3 and graph.paths[0].stops[0].id == "a" and graph.paths[0].stops[1].id == "b" and graph.paths[0].stops[2].id == "destination", "refuge graph discovers mandatory two-intermediate route")
	check(graph.paths[0].estimated_minutes == 40.0 and graph.paths[0].stops[0].rest_minutes == 5.0 and graph.paths[0].stops[1].rest_minutes == 5.0 and graph.paths[0].stops[2].rest_minutes == 0.0, "refuge graph charges each travel leg and intermediate rest")
	check(c._refuge_graph_candidates(points, "source", "destination", 3.0, 35.0, 5.0, 39.0).paths.is_empty(), "refuge graph prunes accumulated budget overflow")
	var broken: Dictionary = points.duplicate()
	broken.erase("b")
	check(c._refuge_graph_candidates(broken, "source", "destination", 3.0, 35.0, 5.0, 40.0).paths.is_empty(), "refuge graph cannot skip removed mandatory checkpoint")
	var all_points := {"source": Vector2(0, 0), "destination": Vector2(7, 0)}
	for i: int in range(6):
		all_points[str(i)] = Vector2(i + 1, 0)
	var dense: Dictionary = c._refuge_graph_candidates(all_points, "source", "destination", 1.0, 10.0, 1.0, 100.0)
	check(dense.paths.size() == 1957 and dense.edge_count == 43 and dense.paths[0].id == "direct", "refuge graph exhausts bounded six-intermediate simple paths")
	var unique: Dictionary = {}
	var valid_paths: bool = true
	var previous_time: float = -1.0
	for path: Dictionary in dense.paths:
		var visited: Dictionary = {}
		for stop: Dictionary in path.stops:
			if visited.has(stop.id) or stop.id == "source":
				valid_paths = false
			visited[stop.id] = true
		if unique.has(path.id) or path.stops[-1].id != "destination" or path.estimated_minutes < previous_time:
			valid_paths = false
		unique[path.id] = true
		previous_time = path.estimated_minutes
	check(valid_paths and unique.size() == 1957, "refuge graph never repeats a vertex or emits duplicate routes")

func _test_refuge_terrain_corridors(c) -> void:
	c.setup(812)
	# Find an unobstructed short corridor on the generated map before
	# introducing temporary obstacles; no production map changes.
	var start := Vector2.ZERO
	var target := Vector2.ZERO
	var clear: Dictionary = {}
	for road: Vector2 in c.layout.roads:
		for direction: Vector2 in [Vector2.RIGHT, Vector2.LEFT, Vector2.DOWN, Vector2.UP]:
			var end: Vector2 = road + direction * 16.0
			var report: Dictionary = c._refuge_terrain_leg(road, end)
			if report.ready and report.crossings.is_empty():
				start = road
				target = end
				clear = report
				break
		if not clear.is_empty():
			break
	check(not clear.is_empty(), "terrain corridor fixture finds clear generated ground")
	if clear.is_empty():
		return
	var middle: Vector2 = (start + target) * 0.5
	check(clear.reason == "sampled_clear" and clear.samples == 47 and absf(clear.distance - 16.0) < 0.5 and clear.max_grade <= 0.5, "terrain corridor samples fine geometry and elevation")
	var points := {"source": start, "destination": target}
	var graph: Dictionary = c._refuge_graph_candidates(points, "source", "destination", 2.0, 20.0, 0.0, 30.0, true)
	check(graph.paths.size() == 1 and graph.edge_count == 1 and graph.paths[0].legs[0].terrain.ready and graph.surveyed_corridors == 1 and graph.paths[0].estimated_minutes == ceilf(graph.paths[0].legs[0].distance / 2.0), "terrain corridor graph budgets measured terrain length")
	var obstacle := Rect2(middle - Vector2(1.5, 1.5), Vector2(3, 3))
	c.layout.cliffs.append(obstacle)
	check(c._refuge_terrain_leg(start, target).reason == "cliff", "terrain corridor rejects cliff")
	var blocked: Dictionary = c._refuge_graph_candidates(points, "source", "destination", 2.0, 20.0, 0.0, 30.0, true)
	check(blocked.paths.is_empty() and blocked.edge_count == 0 and blocked.rejected_edges[0].reason == "cliff", "terrain corridor graph removes obstructed edge")
	var bypass: Dictionary = c._refuge_terrain_detour(start, target, 40.0)
	check(bypass.ready and bypass.detour and bypass.direct_reason == "cliff" and bypass.waypoints.size() == 3 and bypass.distance > clear.distance and bypass.attempted <= 12, "terrain detour recovers cliff-blocked corridor")
	if bypass.ready:
		var verified: Dictionary = c._refuge_terrain_polyline(bypass.waypoints, 40.0)
		check(verified.ready and is_equal_approx(verified.distance, bypass.distance) and bypass.waypoints[0] == start and bypass.waypoints[-1] == target, "terrain detour verifies every segment")
	else:
		check(false, "terrain detour verifies every segment")
	var recovered: Dictionary = c._refuge_graph_candidates(points, "source", "destination", 2.0, 40.0, 0.0, 40.0, true, true)
	check(recovered.paths.size() == 1 and recovered.edge_count == 1 and recovered.paths[0].legs[0].terrain.detour and recovered.paths[0].legs[0].terrain.waypoints[0] == start and recovered.paths[0].legs[0].terrain.waypoints[-1] == target, "terrain detour restores graph edge with direction-correct waypoints")
	check(recovered.paths.size() == 1 and recovered.paths[0].estimated_minutes == ceilf(recovered.paths[0].legs[0].distance / 2.0), "terrain detour charges measured bypass duration")
	check(not c._refuge_terrain_detour(start, target, 16.1).ready, "terrain detour respects actual leg distance limit")
	c.layout.cliffs.pop_back()
	var no_detour: Dictionary = c._refuge_terrain_detour(start, target, 40.0)
	check(no_detour.ready and not no_detour.detour and no_detour.attempted == 0 and no_detour.waypoints == [start, target], "terrain detour keeps clear direct corridor without extra search")
	c.layout.water.append({"id": "test_water", "type": "river", "rect": obstacle})
	check(c._refuge_terrain_leg(start, target).reason == "water_without_crossing", "terrain corridor rejects unbridged water")
	c.layout.crossings.append({"id": "test_bridge", "water": "test_water", "type": "bridge", "rect": obstacle.grow(2.0)})
	var bridge: Dictionary = c._refuge_terrain_leg(start, target)
	check(bridge.ready and bridge.crossings == ["test_bridge"], "terrain corridor accepts authored crossing over water")
	c.layout.crossings[-1].water = "different_water"
	check(c._refuge_terrain_leg(start, target).reason == "water_without_crossing", "terrain corridor rejects unrelated crossing")
	c.layout.crossings.pop_back()
	c.layout.water.pop_back()
	# Wide water band blocks every lateral midpoint option. An offset
	# authored crossing is the only permitted way through the band.
	var horizontal: bool = absf(target.x - start.x) > absf(target.y - start.y)
	var band_size := Vector2(3, 140) if horizontal else Vector2(140, 3)
	var band := Rect2(middle - band_size * 0.5, band_size)
	var normal: Vector2 = (target - start).normalized().orthogonal()
	c.layout.water.append({"id": "test_band", "type": "river", "rect": band})
	check(not c._refuge_terrain_detour(start, target, 60.0).ready, "terrain detour cannot bypass broad unbridged water")
	var bridge_center: Vector2 = middle + normal * 8.0
	var bridge_size := Vector2(7, 3) if horizontal else Vector2(3, 7)
	c.layout.crossings.append({"id": "offset_bridge", "water": "test_band", "type": "bridge", "rect": Rect2(bridge_center - bridge_size * 0.5, bridge_size)})
	var bridge_detour: Dictionary = c._refuge_terrain_detour(start, target, 60.0)
	check(bridge_detour.ready and bridge_detour.detour and bridge_detour.crossings.has("offset_bridge") and bridge_detour.direct_reason == "water_without_crossing", "terrain detour finds alternative authored bridge")
	c.layout.crossings[-1].water = "other_band"
	check(not c._refuge_terrain_detour(start, target, 60.0).ready, "terrain detour rejects bridge for unrelated water")
	c.layout.crossings.pop_back()
	c.layout.water.pop_back()
	var building: Dictionary = c.layout.buildings[0]
	var inside := Vector2(building.position.x, building.position.z)
	check(c._refuge_terrain_leg(inside, inside).reason == "building_obstructed", "terrain corridor disallows indoor shortcuts")
	var outside: Vector2 = c.layout.bounds.position - Vector2.ONE
	check(c._refuge_terrain_leg(outside, outside).reason == "outside_map", "terrain corridor rejects outside map")
	check(c._refuge_terrain_leg(start, start + Vector2(2000, 0)).reason == "sample_limit", "terrain corridor discloses bounded sample distance")
	check(c._refuge_terrain_leg(start, target).ready, "terrain corridor restores original geometry after fixtures")
	var observer := Vector3(middle.x, c.layout.height_at(middle), middle.y)
	var observers: Array = [observer]
	var calls := {"count": 0}
	c.threat_at = func(_pos: Vector3) -> bool:
		calls.count += 1
		return false
	var observed: Dictionary = c._refuge_corridor_risk([start, target], observers)
	check(observed.rank == 0 and observed.clear == 5 and observed.samples == 5 and calls.count == 5, "corridor risk samples locally observed clear route")
	calls.count = 0
	var unknown: Dictionary = c._refuge_corridor_risk([start, target], [])
	check(unknown.rank == 1 and unknown.unknown == 5 and unknown.clear == 0 and calls.count == 0, "corridor risk never treats remote false as known safety")
	c.threat_at = func(_pos: Vector3) -> Variant: return null
	check(c._refuge_corridor_risk([start, target], observers).rank == 1, "corridor risk rejects nonboolean observations")
	c.threat_at = Callable()
	check(c._refuge_corridor_risk([start, target], observers).unknown == 5, "corridor risk handles absent observation callback")
	c.threat_at = func(pos: Vector3) -> bool: return Vector2(pos.x, pos.z).distance_to(middle) < 1.5
	var danger: Dictionary = c._refuge_corridor_risk([start, target], observers)
	check(danger.rank == 2 and danger.threatened == 1 and danger.reason == "local_threat", "corridor risk detects threat along otherwise clear terrain")
	var safer: Dictionary = c._refuge_terrain_detour(start, target, 40.0, true, observers)
	check(safer.ready and safer.detour and safer.risk.rank == 0 and safer.distance > clear.distance and safer.attempted <= 12, "corridor risk prefers longer observed clear detour")
	var refused: Dictionary = c._refuge_graph_candidates(points, "source", "destination", 2.0, 40.0, 0.0, 40.0, true, false, true, observers)
	check(refused.paths.is_empty() and refused.rejected_edges[0].reason == "local_threat", "corridor risk excludes known threatened graph edge")
	var safe_graph: Dictionary = c._refuge_graph_candidates(points, "source", "destination", 2.0, 40.0, 0.0, 40.0, true, true, true, observers)
	check(safe_graph.paths.size() == 1 and safe_graph.paths[0].risk.rank == 0 and safe_graph.paths[0].legs[0].terrain.detour, "corridor risk recovers safe graph alternative")
	var remote_graph: Dictionary = c._refuge_graph_candidates(points, "source", "destination", 2.0, 40.0, 0.0, 40.0, true, false, true, [])
	check(remote_graph.paths.size() == 1 and remote_graph.paths[0].risk.rank == 1 and remote_graph.paths[0].risk.unknown == 5, "corridor risk keeps unknown route as conditional candidate")
	c.threat_at = func(_pos: Vector3) -> bool: return true
	var hostile: Dictionary = c._refuge_graph_candidates(points, "source", "destination", 2.0, 40.0, 0.0, 40.0, true, true, true, observers)
	check(hostile.paths.is_empty() and hostile.rejected_edges[0].reason == "local_threat", "corridor risk refuses detours when all local samples threatened")
	var path: Array = [start, target]
	c.add_player("scout")
	c.add_player("partner")
	c.threat_at = func(_pos: Vector3) -> bool: return false
	c.set_position("scout", Vector3(start.x, c.layout.height_at(start), start.y))
	var first: Dictionary = c.shelter_contingency_record_recon("scout", path)
	check(first.valid and first.recorded > 0 and first.recorded < first.samples and first.unknown == first.samples - first.recorded, "progressive recon captures only actual nearby samples")
	var partial: Dictionary = c._refuge_corridor_risk(path, [], ["scout"])
	check(partial.tier == 2 and partial.historical == first.recorded and partial.unknown == first.unknown, "progressive recon retains partial coverage without assuming remote safety")
	c.set_position("scout", Vector3(target.x, c.layout.height_at(target), target.y))
	var second: Dictionary = c.shelter_contingency_record_recon("scout", [target, start])
	var historical: Dictionary = c._refuge_corridor_risk(path, [], ["scout"])
	check(second.valid and historical.tier == 1 and historical.historical == 5 and historical.unknown == 0 and historical.reason == "historical_clear", "progressive recon combines observations from actual movement")
	check(c._refuge_corridor_risk([target, start], [], ["scout"]) == historical, "progressive recon reuses exact samples in either direction")
	check(c._refuge_corridor_risk(path, [], ["partner"]).unknown == 5, "progressive recon isolates observations from unrelated roster")
	var historical_graph: Dictionary = c._refuge_graph_candidates(points, "source", "destination", 2.0, 40.0, 0.0, 40.0, true, false, true, [], ["scout"])
	check(historical_graph.paths.size() == 1 and historical_graph.paths[0].risk.tier == 1 and historical_graph.paths[0].risk.historical == 5, "progressive recon distinguishes historical route from currently observed route")
	c.threat_at = func(pos: Vector3) -> bool: return Vector2(pos.x, pos.z).distance_to(middle) < 1.5
	check(c._refuge_corridor_risk(path, observers, ["scout"]).tier == 3, "progressive recon live threat overrides historical clear")
	c.set_position("partner", observer)
	var danger_record: Dictionary = c.shelter_contingency_record_recon("partner", path)
	var contested: Dictionary = c._refuge_corridor_risk(path, [], ["scout", "partner"])
	check(danger_record.recorded == 5 and contested.tier == 3 and contested.reason == "historical_threat" and contested.historical_threatened == 1, "progressive recon same-time conflict favors threat")
	var blocked_history: Dictionary = c._refuge_graph_candidates(points, "source", "destination", 2.0, 40.0, 0.0, 40.0, true, false, true, [], ["scout", "partner"])
	check(blocked_history.paths.is_empty() and blocked_history.rejected_edges[0].reason == "historical_threat", "progressive recon removes route after new threat report")
	c.threat_at = func(_pos: Vector3) -> bool: return false
	check(c._refuge_corridor_risk(path, observers, ["scout", "partner"]).tier == 0, "progressive recon live clear overrides historical threat")
	c.elapsed_minutes += 1.0
	c.set_position("scout", observer)
	c.shelter_contingency_record_recon("scout", path)
	check(c._refuge_corridor_risk(path, [], ["scout", "partner"]).tier == 1, "progressive recon newer clear supersedes older threat")
	c.threat_at = func(_pos: Vector3) -> Variant: return null
	check(c._refuge_corridor_risk(path, observers, ["scout"]).unknown == 5, "progressive recon live unknown does not fall back to historical clear")
	check(c.shelter_contingency_record_recon("scout", path).recorded == 0 and c._refuge_corridor_risk(path, [], ["scout"]).unknown == 5, "progressive recon invalidates unavailable local observations")
	c.threat_at = func(_pos: Vector3) -> bool: return false
	c.shelter_contingency_record_recon("scout", path)
	c.elapsed_minutes += 15.0
	check(c._refuge_corridor_risk(path, [], ["scout", "partner"]).unknown == 5, "progressive recon expires at exact time boundary")
	c.set_connected("scout", false)
	check(not c.shelter_contingency_record_recon("scout", path).valid and not c.shelter_contingency_record_recon("partner", [start, Vector2(INF, 0)]).valid and not c.shelter_contingency_record_recon("partner", [start, start + Vector2(2000, 0)]).valid, "progressive recon rejects unavailable scout and malformed or oversized paths")
	c.set_connected("scout", true)
	c.shelter_contingency_record_recon("scout", path)
	check(not c._refuge_recon.is_empty() and not c.to_dict().has("_refuge_recon"), "progressive recon is transient and outside checkpoint schema")
	c.setup(812)
	check(c._refuge_recon.is_empty(), "progressive recon clears on new campaign")
	c.add_player("scout")
	c.set_position("scout", observer)
	c.shelter_contingency_record_recon("scout", path)
	var checkpoint: Dictionary = c.to_dict()
	check(c.apply_dict({}) != OK and not c._refuge_recon.is_empty(), "progressive recon preserves cache on rejected checkpoint")
	check(c.apply_dict(checkpoint) == OK and c._refuge_recon.is_empty() and c._refuge_corridor_risk(path, [], ["scout"]).unknown == 5, "progressive recon clears on successful checkpoint restore")
	c.threat_at = Callable()

func _v5(document: Dictionary) -> Dictionary:
	var old: Dictionary = document.duplicate(true)
	old.version = 5
	for field in ["construction_rules", "beds", "site_storage_levels"]:
		old.erase(field)
	for record: Dictionary in old.players.values():
		record.erase("inspected_rooms")
		record.session.version = 4
		record.session.state.inventory.erase("bed")
		record.session.state.stash.erase("bed")
	if not old.shelter.is_empty():
		old.shelter.erase("building")
		old.shelter.erase("legacy")
		old.shelter.stash.erase("bed")
	return old

func _test_persistence(c) -> void:
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	c.add_player("b")
	_empty(a.session)
	a.session.inventory.bed = 1
	var building: Dictionary = c.layout.hospital
	var id: String = building.id
	var p: Vector3 = c.layout.room_position(building, building.rooms[-1])
	var stair: Dictionary = building.stairs[0]
	c.set_position("a", stair.start)
	check(not c.place_bed("a", stair.start) and a.session.inventory.bed == 1, "bed footprint cannot block actual authored stair route")
	c.set_position("a", p + Vector3(0, 0.6, 0))
	check(not c.place_bed("a", p + Vector3(0, 0.6, 0)), "bed cannot float between authored floors")
	_inspect(c, "a", building)
	c.set_position("a", p)
	check(c.place_bed("a", p), "bed may be placed on a valid upper authored floor")
	c.building_threat = func(_id: String) -> bool: return false
	c.activate_shelter("a", id)
	c.enter_shelter("a")
	a.session.stash.scrap = 8
	a.session.expand_storage()
	c.construction_rules.bed = {"scrap": 2} # Explicit fixture-only pending tuning.
	c.construction_rules.repair = {"scrap": 2}
	var path := "user://building_shelter_model.json"
	check(c.save_to(path) == OK, "v6 saves actual JSON with bed upperfloor and shared storage")
	var restored = c.get_script().new()
	restored.building_threat = func(_id: String) -> bool: return true
	restored.entry_under_attack = func(_id: String) -> bool: return true
	check(restored.load_from(path) == OK, "v6 real file reload validates full model")
	if restored.players.is_empty():
		return
	check(restored.beds[id].position == p and restored.beds[id].owner == "a" and restored.shelter.building == id and restored.shelter.storage_level == 1 and restored.players.a.session.in_shelter, "bed ownership floor active building and upgraded depot persist")
	check(restored.players.a.inspected_rooms == a.inspected_rooms and restored.players.b.inspected_rooms.is_empty() and restored.construction_rules == c.construction_rules, "private inspections and configured pending recipes persist exactly")
	check(restored.building_threat.call(id) and restored.entry_under_attack.call(id), "transactional reload retains live host callbacks")
	var data: Dictionary = c.to_dict()
	var legacy_rules: Dictionary = data.duplicate(true)
	legacy_rules.construction_rules.bed = {}
	legacy_rules.construction_rules.repair = {}
	var migrated = c.get_script().new()
	check(migrated.apply_dict(legacy_rules) == OK and migrated.construction_rules.bed == {"scrap": 2} and migrated.construction_rules.repair == {"scrap": 1}, "empty v6 placeholders recover production costs")
	check(migrated.players.a.session.inventory == a.session.inventory and migrated.beds == c.beds and legacy_rules.construction_rules.bed.is_empty(), "migration preserves beds and stock without mutating input")
	var before: String = JSON.stringify(c.to_dict(), "", true, true)
	var invalids: Array[Dictionary] = []
	for mode in range(9):
		var bad: Dictionary = data.duplicate(true)
		match mode:
			0: bad.players.a.inspected_rooms[id + ":00:fake"] = true
			1: bad.players.a.inspected_rooms[bad.players.a.inspected_rooms.keys()[0]] = 1
			2: bad.beds[id].owner = "missing"
			3: bad.beds[id].position = [0, 200, 0]
			4: bad.shelter.building = "invented"
			5: bad.beds.erase(id)
			6: bad.construction_rules.repair = {"scrap": 0}
			7: bad.site_storage_levels.fake = 2
			8: bad.shelter.stash.bed = -1
		invalids.append(bad)
	var rejected := 0
	for bad: Dictionary in invalids:
		if c.apply_dict(bad) == ERR_INVALID_DATA and JSON.stringify(c.to_dict(), "", true, true) == before:
			rejected += 1
	check(rejected == invalids.size(), "malformed inspected IDs beds recipes sites and active links reject atomically")
	c.abandon_shelter("a")
	check(c.save_to(path) == OK and restored.load_from(path) == OK and restored.site_storage_levels[id] == 1 and restored.shelter.is_empty(), "abandoned site investments survive actual file reload")
	c.setup(812)
	a = c.add_player("a")
	var legacy: Dictionary = _v5(c.to_dict())
	var plot := Vector3.ZERO
	for x in range(-3800, 3800, 80):
		for z in range(-3800, 3800, 80):
			if c.layout.valid_base(Vector2(x, z)):
				plot = Vector3(x, c.layout.height_at(Vector2(x, z)), z)
				break
		if plot != Vector3.ZERO:
			break
	legacy.shelter = {"position": [plot.x, plot.y, plot.z], "stash": a.session.stash.duplicate(true), "storage_level": 1}
	legacy.shelter.stash.erase("bed")
	legacy.shelter.stash.cure = 1
	legacy.players.a.position = legacy.shelter.position.duplicate()
	legacy.players.a.session.state.shelter_built = true
	legacy.players.a.session.state.in_shelter = true
	legacy.players.a.session.state.storage_level = 1
	legacy.players.a.session.state.stash = legacy.shelter.stash.duplicate(true)
	var box: String = legacy.containers.keys()[0]
	legacy.players.a.loot[box].remaining = {}
	check(restored.apply_dict(legacy) == OK and restored.shelter.legacy and restored.beds.is_empty() and restored.shelter.stash.cure == 1 and restored.shelter.storage_level == 1 and restored.players.a.loot[box].remaining.is_empty(), "v5 ground shelter keeps exact stash upgrade private loot and no invented bed")
	var v4: Dictionary = legacy.duplicate(true)
	v4.version = 4
	for record: Dictionary in v4.players.values():
		record.erase("loot")
	check(c.apply_dict(v4) == OK and c.shelter.legacy and c.players.a.loot[box].remaining == v4.containers[box].remaining, "v4 shared loot migrates exactly alongside ground shelter without refilling")
	if restored.shelter.is_empty():
		return
	check(restored.enter_shelter("a") and not restored.abandon_shelter("a"), "legacy radius access remains but nonempty shared depot protects abandonment")
	restored.players.a.session.stash.cure = 0
	var bed_count: int = restored.players.a.session.inventory.bed
	check(restored.abandon_shelter("a") and restored.players.a.session.inventory.bed == bed_count, "legacy ground shelter abandonment invents no bed refund")
	var bad_old: Dictionary = legacy.duplicate(true)
	bad_old.shelter.stash.bed = 0
	check(restored.apply_dict(bad_old) == ERR_INVALID_DATA, "legacy saves cannot smuggle even zero malformed new bed count")
	bad_old = legacy.duplicate(true)
	bad_old.players.a.session = a.session.to_dict()
	bad_old.players.a.session.state.shelter_built = true
	bad_old.players.a.session.state.in_shelter = true
	bad_old.players.a.session.state.storage_level = 1
	bad_old.players.a.session.state.stash = legacy.shelter.stash.duplicate(true)
	bad_old.players.a.session.state.stash.bed = 0
	check(restored.apply_dict(bad_old) == ERR_INVALID_DATA, "historical campaign cannot smuggle current-session bed schema")
	DirAccess.remove_absolute(path)
