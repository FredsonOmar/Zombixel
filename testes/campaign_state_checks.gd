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

func _finish() -> void:
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _run() -> void:
	create_timer(45.0).timeout.connect(func() -> void: quit(1))
	if not FileAccess.file_exists("res://codigo/sistema/campaign_state.gd"):
		check(false, "authoritative campaign clock exists and pauses without connected survivors")
		_finish()
		return
	var script: GDScript = load("res://codigo/sistema/campaign_state.gd")
	if OS.get_cmdline_user_args().has("completion"):
		_test_completion(script)
	elif OS.get_cmdline_user_args().has("edges"):
		_test_edges(script)
	elif OS.get_cmdline_user_args().has("save"):
		_test_save(script)
	elif OS.get_cmdline_user_args().has("entries"):
		_test_entries(script)
	elif OS.get_cmdline_user_args().has("life"):
		_test_life(script)
	elif OS.get_cmdline_user_args().has("shelter"):
		_test_shelter(script)
	elif OS.get_cmdline_user_args().has("loot"):
		_test_loot(script)
	else:
		_test_clock(script)
		_test_loot(script)
		_test_shelter(script)
		_test_life(script)
		_test_entries(script)
		_test_save(script)
		_test_edges(script)
		_test_completion(script)
	_finish()

func _test_clock(script: GDScript) -> void:
	var c: RefCounted = script.new()
	c.setup(812)
	check(c.minute == 960.0 and c.elapsed_minutes == 0.0 and c.players.is_empty() and c.shelter.is_empty(), "seed setup starts without a magical base or connected survivors")
	c.tick(2.0)
	check(c.minute == 960.0, "zero connections pauses clock")
	var a: Dictionary = c.add_player("a")
	var initial_hunger: float = a.session.hunger
	c.tick(2.0)
	check(is_equal_approx(c.minute, 963.0) and is_equal_approx(a.session.minute, c.minute) and is_equal_approx(a.session.hunger, initial_hunger - 0.2), "one authority tick advances each session exactly once")
	c.set_connected("a", false)
	c.tick(2.0)
	check(c.minute == 963.0, "disconnecting last player pauses entire simulation")
	c.add_player("b")
	c.tick(2.0)
	check(c.minute == 966.0 and a.session.hunger < initial_hunger - 0.2, "disconnected survivor remains vulnerable to needs while another is connected")
	var old: RefCounted = a.session
	check(c.add_player("a").session == old, "same identity reconnects without resetting its character")
	c.setup(813)
	check(c.players.is_empty() and c.bags.is_empty() and c.barricades.is_empty() and not c.ended and c.minute == 960.0, "explicit new campaign resets full lifecycle")

func _empty(session) -> void:
	for kind in session.inventory:
		session.inventory[kind] = 0

func _test_loot(script: GDScript) -> void:
	var c = script.new()
	if not c.has_method("loot"):
		check(false, "loot authority owns independent containers with repeated individual refill")
		return
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var remote: Dictionary = c.add_player("remote")
	var id: String = c.containers.keys()[0]
	var box: Dictionary = c.containers[id]
	var stock: Dictionary = a.loot[id]
	_empty(a.session)
	_empty(b.session)
	a.session.inventory.map = 1
	b.session.inventory.map = 1
	c.set_position("a", box.position + Vector3(0, 3.2, 0))
	check(c.loot("a", id).taken.is_empty(), "container rejects different floor")
	c.set_position("a", box.position + Vector3(3, 0, 0))
	check(c.loot("a", id).taken.is_empty(), "container rejects distant looter")
	c.set_position("a", box.position)
	c.set_position("b", box.position + Vector3(1, 0, 0))
	c.set_position("remote", box.position + Vector3(100, 0, 0))
	b.map.observe_container(id, false, 0.0)
	remote.map.observe_container(id, true, 0.0)
	var original: Dictionary = box.contents.duplicate(true)
	var result: Dictionary = c.loot("a", id)
	check(result.taken == original and result.remaining.is_empty() and c.loot("a", id).taken.is_empty(), "first looter owns personal contents; double click cannot duplicate")
	check(a.map.containers[id].looted and not b.map.containers[id].looted and remote.map.containers[id].looted, "only the map-carrying looter updates knowledge; nearby ally keeps their own prior indicator")
	check(c.loot("b", id).taken == original and b.map.containers[id].looted and c.loot("b", id).taken.is_empty(), "ally independently takes personal stock once and records their own emptiness")
	result.remaining.food = 999
	check(not stock.remaining.has("food"), "loot receipt cannot mutate authoritative remaining ledger")
	var first_deadline: float = stock.next_refill
	_jump_loot_clock(c, first_deadline)
	check(stock.remaining == c.layout.refill_contents(id, 1) and stock.next_refill > first_deadline and not b.map.containers[id].looted and not remote.map.containers[id].looted and remote.map.containers[id].minute == 0.0, "actual personal refill repeats district template and invalidates only the owner's known loot indicator without refreshing timestamps")
	_empty(b.session)
	check(c.loot("b", id).taken == c.layout.refill_contents(id, 1), "ally can take replenished personal stock once")
	var second_deadline: float = stock.next_refill
	_jump_loot_clock(c, second_deadline)
	check(stock.remaining == c.layout.refill_contents(id, 2) and stock.next_refill > second_deadline, "container refills more than once instead of a one-shot timer")
	_empty(a.session)
	a.session.inventory.ammo = a.session.capacity
	check(c.loot("a", id).taken.is_empty() and stock.remaining == c.layout.refill_contents(id, 2), "full bag retains personal overflow in the world")

