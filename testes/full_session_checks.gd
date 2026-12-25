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
	create_timer(25.0).timeout.connect(func(): check(false, "watchdog"); _finish())
	if not FileAccess.file_exists("res://codigo/sistema/full_session.gd"):
		check(false, "full survivor model exists")
		_finish()
		return
	var script: GDScript = load("res://codigo/sistema/full_session.gd")
	_test_weapons(script)
	_test_storage(script)
	_test_skills(script)
	_test_exploration_receipts(script)
	_test_needs(script)
	_test_effort_needs(script)
	_test_infection(script)
	_test_radio(script)
	_test_documents(script)
	_test_files(script)
	_test_legacy(script)
	_test_boundaries(script)
	_finish()

func _test_weapons(script: GDScript) -> void:
	var s: Variant = script.new()
	check(s.capacity == 12 and s.bag_count() == 9, "twelve bag units with nine starting provisions")
	check(not s.in_shelter and not s.shelter_built and s.stash_count() == 0, "no free shelter or stock on construction")
	check(s.inventory.food == 2 and s.inventory.water == 2 and s.inventory.medicine == 1 and s.inventory.ammo == 4, "real initial provisions")
	check(s.has_weapon("melee") and s.has_weapon("firearm"), "two equipped starting weapons do not occupy inventory")
	var first: Dictionary = s.weapons.melee.duplicate(true)
	check(not s.damage_weapon("melee", 25.0) and s.weapon_durability("melee") == 75.0, "successful hit wears only chosen instance")
	check(s.weapon_durability("firearm") == 100.0 and s.repair_cost("melee") == 2, "proportional repair rounds up missing quarter")
	check(not s.repair_weapon("melee"), "workshop unavailable before shelter construction")
	s.shelter_built = true
	s.in_shelter = true
	s.stash.scrap = 20
	check(s.repair_weapon("melee") and s.weapon_durability("melee") == 100.0 and s.stash.scrap == 18, "workshop consumes proportional scrap and fully repairs")
	check(s.repair_cost("melee") == 0 and not s.repair_weapon("melee"), "intact repair cannot waste scrap")
	check(s.upgrade_handling("melee") and s.weapons.melee.handling == 1 and s.weapons.firearm.handling == 0, "handling belongs only to selected weapon")
	check(s.upgrade_handling("firearm") and s.reload_duration() < 2.2, "firearm handling actually improves reload")
	check(not s.upgrade_handling("firearm"), "duplicate handling upgrade rejected")
	check(s.damage_weapon("melee", 100.0) and not s.has_weapon("melee") and s.weapons.melee.is_empty(), "zero durability destroys complete weapon instance")
	check(not s.repair_weapon("melee") and not s.upgrade_handling("melee") and s.repair_cost("melee") == 0, "destroyed instance cannot be repaired or upgraded")
	check(s.replace_weapon("melee", "Cano") and s.weapons.melee.id != first.id and s.weapons.melee.handling == 0, "replacement has fresh identity and loses destroyed modification")
	check(not s.damage_weapon("melee", -1.0) and not s.damage_weapon("unknown", 10.0) and not s.damage_weapon("melee", NAN), "invalid wear cannot mutate instance")
	check(s.add_item("scrap", 10) == 3 and s.bag_count() == 12 and s.add_item("cure") == 0, "partial pickup respects total unit capacity")
	check(s.add_item("unknown", 2) == 0 and s.add_item("food", -1) == 0, "invalid pickup rejected")
	var fresh: Variant = script.new()
	check(fresh.weapon_durability("melee") == 100.0 and fresh.weapons.melee.handling == 0 and fresh.stash_count() == 0, "new campaign resets weapon modifications and stocks")

func _test_storage(script: GDScript) -> void:
	var s: Variant = script.new()
	if not s.has_method("preview_deposit"):
		check(false, "limited shelter storage supports review before confirmation")
		return
	check(s.stash_capacity() == 0 and not s.expand_storage(), "unbuilt shelter has no storage or workshop")
	var before: Dictionary = s.inventory.duplicate(true)
	check(s.confirm_deposit({"food": 2}).accepted.is_empty() and s.inventory == before, "no deposit outside constructed shelter")
	s.shelter_built = true
	s.in_shelter = true
	check(s.stash_capacity() == 24, "built shelter starts with fixed twenty four slots")
	s.stash.ammo = 22
	var preview: Dictionary = s.preview_deposit({"food": 2, "water": 2, "medicine": 1})
	check(preview.accepted == {"food": 2} and preview.excess == {"water": 2, "medicine": 1}, "batch review allocates deterministic slots and lists overflow")
	check(s.inventory == before and s.stash_count() == 22, "review never mutates either container")
	var peer: Variant = script.new()
	peer.stash = s.stash
	var result: Dictionary = s.confirm_deposit({"food": 2, "water": 2, "medicine": 1})
	check(result == preview and s.stash_count() == 24 and s.inventory.food == 0 and s.inventory.water == 2, "confirm transfers accepted units only and keeps excess")
	check(peer.stash.food == 2, "confirmation mutates shared dictionary in place")
	var snapshot: Dictionary = s.inventory.duplicate(true)
	check(s.confirm_deposit({"food": -1}).error == ERR_INVALID_DATA and s.confirm_deposit({"unknown": 1}).error == ERR_INVALID_DATA and s.inventory == snapshot, "invalid batch is rejected transactionally")
	check(s.preview_deposit({"food": 0.5}).error == ERR_INVALID_DATA, "fractional item selection rejected")
	s.stash.ammo = 0
	s.stash.scrap = 16
	check(s.expand_storage() and s.storage_level == 1 and s.stash_capacity() == 40 and s.stash.scrap == 8, "first fixed storage expansion consumes eight scrap")
	check(not s.expand_storage() and s.storage_level == 1, "unaffordable expansion has no partial effects")
	s.stash.scrap = 24
	check(s.expand_storage() and s.stash_capacity() == 64 and s.stash.scrap == 8, "second expansion consumes sixteen scrap")
	s.stash.scrap = 24
	check(s.expand_storage() and s.stash_capacity() == 96 and s.stash.scrap == 0 and not s.expand_storage(), "last expansion caps at ninety six slots")
	check(s.withdraw_item("food", 2) == 2 and s.inventory.food == 2 and peer.stash.food == 0, "withdraw moves real shared stock to carried slots")
	s.add_item("scrap", 20)
	check(s.withdraw_item("ammo", 1) == 0 and s.withdraw_item("food", -1) == 0, "withdraw cannot fabricate stock or negative counts")
	s.in_shelter = false
	check(s.withdraw_item("scrap") == 0 and s.preview_deposit({"water": 1}).excess == {"water": 1}, "workshop and storage cannot be used remotely")
	check(script.new().stash_capacity() == 0, "new campaign resets storage construction and levels")

