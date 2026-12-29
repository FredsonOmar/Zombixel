extends SceneTree
## Focused guard for the data-only extraction and the unchanged public aliases.

var passed: Array[String] = []
var failed: Array[String] = []

const SESSAO_PATH := "res://dados/itens/conteudo_sessao.gd"
const MUNDO_PATH := "res://dados/mundo/conteudo_mundo.gd"
const SESSAO_NAMES: Array[String] = ["KINDS", "MAX_JSON_INTEGER", "STORAGE_CAPACITIES", "STORAGE_COSTS", "SKILLS", "SPECIALS", "GAME_MINUTES_PER_SECOND", "INFECTION_PER_MINUTE", "IMMUNITY_DURATION", "RADIO_DRAIN_PER_SECOND", "SAVE_MODEL", "SAVE_VERSION", "V4_KINDS", "STATE_FIELDS", "LEGACY_COMBAT_IDS"]
const MUNDO_NAMES: Array[String] = ["SIZE", "CHUNK", "FLOOR_HEIGHT", "GENERATION_VERSION", "CATALOG", "FOOTPRINTS"]
const EXPECTED_KINDS: Array[String] = ["food", "water", "medicine", "scrap", "ammo", "cure", "manual_combat", "manual_stealth", "manual_survival", "manual_workshop", "radio", "paper", "pencil", "pen", "map", "bed"]
const EXPECTED_V4_KINDS: Array[String] = ["food", "water", "medicine", "scrap", "ammo", "cure", "manual_combat", "manual_stealth", "manual_survival", "manual_workshop", "radio", "paper", "pencil", "pen", "map"]
const EXPECTED_STATE_FIELDS: Array[String] = ["inventory", "stash", "capacity", "health", "hunger", "thirst", "stamina", "minute", "elapsed_minutes", "infection", "immunity_minutes", "permadead", "xp", "exploration_rewards", "skills", "in_shelter", "shelter_built", "storage_level", "weapons", "radio_on", "radio_charge", "next_weapon_id", "survival_seconds"]
const EXPECTED_FOOTPRINTS: Dictionary = {
	"house": [Vector2(14, 12), Vector2(16, 20), Vector2(20, 14), Vector2(22, 18), Vector2(26, 16), Vector2(28, 22)],
	"shop": [Vector2(16, 14), Vector2(18, 24), Vector2(24, 16), Vector2(26, 22), Vector2(30, 20), Vector2(34, 28)],
	"workshop": [Vector2(20, 16), Vector2(24, 30), Vector2(30, 20), Vector2(34, 26), Vector2(40, 24), Vector2(42, 34)],
	"clinic": [Vector2(18, 16), Vector2(20, 24), Vector2(24, 18), Vector2(26, 22), Vector2(28, 20), Vector2(30, 26)]
}

func _initialize() -> void:
	call_deferred("_run")

func check(value: bool, label: String) -> void:
	print(("PASS " if value else "FAIL ") + label)
	(passed if value else failed).append(label)