func _jump_loot_clock(c, deadline: float) -> void:
	# Skip unrelated needs decay in this focused timer fixture, not production.
	c.elapsed_minutes = deadline - 0.15
	c.minute = fposmod(960.0 + c.elapsed_minutes, 1440.0)
	for record: Dictionary in c.players.values():
		record.session.minute = c.minute
		record.session.elapsed_minutes = c.elapsed_minutes
	c.tick(0.11)

func _plot(c) -> Vector3:
	for x in range(-3800, 3800, 80):
		for z in range(-3800, 3800, 80):
			var p := Vector2(x, z)
			if c.layout.valid_base(p):
				return Vector3(x, c.layout.height_at(p), z)
	return Vector3(INF, INF, INF)

func _test_shelter(script: GDScript) -> void:
	var c = script.new()
	if not c.has_method("start_sleep"):
		check(false, "shelter costs carried scrap and sleep advances needs/infection correctly")
		return
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var plot: Vector3 = _plot(c)
	check(plot.is_finite() and not a.session.shelter_built and not c.enter_shelter("a"), "return point provides no stash, workshop or safe shelter")
	c.set_position("a", plot)
	_empty(a.session)
	a.session.inventory.scrap = 5
	check(not c.build_shelter("a", plot), "ground shelter cannot be created by old five-scrap action")
	a.session.inventory.scrap = 6
	c.set_position("a", plot + Vector3(20, 0, 0))
	check(not c.build_shelter("a", plot), "cannot construct a distant base")
	c.set_position("a", plot)
	check(not c.build_shelter("a", plot) and _legacy_ground(c, plot), "ground build is denied but existing legacy shared shelter migrates")
	a = c.players.a
	b = c.players.b
	check(a.session.shelter_built and b.session.shelter_built and a.session.stash == c.shelter.stash, "base establishes shared storage for every survivor")
	a.session.stash.scrap = 17
	check(b.session.stash.scrap == 17 and c.shelter.stash.scrap == 17, "shared stash has one mutable owner rather than per-player copies")
	c.set_position("b", plot)
	check(c.enter_shelter("a") and c.enter_shelter("b"), "nearby survivors can enter shared shelter")
	check(a.session.expand_storage(), "workshop expands the shared stash using its own model")
	c.tick(0.01)
	check(b.session.storage_level == a.session.storage_level and c.shelter.storage_level == 1, "shared storage level propagates to other survivors")
	c.set_position("b", plot + Vector3(20, 0, 0))
	check(not b.session.in_shelter, "walking away revokes remote stash and safe-rest access")
	c.set_connected("b", false)
	a.session.infection = 1.0
	a.session.health = 50.0
	var h: float = a.session.hunger
	var t: float = a.session.thirst
	check(c.start_sleep("a"), "shelter sleep starts toward next morning")
	var infection: float = a.session.infection
	c.tick(1.0)
	check(c.elapsed_minutes > 10.0 and a.session.hunger == h and a.session.thirst == t and a.session.infection > infection and a.session.health > 50.0, "all connected sleepers accelerate but shelter freezes only hunger/thirst, not infection")
	var before: float = c.elapsed_minutes
	c.threat_at = func(_p: Vector3) -> bool: return true
	c.tick(1.0)
	check(not a.sleeping and is_equal_approx(c.elapsed_minutes - before, 1.5), "threat interrupts before accelerated time can skip an attack")
	c.threat_at = Callable()
	c.leave_shelter("a")
	c.set_position("a", plot + Vector3(10, 0, 0))
	h = a.session.hunger
	t = a.session.thirst
	check(c.start_sleep("a"), "free outdoor floor supports camping without an item")
	c.tick(1.0)
	check(a.session.hunger < h and a.session.thirst < t, "outdoor camping does not freeze needs")
	c.stop_sleep("a")
	c.set_connected("b", true)
	c.start_sleep("a")
	before = c.elapsed_minutes
	c.tick(1.0)
	check(is_equal_approx(c.elapsed_minutes - before, 1.5), "one awake connected survivor prevents sleep acceleration")
	c.stop_sleep("a")
	var heard: Array = []
	c.noise = func(p: Vector3, radius: float) -> void: heard.append([p, radius])
	a.session.inventory.scrap = 1
	var entry_building: Dictionary = c.layout.buildings[0]
	var entry_id: String = entry_building.id
	c.set_position("a", entry_building.entrance)
	check(c.set_barricade("a", entry_id, entry_building.entrance) and heard.size() == 1 and a.session.inventory.scrap == 0, "nearby barricade costs one scrap and emits physical-world noise")
	c.tick(1.0)
	check(c.barricades.has(entry_id) and c.barricades[entry_id].closed, "barricade persists across ticks")
	c.damage_barricade(entry_id, 25.0)
	check(c.barricades[entry_id].health == 75.0, "barricade holds persistent damage")
	c.damage_barricade(entry_id, 100.0)
	check(not c.barricades.has(entry_id), "destroyed barricade opens entry")