func _test_skills(script: GDScript) -> void:
	var s: Variant = script.new()
	if not s.has_method("buy_skill"):
		check(false, "complete public skill tree with prerequisites and effect APIs")
		return
	check(s.xp == 0 and s.skills.is_empty() and s.SKILLS.size() == 19, "nineteen survivor skills begin locked")
	for id: String in s.SKILLS:
		var definition: Dictionary = s.SKILLS[id]
		check(definition.title is String and not definition.description.is_empty() and definition.prerequisites is Array and definition.manual is String, "skill public definition " + id)
	s.award_xp("unknown", 100)
	s.award_xp("explore", -1)
	check(s.xp == 0 and not s.buy_skill("combat_counter"), "invalid XP and unaffordable purchases have no effects")
	s.award_xp("combat", 500)
	check(s.xp == 1, "combat XP capped to one per action")
	s.award_xp("discovery", 1000)
	check(not s.buy_skill("combat_wear") and not s.buy_skill("combat_heavy"), "wear and heavy require counter")
	check(s.buy_skill("combat_counter") and not s.buy_skill("combat_wear"), "wear additionally requires improved push")
	check(s.buy_skill("combat_push") and s.buy_skill("combat_wear") and s.buy_skill("combat_heavy"), "both combat branches unlock through their real prerequisites")
	var spent: int = s.xp
	check(not s.buy_skill("combat_counter") and not s.buy_skill("unknown") and s.xp == spent, "duplicate and unknown purchases cannot charge XP")
	check(s.effort_cost("push") < script.new().effort_cost("push") and s.counter_window_duration() > 0.0, "counter timing and cheaper push exposed to combat")
	check(s.weapon_wear_scale("normal") < s.weapon_wear_scale("heavy") and s.weapon_wear_scale("execution") >= 1.0, "common hit wear perk never discounts stronger hit category")
	var plain: Variant = script.new()
	var attack: float = s.effort_cost("attack")
	check(s.effort_cost("heavy") > attack and s.effort_cost("unknown") == 0.0, "heavy remains more costly and unknown efforts are harmless")
	check(not s.buy_skill("stealth_2") and not s.buy_skill("survival_2") and not s.buy_skill("workshop_2"), "second nodes require their own first nodes")
	for id: String in ["combat_still", "combat_move", "combat_recover", "stealth_1", "stealth_2", "survival_1", "survival_2", "survival_effort", "survival_recovery", "workshop_1", "workshop_2"]:
		check(s.buy_skill(id), "purchase effect-bearing node " + id)
	check(s.aim_spread_scale(false, false) < plain.aim_spread_scale(false, false) and s.aim_spread_scale(true, false) < plain.aim_spread_scale(true, false), "firearm skills reduce idle and walking spread only")
	check(s.aim_spread_scale(true, true) > s.aim_spread_scale(true, false) * 2.0 and s.stability_recovery_scale() > 1.0, "sprint spread remains large and recovery perk is exposed")
	check(s.noise_scale(true) < 1.0 and s.noise_scale(false) == 1.0 and s.detection_scale(true) < 1.0 and s.detection_scale(false) == 1.0, "stealth perks only reduce crouched noise and vision not gunfire")
	check(s.mobility_scale() == plain.mobility_scale(), "stealth skills never raise speed")
	check(s.needs_drain_scale() < 1.0 and s.natural_healing_rate() > plain.natural_healing_rate(), "survival resource and healing branches expose effects")
	check(s.effort_cost("attack") < attack and s.effort_cost("sprint") < plain.effort_cost("sprint") and s.effort_cost("dodge") < plain.effort_cost("dodge"), "survival effort lowers all approved effort costs")
	check(s.recovery_rate(false) > plain.recovery_rate(false) and s.recovery_rate(true) == plain.recovery_rate(true), "recovery skill helps stopping not movement")
	check(s.reload_duration() < plain.reload_duration() and s.weapon_wear_scale("heavy") < plain.weapon_wear_scale("heavy"), "workshop survivor effects stay separate from weapon handling")
	check(not s.buy_skill("combat_special") and not s.study_manual("manual_combat"), "manual-only node cannot be bought or studied from nothing")
	s.shelter_built = true
	s.in_shelter = true
	for kind: String in s.SPECIALS:
		s.stash[kind] = 1
		check(s.study_manual(kind) and s.has_skill(s.SPECIALS[kind]) and s.stash[kind] == 0 and not s.study_manual(kind), "manual study consumes once and unlocks " + kind)
	check(s.execution_duration() < plain.execution_duration() and s.stealth_execution_duration() < plain.stealth_execution_duration() and s.infection_progress_scale() < 1.0, "manual effects apply to both executions and infection progression")
	s.damage_weapon("melee", 90.0)
	plain.damage_weapon("melee", 90.0)
	check(s.repair_cost("melee") < plain.repair_cost("melee") and s.repair_cost("melee") > 0, "manual repair savings remain proportional and nonfree")
	check(s.skill_effects().size() >= 19, "all model effects exposed in a named snapshot for integration")
	check(script.new().skills.is_empty(), "new campaign does not inherit former survivor skills")

