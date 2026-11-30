extends SceneTree
## Recipe costs below are test fixtures only, not approved gameplay balancing.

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
	create_timer(30.0).timeout.connect(func(): check(false, "bed inventory watchdog"); _finish())
	var script: GDScript = load("res://codigo/sistema/full_session.gd")
	var s: Variant = script.new()
	var supported: bool = s.KINDS.has("bed") and s.inventory.get("bed") == 0 and s.stash.get("bed") == 0
	check(supported, "bed is an ordinary inventory and stash kind with no free initial bed")
	if not supported:
		_finish()
		return
	_test_inventory(script)
	var crafting: bool = s.has_method("can_craft_bed") and s.has_method("craft_bed")
	check(crafting, "bed crafting accepts an explicit external recipe and has a pure preview API")
	if crafting:
		_test_crafting(script)
	_test_persistence(script)
	_finish()

func _test_inventory(script: GDScript) -> void:
	var s: Variant = script.new()
	check(s.bag_count() == 9 and s.stash_count() == 0 and not s.shelter_built, "bed support preserves initial provisions and unbuilt shelter")
	check(s.add_item("bed", 4) == 3 and s.bag_count() == 12 and s.add_item("bed") == 0, "each bed occupies one of twelve bag slots with partial pickup")
	var before: Dictionary = s.to_dict()
	check(s.confirm_deposit({"bed": 3}).accepted.is_empty() and s.to_dict() == before, "bed cannot be deposited before shelter construction")
	s.shelter_built = true
	s.in_shelter = true
	s.stash.ammo = 23
	var review: Dictionary = s.preview_deposit({"bed": 3})
	check(review.accepted == {"bed": 1} and review.excess == {"bed": 2} and s.inventory.bed == 3, "bed preview uses actual combined storage capacity without spending")
	check(s.confirm_deposit({"bed": 3}) == review and s.inventory.bed == 2 and s.stash.bed == 1 and s.stash_count() == 24, "bed deposit moves accepted physical units only")
	check(s.withdraw_item("bed") == 1 and s.inventory.bed == 3 and s.stash.bed == 0 and s.bag_count() == 12, "bed withdrawal uses carried capacity and real stash counts")
	check(not s.consume("bed") and s.inventory.bed == 3, "bed is not a provision consumable")
	var fresh: Variant = script.new()
	check(fresh.inventory.bed == 0 and fresh.stash.bed == 0 and fresh.bag_count() == 9, "new survivor resets carried and stored beds")

func _reject_recipe(s: Variant, recipe: Dictionary, label: String) -> void:
	var before: String = var_to_str(s.to_dict())
	check(not s.can_craft_bed(recipe) and not s.craft_bed(recipe) and var_to_str(s.to_dict()) == before, "atomic bed recipe rejection " + label)

func _test_crafting(script: GDScript) -> void:
	var s: Variant = script.new()
	# Fixture only: the real recipe is intentionally left to external configuration.
	var fixture: Dictionary = {"scrap": 2}
	_reject_recipe(s, {}, "empty configuration remains pending and never free")
	_reject_recipe(s, fixture, "missing carried ingredients")
	s.shelter_built = true
	s.in_shelter = true
	s.stash.scrap = 2
	_reject_recipe(s, fixture, "stored ingredients are not carried materials")
	s.in_shelter = false
	check(s.add_item("scrap", 3) == 3 and s.bag_count() == 12, "prepare full carried bag using fixture materials")
	var before: Dictionary = s.to_dict()
	check(s.can_craft_bed(fixture) and s.to_dict() == before, "full bag craft preview accounts for net freed slots and stays pure")
	var carried_alias: Dictionary = s.inventory
	check(s.craft_bed(fixture) and s.inventory.scrap == 1 and s.inventory.bed == 1 and s.bag_count() == 11, "explicit fixture craft consumes exactly two carried scrap and produces one bed")
	check(carried_alias == s.inventory and carried_alias.bed == 1 and s.stash.scrap == 2 and fixture == {"scrap": 2}, "craft preserves shared inventory identity without touching stash or caller recipe")
	check(s.minute == before.state.minute and s.stamina == before.state.stamina and s.elapsed_minutes == before.state.elapsed_minutes and not s.in_shelter, "bed craft does not invent shelter time or stamina costs")
	_reject_recipe(s, fixture, "repeat cannot duplicate output after materials run out")
	s.inventory.scrap = 2
	var invalid_recipes: Array[Dictionary] = [{}, {"scrap": 0}, {"scrap": -1}, {"scrap": 0.5}, {"scrap": NAN}, {"scrap": INF}, {"scrap": true}, {"scrap": "2"}, {"scrap": null}, {"scrap": []}, {"scrap": {}}, {"scrap": 9007199254740992}, {"unknown": 1}, {"bed": 1}, {1: 1}, {"scrap": 1, "unknown": 1}, {"scrap": 1, "bed": 1}, {"scrap": 1, "food": 3}, {"scrap": 1, "water": 0}]
	for index: int in range(invalid_recipes.size()):
		_reject_recipe(s, invalid_recipes[index], "invalid or unaffordable entry %d" % index)
	for state: String in ["downed", "permadead", "overfull", "nan_health"]:
		var blocked: Variant = script.new()
		blocked.inventory.scrap = 2
		if state == "downed":
			blocked.health = 0.0
		elif state == "permadead":
			blocked.permadead = true
		elif state == "nan_health":
			blocked.health = NAN
		else:
			blocked.inventory.ammo = 7
		_reject_recipe(blocked, fixture, state)
	var exact: Variant = script.new()
	exact.inventory.scrap = 1
	exact.inventory.ammo = 6
	check(exact.bag_count() == 12 and exact.craft_bed({"scrap": 1}) and exact.bag_count() == 12 and exact.inventory.bed == 1, "one-input recipe may replace one unit in a full bag without overflow")
	var mixed: Variant = script.new()
	mixed.inventory.scrap = 1
	check(mixed.craft_bed({"scrap": 1.0, "water": 1}) and mixed.inventory.scrap == 0 and mixed.inventory.water == 1 and mixed.inventory.bed == 1, "valid multi-material recipe and integral JSON number spend every input exactly once")
	var fresh: Variant = script.new()
	check(fresh.inventory.bed == 0 and not fresh.can_craft_bed({}) and not fresh.craft_bed({}), "restart still has no bed or implicit default recipe")