func _test_life(script: GDScript) -> void:
	var c = script.new()
	if not c.has_method("hold_revive"):
		check(false, "death rescue hold, bags, blocked returns and permanent character loss are authoritative")
		return
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	c.set_position("b", a.position + Vector3(1, 0, 0))
	b.session.xp = 42
	b.session.inventory.cure = 1
	b.session.inventory.manual_combat = 1
	b.session.infection = 2.0
	b.session.weapons.firearm.handling = 1
	b.session.weapons.firearm.durability = 43.0
	var weapon: Dictionary = b.session.weapons.firearm.duplicate(true)
	c.damage("b", 200.0)
	check(b.status == "downed" and b.down_remaining == 15.0 and c.bags.is_empty(), "ordinary lethal damage opens fifteen-second rescue window before dropping inventory")
	check(c.begin_revive("a", "b") and not c.hold_revive("a", "b", 1.5) and a.session.inventory.medicine == 1 and b.status == "downed", "hold progresses without spending medical kit early")
	c.damage("a", 1.0)
	check(a.revive_progress == 0.0 and a.revive_target.is_empty() and a.session.inventory.medicine == 1, "damage interrupts rescue without consuming kit")
	c.begin_revive("a", "b")
	c.hold_revive("a", "b", 2.0)
	c.set_position("a", b.position + Vector3(4, 0, 0))
	check(a.revive_target.is_empty() and not c.hold_revive("a", "b", 2.0), "distance immediately cancels partial rescue")
	c.set_position("a", b.position + Vector3(1, 0, 0))
	c.begin_revive("a", "b")
	c.hold_revive("a", "b", 1.0)
	c.damage("b", 1.0)
	check(a.revive_target.is_empty(), "damage to the downed target also interrupts rescue")
	c.begin_revive("a", "b")
	check(c.hold_revive("a", "b", 3.0) and b.status == "active" and b.session.health == 50.0 and a.session.inventory.medicine == 0, "three-second completion consumes one kit and restores exactly half health")
	check(not c.hold_revive("a", "b", 3.0) and not c.begin_revive("a", "b"), "completed rescue cannot spend or revive twice")
	c.damage("b", 200.0)
	check(not c.begin_revive("a", "b"), "no carried first-aid kit means no rescue")
	c.tick(15.0)
	check(b.status == "active" and b.position == c.layout.returns[b.return_index] and b.session.xp >= 42 and b.session.infection > 2.0 and b.session.inventory.cure == 0, "ordinary timeout returns to own point without resetting XP or infection")
	check(c.bags.size() == 1 and not b.session.has_weapon("firearm") and not b.session.has_weapon("melee"), "death moves all equipped weapons and carried items into one physical bag")
	var bag_id: String = c.bags.keys()[0]
	var bag: Dictionary = c.bags[bag_id]
	check(bag.contents.cure == 1 and bag.contents.manual_combat == 1 and bag.weapons.firearm == weapon and b.map.waypoints.is_empty(), "death bag keeps cure, manuals and exact weapon identity without a map waypoint")
	c.set_position("a", bag.position)
	_empty(a.session)
	var recovered: Dictionary = c.recover_bag("a", bag_id)
	check(a.session.inventory.cure == 1 and recovered.taken.cure == 1 and bag.weapons.firearm == weapon, "any nearby ally recovers items but keeps bag weapons when equipped slot is occupied")
	a.session.weapons.firearm = {}
	a.session.weapons.melee = {}
	c.recover_bag("a", bag_id)
	check(a.session.weapons.firearm == weapon and not c.bags.has(bag_id), "empty slots recover exact weapon durability and modification; emptied bag disappears")
	b.session.infection = 85.0
	c.set_position("b", a.position + Vector3(1, 0, 0))
	var disease: float = b.session.infection
	check(c.carry("a", "b") and b.carried_by == "a", "active terminal ally can be carried without using an ally's dose")
	c.set_position("a", a.position + Vector3(2, 0, 0))
	check(a.position.distance_to(b.position) < 1.0 and b.session.infection == disease and a.session.inventory.cure == 1, "carrying follows helper and never silently applies cure")
	c.drop_carried("a")
	check(b.carried_by.is_empty(), "drop restores independent ally movement")
	_empty(b.session)
	check(c.transfer("a", "b", "cure", 1) == 1 and b.session.infection == disease and b.session.consume("cure"), "nearby transfer passes a dose but only the patient consumes it")
	check(b.session.infection == 0.0 and b.session.immunity_minutes > 0.0, "patient self-treatment preserves portable cure semantics")
	b.session.add_item("water", 1)
	c.damage("b", 200.0)
	var return_position: Vector3 = c.layout.returns[b.return_index]
	c.threat_at = func(p: Vector3) -> bool: return p.distance_to(return_position) < 3.0
	c.tick(15.0)
	check(b.status == "waiting" and not c.respawn("b") and not c.ended and c.active_count() == 1, "occupied personal return leaves a spectator while another survivor remains active")
	c.threat_at = Callable()
	check(c.respawn("b") and b.status == "active", "cleared return allows existing character to respawn")
	bag_id = c.bags.keys()[0]
	var expires: float = c.bags[bag_id].expires
	c.elapsed_minutes = expires - 0.1
	c.tick(0.1)
	check(not c.bags.has(bag_id), "death bag expires after configured 720 world minutes")
	b.session.infection = 99.99
	b.session.immunity_minutes = 0.0
	c.tick(1.0)
	check(b.status == "dead" and b.session.permadead and not c.ended and not c.respawn("b"), "fatal infection permanently kills only that character while party continues")
	var old_session = b.session
	check(c.add_player("b").session == old_session and c.players.b.status == "dead", "reconnecting cannot replace a permanently dead character")
	c.damage("a", 200.0)
	c.threat_at = func(_p: Vector3) -> bool: return true
	c.tick(15.0)
	check(c.ended and c.active_count() == 0 and not c.respawn("a"), "last blocked survivor ends campaign instead of indefinite spectator limbo")
	c.setup(813)
	check(c.add_player("b").status == "active" and not c.players.b.session.permadead and not c.ended, "only an explicit new campaign can replace a permanently dead character")