func _test_exploration_receipts(script: GDScript) -> void:
	var s: Variant = script.new()
	if not s.has_method("award_exploration"):
		check(false, "independent persistent exploration progression API exists")
		return
	var duplicate_pois: Array[String] = ["hospital", "hospital"]
	var hospital: Array[String] = ["hospital"]
	var invalid_pois: Array[String] = [""]
	var new_pois: Array[String] = ["new"]
	check(s.award_exploration("0,0", duplicate_pois) == 10 and s.xp == 10 and not s.has_map(), "first physical cell and unique POI pay unchanged two plus eight XP without map")
	check(s.award_exploration("0,0", hospital) == 0 and s.award_exploration("1,0", hospital) == 2, "opaque progression receipts deduplicate cells and POIs independently")
	var document: Dictionary = s.to_dict()
	var restored: Variant = script.new()
	check(restored.apply_dict(document) == OK and restored.award_exploration("0,0", hospital) == 0, "strict v5 session roundtrip retains private reward eligibility")
	document.state.exploration_rewards["cell:2,0"] = true
	check(not s.exploration_rewards.has("cell:2,0") and not restored.exploration_rewards.has("cell:2,0"), "reward serializer and loader detach their receipt dictionaries")
	for invalid: Variant in [null, [], {"cell:0,0": false}, {"cell:0,0": 1}, {"cell:0,0": "true"}, {"foreign:0,0": true}, {"cell:01,0": true}, {"cell:-1,0": true}, {"cell:512,0": true}, {"cell:0,512": true}, {"cell:0,0\n": true}, {"poi:": true}, {"poi:" + "x".repeat(257): true}, {1: true}]:
		var bad: Dictionary = s.to_dict()
		bad.state.exploration_rewards = invalid
		_reject(restored, bad, "invalid private progression receipts " + str(invalid))
	var before: Dictionary = s.to_dict()
	check(s.award_exploration("-1,0", invalid_pois) == 0 and s.to_dict() == before, "invalid exploration IDs never poison persistent session state")
	s.health = 0.0
	check(s.award_exploration("3,0", new_pois) == 0 and not s.exploration_rewards.has("cell:3,0"), "downing consumes neither rewards nor eligibility")
	s.health = 100.0
	s.xp = int(s.MAX_JSON_INTEGER) - 1
	check(s.award_exploration("3,0", new_pois) == 1 and s.xp == int(s.MAX_JSON_INTEGER), "exploration returns actual capped XP grant using unchanged award policy")
	var large: Dictionary = script.new().to_dict()
	for x: int in range(512):
		for z: int in range(512):
			large.state.exploration_rewards["cell:%d,%d" % [x, z]] = true
	large.state.exploration_rewards["poi:" + "x".repeat(256)] = true
	check(restored.apply_dict(large) == OK and restored.exploration_rewards.size() == 262145, "receipt schema accepts every 512 by 512 world cell and bounded opaque POI without a tiny count cap")
	var old: Dictionary = script.new().to_dict()
	old.version = 3
	for container: String in ["inventory", "stash"]:
		for kind: String in ["paper", "pencil", "pen", "map", "bed"]:
			old.state[container].erase(kind)
	_reject(restored, old, "forged v3 containing nonhistorical exploration receipts")
	old.state.erase("exploration_rewards")
	check(restored.apply_dict(old) == OK and restored.exploration_rewards.is_empty(), "authentic v3 session alone starts with empty private receipts")

func _test_needs(script: GDScript) -> void:
	var s: Variant = script.new()
	if not s.has_method("tick") or not s.has_method("consume"):
		check(false, "manual needs tick and staged infection exist")
		return
	s.health = 60.0
	var provisions: Dictionary = s.inventory.duplicate(true)
	s.tick(10.0)
	check(is_equal_approx(s.minute, 975.0) and is_equal_approx(s.elapsed_minutes, 15.0), "every second advances one point five game minutes")
	check(s.hunger < 100.0 and s.thirst < s.hunger and s.health > 60.0 and s.inventory == provisions, "needs drain and natural healing never consume provisions automatically")
	var well_limit: float = s.stamina_limit()
	var well_recovery: float = s.recovery_rate(false)
	s.hunger = 30.0
	s.thirst = 30.0
	s.health = 60.0
	s.tick(1.0)
	check(s.stamina_limit() < well_limit and s.recovery_rate(false) < well_recovery and s.health == 60.0, "low needs impair vigor before health and stop natural healing")
	s.hunger = 0.0
	s.tick(1.0)
	check(s.health < 60.0, "critical starvation affects health")
	check(s.consume("food") and s.hunger == 35.0 and s.inventory.food == 1, "food consumes one carried dose and restores hunger")
	check(s.consume("water") and s.inventory.water == 1 and s.thirst > 60.0, "water action restores thirst from carried stock")
	check(s.consume("medicine") and s.health > 90.0 and s.inventory.medicine == 0, "medical kit restores health without changing infection")
	s.hunger = 100.0
	check(not s.consume("food") and s.inventory.food == 1 and not s.consume("scrap"), "full or invalid provision actions waste no item")
	s.in_shelter = true
	s.stash.food = 1
	s.inventory.food = 0
	s.hunger = 40.0
	check(not s.consume("food") and s.stash.food == 1, "return point is not a free stash source")
	s.shelter_built = true
	check(s.consume("food") and s.stash.food == 0, "built shelter permits explicit stored provision use")
	s.hunger = 70.0
	s.thirst = 70.0
	s.health = 50.0
	s.tick(10.0, true)
	check(s.hunger == 70.0 and s.thirst == 70.0 and s.health > 50.0, "safe base sleep freezes only needs and heals gradually")
	s.in_shelter = false
	s.tick(10.0, true)
	check(s.hunger < 70.0 and s.thirst < 70.0, "camping cannot request sheltered immunity to needs")
	var camp: Variant = script.new()
	camp.health = 50.0
	camp.hunger = 40.0
	camp.tick(10.0)
	check(camp.health == 50.0, "camping never adds sleep healing outside natural conditions")
	camp.health = 0.0
	camp.hunger = 100.0
	camp.tick(10.0)
	check(camp.health == 0.0 and not camp.consume("medicine"), "natural healing or self kit cannot revive a downed survivor")
	var rational: Variant = script.new()
	rational.award_xp("explore", 100)
	rational.buy_skill("survival_1")
	rational.buy_skill("survival_2")
	var plain: Variant = script.new()
	rational.health = 50.0
	plain.health = 50.0
	rational.tick(10.0)
	plain.tick(10.0)
	check(rational.hunger > plain.hunger and rational.thirst > plain.thirst and rational.health > plain.health, "survival nodes affect actual ticking needs and healing")
	var before: Array = [s.minute, s.elapsed_minutes, s.hunger, s.thirst, s.health]
	for invalid: float in [-1.0, 0.0, NAN, INF]:
		s.tick(invalid)
	check(before == [s.minute, s.elapsed_minutes, s.hunger, s.thirst, s.health], "invalid time steps are harmless")
	var fresh: Variant = script.new()
	check(fresh.hunger == 100.0 and fresh.thirst == 100.0 and fresh.health == 100.0 and fresh.elapsed_minutes == 0.0, "new survivor restores needs clock and health")

