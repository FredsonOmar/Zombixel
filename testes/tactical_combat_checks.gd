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

func key(code: Key, down: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.keycode = code
	event.pressed = down
	Input.parse_input_event(event)

func tap(code: Key) -> void:
	key(code, true)
	await frames(2)
	key(code, false)
	await frames(2)

func pointer_aim(target: Vector3) -> void:
	await frames(3)
	var event := InputEventMouseMotion.new()
	event.position = game.camera.unproject_position(target)
	event.global_position = event.position
	root.push_input(event, true)
	await frames(2)

func done() -> void:
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _run() -> void:
	create_timer(40).timeout.connect(func(): push_error("TACTICAL COMBAT TIMEOUT"); quit(1))
	game = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(game)
	current_scene = game
	await frames(4)
	check(game.has_method("request_dodge"), "live survivor exposes the short stamina-funded dodge")
	if not game.has_method("request_dodge"):
		done()
		return
	game.start_outing()
	for enemy in game.enemies:
		enemy.set_physics_process(false)
	game.player.position = Vector3(-1, 0, 9)
	await pointer_aim(game.player.position + Vector3(1, 0, 0))
	var before: Vector3 = game.player.position
	var energy: float = game.stamina
	await tap(KEY_Q)
	check(game.dodge_remaining > 0 and game.stamina < energy - 20, "Q spends vigor and starts a short dodge")
	await frames(16)
	check(game.player.position.x > before.x + 0.9 and game.dodge_remaining == 0, "dodge progresses through collision movement and ends promptly")
	game.stamina = 0
	await tap(KEY_Q)
	check(game.dodge_remaining == 0, "exhaustion prevents a free second dodge")
	await frames(60)
	check(game.stamina >= 12, "survivor recovers the vigor needed for a paid swing after exhaustion")
	var enemy = game.enemies[0]
	game.player.position = Vector3(0, 0, 8)
	enemy.position = game.player.position + Vector3(1, 0, 0)
	await pointer_aim(enemy.position)
	check(game.player.aim_direction.dot(Vector3.RIGHT) > 0.98, "viewport mouse input aims the actual melee direction at the intended enemy")
	enemy.alert_state = "idle"
	await tap(KEY_SPACE)
	check(enemy.health == enemy.max_health, "brief visible melee preparation cannot deal immediate damage")
	await frames(12)

	check(enemy.knockdown_time > 0 and enemy.health == enemy.max_health - 25, "a melee impact can knock a surviving walker down")
	await frames(25)
	await tap(KEY_E)
	check(game.melee.mode == "finish" and enemy.health > 0, "E begins a vulnerable grounded finisher with no instant kill")
	game.player.immunity = 0
	game.player.take_damage(1)
	await frames(2)
	check(game.melee.mode == "idle" and game.enemies.has(enemy), "being hit interrupts grounded finishing without killing the target")
	await frames(15)
	enemy.knock_down(3.5)
	var before_finish_count: int = game.enemies.size()
	await tap(KEY_E)
	await frames(70)
	check(not is_instance_valid(enemy) and game.enemies.size() == before_finish_count - 1 and game.melee.mode == "idle", "uninterrupted ground finisher completes with the held melee weapon")
	var target = game.find_infected("walker")
	game.player.position = Vector3(0, 0, 8)
	target.position = Vector3(1, 0, 8)
	target.aim_at(target.position + Vector3(1, 0, 0))
	target.alert_state = "idle"
	game.player.stun_time = 0
	key(KEY_CTRL, true)
	await tap(KEY_E)
	check(game.melee.mode == "stealth", "crouched approach behind an unaware enemy begins stealth execution")
	# Detection by the victim interrupts the real execution.
	target.alert_state = "chase"
	await frames(2)
	check(game.melee.mode == "struggle" and game.melee.prompt().contains("[E]"), "interrupted stealth execution becomes a same-button struggle with a clear prompt")
	await tap(KEY_M)
	check(not game.map_open and game.melee.mode == "struggle", "opening the map cannot cancel or bypass an interrupted-execution struggle")
	var progress: float = game.melee.struggle_progress
	key(KEY_E, true)
	await frames(25)
	key(KEY_E, false)
	await frames(2)
	check(game.melee.mode == "struggle" and game.melee.struggle_progress < progress + 0.2, "holding the button cannot substitute for repeated presses")
	for _i in range(8):
		if game.melee.mode == "struggle":
			await tap(KEY_E)
	check(game.melee.mode == "idle" and target.knockdown_time > 0, "winning the struggle knocks the infected down instead of killing it automatically")
	key(KEY_CTRL, false)
	var special = game.find_infected("special")
	if special == null:
		special = game.spawn_special(Vector3(4, 0, 8))
	check(special != null and special.infected_type == "special" and special.status.text.is_empty() and special.chase_speed > 4.6, "special is fast and recognizable by altered silhouette, not a type label or unique sound")
	special.set_physics_process(false)
	special.receive_melee(1)
	check(special.knockdown_time == 0, "special withstands a blow that knocks an ordinary walker down")
	check(game.spawn_special(Vector3(-4, 0, 8)) == null, "special spawn eligibility excludes the residential sector")
	game.player.position = target.position - Vector3(1, 0, 0)
	target.knockdown_time = 0
	target.alert_state = "idle"
	target.aim_at(target.position + Vector3(1, 0, 0))
	key(KEY_CTRL, true)
	await tap(KEY_E)
	target.alert_state = "chase"
	await frames(2)
	await frames(220)
	check(game.melee.mode == "idle" and game.player.health < 100, "losing a struggle releases control and applies its attack penalty")
	key(KEY_CTRL, false)
	game.player.immunity = 0
	game.player.take_damage(1000)
	await frames(2)
	await tap(KEY_ENTER)
	check(game.is_home() and game.melee.mode == "idle" and game.dodge_remaining == 0, "ordinary death resets transient combat states without replacing the protagonist")
	done()