func _test_entries(script: GDScript) -> void:
	var c = script.new()
	if not c.has_method("set_entry_closed"):
		check(false, "regular building entries close and open without scrap before reinforcement")
		return
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var building: Dictionary = c.layout.buildings[0]
	var id: String = building.id
	var entry: Vector3 = building.entrance
	a.session.inventory.scrap = 0
	c.set_position("a", entry + Vector3(1, 0, 0))
	check(not c.set_entry_closed("a", "fake", entry, true), "entry authority rejects invented building IDs")
	check(c.set_entry_closed("a", id, entry, true) and c.barricades[id].closed and c.barricades[id].health == 30.0 and not c.barricades[id].reinforced, "regular door closes with zero scrap")
	check(c.set_entry_closed("a", id, entry, false) and not c.barricades[id].closed, "regular door opens without destroying its persistent record")
	c.set_position("a", entry + Vector3(0, 3.2, 0))
	check(not c.set_entry_closed("a", id, entry, true), "entry interaction rejects a different floor")
	c.set_position("a", entry + Vector3(1, 0, 0))
	a.session.inventory.scrap = 1
	check(c.set_barricade("a", id, entry) and c.barricades[id].reinforced and c.barricades[id].health == 100.0 and c.barricades[id].closed and a.session.inventory.scrap == 0, "reinforcing existing door spends one scrap and installs persistent barricade")
	check(not c.set_entry_closed("a", id, entry, false), "reinforced barricade must be removed or destroyed, not opened for free")