func _test_effort_needs(script: GDScript) -> void:
	var s: Variant = script.new()
	var costs: Dictionary = {"attack": 12.0, "normal": 12.0, "heavy": 28.0, "execution": 20.0, "sprint": 10.0, "dodge": 22.0, "push": 18.0, "unknown": 0.0}
	# Each need affects a different physical dimension; both retain a floor.
	for reserve: float in [100.0, 60.0, 45.0, 30.0, 15.0, 0.0]:
		var deficit: float = clampf(1.0 - reserve / 60.0, 0.0, 1.0)
		var expected_limit: float = 100.0 * (1.0 - 0.30 * deficit)
		var expected_recovery: float = 1.0 - 0.40 * deficit
		s.hunger = reserve
		s.thirst = 100.0
		check(is_equal_approx(s.stamina_limit(), expected_limit) and is_equal_approx(s.recovery_rate(false), 18.0) and is_equal_approx(s.recovery_rate(true), 6.0), "hunger affects only capacity at reserve %s" % reserve)
		s.hunger = 100.0
		s.thirst = reserve
		check(is_equal_approx(s.stamina_limit(), 100.0) and is_equal_approx(s.recovery_rate(false), 18.0 * expected_recovery) and is_equal_approx(s.recovery_rate(true), 6.0 * expected_recovery), "thirst affects only recovery at reserve %s" % reserve)
		s.hunger = reserve
		check(is_equal_approx(s.stamina_limit(), expected_limit) and is_equal_approx(s.recovery_rate(false), 18.0 * expected_recovery), "combined needs do not stack on the same dimension at reserve %s" % reserve)
		for action: String in costs:
			check(is_equal_approx(s.effort_cost(action), float(costs[action])), "base cost unchanged for %s at reserve %s" % [action, reserve])
	s.hunger = 30.0
	s.thirst = 30.0
	s.stamina = 20.0
	s.xp = 100
	check(s.buy_skill("survival_effort") and s.buy_skill("survival_recovery") and s.buy_skill("combat_push"), "existing effort and recovery skills remain purchasable")
	for action: String in costs:
		var expected: float = float(costs[action]) * 0.8 * (0.6 if action == "push" else 1.0)
		check(is_equal_approx(s.effort_cost(action), expected), "skill discounts remain independent of reserves for %s" % action)
	check(is_equal_approx(s.recovery_rate(false), 21.6) and is_equal_approx(s.recovery_rate(true), 4.8), "recovery training still benefits only stationary recovery")
	for stage: Array in [[1.0, 0.8, 0.75], [35.0, 0.5, 0.5], [80.0, 0.2, 0.25]]:
		s.infection = stage[0]
		check(is_equal_approx(s.stamina_limit(), 85.0 * stage[1]) and is_equal_approx(s.recovery_rate(false), 21.6 * stage[2]) and is_equal_approx(s.recovery_rate(true), 4.8 * stage[2]), "infection retains stage modifiers at %s" % stage[0])
	s.infection = 0.0
	var before: Dictionary = s.to_dict()
	s.effort_cost("sprint")
	s.stamina_limit()
	s.recovery_rate(false)
	check(before == s.to_dict(), "physical queries never spend vigor or consume provisions")
	var restored: Variant = script.new()
	check(restored.apply_dict(before) == OK and restored.to_dict() == before and is_equal_approx(restored.stamina_limit(), 85.0) and is_equal_approx(restored.recovery_rate(false), 21.6), "existing save schema preserves derived capacity and recovery")
	var over_limit: Dictionary = before.duplicate(true)
	over_limit.state.stamina = 100.0
	check(restored.apply_dict(over_limit) == OK and is_equal_approx(restored.stamina, 85.0) and over_limit.state.stamina == 100.0, "load respects hunger capacity immediately without modifying the save")
	over_limit.state.infection = 50.0
	check(restored.apply_dict(over_limit) == OK and is_equal_approx(restored.stamina, 42.5), "load combines hunger and infection before the first tick")
	check(restored.consume("food") and is_equal_approx(restored.stamina, 42.5), "eating immediately after load cannot recover excess vigor")
	check(s.consume("food") and is_equal_approx(s.stamina_limit(), 100.0) and is_equal_approx(s.recovery_rate(false), 21.6) and s.stamina == 20.0, "manual food restores capacity without free vigor or recovery")
	check(s.consume("water") and is_equal_approx(s.recovery_rate(false), 27.0) and s.stamina == 20.0 and s.inventory.food == 1 and s.inventory.water == 1, "manual water restores recovery without free vigor")
	s.hunger = 30.0
	s.thirst = 30.0
	s.stamina = 100.0
	s.tick(1.0)
	check(is_equal_approx(s.stamina, s.stamina_limit()) and s.stamina < 85.0 and s.stamina > 84.0, "needs tick clamps current vigor to new capacity")
	s.stamina = 10.0
	s.tick(1.0)
	check(s.stamina == 10.0, "needs tick does not duplicate actor recovery")

