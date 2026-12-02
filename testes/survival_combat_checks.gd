extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []
var game

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, message: String) -> void:
	print(("PASS " if ok else "FAIL ") + message)
	if ok:
		passed.append(message)
	else:
		failed.append(message)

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

func done() -> void:
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _run() -> void:
	create_timer(40).timeout.connect(func(): push_error("COMBAT CHECK TIMEOUT"); quit(1))
	if not ResourceLoader.exists("res://cenas/prototipos/survival_prototype.tscn"):
		check(false, "free exploration prototype exists separately from the preserved legacy scene")
		done()
		return
	game = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(game)
	current_scene = game
	await frames(4)
	game.start_outing()
	for enemy in game.enemies:
		enemy.set_physics_process(false)
	check(game.camera.projection == Camera3D.PROJECTION_ORTHOGONAL and game.player.sprite is AnimatedSprite3D, "oblique 3D camera and animated pixel actors are retained")
	var origin := Vector3(-1, 0, 5)
	game.player.position = origin
	key(KEY_D, true)
	await frames(20)
	key(KEY_D, false)
	await frames(3)
	var walked: float = game.player.position.distance_to(origin)
	check(walked > 0.7, "physical D key moves player through the new combat path")
	check(game.player.sprite.animation == "idle_east", "without mouse aiming, movement sets the matching directional animation")
	game.player.position = origin
	key(KEY_SHIFT, true)
	key(KEY_D, true)
	await frames(20)
	key(KEY_D, false)
	key(KEY_SHIFT, false)
	await frames(3)
	check(game.player.position.distance_to(origin) > walked * 1.35 and game.last_noise_radius >= 5.0, "sprinting is faster and emits an investigation noise")
	game.player.position = Vector3(-12, 0, 1.8)
	# Existing sedan extends to x=-10.85; physical approach must be blocked.
	Input.action_press("move_right")
	Input.action_press("move_down")
	await frames(45)
	Input.action_release("move_right")
	Input.action_release("move_down")
	check(game.player.position.x < -10.9, "existing car collision still blocks the survivor")
	var obstacle: Node3D = game.find_child("AbandonedSedan", true, false)
	game.player.position = obstacle.global_position + Vector3(0, 0, 2.2)
	game.player.aim_at(obstacle.global_position)
	await frames(2)
	var wall_bullets: int = game.magazine
	var obstacle_enemy_health: int = game.enemies[0].health
	game.shoot()
	check(game.magazine == wall_bullets - 1 and game.enemies[0].health == obstacle_enemy_health and is_instance_valid(game.tracer), "shooting static scenery terminates at the obstacle without damaging unrelated infected or engine type errors")
	game.player.position = origin
	var enemy = game.enemies[0]
	enemy.position = origin + Vector3(1.1, 0, 0)
	var hp: int = enemy.health
	game.player.aim_at(enemy.position)
	await tap(KEY_SPACE)
	check(enemy.health == hp, "melee windup never damages instantly")
	await frames(10)
	check(enemy.health == hp - 25, "mouse-facing melee applies one timed impact")
	await frames(25)
	check(enemy.health == hp - 25, "one swing cannot apply repeated damage")
	game.magazine = 0
	await tap(KEY_R)
	check(game.reload_remaining > 0.0 and game.magazine == 0, "R starts a vulnerable manual reload without instant ammunition")
	game.shoot()
	check(game.magazine == 0, "firing is blocked during reload")
	var before_health: int = game.player.health
	game.player.take_damage(10)
	check(game.player.health == before_health - 10, "player remains vulnerable while reloading")
	await frames(145)
	check(game.reload_remaining == 0.0 and game.magazine > 0, "reload completes only after its exposed duration")
	game.player.stun_time = 0
	game.shot_cooldown = 0
	game.player.aim_at(enemy.position)
	var bullets: int = game.magazine
	game.shoot()
	check(game.magazine == bullets - 1 and game.last_noise_radius >= 20.0, "gun consumes a scarce round and emits a much louder noise")
	check(not game.enemies.has(enemy), "aimed shot can finish the wounded infected")
	game.session.melee_durability = 4
	game.player.cooldown = 0
	await tap(KEY_SPACE)
	await frames(14)
	check(game.session.melee_durability == 0 and not game.can_melee(), "melee wear reaches breakage and blocks further swings")
	game.session.firearm_durability = 5
	game.shot_cooldown = 0
	game.player.stun_time = 0
	var mouse := InputEventMouseButton.new()
	mouse.button_index = MOUSE_BUTTON_LEFT
	mouse.pressed = true
	mouse.position = Vector2(400, 220)
	Input.parse_input_event(mouse)
	await frames(2)
	mouse = mouse.duplicate()
	mouse.pressed = false
	Input.parse_input_event(mouse)
	check(game.session.firearm_durability == 0, "actual left mouse button fires and can break the firearm")
	var remaining_bullets: int = game.magazine
	game.shot_cooldown = 0
	game.shoot()
	check(game.magazine == remaining_bullets, "broken firearm cannot consume rounds or shoot")
	var runner = game.find_infected("runner")
	var crawler = game.find_infected("crawler")
	check(runner != null and crawler != null and runner.max_health != crawler.max_health, "runner and crawler have distinct resistance")
	game.player.position = Vector3(0, 0, 6)
	runner.position = Vector3(4, 0, 6)
	runner.alert_state = "idle"
	runner.confirm_time = 0
	runner.set_physics_process(true)
	await frames(3)
	check(runner.alert_state == "confirm" and runner.velocity.length() < runner.chase_speed, "runner must confirm a visible target before charging")
	await frames(38)
	check(runner.alert_state == "chase", "confirmed runner progresses into a charge")
	runner.set_physics_process(false)
	var walker = game.find_infected("walker")
	walker.position = Vector3(-4, 0, 8)
	walker.alert_state = "idle"
	walker.set_physics_process(true)
	game.player.position = Vector3(12, 0, 10)
	var noise_origin := Vector3(-2, 0, 8)
	game.emit_noise(noise_origin, 6.0)
	check(walker.alert_state == "investigate" and walker.investigation_target.distance_to(noise_origin) < 0.01, "infected investigates sound origin rather than the invisible player")
	var distance_before: float = walker.position.distance_to(noise_origin)
	await frames(25)
	check(walker.position.distance_to(noise_origin) < distance_before, "sound investigation physically progresses toward its origin")
	walker.set_physics_process(false)
	var sedan: Node3D = game.find_child("AbandonedSedan", true, false)
	game.player.position = sedan.global_position + Vector3(0, 0, 2)
	walker.position = sedan.global_position + Vector3(0, 0, -2)
	await frames(2)
	check(not walker.can_see_player(), "sedan blocks infected line of sight")
	game.player.take_damage(1000)
	await frames(3)
	check(game.finished and game.ending_panel.visible, "lethal damage produces explicit defeat feedback")
	await tap(KEY_ENTER)
	await frames(3)
	check(not game.finished and game.is_home() and game.player.active, "Enter recovers at shelter without resetting the world")
	done()