func _legacy_fixture(document: Dictionary) -> Dictionary:
	var old: Dictionary = document.duplicate(true)
	for field in ["construction_rules", "beds", "site_storage_levels"]:
		old.erase(field)
	for record: Dictionary in old.players.values():
		record.erase("inspected_rooms")
		record.session.state.inventory.erase("bed")
		record.session.state.stash.erase("bed")
	if not old.shelter.is_empty():
		old.shelter.erase("building")
		old.shelter.erase("legacy")
		old.shelter.stash.erase("bed")
	old.version = 3
	var materials: Array[String] = ["paper", "pencil", "pen", "map"]
	for box in old.layout.containers.values():
		for kind in materials:
			box.contents.erase(kind)
	for box in old.containers.values():
		for kind in materials:
			box.remaining.erase(kind)
	for record in old.players.values():
		record.erase("loot")
		record.session.version = 3
		record.session.state.erase("exploration_rewards")
		for kind in materials:
			record.session.state.inventory.erase(kind)
			record.session.state.stash.erase(kind)
		record.map.version = 1
		record.map.state.erase("active_destination")
		for field in ["street_cells", "interior_cells", "faded_buildings", "minimap_rotates"]:
			record.map.state.erase(field)
		# Old observations also discovered their containing building.
		for id: String in record.map.state.containers:
			var building_id: String = str(old.layout.containers[id].building)
			if not building_id.is_empty():
				record.map.state.discovered[building_id] = true
	if not old.shelter.is_empty():
		for kind in materials:
			old.shelter.stash.erase(kind)
	for bag in old.bags.values():
		for kind in materials:
			bag.contents.erase(kind)
	return old

## Existing ground shelters enter tests only via strict historical migration.
func _legacy_ground(c, plot: Vector3) -> bool:
	var old: Dictionary = c.to_dict()
	old.version = 5
	for field in ["construction_rules", "beds", "site_storage_levels"]:
		old.erase(field)
	var stash: Dictionary = {}
	for kind in load("res://codigo/sistema/full_session.gd").KINDS:
		if kind != "bed":
			stash[kind] = 0
	old.shelter = {"position": [plot.x, plot.y, plot.z], "stash": stash, "storage_level": 0}
	for record: Dictionary in old.players.values():
		record.erase("inspected_rooms")
		record.session.version = 4
		record.session.state.inventory.erase("bed")
		record.session.state.stash = stash.duplicate(true)
		record.session.state.shelter_built = true
		record.session.state.storage_level = 0
		record.session.state.in_shelter = false
	return c.apply_dict(old) == OK