func _test_infection(script: GDScript) -> void:
	var s: Variant = script.new()
	if not s.has_method("infection_stage") or not s.has_method("try_infect"):
		check(false, "infection stages and explicit exposure API exist")
		return
	check(s.infection_stage() == "healthy" and s.immunity_minutes == 0.0, "survivor begins healthy without unearned immunity")
	check(not s.try_infect(-0.1) and not s.try_infect(NAN) and not s.try_infect(1.1) and not s.try_infect(0.9), "invalid exposure rolls and noninfecting bites leave survivor healthy")
	check(s.try_infect(0.1) and s.infection_stage() == "initial" and s.infection == 1.0, "infecting exposure starts first stage")
	var healthy: Variant = script.new()
	check(s.stamina_limit() < healthy.stamina_limit() and s.recovery_rate(false) < healthy.recovery_rate(false) and s.mobility_scale() == 1.0, "initial infection impairs only vigor and recovery not mobility")
	s.shelter_built = true
	s.in_shelter = true
	s.tick(10.0, true)
	check(s.health == 100.0 and s.infection > 1.0 and s.hunger == 100.0, "safe sleep still advances infection without early health damage")
	s.infection = 40.0
	s.tick(10.0)
	check(s.infection_stage() == "severe" and s.health < 100.0 and s.mobility_scale() < 1.0, "severe stage progressively harms health and mobility")
	var p: float = s.infection
	check(not s.try_infect(0.0) and s.infection == p, "additional exposure cannot reset established disease")
	s.infection = 80.0
	s.health = 100.0
	var began: float = s.elapsed_minutes
	s.tick(180.0 / 1.5, true)
	check(s.infection_stage() == "terminal" and not s.permadead and s.health > 0.0 and s.elapsed_minutes - began >= 180.0, "terminal survivor stays conscious for at least three game hours")
	check(s.mobility_scale() > 0.0 and s.mobility_scale() < 0.5 and s.stamina_limit() > 0.0, "terminal survivor can still walk slowly")
	s.inventory.cure = 1
	check(s.consume("cure") and s.infection == 0.0 and s.immunity_minutes >= 1440.0 and s.inventory.cure == 0, "own portable cure works even during terminal stage")
	s.inventory.cure = 1
	check(not s.consume("cure") and s.inventory.cure == 1 and not s.try_infect(0.0), "active immunity prevents exposure and wasting another dose")
	s.tick(s.immunity_minutes / 1.5, true)
	check(s.immunity_minutes == 0.0 and s.infection == 0.0 and s.infection_stage() == "healthy", "expired immunity does not spontaneously reinfect")
	check(s.try_infect(0.0) and s.infection == 1.0 and s.consume("cure"), "new postimmunity exposure restarts first stage and can be treated again")
	var no_dose: Variant = script.new()
	check(not no_dose.consume("cure") and not no_dose.permadead, "healthy survivor cannot consume a nonexistent prophylactic cure")
	var doomed: Variant = script.new()
	doomed.infection = 80.0
	doomed.health = 1.0
	doomed.shelter_built = true
	doomed.in_shelter = true
	doomed.tick(180.0 / 1.5, true)
	check(not doomed.permadead and doomed.health >= 1.0, "infection symptoms alone cannot kill before terminal treatment window")
	doomed.tick(30.0 / 1.5, true)
	check(doomed.permadead and doomed.health == 0.0 and doomed.infection_stage() == "dead", "terminal expiry permanently kills only this survivor")
	var death_clock: float = doomed.elapsed_minutes
	doomed.inventory.cure = 1
	doomed.tick(10.0, true)
	doomed.award_xp("explore", 100)
	check(doomed.elapsed_minutes == death_clock and not doomed.consume("cure") and doomed.xp == 0 and doomed.add_item("food") == 0 and not doomed.buy_skill("stealth_1"), "permanent death freezes progression and forbids resurrection or acquisition")
	var ordinary: Variant = script.new()
	ordinary.infection = 40.0
	ordinary.health = 0.0
	ordinary.tick(1.0)
	check(not ordinary.permadead and ordinary.health == 0.0 and ordinary.infection > 40.0, "ordinary downed state does not become permanent merely because infected")
	var resistant: Variant = script.new()
	var normal: Variant = script.new()
	resistant.inventory.manual_survival = 1
	check(not resistant.study_manual("manual_survival") and resistant.inventory.manual_survival == 1 and not resistant.has_skill("survival_special"), "carried manual cannot be studied outside the constructed shelter")
	resistant.shelter_built = true
	resistant.in_shelter = true
	check(not resistant.study_manual("manual_survival") and resistant.inventory.manual_survival == 1, "manual must be delivered before sheltered study")
	resistant.confirm_deposit({"manual_survival": 1})
	check(resistant.study_manual("manual_survival") and resistant.stash.manual_survival == 0, "delivered manual is studied only at the constructed shelter")
	resistant.try_infect(0.0)
	normal.try_infect(0.0)
	resistant.tick(30.0)
	normal.tick(30.0)
	check(resistant.infection < normal.infection and resistant.infection > 1.0, "manual slows actual infection without making it disappear")
	check(script.new().infection_stage() == "healthy" and not script.new().permadead, "new campaign does not inherit disease or permanent death")

func _test_radio(script: GDScript) -> void:
	var s: Variant = script.new()
	if not s.has_method("radio_ready") or not s.has_method("transmit_radio"):
		check(false, "radio ownership power and transmission API exist")
		return
	check(not s.radio_on and s.radio_charge == 100.0 and not s.radio_ready() and not s.set_radio_on(true), "no radio transmission before owning a powered device")
	s.add_item("radio")
	check(s.set_radio_on(true) and s.radio_ready(), "carried switched on radio is ready for team channel")
	s.tick(60.0)
	check(s.radio_charge == 100.0, "idle receive and world ticking never drain radio charge")
	check(s.transmit_radio(2.0) and s.radio_charge < 100.0, "only explicit radio transmission drains charge")
	var charge: float = s.radio_charge
	for invalid: float in [NAN, INF, -1.0, 0.0]:
		check(not s.transmit_radio(invalid) and s.radio_charge == charge, "invalid transmission duration cannot change charge " + str(invalid))
	check(s.set_radio_on(false) and not s.radio_ready() and not s.transmit_radio(1.0) and s.radio_charge == charge, "switching radio off prevents transmit without battery drain")
	s.set_radio_on(true)
	s.inventory.radio = 0
	check(not s.radio_ready() and not s.transmit_radio(1.0), "giving away the radio removes remote communication")
	s.stash.radio = 1
	s.shelter_built = true
	s.in_shelter = true
	check(not s.radio_ready(), "a stored radio is not a carried communicator")
	s.inventory.radio = 1
	s.radio_charge = 0.01
	s.set_radio_on(true)
	check(s.transmit_radio(10.0) and s.radio_charge == 0.0 and not s.radio_on and not s.radio_ready(), "last transmission drains to zero switches off and cannot underflow")
	check(not s.set_radio_on(true) and not s.transmit_radio(1.0), "empty battery cannot be reenabled to bypass charge")
	s.radio_charge = 100.0
	s.permadead = true
	check(not s.set_radio_on(true) and not s.radio_ready(), "permanently dead survivor cannot communicate")
	check(not script.new().radio_on and script.new().radio_charge == 100.0 and script.new().inventory.radio == 0, "new survivor resets radio state without granting a device")

func _rich_survivor(script: GDScript) -> Variant:
	var s: Variant = script.new()
	s.award_xp("discovery", 1000)
	for id: String in s.SKILLS:
		s.buy_skill(id)
	s.shelter_built = true
	s.in_shelter = true
	for kind: String in s.SPECIALS:
		s.inventory[kind] = 1
		s.confirm_deposit({kind: 1})
		s.study_manual(kind)
	s.stash.scrap = 20
	s.expand_storage()
	s.upgrade_handling("firearm")
	s.damage_weapon("firearm", 12.375)
	s.damage_weapon("melee", 100.0)
	s.inventory.cure = 1
	s.inventory.radio = 1
	s.radio_on = true
	s.radio_charge = 77.125
	s.health = 73.125
	s.hunger = 68.125
	s.thirst = 57.375
	s.stamina = 17.125
	s.infection = 50.125
	s.minute = 1000.125
	s.elapsed_minutes = 1234.123456789
	s.survival_seconds = 3.123456789
	return s

func _reject(s: Variant, document: Dictionary, label: String) -> void:
	var before: Dictionary = s.to_dict()
	check(s.apply_dict(document) == ERR_INVALID_DATA and s.to_dict() == before, "transactional reject " + label)

