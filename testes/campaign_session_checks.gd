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
	if not FileAccess.file_exists("res://codigo/sistema/campaign_session.gd"):
		check(false, "campaign model extends survival with five new loot kinds")
		_finish()
		return
	var script = load("res://codigo/sistema/campaign_session.gd")
	_test_loot(script)
	_test_progression(script)
	_test_infection(script)
	_test_persistence(script)
	_finish()

func _test_loot(script) -> void:
	var s = script.new()
	var extra := ["cure", "manual_combat", "manual_stealth", "manual_survival", "manual_workshop"]
	for kind in extra:
		check(s.inventory.get(kind) == 0 and s.stash.get(kind) == 0, "zero extra loot default " + kind)
	s.begin_outing()
	for kind in extra:
		check(s.collect("loot-" + kind, kind), "collect extended kind " + kind)
	check(s.bag_count() == 5 and not s.collect("loot-cure", "cure"), "extended bag counts and rejects stable-id duplication")
	for i in range(3):
		s.collect("ammo-%d" % i, "ammo")
	check(s.bag_count() == 8 and not s.collect("full", "manual_combat") and not s.collected.has("full"), "all loot shares eight slots without reserving rejected id")
	check(not s.collect("", "cure") and not s.collect("unknown", "stone"), "invalid extended pickups rejected")
	s.return_home()
	check(s.bag_count() == 0 and s.stash.cure == 1 and s.stash.manual_workshop == 1 and s.stash.ammo == 9, "home deposits all loot kinds")
	s.begin_outing()
	s.collect("lost-manual", "manual_combat")
	s.collect("lost-cure", "cure")
	s.health = 0.0
	s.die()
	check(s.in_shelter and s.health == 30.0 and s.bag_count() == 0 and s.stash.manual_combat == 1, "ordinary death loses extended bag but preserves stash at health thirty")
	check(not s.collect("lost-manual", "manual_combat"), "ordinary death preserves pickup history")