func _test_save(script: GDScript) -> void:
	var c = script.new()
	if not c.has_method("save_to"):
		check(false, "v4 campaign JSON is validated atomically with complete survivor and world state")
		return
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	var dropper: Dictionary = c.add_player("dropper")
	dropper.session.inventory.cure = 1
	dropper.session.inventory.manual_workshop = 1
	dropper.session.weapons.firearm.handling = 1
	dropper.session.weapons.firearm.durability = 23.5
	c.damage("dropper", 200.0)
	c.tick(15.0)
	var plot: Vector3 = _plot(c)
	c.set_position("a", plot)
	_empty(a.session)
	a.session.inventory.scrap = 6
	check(_legacy_ground(c, plot), "save fixture loads existing shared ground shelter through migration")
	a = c.players.a
	b = c.players.b
	a.session.stash.scrap = 3
	a.session.inventory.medicine = 1
	a.session.xp = 17
	var building: Dictionary = c.layout.buildings[0]
	c.set_position("a", building.entrance)
	c.set_entry_closed("a", building.id, building.entrance, true)
	c.set_position("a", plot)
	c.set_position("b", plot + Vector3(1, 0, 0))
	b.session.infection = 2.5
	b.session.inventory.cure = 1
	c.damage("b", 200.0)
	c.set_connected("b", false)
	c.begin_revive("a", "b")
	c.hold_revive("a", "b", 1.25)
	a.input = {"move": Vector2(0.25, -0.5), "aim": Vector3(1, 0, 0), "revive": true}
	a.map.visit(plot)
	a.map.add_waypoint(Vector2(100, 100))
	var data: Dictionary = c.to_dict()
	var path := "user://campaign_state_checks.json"
	check(data.version == 6 and c.save_to(path) == OK and FileAccess.get_file_as_string(path).begins_with("{"), "v6 save writes actual valid JSON through explicit path")
	var restored = script.new()
	check(restored.load_from(path) == OK and restored.players.size() == 3 and restored.layout.seed_value == c.layout.seed_value and is_equal_approx(restored.elapsed_minutes, c.elapsed_minutes), "actual file reload rebuilds seeded world and authoritative clock")
	check(typeof(restored.shelter.stash.scrap) == TYPE_INT and typeof(restored.players.b.session.stash.scrap) == TYPE_INT, "JSON restore normalizes shared stash counts back to integer units")
	check(not restored.players.b.connected and restored.players.b.status == "downed" and restored.players.a.revive_target == "b" and restored.players.a.revive_progress == 1.25 and restored.players.a.input.move == Vector2(0.25, -0.5), "disconnected downed bodies, held rescue and vector-valued optional controls survive JSON")
	check(restored.players.a.session.xp == 17 and restored.players.a.map.waypoints == a.map.waypoints and restored.players.b.session.infection == 2.5 and restored.players.b.session.inventory.cure == 1, "individual XP, map, doses and infection survive complete persistence")
	var bag_id: String = c.bags.keys()[0]
	check(restored.bags[bag_id].weapons.firearm.handling == 1 and restored.bags[bag_id].weapons.firearm.durability == 23.5 and restored.bags[bag_id].contents.manual_workshop == 1 and restored.barricades[building.id].closed and not restored.barricades[building.id].reinforced, "bag weapon modifications and ordinary closed entries persist")
	restored.players.a.session.stash.food = 1
	check(restored.players.b.session.stash.food == 1 and restored.shelter.stash.food == 1, "restored sessions rebind to one shared stash owner")
	check(c.save_to(path) == OK, "atomic save can replace an existing checkpoint without truncation")
	var previous: String = FileAccess.get_file_as_string(path)
	a.session.inventory.food = -1
	check(c.save_to(path) == ERR_INVALID_DATA and FileAccess.get_file_as_string(path) == previous, "invalid live state cannot overwrite last valid checkpoint")
	a.session.inventory.food = 0
	var before: String = JSON.stringify(c.to_dict(), "", true, true)
	var invalids: Array[Dictionary] = []
	var bad: Dictionary = data.duplicate(true)
	bad.version = 99
	invalids.append(bad)
	bad = data.duplicate(true)
	bad.players.a.connected = "yes"
	invalids.append(bad)
	bad = data.duplicate(true)
	bad.players.a.position = [0, 1]
	invalids.append(bad)
	bad = data.duplicate(true)
	bad.players.a.return_index = 0.5
	invalids.append(bad)
	bad = data.duplicate(true)
	bad.players.a.session.state.inventory.food = 99
	invalids.append(bad)
	bad = data.duplicate(true)
	bad.players.b.session.state.stash.scrap = 1
	invalids.append(bad)
	bad = data.duplicate(true)
	bad.players.a.revive_target = "missing"
	invalids.append(bad)
	bad = data.duplicate(true)
	bad.players.a.carried_by = "a"
	invalids.append(bad)
	bad = data.duplicate(true)
	bad.bags[bag_id].weapons.firearm.durability = -1
	invalids.append(bad)
	bad = data.duplicate(true)
	bad.containers[bad.containers.keys()[0]].remaining = {"cure": 999}
	invalids.append(bad)
	bad = data.duplicate(true)
	bad.minute = NAN
	invalids.append(bad)
	bad = data.duplicate(true)
	bad.players.a.map.state.waypoints = [[INF, 0]]
	invalids.append(bad)
	var rejected := 0
	for invalid in invalids:
		if c.apply_dict(invalid) == ERR_INVALID_DATA and JSON.stringify(c.to_dict(), "", true, true) == before:
			rejected += 1
	check(rejected == invalids.size(), "malformed clocks, counts, vectors, maps, statuses and cross-player links reject before any mutation")
	var migrated: Dictionary = _legacy_fixture(data)
	migrated.version = 2
	migrated.erase("next_bag_id")
	for id in migrated.players:
		migrated.players[id].erase("input")
	for id in migrated.bags:
		migrated.bags[id].erase("weapons")
	for id in migrated.barricades:
		migrated.barricades[id].erase("reinforced")
	check(restored.apply_dict(migrated) == OK and restored.to_dict().version == 6 and restored.players.a.input.is_empty(), "compatible v2 campaigns migrate optional input, bag weapons, personal loot and entry metadata")
	var broken_path := "user://campaign_state_checks_broken.json"
	var file := FileAccess.open(broken_path, FileAccess.WRITE)
	file.store_string("{broken")
	file.close()
	check(c.load_from(broken_path) == ERR_PARSE_ERROR and JSON.stringify(c.to_dict(), "", true, true) == before, "malformed on-disk JSON fails visibly and preserves the running campaign")
	check(c.load_from("user://campaign_state_missing/absent.json") != OK and c.save_to("user://campaign_state_missing/absent.json") != OK, "missing paths surface real filesystem errors")
	DirAccess.remove_absolute(path)
	DirAccess.remove_absolute(broken_path)