func _test_documents(script: GDScript) -> void:
	var s: Variant = script.new()
	if not s.has_method("to_dict") or not s.has_method("apply_dict"):
		check(false, "validated detached full survivor document exists")
		return
	check(s.apply_dict(s.to_dict()) == OK, "default survivor document is valid")
	s = _rich_survivor(script)
	var document: Dictionary = s.to_dict()
	var restored: Variant = script.new()
	check(restored.apply_dict(document) == OK and restored.to_dict() == document, "full dictionary roundtrip retains all needs skills equipment stock and radio")
	check(restored.weapons.melee.is_empty() and restored.weapons.firearm.handling == 1 and restored.storage_level == 1 and restored.skills.size() == 19, "destroyed weapon cannot resurrect and survivor skills are preserved")
	document.state.inventory.food = 0
	document.state.weapons.firearm.title = "Changed source"
	check(restored.inventory.food == 2 and s.inventory.food == 2 and restored.weapons.firearm.title != "Changed source", "serializer and loader own detached nested state")
	var parser: JSON = JSON.new()
	check(parser.parse(JSON.stringify(s.to_dict(), "", true, true)) == OK, "full precision document is actual JSON")
	check(restored.apply_dict(parser.data) == OK and typeof(restored.inventory.food) == TYPE_INT and typeof(restored.xp) == TYPE_INT and typeof(restored.weapons.firearm.handling) == TYPE_INT, "JSON integral floats normalize back to count and level integers")
	check(absf(restored.elapsed_minutes - s.elapsed_minutes) < 0.00000001 and absf(restored.survival_seconds - s.survival_seconds) < 0.00000001, "fractional progression survives JSON without truncation")
	for field: String in s.to_dict().state:
		var missing: Dictionary = s.to_dict()
		missing.state.erase(field)
		_reject(restored, missing, "missing field " + field)
	for version: Variant in [0, 2, 3.5, 6, "3", true, NAN, INF]:
		var wrong: Dictionary = s.to_dict()
		wrong.version = version
		_reject(restored, wrong, "unsupported version " + str(version))
	for field: String in ["health", "hunger", "thirst", "stamina", "radio_charge", "infection"]:
		for value: Variant in [-1.0, 101.0, NAN, INF, "50", true]:
			var wrong: Dictionary = s.to_dict()
			wrong.state[field] = value
			_reject(restored, wrong, "bounded numeric " + field + "=" + str(value))
	for field: String in ["xp", "storage_level", "next_weapon_id"]:
		var wrong: Dictionary = s.to_dict()
		wrong.state[field] = 1.5
		_reject(restored, wrong, "fractional integer " + field)
	for field: String in ["in_shelter", "shelter_built", "permadead", "radio_on"]:
		var wrong: Dictionary = s.to_dict()
		wrong.state[field] = 1
		_reject(restored, wrong, "nonboolean " + field)
	for field: String in ["elapsed_minutes", "immunity_minutes", "survival_seconds", "minute"]:
		var wrong: Dictionary = s.to_dict()
		wrong.state[field] = -0.1
		_reject(restored, wrong, "negative timer " + field)
	var bad: Dictionary = s.to_dict()
	bad.state.capacity = 13
	_reject(restored, bad, "fixed bag capacity")
	bad = s.to_dict()
	bad.state.inventory.ammo = 100
	_reject(restored, bad, "combined bag overflow")
	bad = s.to_dict()
	bad.state.stash.ammo = 100
	_reject(restored, bad, "storage level overflow")
	bad = s.to_dict()
	bad.state.inventory.food = 0.5
	_reject(restored, bad, "fractional item")
	bad = s.to_dict()
	bad.state.stash["unknown"] = 0
	_reject(restored, bad, "unknown resource")
	bad = s.to_dict()
	bad.state.skills["foreign_skill"] = true
	_reject(restored, bad, "unknown skill")
	bad = s.to_dict()
	bad.state.skills.erase("combat_counter")
	_reject(restored, bad, "missing multi prerequisite")
	bad = s.to_dict()
	bad.state.skills.stealth_1 = "true"
	_reject(restored, bad, "nonboolean skill")
	bad = s.to_dict()
	bad.state.weapons.firearm.durability = 0.0
	_reject(restored, bad, "zero durability retained weapon")
	bad = s.to_dict()
	bad.state.weapons.firearm.handling = 2
	_reject(restored, bad, "invalid weapon handling")
	bad = s.to_dict()
	bad.state.weapons.firearm["script"] = "res://foreign.gd"
	_reject(restored, bad, "extra weapon payload")
	bad = s.to_dict()
	bad.state.next_weapon_id = 1
	_reject(restored, bad, "weapon identity reuse")
	bad = s.to_dict()
	bad.state.permadead = true
	_reject(restored, bad, "permanent death with live health")
	bad = s.to_dict()
	bad.state.immunity_minutes = 100.0
	_reject(restored, bad, "simultaneous active infection and immunity")
	bad = s.to_dict()
	bad.state.shelter_built = false
	_reject(restored, bad, "storage without constructed shelter")
	bad = s.to_dict()
	bad.state.minute = 1440.0
	_reject(restored, bad, "unwrapped time")
	bad = s.to_dict()
	bad.state.survival_seconds = 30.0
	_reject(restored, bad, "unclaimed survival XP interval")
	bad = s.to_dict()
	bad.state["foreign"] = 1
	_reject(restored, bad, "extra state field")
	bad = s.to_dict()
	bad["foreign"] = 1
	_reject(restored, bad, "extra envelope field")
	bad = s.to_dict()
	bad.model = "foreign"
	_reject(restored, bad, "unknown model")
	var dead: Variant = script.new()
	dead.infection = 100.0
	dead.tick(1.0)
	check(restored.apply_dict(dead.to_dict()) == OK and restored.permadead and restored.health == 0.0, "permanent death itself roundtrips without revival")
	var immune: Variant = script.new()
	immune.try_infect(0.0)
	immune.add_item("cure")
	immune.consume("cure")
	check(restored.apply_dict(immune.to_dict()) == OK and restored.immunity_minutes == immune.immunity_minutes and restored.infection == 0.0, "cure and immunity checkpoint survives reload")

func _write_fixture(path: String, text: String) -> bool:
	var file: FileAccess = FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		return false
	file.store_string(text)
	file.flush()
	var error: Error = file.get_error()
	file.close()
	return error == OK