func _test_progression(script) -> void:
	var s = script.new()
	for method in ["award_xp", "buy_skill", "has_skill", "study_manual"]:
		if not s.has_method(method):
			check(false, "campaign progression provides " + method)
			return
	check(s.xp == 0 and s.skills.is_empty(), "progression defaults untrained with zero XP")
	s.award_xp("bad", 100)
	s.award_xp("explore", -2)
	s.award_xp("discovery", 0)
	check(s.xp == 0, "invalid XP sources and amounts ignored")
	s.award_xp("combat", 50)
	s.award_xp("explore", 2)
	s.award_xp("discovery", 3)
	s.award_xp("survival", 1)
	check(s.xp == 7, "XP accepts event sources and caps combat at one per call")
	check(not s.buy_skill("combat_1") and not s.buy_skill("unknown"), "purchase rejects insufficient XP and unknown skills")
	s.award_xp("explore", 100)
	s.begin_outing()
	for tree in ["combat", "stealth", "survival", "workshop"]:
		check(not s.buy_skill(tree + "_2"), "second skill requires first " + tree)
		check(s.buy_skill(tree + "_1") and s.buy_skill(tree + "_2"), "buy both common skills outside with no tree exclusions " + tree)
		check(s.has_skill(tree + "_1") and not s.buy_skill(tree + "_1"), "owned common skill cannot be bought twice " + tree)
	check(s.xp == 19 and s.skills.size() == 8, "all eight common skills charge costs eight and fourteen")
	check(is_equal_approx(s.reload_duration(), 2.2 * 0.85), "workshop second skill reduces normal reload duration")
	s.return_home()
	s.stash.scrap = 4
	s.upgrade_handling()
	check(is_equal_approx(s.reload_duration(), 1.5 * 0.85), "workshop reload stacks with legacy handling")
	var manuals = script.new()
	check(not manuals.study_manual("manual_combat") and not manuals.study_manual("unknown") and not manuals.buy_skill("combat_special"), "special cannot be bought or studied without a manual")
	for tree in ["combat", "stealth", "survival", "workshop"]:
		var kind: String = "manual_" + tree
		manuals.begin_outing()
		manuals.collect("study-" + tree, kind)
		check(not manuals.study_manual(kind) and manuals.inventory[kind] == 1, "manual study requires shelter " + tree)
		manuals.return_home()
		check(manuals.study_manual(kind) and manuals.has_skill(tree + "_special") and manuals.stash[kind] == 0 and manuals.xp == 0, "manual independently unlocks special without XP or prerequisites " + tree)
		manuals.stash[kind] = 1
		check(not manuals.study_manual(kind) and manuals.stash[kind] == 1, "owned special does not waste another manual " + tree)
	manuals.firearm_durability = 20.0
	manuals.stash.scrap = 1
	check(manuals.repair_weapon("firearm") and manuals.stash.scrap == 0 and manuals.firearm_durability == 100.0, "workshop special repairs with one scrap")
	check(not manuals.repair_weapon("firearm") and not manuals.repair_weapon("unknown"), "special repair still rejects full or invalid weapon")
	s.health = 50.0
	s.hunger = 100.0
	s.thirst = 100.0
	s.begin_outing()
	s.tick(10.0)
	check(is_equal_approx(s.hunger, 99.2) and is_equal_approx(s.thirst, 98.72) and is_equal_approx(s.health, 54.0), "survival skills reduce needs and add natural healing")
	var timer = script.new()
	timer.tick(100.0)
	timer.resting = true
	timer.tick(100.0)
	check(timer.xp == 0 and timer.survival_seconds == 0.0, "shelter idle and rest grant no survival XP")
	timer.begin_outing()
	timer.tick(29.75)
	check(timer.xp == 0, "survival XP waits for full thirty outing seconds")
	timer.tick(0.5)
	check(timer.xp == 1 and is_equal_approx(timer.survival_seconds, 0.25), "survival XP preserves fractional remainder")
	timer.return_home()
	timer.tick(80.0)
	timer.begin_outing()
	timer.tick(59.75)
	check(timer.xp == 3 and is_zero_approx(timer.survival_seconds), "survival XP accumulates outing time across returns")
	timer.skills["stealth_1"] = true
	timer.collect("lost-study", "manual_stealth")
	timer.die()
	check(timer.xp == 3 and timer.has_skill("stealth_1") and timer.inventory.manual_stealth == 0, "ordinary death preserves XP and skills but loses unstudied manual")