func _historical(current: Dictionary, version: int) -> Dictionary:
	var old: Dictionary = current.duplicate(true)
	old.version = version
	for container: String in ["inventory", "stash"]:
		old.state[container].erase("bed")
		if version == 3:
			for kind: String in ["paper", "pencil", "pen", "map"]:
				old.state[container].erase(kind)
	if version == 3:
		old.state.erase("exploration_rewards")
	return old

func _reject_document(s: Variant, document: Dictionary, label: String) -> void:
	var before: Dictionary = s.to_dict()
	check(s.apply_dict(document) == ERR_INVALID_DATA and s.to_dict() == before, "atomic bed schema rejection " + label)

func _test_persistence(script: GDScript) -> void:
	var s: Variant = script.new()
	s.inventory.bed = 1
	s.inventory.map = 1
	s.inventory.scrap = 1
	s.shelter_built = true
	s.in_shelter = true
	s.stash.bed = 2
	s.stash.food = 2
	s.stash.map = 1
	s.stash.manual_survival = 1
	s.health = 61.125
	s.stamina = 9.25
	s.elapsed_minutes = 78.125
	s.xp = 17
	s.exploration_rewards = {"cell:2,3": true, "poi:hospital": true}
	var current: Dictionary = s.to_dict()
	check(current.model == "full_session" and current.version == 5, "bed inventory publishes strict full_session version five")
	var restored: Variant = script.new()
	check(restored.apply_dict(current) == OK and restored.to_dict() == current, "v5 roundtrip preserves beds and every existing state field")
	var json: JSON = JSON.new()
	check(json.parse(JSON.stringify(current, "", true, true)) == OK and restored.apply_dict(json.data) == OK and restored.to_dict() == current and typeof(restored.inventory.bed) == TYPE_INT and typeof(restored.stash.bed) == TYPE_INT, "v5 real JSON integral counts normalize without losing beds or prior state")
	var detached: Dictionary = s.to_dict()
	check(restored.apply_dict(detached) == OK, "bed deserializer accepts detached fixture before alias check")
	detached.state.inventory.bed = 0
	detached.state.stash.bed = 0
	check(s.inventory.bed == 1 and restored.inventory.bed == 1 and s.stash.bed == 2 and restored.stash.bed == 2, "bed serializer and deserializer do not alias caller dictionaries")
	for version: Variant in [0, 1, 2, 3.5, 4.5, 6, "5", true, NAN, INF]:
		var bad: Dictionary = current.duplicate(true)
		bad.version = version
		_reject_document(restored, bad, "unsupported version " + str(version))
	for container: String in ["inventory", "stash"]:
		var bad: Dictionary = current.duplicate(true)
		bad.state[container].erase("bed")
		_reject_document(restored, bad, "v5 missing required bed " + container)
		for value: Variant in [-1, 0.5, true, "1", NAN, INF, null]:
			bad = current.duplicate(true)
			bad.state[container].bed = value
			_reject_document(restored, bad, "v5 invalid bed " + container + "=" + str(value))
		bad = current.duplicate(true)
		bad.state[container].bed = 25
		_reject_document(restored, bad, "v5 combined capacity " + container)
		bad = current.duplicate(true)
		bad.state[container]["foreign"] = 0
		_reject_document(restored, bad, "v5 unknown count " + container)
	for version: int in [4, 3]:
		var old: Dictionary = _historical(current, version)
		var original: Dictionary = old.duplicate(true)
		var expected: Dictionary = current.duplicate(true)
		for container: String in ["inventory", "stash"]:
			expected.state[container].bed = 0
			if version == 3:
				for kind: String in ["paper", "pencil", "pen", "map"]:
					expected.state[container][kind] = 0
		if version == 3:
			expected.state.exploration_rewards = {}
		check(restored.apply_dict(old) == OK and restored.to_dict() == expected and old == original, "strict v%d migration preserves old fields and adds only absent zero counts on detached data" % version)
		restored.inventory.bed = 1
		check(restored.apply_dict(old) == OK and restored.to_dict() == expected, "repeated v%d deserialization replaces rather than accumulates beds or old counts" % version)
		check(json.parse(JSON.stringify(old, "", true, true)) == OK and restored.apply_dict(json.data) == OK and restored.to_dict() == expected, "v%d actual JSON migration accepts integral float version and old counts" % version)
		for container: String in ["inventory", "stash"]:
			for forbidden: String in (["bed", "foreign"] if version == 4 else ["bed", "paper", "pencil", "pen", "map", "foreign"]):
				var bad: Dictionary = old.duplicate(true)
				bad.state[container][forbidden] = 0
				_reject_document(restored, bad, "v%d nonhistorical count %s.%s" % [version, container, forbidden])
			for kind: String in old.state[container]:
				var bad: Dictionary = old.duplicate(true)
				bad.state[container].erase(kind)
				_reject_document(restored, bad, "v%d missing original %s.%s" % [version, container, kind])
				bad = old.duplicate(true)
				bad.state[container].erase(kind)
				bad.state[container]["foreign"] = 0
				_reject_document(restored, bad, "v%d same-size foreign replacement %s.%s" % [version, container, kind])
				bad = old.duplicate(true)
				bad.state[container][kind] = -1
				_reject_document(restored, bad, "v%d invalid original %s.%s" % [version, container, kind])
			for value: Variant in [[], null, "counts"]:
				var bad: Dictionary = old.duplicate(true)
				bad.state[container] = value
				_reject_document(restored, bad, "v%d malformed container %s=%s" % [version, container, str(value)])
			var bad: Dictionary = old.duplicate(true)
			bad.state[container].food = 97
			_reject_document(restored, bad, "v%d original combined capacity %s" % [version, container])
		for invalid_field: String in ["health", "foreign", "exploration_rewards"]:
			var bad: Dictionary = old.duplicate(true)
			bad.state[invalid_field] = "malformed"
			_reject_document(restored, bad, "v%d invalid historical field %s" % [version, invalid_field])
		var bad: Dictionary = old.duplicate(true)
		bad["foreign"] = 0
		_reject_document(restored, bad, "v%d extra envelope field" % version)
		bad = old.duplicate(true)
		bad.state.erase("health")
		_reject_document(restored, bad, "v%d missing old scalar" % version)
		bad = old.duplicate(true)
		bad.state = []
		_reject_document(restored, bad, "v%d malformed state" % version)
	_test_legacy(script)
	_test_files(script, current)

