extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []
var game

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, text: String) -> void:
	print(("PASS " if ok else "FAIL ") + text)
	if ok:
		passed.append(text)
	else:
		failed.append(text)

func frames(count: int) -> void:
	for _i in range(count):
		await physics_frame

func tap(code: Key) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.keycode = code
	event.pressed = true
	Input.parse_input_event(event)
	await frames(2)
	event = event.duplicate()
	event.pressed = false
	Input.parse_input_event(event)
	await frames(2)

func done() -> void:
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _run() -> void:
	create_timer(40).timeout.connect(func(): push_error("EXPEDITION TEST TIMEOUT"); quit(1))
	game = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(game)
	current_scene = game
	await frames(4)
	check(game.get("session") != null, "playable world integrates the survival session")
	if game.get("session") == null:
		done()
		return
	var session = game.session
	check(game.is_home() and session.bag_count() == 0, "new game begins safely at the shelter with an empty backpack")
	check(game.districts.size() == 3 and game.hud.destination_buttons.size() == 1, "all three districts remain accessible through one continuous-world exit without mission gates")
	check(game.hud.health_bar.size.y <= 6 and game.hud.food_bar.size.y <= 6 and game.hud.water_bar.size.y <= 6, "compact needs bars never overlap the weapon status row")
	for enemy in game.enemies:
		enemy.set_physics_process(false)
	# Use the very same button callback as the graphical shelter.
	game.hud.destination_buttons[0].pressed.emit()
	await frames(3)
	check(not game.is_home() and not game.finished and session.expedition == 1, "shelter destination action begins a free expedition")
	var food
	for item in game.pickups:
		if item.get_meta("kind") == "food":
			food = item
			break
	var id: String = food.get_meta("id")
	game.player.position = food.position + Vector3(0, 0, 0.5)
	await frames(2)
	await tap(KEY_F)
	check(session.inventory.food == 1 and session.collected.has(id) and not food.visible, "F collects a real food pickup into the limited backpack once")
	await tap(KEY_F)
	check(session.inventory.food == 1, "repeated interaction cannot duplicate a looted pickup")
	session.hunger = 30
	await tap(KEY_1)
	check(session.inventory.food == 0 and session.hunger > 60, "food consumption is manual through the production key handler")
	var hunger: float = session.hunger
	var thirst: float = session.thirst
	await frames(120)
	check(session.hunger < hunger and session.thirst < thirst, "hunger and thirst decline during an actual outing")
	session.inventory.water = session.capacity - session.bag_count()
	var carried_water: int = session.inventory.water
	var fresh
	for item in game.pickups:
		if item.visible:
			fresh = item
			break
	game.player.position = fresh.position + Vector3(0, 0, 0.5)
	await frames(2)
	await tap(KEY_F)
	check(session.bag_count() == 8 and fresh.visible and game.hint_label.text.contains("cheia"), "full backpack refuses collection with visible feedback")
	await tap(KEY_ESCAPE)
	var paused_clock: float = session.minute
	var paused_position: Vector3 = game.player.position
	var paused_bullets: int = game.magazine
	await tap(KEY_2)
	game.shoot()
	await frames(20)
	check(game.paused and game.hud.pause_panel.visible and session.minute == paused_clock and game.magazine == paused_bullets and game.player.position == paused_position, "pause freezes world time, actions and movement with explicit overlay")
	await tap(KEY_ESCAPE)
	var before_stock: int = session.stash.water
	game.player.position = game.BASE + Vector3(0, 0, 0.6)
	await frames(2)
	await tap(KEY_F)
	check(game.is_home() and not game.finished and session.bag_count() == 0 and session.stash.water == before_stock + carried_water, "player returns whenever desired and deposits cargo without ending the game")
	check(not food.visible, "previously looted resource remains absent after returning")
	game.player.health = 60
	session.health = 60
	var clock: float = session.minute
	game.hud.rest_button.pressed.emit()
	await frames(65)
	check(game.player.health > 60 and session.minute > clock and session.resting, "shelter rest heals progressively and advances time")
	game.hud.rest_button.pressed.emit()
	var idle_clock: float = session.minute
	await frames(10)
	check(session.minute == idle_clock, "stopping rest stops accelerated shelter time")
	session.melee_durability = 0
	session.stash.scrap = 8
	game.hud.repair_melee_button.pressed.emit()
	check(session.melee_durability == 100 and session.stash.scrap == 6, "workshop repairs the broken melee weapon using stash scrap")
	game.hud.upgrade_button.pressed.emit()
	check(session.handling_level == 1 and session.reload_duration() < 2.2 and session.stash.scrap == 2, "first permanent workshop upgrade improves firearm handling")
	game.hud.destination_buttons[0].pressed.emit()
	await frames(3)
	check(session.expedition == 2 and game.current_district() == "residential" and game.conditions_text() != "Calmo", "later outings retain the physical shelter exit and vary their conditions")
	for enemy in game.enemies:
		enemy.set_physics_process(false)
	session.minute = 17 * 60 + 10
	await frames(2)
	check(game.hud.clock_label.text.contains("ESCURECER") and game.hint_label.text.contains("escurecer"), "dusk is warned before darkness through HUD and notice")
	var daylight: float = game.sight_range("walker")
	session.minute = 18 * 60
	await frames(2)
	check(session.is_night() and game.sight_range("walker") > daylight and game.night_overlay.color.a > 0.1, "night visibly darkens the outing and raises infected awareness")
	var finds_before: int = game.generated_finds
	game.find_progress = 359.99
	await frames(3)
	check(game.generated_finds == finds_before + 1 and not food.visible, "time produces one small new find without refilling previously looted locations")
	game.player.health = 40
	session.health = 40
	session.hunger = 50
	session.thirst = 90
	await frames(100)
	check(game.player.health == 40, "natural healing is disabled unless both needs exceed fifty percent")
	session.hunger = 90
	await frames(270)
	check(game.player.health > 40, "well-fed hydrated survivor slowly recovers without instant healing")
	var survivor_stash: Dictionary = session.stash.duplicate()
	session.inventory.scrap = 3
	game.player.immunity = 0
	game.player.take_damage(1000)
	await frames(3)
	check(game.finished and session.bag_count() == 0 and session.stash == survivor_stash, "death loses carried cargo but preserves deposited resources")
	await tap(KEY_ENTER)
	await frames(2)
	check(game.is_home() and not game.finished and session.handling_level == 1 and session.collected.has(id), "death recovery preserves upgrades and world depletion instead of restarting the world")
	check(game.hud.home_panel.visible and not game.ending_panel.visible, "recovery restores the actual shelter interface")
	var deceased = game.enemies[0]
	var deceased_id: String = deceased.get_meta("id")
	deceased.health = 0
	game._remove_if_dead(deceased)
	await frames(2)
	# Explicit path avoids ever reading or writing the user's existing saves.
	var save_path := "res://output/validation/expedition-fixture.json"
	check(game.save_game(save_path) == OK, "shelter checkpoint serializes actual world and survival state")
	check(game.save_game(save_path) == OK, "owned shelter checkpoint can be updated atomically without stale temporary files")
	var saved_count: int = session.stash.water
	session.stash.water = 0
	var load_error: Error = game.load_game(save_path)
	check(load_error == OK and game.session.stash.water == saved_count and game.session.collected.has(id), "checkpoint load restores the integrated stash and depleted resource IDs")
	var revived := false
	for enemy in game.enemies:
		if enemy.get_meta("id") == deceased_id:
			revived = true
	check(not revived and game.dead_infected.has(deceased_id) and game.generated_finds == finds_before + 1, "checkpoint preserves killed infected and new-find progression")
	var broken_file := FileAccess.open(save_path, FileAccess.WRITE)
	broken_file.store_string('{"format":"santa-luz-survival","world":{"magazine":-4}}')
	broken_file.close()
	var intact_stock: Dictionary = game.session.stash.duplicate()
	check(game.load_game(save_path) != OK and game.session.stash == intact_stock and game.is_home(), "invalid checkpoint is rejected without partial world mutation")
	DirAccess.remove_absolute(save_path)
	done()