func _finish() -> void:
	print("RESULT " + JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _run() -> void:
	create_timer(30.0).timeout.connect(func(): check(false, "watchdog"); _finish())
	for path: String in [SESSAO_PATH, MUNDO_PATH, "res://codigo/sistema/full_session.gd", "res://codigo/mundo/world_layout.gd"]:
		check(ResourceLoader.exists(path), "resource exists " + path)
	var sessao: GDScript = load(SESSAO_PATH)
	var mundo: GDScript = load(MUNDO_PATH)
	var full_script: GDScript = load("res://codigo/sistema/full_session.gd")
	var layout_script: GDScript = load("res://codigo/mundo/world_layout.gd")
	if sessao == null or mundo == null or full_script == null or layout_script == null:
		_finish()
		return
	var session_data_names: Array[String] = SESSAO_NAMES.duplicate()
	session_data_names.append("CONSTRUCTION_COSTS")
	_check_data_only(sessao, session_data_names)
	check(sessao.get_script_constant_map().get("CONSTRUCTION_COSTS") == {"bed": {"scrap": 2}, "barricade": {"scrap": 1}, "repair": {"scrap": 1}}, "construction costs require two scrap for a bed and one for a barricade or repair")
	_check_data_only(mundo, MUNDO_NAMES)
	var full: Variant = full_script.new()
	var layout: Variant = layout_script.new()
	_check_aliases(sessao, full_script, full, SESSAO_NAMES)
	_check_aliases(mundo, layout_script, layout, MUNDO_NAMES)
	_check_survivor(sessao, full)
	_check_world(mundo, layout)
	_finish()

func _check_data_only(script: GDScript, names: Array[String]) -> void:
	var constants: Dictionary = script.get_script_constant_map()
	var source: String = FileAccess.get_file_as_string(script.resource_path)
	var data_only: bool = script.get_instance_base_type() == "RefCounted"
	for line: String in source.split("\n"):
		var stripped: String = line.strip_edges()
		data_only = data_only and not stripped.begins_with("func ") and not stripped.begins_with("static func ") and not stripped.begins_with("var ") and not stripped.begins_with("signal ") and not stripped.begins_with("class ")
	check(data_only and source.begins_with("extends RefCounted"), script.resource_path + " is behavior-free RefCounted data")
	var complete: bool = constants.size() == names.size()
	for name: String in names:
		complete = complete and constants.has(name)
	check(complete, script.resource_path + " preserves the complete public constant API")

func _check_aliases(data: GDScript, owner: GDScript, instance: Variant, names: Array[String]) -> void:
	var same: bool = true
	var accessible: bool = true
	for name: String in names:
		same = same and data.get_script_constant_map()[name] == owner.get_script_constant_map()[name]
		accessible = accessible and instance.get(name) == data.get_script_constant_map()[name]
	check(same and accessible, owner.resource_path + " preserves static and instance constants " + str(names))

func _check_survivor(data: GDScript, full: Variant) -> void:
	var skills_order: Array[String] = ["combat_counter", "combat_push", "combat_wear", "combat_heavy", "combat_still", "combat_move", "combat_recover", "combat_special", "stealth_1", "stealth_2", "stealth_special", "survival_1", "survival_2", "survival_effort", "survival_recovery", "survival_special", "workshop_1", "workshop_2", "workshop_special"]
	check(data.KINDS == EXPECTED_KINDS and data.V4_KINDS == EXPECTED_V4_KINDS and data.STATE_FIELDS == EXPECTED_STATE_FIELDS, "item order, historical whitelist and save field order are unchanged")
	check(data.STORAGE_CAPACITIES == [24, 40, 64, 96] and data.STORAGE_COSTS == [8, 16, 24], "storage values and integer element types are unchanged")
	check(data.SKILLS.keys() == skills_order and data.SKILLS.size() == 19, "all nineteen skills retain declaration order")
	check(data.SPECIALS == {"manual_combat": "combat_special", "manual_stealth": "stealth_special", "manual_survival": "survival_special", "manual_workshop": "workshop_special"} and data.LEGACY_COMBAT_IDS == {"combat_1": "combat_counter", "combat_2": "combat_push"}, "manual and legacy mappings are unchanged")
	check(data.MAX_JSON_INTEGER == 9007199254740991.0 and data.GAME_MINUTES_PER_SECOND == 1.5 and data.INFECTION_PER_MINUTE == 0.1 and data.IMMUNITY_DURATION == 4320.0 and data.RADIO_DRAIN_PER_SECOND == 0.2, "numeric tuning values are unchanged")
	check(data.SAVE_MODEL == "full_session" and data.SAVE_VERSION == 5 and full.to_dict().model == "full_session" and full.to_dict().version == 5 and full.to_dict().state.keys() == EXPECTED_STATE_FIELDS, "full_session v5 envelope is unchanged")
	check(full.bag_count() == 9 and full.inventory.food == 2 and full.inventory.water == 2 and full.inventory.medicine == 1 and full.inventory.ammo == 4, "initial survivor behavior is unchanged")
	check(full.apply_dict(full.to_dict()) == OK, "current survivor document still roundtrips")
	var v4: Dictionary = full.to_dict()
	v4.version = 4
	for container: String in ["inventory", "stash"]:
		v4.state[container].erase("bed")
	check(full.apply_dict(v4) == OK and full.to_dict().version == 5 and full.inventory.bed == 0, "historical v4 migration still adds only a zero bed count")

func _check_world(data: GDScript, layout: Variant) -> void:
	check(data.SIZE == 8192.0 and data.CHUNK == 128.0 and data.FLOOR_HEIGHT == 3.2, "world dimensions are unchanged")
	check(data.FOOTPRINTS == EXPECTED_FOOTPRINTS, "authored metre footprints and order are unchanged")
	check(data.CATALOG.keys() == ["house", "shop", "workshop", "clinic", "hospital"] and data.CATALOG.house == {"size": Vector2(22, 20), "floors": 1, "title": "Casa com quintal", "rooms": [["living", Rect2(-9, 0, 18, 8)], ["kitchen", Rect2(-9, -8, 8, 7)], ["bedroom", Rect2(1, -8, 8, 7)]]}, "catalog order and authored house plan are unchanged")
	check(data.CATALOG.hospital == {"size": Vector2(48, 48), "floors": 3, "title": "Hospital Santa Luz", "rooms": [["west_ward", Rect2(-18, -19, 13, 14)], ["east_ward", Rect2(5, -19, 15, 14)], ["west_medical", Rect2(-18, 5, 13, 14)], ["east_lab", Rect2(5, 5, 15, 14)], ["hall", Rect2(-4, -21, 8, 42)]]}, "authored hospital rooms and floors are unchanged")
	check(layout.bounds == Rect2(-4096, -4096, 8192, 8192) and layout.generation_version == data.GENERATION_VERSION, "world constructor uses the current generation with the same bounds")
	var golden: Dictionary = {1: "d051c2f8fbe4280a19863cd6d66d64e82db860182a2cde3330f077a2d1c8df26", 7: "2ef75b50de3be82cfe635f4d8df1c150174c2a02479e048f9987b4379046adf3", 17321: "a6c31d0bc519319f3732ad5717bfcc8251a6fdf8324ae52afb4e9dedd6151581"}
	for seed_id: int in golden:
		layout.generate(seed_id, 1)
		var stripped: Dictionary = layout.to_dict()
		for container: Dictionary in stripped.containers.values():
			for kind: String in ["paper", "pencil", "pen", "map"]:
				container.contents.erase(kind)
		check(var_to_str(stripped).sha256_text() == golden[seed_id], "historical generation v1 remains byte-identical seed " + str(seed_id))
	layout.generate(17321)
	var twin: Variant = layout.get_script().new()
	twin.generate(17321)
	check(var_to_str(layout.to_dict()) == var_to_str(twin.to_dict()), "same seed still replays complete world data")