func _test_legacy(script: GDScript) -> void:
	for legacy_name: String in ["survival_session", "campaign_session"]:
		var legacy: Variant = load("res://codigo/sistema/" + legacy_name + ".gd").new()
		legacy.stash.food = 2
		legacy.stash.scrap = 3
		var document: Dictionary = legacy.to_dict()
		var original: Dictionary = document.duplicate(true)
		var restored: Variant = script.new()
		check(restored.apply_dict(document) == OK and document == original and restored.inventory.bed == 0 and restored.stash.bed == 0 and restored.stash.food == 2 and restored.stash.scrap == 3, legacy_name + " migration preserves historical stock without manufacturing beds")
		var json: JSON = JSON.new()
		check(json.parse(JSON.stringify(document, "", true, true)) == OK and restored.apply_dict(json.data) == OK and restored.inventory.bed == 0 and restored.stash.bed == 0, legacy_name + " actual JSON migration grants no bed")

func _test_files(script: GDScript, current: Dictionary) -> void:
	var root_path: String = ProjectSettings.globalize_path("res://").replace("\\", "/")
	if not root_path.contains("/.regression/state/"):
		check(false, "bed file checks require isolated runner project")
		return
	var s: Variant = script.new()
	var restored: Variant = script.new()
	var path: String = "res://bed_inventory_fixture_%d.json" % Time.get_ticks_usec()
	check(s.apply_dict(current) == OK and s.save_to(path) == OK and restored.load_from(path) == OK and restored.to_dict() == current, "v5 real isolated file save parse and readback preserves carried and stored beds")
	for version: int in [4, 3]:
		var document: Dictionary = _historical(current, version)
		var text: String = JSON.stringify(document, "", true, true)
		var file: FileAccess = FileAccess.open(path, FileAccess.WRITE)
		if file == null:
			check(false, "create isolated v%d bed migration fixture" % version)
			return
		file.store_string(text)
		file.close()
		check(restored.load_from(path) == OK and restored.inventory.bed == 0 and restored.stash.bed == 0 and FileAccess.get_file_as_string(path) == text, "v%d file migration adds no bed and never rewrites source bytes" % version)
	check(DirAccess.remove_absolute(path) == OK, "remove only the owned isolated bed persistence fixture")