func _test_files(script: GDScript) -> void:
	var s: Variant = script.new()
	if not s.has_method("save_to") or not s.has_method("load_from"):
		check(false, "explicit validated atomic file persistence exists")
		return
	# Only resource-local disposable fixtures in the runner's isolated copy.
	var root_path: String = ProjectSettings.globalize_path("res://").replace("\\", "/")
	if not root_path.contains("/.regression/state/"):
		check(false, "file persistence checks require isolated runner project")
		return
	var path: String = "res://full_session_fixture_%d.json" % Time.get_ticks_usec()
	s = _rich_survivor(script)
	check(s.save_to("") == ERR_INVALID_PARAMETER and s.load_from("") == ERR_INVALID_PARAMETER, "persistence never chooses an implicit save path")
	check(s.save_to(path) == OK and FileAccess.file_exists(path) and not FileAccess.file_exists(path + ".tmp"), "atomic writer publishes a complete validated file and removes sidecar")
	var saved: String = FileAccess.get_file_as_string(path)
	var restored: Variant = script.new()
	check(restored.load_from(path) == OK and restored.inventory == s.inventory and restored.weapons == s.weapons and restored.skills == s.skills, "actual file save parse and reload retains equipped state and progression")
	check(absf(restored.elapsed_minutes - s.elapsed_minutes) < 0.00000001 and absf(restored.survival_seconds - s.survival_seconds) < 0.00000001, "actual file writer preserves precise fractional timers")
	s.inventory.food = 1
	check(s.save_to(path) == OK and restored.load_from(path) == OK and restored.inventory.food == 1, "second atomic save replaces existing checkpoint and is read back from exact target")
	saved = FileAccess.get_file_as_string(path)
	var original: Dictionary = restored.to_dict()
	check(_write_fixture(path + ".tmp", "sidecar owned by another operation"), "create explicit unowned sidecar fixture")
	check(s.save_to(path) == ERR_ALREADY_EXISTS and FileAccess.get_file_as_string(path) == saved and FileAccess.get_file_as_string(path + ".tmp") == "sidecar owned by another operation", "writer never truncates a preexisting target or sidecar on collision")
	check(DirAccess.remove_absolute(path + ".tmp") == OK, "remove only test owned collision fixture")
	s.inventory.food = -1
	check(s.save_to(path) == ERR_INVALID_DATA and FileAccess.get_file_as_string(path) == saved and not FileAccess.file_exists(path + ".tmp"), "invalid live state cannot overwrite a previously valid checkpoint")
	check(restored.load_from(path + ".missing") != OK and restored.to_dict() == original, "missing load leaves live survivor untouched")
	for text: String in ["{broken", "[]", "null", "{\"model\":\"full_session\",\"version\":3,\"state\":{}}"]:
		check(_write_fixture(path, text), "write corrupt fixture " + text)
		check(restored.load_from(path) != OK and restored.to_dict() == original, "corrupt actual file cannot partially apply " + text)
	var directory: String = path + ".directory"
	check(DirAccess.make_dir_absolute(directory) == OK, "create rename failure target fixture")
	var healthy: Variant = script.new()
	check(healthy.save_to(directory) != OK and DirAccess.dir_exists_absolute(directory) and not FileAccess.file_exists(directory + ".tmp"), "failed publish preserves target directory and cleans only writer owned temporary")
	check(DirAccess.remove_absolute(directory) == OK and DirAccess.remove_absolute(path) == OK, "persistence fixtures cleaned without touching user saves")
	check(script.new().bag_count() == 9 and script.new().skills.is_empty(), "construction after filesystem activity still never implicitly loads")

func _test_legacy(script: GDScript) -> void:
	var s: Variant = script.new()
	if not s.has_method("apply_dict"):
		check(false, "legacy checkpoints migrate explicitly and transactionally")
		return
	var legacy_script: GDScript = load("res://codigo/sistema/survival_session.gd")
	var legacy: Variant = legacy_script.new()
	legacy.inventory.food = 3
	legacy.inventory.water = 1
	legacy.inventory.scrap = 2
	legacy.health = 73.5
	legacy.minute = 1200.25
	legacy.melee_durability = 0.0
	legacy.firearm_durability = 23.5
	legacy.handling_level = 1
	var document: Dictionary = legacy.to_dict()
	var original: Dictionary = document.duplicate(true)
	var error: Error = s.apply_dict(document)
	check(error == OK, "legacy v1 survivor explicitly migrates to full survivor")
	if error != OK:
		return
	check(document == original and s.capacity == 12 and s.bag_count() == 6 and s.inventory.food == 3 and s.stash.food == 2 and s.shelter_built, "v1 migration preserves real inventory stock and existing legacy shelter without mutating input")
	check(s.health == 73.5 and s.minute == 1200.25 and s.weapons.melee.is_empty() and s.weapons.firearm.durability == 23.5 and s.weapons.firearm.handling == 1, "v1 preserves wear and firearm modification without reviving destroyed melee")
	check(s.xp == 0 and s.skills.is_empty() and s.infection == 0.0 and s.immunity_minutes == 0.0 and s.inventory.radio == 0, "v1 migration invents no XP skills infection or radio")
	check(s.to_dict().model == "full_session" and s.apply_dict(s.to_dict()) == OK, "migrated v1 resaves as validated current envelope")
	var campaign_script: GDScript = load("res://codigo/sistema/campaign_session.gd")
	var campaign: Variant = campaign_script.new()
	for kind: String in campaign.stash:
		campaign.stash[kind] = 0
	campaign.inventory.food = 1
	campaign.inventory.ammo = 1
	campaign.inventory.cure = 1
	campaign.inventory.manual_combat = 1
	campaign.stash.food = 15
	campaign.stash.scrap = 17
	campaign.stash.manual_survival = 1
	campaign.skills = {"combat_1": true, "combat_2": true, "stealth_1": true, "stealth_2": true, "survival_1": true, "survival_2": true, "workshop_1": true, "workshop_2": true, "combat_special": true}
	campaign.xp = 47
	campaign.infection = 42.5
	campaign.elapsed_minutes = 123.123456789
	campaign.survival_seconds = 2.5
	campaign.in_shelter = false
	campaign.firearm_durability = 40.0
	campaign.melee_durability = 60.0
	campaign.handling_level = 1
	document = campaign.to_dict()
	original = document.duplicate(true)
	check(s.apply_dict(document) == OK and document == original, "legacy v2 campaign explicitly migrates both validated layers transactionally")
	check(s.inventory.cure == 1 and s.inventory.manual_combat == 1 and s.stash.manual_survival == 1 and not s.has_skill("survival_special"), "v2 migration preserves doses and manuals without silently studying items")
	check(s.xp == 47 and s.has_skill("combat_counter") and s.has_skill("combat_push") and s.has_skill("combat_special") and not s.has_skill("combat_wear") and not s.has_skill("combat_heavy"), "v2 obsolete melee nodes map explicitly to counter and push without unlocking descendants")
	check(s.skills.size() == 9 and s.infection == 42.5 and s.elapsed_minutes == campaign.elapsed_minutes and s.survival_seconds == 2.5, "v2 preserves survivor progression infection and fractional timers")
	check(s.storage_level == 1 and s.stash_capacity() == 40 and s.stash_count() == 33 and not s.in_shelter, "v2 existing stock chooses smallest fixed capacity that loses no item")
	check(s.weapons.melee.durability == 60.0 and s.weapons.melee.handling == 0 and s.weapons.firearm.durability == 40.0 and s.weapons.firearm.handling == 1, "legacy global reload modification migrates only onto existing firearm")
	var json: JSON = JSON.new()
	check(json.parse(JSON.stringify(document, "", true, true)) == OK and s.apply_dict(json.data) == OK, "JSON float versions migrate through both legacy envelopes")
	var invalid: Dictionary = document.duplicate(true)
	invalid.campaign.inventory.cure = 8
	_reject(s, invalid, "v2 combined base and extra capacity overflow")
	invalid = document.duplicate(true)
	invalid.campaign.skills.erase("combat_1")
	_reject(s, invalid, "v2 broken prerequisite")
	invalid = document.duplicate(true)
	invalid.campaign.stash.manual_survival = 100
	_reject(s, invalid, "v2 storage beyond maximum refuses lossy migration")
	invalid = document.duplicate(true)
	invalid.base.state.health = "100"
	_reject(s, invalid, "v2 invalid base layer")
	invalid = original.duplicate(true)
	invalid.version = 2.5
	_reject(s, invalid, "v2 fractional schema")
	campaign.permadead = true
	campaign.health = 0.0
	campaign.infection = 40.0
	check(s.apply_dict(campaign.to_dict()) == OK and s.permadead and s.infection == 100.0 and s.health == 0.0, "v2 earlier fatal disease semantics migrate to current terminal death not resurrection")
	check(script.new().stash_count() == 0 and not script.new().shelter_built and script.new().skills.is_empty(), "legacy migration never changes new campaign defaults")
	var root_path: String = ProjectSettings.globalize_path("res://").replace("\\", "/")
	if not root_path.contains("/.regression/state/"):
		check(false, "legacy file checks require the isolated runner project")
		return
	var path: String = "res://legacy_session_fixture_%d.json" % Time.get_ticks_usec()
	var old_text: String = JSON.stringify(original, "", true, true)
	check(_write_fixture(path, old_text) and s.load_from(path) == OK and s.xp == 47, "actual legacy file parses and migrates through explicit load API")
	check(FileAccess.get_file_as_string(path) == old_text, "loading legacy document never rewrites the historical file")
	check(s.save_to(path + ".current") == OK and script.new().load_from(path + ".current") == OK, "migrated survivor atomically saves and reloads a separate current checkpoint")
	var current_text: String = FileAccess.get_file_as_string(path + ".current")
	check(current_text.contains("full_session") and not current_text.contains("campaign_session") and FileAccess.get_file_as_string(path) == old_text, "current envelope publication leaves the original legacy checkpoint untouched")
	check(DirAccess.remove_absolute(path) == OK and DirAccess.remove_absolute(path + ".current") == OK, "legacy fixtures cleaned only from disposable copy")

