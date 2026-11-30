extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func check(value: bool, label: String) -> void:
	(passed if value else failed).append(label)
	print(("PASS " if value else "FAIL ") + label)

func _finish() -> void:
	print("RESULT " + JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _run() -> void:
	create_timer(45.0).timeout.connect(func(): check(false, "physical map watchdog"); _finish())
	var script: GDScript = load("res://codigo/sistema/full_session.gd")
	var s: Variant = script.new()
	var available: bool = s.has_method("has_map") and s.has_method("can_craft_map") and s.has_method("craft_map")
	check(available, "physical map carried ownership and instant crafting APIs exist")
	if not available:
		_finish()
		return
	_test_crafting(script)
	_test_persistence(script)
	_test_attainable_materials(script)
	_finish()

func _test_crafting(script: GDScript) -> void:
	var s: Variant = script.new()
	for kind: String in ["paper", "pencil", "pen", "map"]:
		check(s.KINDS.has(kind) and s.inventory.get(kind) == 0 and s.stash.get(kind) == 0, "new physical item starts at zero " + kind)
	check(s.bag_count() == 9 and not s.has_map() and not s.can_craft_map(), "initial provisions unchanged without free map or recipe")
	var before: Dictionary = s.to_dict()
	check(not s.craft_map() and s.to_dict() == before, "missing recipe fails without any mutation")
	check(s.add_item("paper") == 1 and s.add_item("pencil") == 1 and s.add_item("pen") == 1 and s.bag_count() == 12, "recipe materials use the existing twelve inventory slots")
	before = s.to_dict()
	check(s.can_craft_map() and s.to_dict() == before, "recipe preview is pure and full bag permits net shrinking craft")
	check(s.craft_map() and s.has_map() and s.inventory.map == 1 and s.inventory.paper == 0 and s.inventory.pencil == 0 and s.inventory.pen == 1 and s.bag_count() == 11, "instant outdoor craft consumes paper and preferred pencil and creates one carried map")
	check(not s.in_shelter and not s.shelter_built and s.minute == before.state.minute and s.elapsed_minutes == before.state.elapsed_minutes and s.stamina == before.state.stamina, "craft anywhere requires neither shelter nor time nor vigor")
	before = s.to_dict()
	check(not s.craft_map() and s.to_dict() == before, "repeated craft without paper cannot duplicate the map")
	s.add_item("paper")
	check(s.craft_map() and s.inventory.map == 2 and s.inventory.pen == 0 and s.inventory.paper == 0, "pen alternative is also consumed and every output is physical")
	s.shelter_built = true
	s.in_shelter = true
	check(s.confirm_deposit({"map": 2}).accepted == {"map": 2} and not s.has_map() and s.stash.map == 2, "depositing every map removes carried access even inside shelter")
	s.stash.paper = 1
	s.stash.pencil = 1
	before = s.to_dict()
	check(not s.can_craft_map() and not s.craft_map() and s.to_dict() == before, "stored materials cannot be consumed remotely or directly by crafting")
	check(s.withdraw_item("map") == 1 and s.has_map() and s.inventory.map == 1 and s.stash.map == 1, "withdraw restores carried physical map access")
	for blocked_state: String in ["downed", "permadead", "overfull"]:
		var blocked: Variant = script.new()
		blocked.inventory.paper = 1
		blocked.inventory.pencil = 1
		if blocked_state == "downed":
			blocked.health = 0.0
		elif blocked_state == "permadead":
			blocked.permadead = true
		else:
			blocked.inventory.ammo = 7
		before = blocked.to_dict()
		check(not blocked.can_craft_map() and not blocked.craft_map() and blocked.to_dict() == before, "craft rejects " + blocked_state + " atomically")
	var fresh: Variant = script.new()
	check(not fresh.has_map() and fresh.inventory.paper == 0 and fresh.inventory.pencil == 0 and fresh.inventory.pen == 0 and fresh.stash.map == 0, "new survivor cannot inherit map or crafting materials")

func _reject(s: Variant, document: Dictionary, label: String) -> void:
	var before: Dictionary = s.to_dict()
	check(s.apply_dict(document) == ERR_INVALID_DATA and s.to_dict() == before, "strict atomic map schema rejection " + label)

func _v3_document(s: Variant) -> Dictionary:
	var document: Dictionary = s.to_dict()
	document.version = 3
	document.state.erase("exploration_rewards")
	for container: String in ["inventory", "stash"]:
		for kind: String in ["paper", "pencil", "pen", "map", "bed"]:
			document.state[container].erase(kind)
	return document

func _test_persistence(script: GDScript) -> void:
	var s: Variant = script.new()
	check(s.to_dict().version == 5, "physical item schema serializes as full_session v5")
	for kind: String in s.KINDS:
		s.inventory[kind] = 0
	s.shelter_built = true
	s.in_shelter = true
	for kind: String in ["paper", "pencil", "pen", "map"]:
		s.inventory[kind] = 1
		s.stash[kind] = 2
	s.health = 65.125
	s.stamina = 9.25
	s.elapsed_minutes = 312.125
	s.weapons.melee.durability = 40.0
	s.xp = 7
	var current: Dictionary = s.to_dict()
	var restored: Variant = script.new()
	check(restored.apply_dict(current) == OK and restored.to_dict() == current, "v5 dictionary roundtrip preserves every new carried and stored count and old state")
	var parser: JSON = JSON.new()
	check(parser.parse(JSON.stringify(current, "", true, true)) == OK and restored.apply_dict(parser.data) == OK and restored.to_dict() == current and typeof(restored.inventory.map) == TYPE_INT, "v5 JSON roundtrip normalizes new counts without truncating state")
	for container: String in ["inventory", "stash"]:
		for kind: String in ["paper", "pencil", "pen", "map"]:
			var missing: Dictionary = current.duplicate(true)
			missing.state[container].erase(kind)
			_reject(restored, missing, "v5 missing " + container + "." + kind)
			for value: Variant in [-1, 0.5, true, "1", NAN, INF]:
				var invalid: Dictionary = current.duplicate(true)
				invalid.state[container][kind] = value
				_reject(restored, invalid, "v5 invalid " + container + "." + kind + "=" + str(value))
		var unknown: Dictionary = current.duplicate(true)
		unknown.state[container]["foreign"] = 0
		_reject(restored, unknown, "v5 unknown count " + container)
	var overflow: Dictionary = current.duplicate(true)
	overflow.state.inventory.map = 10
	_reject(restored, overflow, "v5 combined old and new backpack capacity")
	overflow = current.duplicate(true)
	overflow.state.stash.map = 19
	_reject(restored, overflow, "v5 combined old and new stash capacity")
	var legacy: Dictionary = _v3_document(s)
	var original: Dictionary = legacy.duplicate(true)
	var expected: Dictionary = current.duplicate(true)
	for container: String in ["inventory", "stash"]:
		for kind: String in ["paper", "pencil", "pen", "map", "bed"]:
			expected.state[container][kind] = 0
	check(restored.apply_dict(legacy) == OK and restored.to_dict() == expected and legacy == original, "exact full_session v3 migrates absent map materials and bed counts to zero on a detached copy")
	check(parser.parse(JSON.stringify(legacy, "", true, true)) == OK and restored.apply_dict(parser.data) == OK and restored.to_dict() == expected, "JSON decoded v3 version and counts migrate without granting materials or a map")
	for container: String in ["inventory", "stash"]:
		for old_kind: String in ["food", "radio"]:
			var missing: Dictionary = legacy.duplicate(true)
			missing.state[container].erase(old_kind)
			_reject(restored, missing, "v3 missing original key " + container + "." + old_kind)
		for foreign: String in ["foreign", "map", "paper", "pencil", "pen"]:
			var extra: Dictionary = legacy.duplicate(true)
			extra.state[container][foreign] = 0
			_reject(restored, extra, "v3 nonhistorical key " + container + "." + foreign)
		var invalid: Dictionary = legacy.duplicate(true)
		invalid.state[container].food = -1
		_reject(restored, invalid, "v3 malformed original count " + container)
	var invalid: Dictionary = legacy.duplicate(true)
	invalid.state.health = "65"
	_reject(restored, invalid, "v3 malformed old scalar")
	invalid = legacy.duplicate(true)
	invalid.state["foreign"] = 0
	_reject(restored, invalid, "v3 unknown state field")
	invalid = legacy.duplicate(true)
	invalid["foreign"] = 0
	_reject(restored, invalid, "v3 unknown envelope field")
	invalid = legacy.duplicate(true)
	invalid.state.inventory.food = 13
	_reject(restored, invalid, "v3 original capacity overflow")
	var root_path: String = ProjectSettings.globalize_path("res://").replace("\\", "/")
	if not root_path.contains("/.regression/state/"):
		check(false, "physical map file checks require an isolated runner project")
		return
	var path: String = "res://physical_map_fixture_%d.json" % Time.get_ticks_usec()
	check(s.save_to(path) == OK and restored.load_from(path) == OK and restored.to_dict() == current, "actual v5 file save parse and readback preserves physical map inventory")
	var old_text: String = JSON.stringify(legacy, "", true, true)
	var file: FileAccess = FileAccess.open(path + ".v3", FileAccess.WRITE)
	if file == null:
		check(false, "create isolated v3 physical map migration fixture")
		return
	file.store_string(old_text)
	file.close()
	check(restored.load_from(path + ".v3") == OK and restored.to_dict() == expected and FileAccess.get_file_as_string(path + ".v3") == old_text, "actual v3 file migrates while original bytes remain unchanged")
	check(DirAccess.remove_absolute(path) == OK and DirAccess.remove_absolute(path + ".v3") == OK, "remove only isolated physical map persistence fixtures")

func _test_attainable_materials(script: GDScript) -> void:
	var layout: Variant = load("res://codigo/mundo/world_layout.gd").new()
	# Captured from the untouched generator before physical materials existed.
	var legacy_hashes: Dictionary = {1: "d051c2f8fbe4280a19863cd6d66d64e82db860182a2cde3330f077a2d1c8df26", 7: "2ef75b50de3be82cfe635f4d8df1c150174c2a02479e048f9987b4379046adf3", 17321: "a6c31d0bc519319f3732ad5717bfcc8251a6fdf8324ae52afb4e9dedd6151581"}
	var tool_types: Dictionary = {}
	for seed_id: int in legacy_hashes:
		layout.generate(seed_id, 1) # Historical golden hashes describe generation v1.
		var stripped: Dictionary = layout.to_dict()
		for container: Dictionary in stripped.containers.values():
			for kind: String in ["paper", "pencil", "pen", "map"]:
				container.contents.erase(kind)
		check(var_to_str(stripped).sha256_text() == legacy_hashes[seed_id], "legacy geometry other loot and generation RNG sequence stay byte identical seed " + str(seed_id))
		layout.generate(seed_id) # Attainability below exercises new campaigns too.
		var serialized: Dictionary = layout.to_dict()
		for district: String in ["residential", "commercial"]:
			var candidate: Dictionary = {}
			for container: Dictionary in layout.containers.values():
				if container.district != district or container.kind not in ["pantry", "toolbox"]:
					continue
				if int(container.contents.get("paper", 0)) > 0 and int(container.contents.get("pencil", 0)) + int(container.contents.get("pen", 0)) > 0 and container.position.y == 0.0:
					candidate = container
					break
			check(not candidate.is_empty(), "real ground floor supply container guarantees paper and writing tool " + district + " seed " + str(seed_id))
			if candidate.is_empty():
				continue
			var destination: Vector2 = Vector2(candidate.position.x, candidate.position.z)
			var reachable: bool = layout.passable(destination)
			for start: Vector3 in layout.returns:
				reachable = reachable and layout.route_exists(Vector2(start.x, start.z), destination)
			check(reachable, "all starting returns can reach map recipe through existing roads and doors " + district + " seed " + str(seed_id))
			check(serialized.containers[candidate.id].contents == candidate.contents and not candidate.contents.has("map"), "layout serialization records attainable materials without granting finished map " + district + " seed " + str(seed_id))
			for cycle: int in [0, 1, 5]:
				var contents: Dictionary = layout.refill_contents(candidate.id, cycle)
				var writer: String = "pencil" if int(contents.get("pencil", 0)) > 0 else "pen"
				tool_types[writer] = true
				var survivor: Variant = script.new()
				var materialized: bool = not survivor.has_map() and int(contents.get("paper", 0)) > 0 and int(contents.get(writer, 0)) > 0
				if materialized:
					materialized = survivor.add_item("paper", 1) == 1 and survivor.add_item(writer, 1) == 1
				check(materialized and survivor.craft_map() and survivor.has_map() and survivor.inventory.paper == 0 and survivor.inventory[writer] == 0 and survivor.bag_count() <= survivor.capacity, "obtain real cycle loot then consume recipe and carry map " + district + " seed " + str(seed_id) + " cycle " + str(cycle))
				check(contents == layout.refill_contents(candidate.id, cycle), "material refill remains deterministic " + district + " seed " + str(seed_id) + " cycle " + str(cycle))
	check(tool_types.has("pencil") and tool_types.has("pen"), "both alternative writing tools are obtainable in world supply loot")