func _test_infection(script) -> void:
	var s = script.new()
	if not s.has_method("try_infect"):
		check(false, "campaign exposes special-bite infection roll")
		return
	check(s.infection == 0.0 and s.immunity_minutes == 0.0 and not s.permadead and s.elapsed_minutes == 0.0, "infection and absolute time start clean")
	s.tick(10.0)
	check(s.elapsed_minutes == 0.0 and s.minute == 960.0, "clean unprotected idle shelter clock stays frozen")
	check(not s.try_infect(0.35) and not s.try_infect(0.99) and not s.try_infect(NAN), "infection roll rejects threshold and invalid values")
	check(s.try_infect(0.3499) and s.infection == 1.0 and s.in_shelter, "successful special bite infects immediately without model area restriction")
	check(not s.try_infect(0.0) and s.infection == 1.0, "repeat bite does not reset existing infection")
	s.health = 60.0
	s.skills["survival_1"] = true
	s.skills["survival_2"] = true
	s.tick(0.5)
	check(is_equal_approx(s.infection, 1.0175) and is_equal_approx(s.health, 59.95) and s.minute == 960.75 and s.elapsed_minutes == 0.75, "fractional infection progresses and drains health in idle shelter")
	s.resting = true
	s.tick(10.0)
	check(is_equal_approx(s.health, 58.95) and is_equal_approx(s.infection, 1.3675), "infected rest suppresses healing while disease drains")
	s.begin_outing()
	s.tick(10.0)
	check(is_equal_approx(s.health, 57.95), "infected outing suppresses natural healing including skill bonus")
	s.stash.cure = 1
	check(not s.consume("cure") and s.stash.cure == 1, "outside cannot use shelter cure")
	s.collect("field-cure", "cure")
	var hp: float = s.health
	check(s.consume("cure") and s.inventory.cure == 0 and s.infection == 0.0 and s.immunity_minutes == 4320.0 and s.health == hp, "carried cure removes infection grants three-day immunity without healing")
	check(not s.try_infect(0.0), "cure immunity blocks bite infection")
	s.return_home()
	check(not s.consume("cure") and s.stash.cure == 1, "clean protagonist cannot waste stash cure")
	s.immunity_minutes = 1.0
	var before_time: float = s.elapsed_minutes
	s.tick(0.5)
	check(s.immunity_minutes == 0.25 and s.elapsed_minutes == before_time + 0.75 and s.health == hp, "immunity counts down while idle in shelter")
	s.tick(0.5)
	check(s.immunity_minutes == 0.0 and s.try_infect(0.0), "fractional immunity expiry allows next bite")
	check(s.consume("cure") and s.stash.cure == 0 and s.health == hp, "home consumes stash cure without healing")
	var before: Dictionary = {"minute": s.minute, "elapsed": s.elapsed_minutes, "immune": s.immunity_minutes, "health": s.health}
	for dt in [-1.0, 0.0, NAN, INF, -INF]:
		s.tick(dt)
	check(before == {"minute": s.minute, "elapsed": s.elapsed_minutes, "immune": s.immunity_minutes, "health": s.health}, "invalid deltas cannot mutate immunity or clocks")
	s.infection = 20.0
	s.skills["survival_special"] = true
	s.tick(10.0)
	check(is_equal_approx(s.infection, 20.28), "survival special slows only infection progression by twenty percent")
	var infection_before: float = s.infection
	var immune_before: float = s.immunity_minutes
	before_time = s.elapsed_minutes
	s.die()
	check(s.health == 30.0 and s.infection == infection_before and s.immunity_minutes == immune_before and s.elapsed_minutes == before_time and s.has_skill("survival_special"), "ordinary rescue preserves disease immunity skills and absolute time")
	var lethal = script.new()
	lethal.infection = 99.99
	lethal.tick(1.0)
	check(lethal.permadead and lethal.health == 0.0 and lethal.infection == 100.0, "full infection causes permanent protagonist death")
	lethal.xp = 100
	lethal.stash.manual_combat = 1
	lethal.stash.cure = 1
	lethal.firearm_durability = 10.0
	var death_minute: float = lethal.minute
	var death_time: float = lethal.elapsed_minutes
	lethal.tick(200.0)
	lethal.die()
	lethal.begin_outing()
	lethal.award_xp("discovery", 10)
	check(lethal.permadead and lethal.health == 0.0 and lethal.minute == death_minute and lethal.elapsed_minutes == death_time and lethal.expedition == 0 and lethal.xp == 100, "permanent death freezes model and cannot revive or replace protagonist")
	check(not lethal.buy_skill("combat_1") and not lethal.study_manual("manual_combat") and not lethal.consume("cure") and not lethal.collect("dead-loot", "food") and not lethal.repair_weapon("firearm") and not lethal.upgrade_handling(), "permanent death blocks resource and progression actions")
	var drained = script.new()
	drained.infection = 1.0
	drained.health = 0.01
	drained.resting = true
	drained.tick(0.5)
	check(drained.permadead and drained.health == 0.0 and drained.infection < 100.0, "infected health depletion is permanent even below full infection")
	var direct = script.new()
	direct.infection = 1.0
	direct.health = 0.0
	direct.die()
	check(not direct.permadead and direct.health == 30.0 and direct.in_shelter and direct.infection == 1.0, "ordinary combat death returns infected protagonist to shelter without curing the disease")
	var terminal = script.new()
	terminal.infection = 100.0
	terminal.die()
	check(terminal.permadead and terminal.health == 0.0, "terminal infection cannot be rescued before next tick")

