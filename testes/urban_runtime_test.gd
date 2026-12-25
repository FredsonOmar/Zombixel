extends SceneTree

var failures: Array[String] = []
var passed: Array[String] = []
var game: Node2D

func _initialize() -> void:
	call_deferred("_run")

func check(value: bool, name: String) -> void:
	if value:
		passed.append(name)
		print("PASS ",name)
	else:
		failures.append(name)
		push_error("FAIL " + name)

func frames(count: int) -> void:
	for index in range(count):
		await physics_frame

func key(code: Key, down: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.keycode = code
	event.pressed = down
	Input.parse_input_event(event)

func tap(code: Key) -> void:
	key(code,true)
	await frames(2)
	key(code,false)
	await frames(2)

func _run() -> void:
	create_timer(35).timeout.connect(func(): push_error("TEST TIMEOUT"); quit(2))
	var scene: PackedScene = load("res://cenas/prototipos/urban_street.tscn")
	game = scene.instantiate()
	root.add_child(game)
	current_scene = game
	await frames(5)
	check(game.player.health == 100 and game.enemies.size() == 3, "scene spawns survivor and three infected")
	for enemy in game.enemies:
		enemy.set_physics_process(false)
	if DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
		var image := root.get_texture().get_image()
		var capture := "C:/Users/Freds/AppData/Local/hermes/cache/scratch/urban-runtime-preview.png"
		check(image.save_png(capture) == OK, "runtime screenshot saved")
		print("SCREENSHOT ",capture)
	var start: Vector2 = game.player.position
	key(KEY_D,true)
	await frames(24)
	key(KEY_D,false)
	await frames(2)
	check(game.player.position.x > start.x + 25, "D key moves survivor through physics")
	# Car collision: approach its left footprint at y480.
	game.player.position = Vector2(280,480)
	key(KEY_D,true)
	await frames(45)
	key(KEY_D,false)
	await frames(2)
	check(game.player.position.x < 300, "vehicle blocks walking at its foot-plane")
	# The shelter refuses an unfinished expedition without changing inventory.
	game.player.position = game.BASE
	await tap(KEY_F)
	check(not game.finished and game.player.controls_enabled and game.player.supplies == 0, "shelter refuses early return without locking controls")
	# Collect through the same F path as normal gameplay, without assigning supplies.
	var first: Node2D = game.pickups[0]
	game.player.position = first.position + Vector2(0,10)
	await frames(2)
	var short_press := InputEventKey.new()
	short_press.physical_keycode = KEY_F
	short_press.pressed = true
	var short_release := short_press.duplicate() as InputEventKey
	short_release.pressed = false
	if game.has_method("_unhandled_input"):
		game._unhandled_input(short_press)
		game._unhandled_input(short_release)
	await frames(2)
	check(game.player.supplies == 1 and game.pickups.size() == 3, "urban short press collects exactly once")
	# Restore fixture only if short press was not supported by the old code.
	var remaining_loot: int = 3 - game.player.supplies
	game.player.position = game.pickups[0].position + Vector2(0,10)
	var echo := short_press.duplicate() as InputEventKey
	echo.echo = true
	game._unhandled_input(echo)
	await frames(2)
	check(game.player.supplies == 1, "urban echo cannot collect another resource")
	for index in range(remaining_loot):
		var item: Node2D = game.pickups[0]
		game.player.position = item.position + Vector2(0,10)
		await frames(2)
		await tap(KEY_F)
	check(game.player.supplies == 3 and game.pickups.size() == 1, "F collects three real loot items exactly once")
	check(game.hud.supplies == 3, "HUD reflects collected inventory")
	# Physical combat against a real enemy, then actual AI contact damage.
	game.player.position = Vector2(550,470)
	game.player.facing = Vector2.RIGHT
	var enemy: CharacterBody2D = game.enemies[0]
	enemy.position = Vector2(579,470)
	await frames(2)
	await tap(KEY_SPACE)
	await frames(9)
	check(enemy.health == 25, "space attacks enemy in facing cone")
	await create_timer(0.5).timeout
	await tap(KEY_SPACE)
	await frames(9)
	check(game.enemies.size() == 2 and game.blood.size() == 1, "second strike kills infected and leaves visible aftermath")
	var remaining: CharacterBody2D = game.enemies[0]
	remaining.position = game.player.position + Vector2(0,55)
	remaining.set_physics_process(true)
	var before: float = remaining.position.distance_to(game.player.position)
	await frames(25)
	check(remaining.position.distance_to(game.player.position) < before-5, "infected pursues survivor using physics")
	remaining.position = game.player.position + Vector2(0,12)
	remaining.cooldown = 0
	await frames(3)
	check(game.player.health == 100 and remaining.windup_remaining > 0.0, "enemy warns before contact damage")
	await frames(14)
	check(game.player.health == 100, "no damage before windup ends")
	await frames(1)
	check(game.player.health == 90, "enemy contact applies damage")
	remaining.set_physics_process(false)
	game.player.position = game.BASE
	game.player.attack_pending = true
	game.player.attack_time = 0.30
	await tap(KEY_F)
	check(not game.player.attack_pending and game.player.attack_time == 0.0, "completion cancels a pending melee attack")
	check(game.finished and game.won, "F at pharmacy completes supplied expedition")
	check(not game.player.controls_enabled, "completion locks player controls")
	var all_stopped := true
	for item in game.enemies:
		all_stopped = all_stopped and not item.active
	check(all_stopped, "completion freezes all enemies")
	var final_health: int = game.player.health
	var final_supplies: int = game.player.supplies
	game._enemy_struck(10, game.player.position)
	game._defeated()
	game.interact_nearest()
	check(game.won and game.player.health == final_health and game.player.supplies == final_supplies, "late callbacks cannot change a completed victory")
	var restart_press := InputEventKey.new()
	restart_press.physical_keycode = KEY_R
	restart_press.pressed = true
	var restart_release := restart_press.duplicate() as InputEventKey
	restart_release.pressed = false
	game._unhandled_input(restart_press)
	game._unhandled_input(restart_release)
	await frames(3)
	var fresh: Node2D = current_scene
	check(fresh != game and fresh.player.health == 100 and fresh.player.supplies == 0, "R restarts clean scene")
	fresh.player.immunity = 0
	fresh.player.take_damage(100)
	check(fresh.finished and not fresh.won, "lethal damage opens defeat state")
	check(fresh.hud.health == 0 and fresh.hud.condition.value == 0 and fresh.hud.banner.visible, "defeat synchronizes health HUD immediately")
	fresh._finish(true)
	check(not fresh.won, "late victory cannot replace defeat")
	await tap(KEY_R)
	await frames(3)
	var restarted: Node2D = current_scene
	check(restarted != fresh and not restarted.finished and restarted.player.health == 100 and restarted.pickups.size() == 4 and restarted.enemies.size() == 3 and not restarted.hud.banner.visible, "defeat restart restores world and clears ending HUD")
	print("RESULT ",JSON.stringify({"passed":passed,"failed":failures}))
	quit(0 if failures.is_empty() else 1)