func _test_edges(script: GDScript) -> void:
	var c = script.new()
	c.setup(812)
	var a: Dictionary = c.add_player("awake")
	var b: Dictionary = c.add_player("sleeper")
	var plot: Vector3 = _plot(c)
	c.set_position("sleeper", plot)
	check(c.start_sleep("sleeper"), "second connected survivor can camp while first remains awake")
	c.threat_at = func(p: Vector3) -> bool: return p.distance_to(plot) < 2.0
	c.tick(0.1)
	check(not b.sleeping, "awake first record cannot suppress threat interruption for a later sleeper")
	c.threat_at = Callable()
	c.setup(812)
	a = c.add_player("a")
	c.set_position("a", plot)
	_empty(a.session)
	a.session.inventory.scrap = 6
	check(_legacy_ground(c, plot), "sleep fixture migrates existing legacy shelter")
	a = c.players.a
	c.enter_shelter("a")
	c.start_sleep("a")
	var destination: float = a.sleep_target
	c.tick((destination - c.elapsed_minutes) / 90.0)
	check(not a.sleeping and is_equal_approx(c.minute, 360.0) and is_equal_approx(c.elapsed_minutes, destination), "sleep completes at six o'clock rather than skipping beyond morning")
	c.start_sleep("a")
	check(is_equal_approx(a.sleep_target - c.elapsed_minutes, 1440.0), "starting sleep at six targets the following morning")
	c.stop_sleep("a")
	c.leave_shelter("a")
	var hospital: Dictionary = c.layout.hospital
	var room: Dictionary = hospital.rooms[0]
	var interior: Vector3 = c.layout.room_position(hospital, room)
	c.set_position("a", interior)
	check(c.start_sleep("a") and c.sleep_exposure("a") < 1.0, "accessible indoor floor supports camping with lower AI exposure")
	c.stop_sleep("a")
	var wall: Dictionary = hospital.walls[0]
	var center: Vector2 = wall.rect.get_center()
	c.set_position("a", hospital.position + Vector3(center.x, int(wall.floor) * 3.2, center.y))
	check(not c.start_sleep("a"), "camping rejects an occupied authored wall instead of trusting any interior coordinate")
	c.set_position("a", plot)
	a.session.health = 50.0
	a.session.hunger = 49.0
	a.session.thirst = 49.0
	c.start_sleep("a")
	c.tick(0.1)
	check(a.session.health == 50.0 and a.session.hunger < 49.0, "camping below healthy-needs threshold grants no special healing")
	c.stop_sleep("a")
	b = c.add_player("b")
	c.set_position("b", plot + Vector3(1, 0, 0))
	for i in range(4):
		b.session.replace_weapon("firearm")
	var expected_weapon: Dictionary = b.session.weapons.firearm.duplicate(true)
	a.session.weapons.firearm = {}
	c.damage("b", 200.0)
	c.tick(15.0)
	check(b.position == c.shelter.position and b.session.inventory.food == 0, "constructed shared base replaces personal return without granting a free starter kit")
	var bag_id: String = c.bags.keys()[0]
	c.set_position("a", c.bags[bag_id].position)
	c.recover_bag("a", bag_id)
	var survivor = load("res://codigo/sistema/full_session.gd").new()
	check(a.session.weapons.firearm == expected_weapon and survivor.apply_dict(a.session.to_dict()) == OK, "foreign recovered weapon preserves ID while advancing local replacement sequence for valid saves")
	c.setup(812)
	c.add_player("a")
	var changed_id := ""
	for id in c.containers:
		if c.layout.refill_contents(id, 1) != c.containers[id].contents:
			changed_id = id
			break
	check(not changed_id.is_empty(), "generated district/type loot offers a deterministic later-cycle distribution")
	var box: Dictionary = c.players.a.loot[changed_id]
	_jump_loot_clock(c, box.next_refill)
	check(box.get("cycle", 0) == 1 and box.remaining == c.layout.refill_contents(changed_id, 1), "refill advances deterministic per-container cycle rather than resetting the initial loot forever")
	c.setup(-812)
	c.add_player("a")
	var clone = script.new()
	check(clone.apply_dict(c.to_dict()) == OK and clone.layout.seed_value == -812, "negative explicit seeds remain reproducible and persistable")
	var bad: Dictionary = c.to_dict()
	bad.minute += 1.0
	check(clone.apply_dict(bad) == ERR_INVALID_DATA, "finite but contradictory global and survivor clocks are rejected")