const SAVE_PATH := "res://output/validation/campaign-owned-save.json"

func _same_json_state(actual: Variant, expected: Variant) -> bool:
	if actual is Dictionary and expected is Dictionary:
		if actual.size() != expected.size():
			return false
		for key in expected:
			if not actual.has(key) or not _same_json_state(actual[key], expected[key]):
				return false
		return true
	if typeof(actual) == TYPE_FLOAT and typeof(expected) == TYPE_FLOAT:
		return absf(actual - expected) < 0.0000000001
	return typeof(actual) == typeof(expected) and actual == expected

func _reject(s, document: Dictionary, label: String) -> void:
	var before: Dictionary = s.to_dict()
	check(s.apply_dict(document) == ERR_INVALID_DATA and s.to_dict() == before, "atomic rejection " + label)

func _test_persistence(script) -> void:
	var s = script.new()
	var document: Dictionary = s.to_dict()
	if document.get("model") != "campaign_session":
		check(false, "campaign checkpoint has version two envelope")
		return
	check(document.version == 2 and document.size() == 4 and document.base.model == "survival_session" and document.base.version == 1, "version two embeds legacy base envelope")
	var legacy_script = load("res://codigo/sistema/survival_session.gd")
	var legacy = legacy_script.new()
	legacy.begin_outing()
	legacy.collect("legacy-food", "food")
	legacy.health = 44.5
	legacy.tick(2.5)
	check(s.apply_dict(legacy.to_dict()) == OK and s.inventory.food == 1 and s.health == legacy.health and s.expedition == 1 and s.xp == 0 and s.infection == 0.0 and s.stash.manual_combat == 0, "legacy migration preserves all base state and defaults campaign state")
	s.award_xp("explore", 50)
	s.buy_skill("combat_1")
	s.collect("saved-manual", "manual_stealth")
	s.collect("saved-cure", "cure")
	s.infection = 12.5
	s.immunity_minutes = 1.25
	s.tick(0.25)
	document = s.to_dict()
	check(document.base.state.inventory.size() == 5 and document.base.state.stash.size() == 5 and document.campaign.inventory.size() == 5 and document.campaign.stash.size() == 5 and legacy.apply_dict(document.base) == OK, "base envelope filters extended counts and remains independently valid")
	var restored = script.new()
	check(restored.apply_dict(document) == OK and restored.to_dict() == document and typeof(restored.inventory.cure) == TYPE_INT and typeof(restored.xp) == TYPE_INT, "version two roundtrip restores all fields and integer counts")
	document.base.state.inventory.food = 0
	document.campaign.inventory.cure = 0
	document.campaign.skills.combat_1 = false
	check(s.inventory.food == 1 and restored.inventory.food == 1 and s.inventory.cure == 1 and restored.inventory.cure == 1 and restored.has_skill("combat_1"), "saved and applied nested documents never alias live state")
	for field in ["model", "version", "base", "campaign"]:
		document = s.to_dict()
		document.erase(field)
		_reject(restored, document, "missing envelope " + field)
	for field in s.to_dict().campaign:
		document = s.to_dict()
		document.campaign.erase(field)
		_reject(restored, document, "missing campaign " + field)
	for mutation in [["xp", -1], ["xp", 1.5], ["xp", true], ["infection", -0.1], ["infection", 100.1], ["infection", NAN], ["immunity_minutes", -1.0], ["immunity_minutes", INF], ["elapsed_minutes", -1.0], ["elapsed_minutes", "0"], ["survival_seconds", -0.1], ["survival_seconds", 30.0], ["permadead", 1], ["skills", []], ["skills", {"unknown": true}], ["skills", {"combat_1": 1}], ["skills", {"combat_2": true}], ["skills", {"combat_1": false, "combat_2": true}], ["inventory", {}], ["stash", []]]:
		document = s.to_dict()
		document.campaign[mutation[0]] = mutation[1]
		_reject(restored, document, "invalid %s %s" % [mutation[0], str(mutation[1])])
	for container in ["inventory", "stash"]:
		for value in [-1, 0.5, true, "1"]:
			document = s.to_dict()
			document.campaign[container].cure = value
			_reject(restored, document, "invalid extended count " + container + str(value))
		document = s.to_dict()
		document.campaign[container]["unknown"] = 0
		_reject(restored, document, "unknown extended kind " + container)
	document = s.to_dict()
	document.campaign.inventory.cure = 8
	_reject(restored, document, "combined base and extra bag overflow")
	document = s.to_dict()
	document.base.state.health = "bad"
	_reject(restored, document, "corrupt nested base")
	document = s.to_dict()
	document.campaign.permadead = true
	_reject(restored, document, "permadead with positive health")
	check(restored.apply_dict(legacy_script.new().to_dict()) == OK and restored.xp == 0 and restored.skills.is_empty() and restored.infection == 0.0 and restored.inventory.cure == 0 and restored.survival_seconds == 0.0, "legacy migration resets previously used campaign fields")
	if FileAccess.file_exists(SAVE_PATH) or FileAccess.file_exists(SAVE_PATH + ".tmp"):
		check(false, "campaign fixtures refuse pre-existing targets")
		return
	DirAccess.make_dir_recursive_absolute("res://output/validation")
	check(s.save_to(SAVE_PATH) == OK and not FileAccess.file_exists(SAVE_PATH + ".tmp"), "atomic campaign save writes and renames its own sidecar")
	var saved_text := FileAccess.get_file_as_string(SAVE_PATH)
	var load_error: Error = restored.load_from(SAVE_PATH)
	# Godot's decimal JSON parser can shift a binary float by one ULP.
	check(load_error == OK and _same_json_state(restored.to_dict(), s.to_dict()), "real JSON load restores complete campaign")
	var file := FileAccess.open(SAVE_PATH + ".tmp", FileAccess.WRITE)
	if file == null:
		check(false, "owned sidecar fixture opens")
		return
	file.store_string("owned sentinel")
	file.close()
	check(s.save_to(SAVE_PATH) == ERR_ALREADY_EXISTS and FileAccess.get_file_as_string(SAVE_PATH) == saved_text and FileAccess.get_file_as_string(SAVE_PATH + ".tmp") == "owned sentinel", "campaign save preserves pre-existing sidecar and target")
	DirAccess.remove_absolute(SAVE_PATH + ".tmp")
	s.xp = -1
	check(s.save_to(SAVE_PATH) == ERR_INVALID_DATA and FileAccess.get_file_as_string(SAVE_PATH) == saved_text, "invalid campaign cannot overwrite valid target")
	s.xp = 42
	file = FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	file.store_string("{")
	file.close()
	var before: Dictionary = restored.to_dict()
	check(restored.load_from(SAVE_PATH) != OK and restored.to_dict() == before, "malformed JSON load preserves live campaign")
	s.infection = 100.0
	s.health = 0.0
	s.permadead = true
	check(s.save_to(SAVE_PATH) == OK and restored.load_from(SAVE_PATH) == OK and restored.permadead and restored.health == 0.0 and restored.has_skill("combat_1"), "permanent protagonist death persists through application restart")
	restored.die()
	check(restored.permadead and restored.health == 0.0, "loaded permanent death cannot revive")
	check(DirAccess.remove_absolute(SAVE_PATH) == OK and not FileAccess.file_exists(SAVE_PATH), "campaign removes only owned isolated fixture")
