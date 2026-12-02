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

func finish() -> void:
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	print("PROVISION EDGE %s: %d passed, %d failed" % ["PASS" if failed.is_empty() else "FAIL", passed.size(), failed.size()])
	quit(0 if failed.is_empty() else 1)

func frames(count: int) -> void:
	for _i in range(count):
		await physics_frame

func key(code: Key, down: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.keycode = code
	event.pressed = down
	Input.parse_input_event(event)

func quick_tap(code: Key) -> void:
	key(code, true)
	key(code, false)

func attack_then_item(code: Key) -> void:
	# No await: attack press/release and item press/release precede one tick.
	quick_tap(KEY_SPACE)
	quick_tap(code)

func _run() -> void:
	create_timer(30).timeout.connect(func():
		check(false, "watchdog: provision edge checks completed within 30 seconds")
		finish()
	)
	game = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(game)
	current_scene = game
	await frames(4)
	game.start_outing()
	for enemy in game.enemies:
		enemy.set_physics_process(false)
	game.player.position = Vector3(-1, 0, 9)
	await frames(4)
	check(not game.is_home() and not game.controls_blocked(), "fixture uses the live expedition scene outside shelter")
	await provision_edge("food", KEY_1)
	await provision_edge("water", KEY_2)
	await treatment_edge("medicine", KEY_3)
	await treatment_edge("cure", KEY_4)
	finish()

func provision_edge(kind: String, code: Key) -> void:
	game.session.hunger = 30
	game.session.thirst = 40
	game.session.inventory[kind] = 2
	game.stamina = 70
	await frames(2)
	check(game.player.attack_time == 0 and not game.player.attack_pending and game.player.cooldown == 0, kind + ": attack starts from recovered state")
	var tick := Engine.get_physics_frames()
	var energy: float = game.stamina
	attack_then_item(code)
	check(Engine.get_physics_frames() == tick and not Input.is_action_pressed("attack") and game.player.attack_time == 0, kind + ": complete attack tap and item tap arrive before the next physics tick")
	print("EDGE ", kind, " inventory=", game.session.inventory[kind], " attack_pending=", game.player.attack_pending, " attack_time=", game.player.attack_time)
	# parse_input_event is buffered; inspect only after real event delivery.
	await frames(2)
	check(game.session.inventory[kind] == 2, kind + ": released attack edge blocks consumption without spending the item")
	check(game.hud.notice_label.text.contains("Comida/água:"), kind + ": blocked edge shows provision feedback")
	print("SWING ", kind, " inventory=", game.session.inventory[kind], " attack_pending=", game.player.attack_pending, " attack_time=", game.player.attack_time)
	check(game.player.attack_pending and game.player.attack_time > 0 and game.stamina < energy - 8, kind + ": real physics starts and funds the swing despite the released attack key")
	await frames(45)
	check(game.player.attack_time == 0 and not game.player.attack_pending and game.player.cooldown == 0, kind + ": swing and cooldown finish without a stuck input")
	if kind == "food":
		game.session.hunger = 20
	else:
		game.session.thirst = 20
	var remaining: int = game.session.inventory[kind]
	var reserve: float = game.session.hunger if kind == "food" else game.session.thirst
	quick_tap(code)
	await frames(2)
	var restored: float = game.session.hunger if kind == "food" else game.session.thirst
	check(game.session.inventory[kind] == remaining - 1 and restored > reserve + 30, kind + ": next manual attempt after recovery consumes once and restores its reserve")

func treatment_edge(kind: String, code: Key) -> void:
	game.session.hunger = 30
	game.session.thirst = 40
	game.player.health = 40
	game.session.health = 40
	game.session.inventory[kind] = 2
	game.session.immunity_minutes = 0
	game.session.infection = 1 if kind == "cure" else 0
	game.stamina = 70
	await frames(45)
	attack_then_item(code)
	await frames(2)
	check(game.session.inventory[kind] == 1, kind + ": portable treatment remains consumable on the released attack edge")
	check(game.player.health == 75 if kind == "medicine" else game.session.infection == 0 and game.session.immunity_minutes > 0, kind + ": treatment applies its real healing effect")
	check(game.player.attack_pending and game.player.attack_time > 0, kind + ": treatment does not cancel the actual physics swing")
	# The existing exception must also remain valid once combat is active.
	game.player.health = 40
	game.session.health = 40
	if kind == "cure":
		game.session.infection = 1
		game.session.immunity_minutes = 0
	quick_tap(code)
	await frames(2)
	check(game.session.inventory[kind] == 0 and (game.player.health == 75 if kind == "medicine" else game.session.infection == 0), kind + ": portable treatment remains usable during the active swing")
	await frames(45)
