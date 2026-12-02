extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []
var game
const LEGACY := "res://output/validation/legacy-campaign-fixture.json"
const MODERN := "res://output/validation/modern-campaign-fixture.json"

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, text: String) -> void:
	print(("PASS " if ok else "FAIL ") + text)
	if ok:
		passed.append(text)
	else:
		failed.append(text)

func write_document(path: String, data: Dictionary) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		push_error("Cannot create owned fixture")
		quit(1)
		return
	file.store_string(JSON.stringify(data, "", true, true))
	file.close()

func _run() -> void:
	create_timer(30).timeout.connect(func(): push_error("CHECKPOINT TEST TIMEOUT"); quit(1))
	game = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(game)
	current_scene = game
	await physics_frame
	await physics_frame
	var legacy = load("res://codigo/sistema/survival_session.gd").new()
	legacy.stash.scrap = 17
	legacy.health = 45
	legacy.firearm_durability = 33
	legacy.collected.r_food_0 = true
	var living: Array = []
	for enemy in game.enemies:
		living.append({"id": enemy.get_meta("id"), "type": enemy.infected_type, "health": enemy.health, "position": [enemy.position.x, enemy.position.y, enemy.position.z]})
	write_document(LEGACY, {"format": "santa-luz-survival", "version": 1, "session": legacy.to_dict(), "world": {"magazine": 2, "dead": [], "living": living, "generated_finds": 0, "find_progress": 12.5}})
	var original := FileAccess.get_file_as_string(LEGACY)
	check(game.load_game(LEGACY) == OK and game.session.stash.scrap == 17 and game.player.health == 45 and game.session.firearm_durability == 33 and game.magazine == 2, "old complete checkpoint migrates into campaign without losing stash health ammunition or durability")
	check(FileAccess.get_file_as_string(LEGACY) == original and game.session.xp == 0 and game.session.infection == 0, "legacy migration leaves the original file untouched and defaults only new campaign fields")
	var old_loot
	for item in game.pickups:
		if item.get_meta("id") == "r_food_0":
			old_loot = item
	check(old_loot != null and not old_loot.visible, "legacy looted resources stay depleted in migrated real world")
	game.session.award_xp("explore", 20)
	game.session.buy_skill("combat_1")
	game.exploration.set_waypoint(Vector2(13, 12))
	game.session.stash.manual_survival = 1
	check(game.save_game(MODERN) == OK and FileAccess.get_file_as_string(LEGACY) == original, "campaign writes a separate version-two checkpoint without rewriting legacy save")
	var document: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(MODERN))
	var baseline: Dictionary = game.session.to_dict()
	document.world.living[0].id = "unknown_999"
	write_document(MODERN, document)
	check(game.load_game(MODERN) == ERR_INVALID_DATA and game.session.to_dict() == baseline, "invalid enemy identity cannot partially replace a live campaign")
	document.world.living[0].id = "walker_1"
	document.session.campaign.infection = 100
	document.session.campaign.permadead = true
	document.session.base.state.health = 0
	write_document(MODERN, document)
	check(game.load_game(MODERN) == OK and game.finished and game.session.permadead and not game.player.active, "loading a recorded terminal campaign restores permanent death instead of reviving its protagonist")
	var terminal_state: Dictionary = game.session.to_dict()
	check(game.save_game(MODERN) == OK, "ended campaign can explicitly save its terminal state for application restart")
	check(game.load_game(LEGACY) != OK and game.session.to_dict() == terminal_state, "older checkpoints cannot revive a campaign already ended in permanent death")
	var event := InputEventKey.new()
	event.keycode = KEY_N
	event.physical_keycode = KEY_N
	event.pressed = true
	root.push_input(event, true)
	await physics_frame
	check(game.new_run_armed and current_scene == game, "first new-game press requests confirmation without destroying ended run")
	event = event.duplicate()
	event.pressed = false
	root.push_input(event, true)
	await physics_frame
	event = event.duplicate()
	event.pressed = true
	root.push_input(event, true)
	await physics_frame
	await physics_frame
	var fresh = current_scene
	check(fresh != game and not fresh.session.permadead and fresh.session.xp == 0 and fresh.session.skills.is_empty(), "confirmed new game creates a separate fresh run without transferring the dead protagonist's progression")
	for path in [LEGACY, MODERN]:
		DirAccess.remove_absolute(path)
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