func _test_completion(script: GDScript) -> void:
	var c = script.new()
	c.setup(812)
	var a: Dictionary = c.add_player("a")
	var b: Dictionary = c.add_player("b")
	check(a.position != b.position and a.session != b.session and a.map != b.map and a.session.xp == 0 and b.session.skills.is_empty() and b.map.visited.is_empty() and b.session.inventory.food == 2, "new identities own independent characters, distinct personal returns, starter kits and unrevealed maps")
	a.session.xp = 12
	a.session.inventory.food = 1
	a.map.visit(a.position)
	var remembered: Vector3 = a.position
	c.set_connected("a", false)
	var record: Dictionary = c.add_player("a")
	check(record.position == remembered and record.session.xp == 12 and record.session.inventory.food == 1 and not record.map.visited.is_empty() and b.session.xp == 0 and b.session.inventory.food == 2, "reentry preserves own progress without sharing inventory, XP or fog")
	for index in range(2, 8):
		c.add_player(str(index))
	check(c.players.size() == 8 and c.add_player("ninth").is_empty() and c.add_player("").is_empty(), "authority admits at most eight total identities and rejects blank identity")
	c.set_connected("b", false)
	c.damage("b", 200.0)
	check(b.status == "downed", "disconnected body remains damageable rather than gaining network invulnerability")
	c.setup(812)
	a = c.add_player("a")
	b = c.add_player("b")
	var id: String = c.containers.keys()[0]
	c.set_position("a", c.containers[id].position)
	_empty(a.session)
	c.loot("a", id)
	check(a.session.xp == 1 and b.session.xp == 0, "shared loot grants action XP only to the actual looter")
	c.set_position("b", a.position + Vector3(1, 0, 0))
	a.session.inventory.medicine = 1
	c.damage("b", 200.0)
	c.begin_revive("a", "b")
	c.hold_revive("a", "b", 3.0)
	check(a.session.xp == 2 and b.session.xp == 0, "successful rescue grants its XP only to the helper")
	var building: Dictionary = c.layout.buildings[0]
	c.set_position("a", building.entrance)
	c.set_entry_closed("a", building.id, building.entrance, true)
	var compatible: Dictionary = _legacy_fixture(c.to_dict())
	compatible.players.a.erase("input")
	compatible.barricades[building.id].erase("reinforced")
	var restored = script.new()
	check(restored.apply_dict(compatible) == OK and restored.players.a.input.is_empty(), "v3 accepts optional input and pre-entry-upgrade reinforced metadata compatibly")
	c.setup(812)
	a = c.add_player("a")
	b = c.add_player("b")
	var plot: Vector3 = _plot(c)
	c.set_position("a", plot)
	_empty(a.session)
	a.session.inventory.scrap = 6
	check(_legacy_ground(c, plot), "fatal-infection fixture migrates existing legacy shelter")
	a = c.players.a
	b = c.players.b
	c.set_position("b", plot)
	c.enter_shelter("a")
	c.enter_shelter("b")
	a.session.infection = 99.99
	c.start_sleep("a")
	c.start_sleep("b")
	c.tick(0.1)
	check(a.status == "dead" and a.session.permadead and b.status == "active" and not c.ended, "accelerated safe sleep cannot skip fatal infection or kill the surviving party")
	c.setup(812)
	a = c.add_player("a")
	b = c.add_player("b")
	var destination: Vector3 = c.layout.returns[b.return_index]
	c.threat_at = func(p: Vector3) -> bool: return p.distance_to(destination) < 2.0
	c.damage("b", 200.0)
	c.tick(15.0)
	var path := "user://campaign_state_lifecycle_checks.json"
	check(c.save_to(path) == OK, "waiting spectator and dropped inventory are valid save states")
	restored.threat_at = func(_p: Vector3) -> bool: return true
	check(restored.load_from(path) == OK and restored.players.b.status == "waiting" and restored.threat_at.call(Vector3.ZERO), "waiting status persists while host callbacks remain bound rather than deserialized")
	c.threat_at = Callable()
	c.respawn("b")
	b.session.infection = 85.0
	c.set_position("b", a.position)
	c.carry("a", "b")
	check(c.save_to(path) == OK and restored.load_from(path) == OK and restored.players.b.carried_by == "a", "carried terminal ally linkage persists through actual JSON reload")
	b.session.infection = 99.99
	c.tick(1.0)
	c.damage("a", 200.0)
	c.threat_at = func(_p: Vector3) -> bool: return true
	c.tick(15.0)
	check(c.ended and c.save_to(path) == OK and restored.load_from(path) == OK and restored.ended and restored.players.b.status == "dead", "ended campaign, blocked last return and permanent character death survive restart")
	DirAccess.remove_absolute(path)