func _test_boundaries(script: GDScript) -> void:
	var fragile: Variant = script.new()
	fragile.infection = 80.0
	fragile.health = 0.25
	fragile.hunger = 10.0
	fragile.thirst = 10.0
	fragile.tick(0.1)
	check(fragile.health <= 0.25 and fragile.health > 0.0, "disease symptom floor never heals a critically injured survivor")
	fragile.hunger = 0.0
	for index: int in range(120):
		fragile.tick(1.0 / 60.0)
	check(fragile.health == 0.0 and not fragile.permadead, "framewise starvation can cause ordinary downing even during terminal disease")
	var near_end: Variant = script.new()
	near_end.infection = 99.9998
	near_end.shelter_built = true
	near_end.in_shelter = true
	near_end.tick(0.00001, true)
	check(not near_end.permadead and near_end.infection < 100.0, "fractional remaining terminal window is not rounded away before expiry")
	var batched: Variant = script.new()
	var sliced: Variant = script.new()
	for s: Variant in [batched, sliced]:
		s.infection = 34.0
		s.health = 70.0
		s.shelter_built = true
		s.in_shelter = true
	batched.tick(400.0, true)
	for index: int in range(400):
		sliced.tick(1.0, true)
	check(absf(batched.infection - sliced.infection) < 0.00000001 and absf(batched.health - sliced.health) < 0.00000001 and absf(batched.elapsed_minutes - sliced.elapsed_minutes) < 0.00000001, "accelerated sleep and equivalent small steps apply the same stage transitions")
	var s: Variant = script.new()
	s.shelter_built = true
	s.in_shelter = true
	s.stash.ammo = 22
	var review: Dictionary = s.preview_deposit({"food": 2})
	s.stash.ammo += 1
	var confirmation: Dictionary = s.confirm_deposit({"food": 2})
	check(review.accepted.food == 2 and confirmation.accepted.food == 1 and confirmation.excess.food == 1 and s.inventory.food == 1 and s.stash_count() == 24, "stale batch confirmation rechecks actual shared storage rather than duplicating reserved capacity")
	var anonymous: Variant = script.new()
	anonymous.inventory.manual_survival = 1
	anonymous.tick(1.0)
	check(anonymous.skills.is_empty() and anonymous.inventory.manual_survival == 1, "carrying a manual and time passing never auto unlocks progression")
	var record: Dictionary = anonymous.to_dict()
	check(script.new().apply_dict(record) == OK and record.state.skills.is_empty(), "loading a carried manual does not silently study it")
	if not s.has_method("weapon_handling_scale") or not s.has_method("melee_recovery_duration"):
		check(false, "selected melee handling exposes a real recovery effect as well as firearm reload")
		return
	s.stash.ammo = 0
	s.stash.scrap = 8
	var base_reload: float = s.reload_duration()
	var base_recovery: float = s.melee_recovery_duration()
	check(s.upgrade_handling("melee") and s.melee_recovery_duration() < base_recovery and s.reload_duration() == base_reload, "melee handling speeds only the equipped melee recovery")
	check(s.upgrade_handling("firearm") and s.reload_duration() < base_reload and s.weapon_handling_scale("unknown") == 1.0, "firearm modification changes only its own reload handling")
	s.damage_weapon("melee", 100.0)
	s.replace_weapon("melee")
	check(s.melee_recovery_duration() == base_recovery and s.reload_duration() < base_reload, "destroying modified melee loses its benefit without removing firearm handling")
	var before: Dictionary = s.to_dict()
	check(not s.replace_weapon("melee", "x".repeat(257)) and s.to_dict() == before, "overlong weapon title cannot create an unsaveable live instance")
	s.next_weapon_id = 9007199254740991
	before = s.to_dict()
	check(not s.replace_weapon("firearm") and s.to_dict() == before, "exhausted identity sequence refuses replacement without corrupting persistence")
