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

func capture_frame(filename: String) -> void:
	if DisplayServer.get_name() == "headless":
		return
	await process_frame
	RenderingServer.force_draw()
	var image := root.get_texture().get_image()
	var error := image.save_png("res://output/validation/" + filename)
	if error != OK:
		push_error("NEEDS CAPTURE FAILED: " + error_string(error))
		quit(1)

func _run() -> void:
	create_timer(45).timeout.connect(func(): push_error("NEEDS EFFORT TIMEOUT"); quit(1))
	game = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(game)
	current_scene = game
	await frames(4)
	game.start_outing()
	for enemy in game.enemies:
		enemy.set_physics_process(false)
	game.player.position = Vector3(-1, 0, 9)
	game.session.health = 80
	game.player.health = 80
	game.session.hunger = 30
	game.session.thirst = 40
	game.stamina = 100
	await frames(4)
	check(game.stamina < 100 and game.player.health == 80, "low reserves reduce available vigor before damaging health")
	check(game.hud.campaign_label.text.contains("VIGOR %03d/" % game.stamina), "live HUD shows current vigor and its needs-limited maximum")
	await capture_frame("needs-vigor-limited.png")
	game.session.inventory.food = 2
	game.session.inventory.water = 2
	var food: int = game.session.inventory.food
	var water: int = game.session.inventory.water
	key(KEY_D, true)
	await frames(4)
	var position_before: Vector3 = game.player.position
	await tap(KEY_1)
	await tap(KEY_2)
	check(game.player.position.distance_to(position_before) > 0.1 and game.session.inventory.food == food - 1 and game.session.inventory.water == water - 1, "manual food and water are usable through real keys while walking")
	key(KEY_SHIFT, true)
	await frames(4)
	food = game.session.inventory.food
	water = game.session.inventory.water
	await tap(KEY_1)
	await tap(KEY_2)
	check(game.session.inventory.food == food and game.session.inventory.water == water and game.hud.notice_label.text.contains("Comida/água:"), "running blocks provisions with feedback without consuming either item")
	await capture_frame("needs-consumption-blocked.png")
	key(KEY_SHIFT, false)
	key(KEY_D, false)
	await frames(4)
	# Both inputs arrive before the next physics tick: cannot eat on the attack edge.
	key(KEY_SPACE, true)
	await tap(KEY_1)
	key(KEY_SPACE, false)
	check(game.session.inventory.food == food and game.player.attack_time > 0, "melee preparation blocks food even when provision input shares the attack's first frame")
	await tap(KEY_2)
	check(game.session.inventory.water == water, "melee recovery also blocks drinking")
	await frames(40)
	game.magazine = 1
	game.session.inventory.ammo = 1
	await tap(KEY_R)
	await tap(KEY_1)
	check(game.reload_remaining > 0 and game.session.inventory.food == food, "vulnerable manual reload cannot be combined with eating")
	await frames(145)
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.position = Vector2(320, 220)
	click.pressed = true
	root.push_input(click, true)
	click = click.duplicate()
	click.pressed = false
	root.push_input(click, true)
	await tap(KEY_2)
	check(game.shot_cooldown > 0 and game.session.inventory.water == water, "firing and shot recovery cannot be combined with drinking")
	await frames(35)
	var target = game.enemies[0]
	target.position = game.player.position + Vector3(0.8, 0, 0)
	target.knock_down(4)
	await tap(KEY_E)
	await tap(KEY_1)
	check(game.melee.mode == "finish" and game.session.inventory.food == food, "contextual execution blocks food without cancelling the vulnerable action")
	game.melee.interrupt()
	await frames(4)
	game.session.inventory.cure = 1
	game.session.try_infect(0)
	await tap(KEY_Q)
	await tap(KEY_4)
	check(game.session.infection == 0 and game.session.inventory.cure == 0, "provision restriction does not block portable infection treatment during danger")
	await frames(20)
	game.session.hunger = 10
	game.session.thirst = 10
	game.session.health = 80
	game.player.health = 80
	await frames(30)
	check(game.player.health == 80 and game.stamina <= 60, "noncritical hunger and thirst limit vigor without health loss")
	game.session.thirst = 0
	await frames(100)
	check(game.player.health < 80, "critical depleted reserve still damages health through the production survival tick")
	game.session.hunger = 20
	game.session.thirst = 20
	game.session.inventory.food = 1
	game.session.inventory.water = 1
	await tap(KEY_1)
	await tap(KEY_2)
	await frames(8)
	check(game.session.inventory.food == 0 and game.session.inventory.water == 0 and game.stamina > 50, "manual consumption restores capacity and recovery without automatic consumption")
	game.player.immunity = 0
	game.player.take_damage(1000)
	await frames(2)
	await tap(KEY_ENTER)
	game.start_outing()
	game.session.inventory.food = 1
	game.session.hunger = 20
	await tap(KEY_1)
	check(not game.finished and game.session.inventory.food == 0 and game.session.hunger > 50, "ordinary death and return leave provision controls usable instead of latched in combat")
	await effort_flow()
	await modal_effort_flow()
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func effort_flow() -> void:
	game.magazine = 2
	game.session.hunger = 100
	game.session.thirst = 100
	game.stamina = 70
	game.player.position = Vector3(-1, 0, 9)
	key(KEY_D, true)
	key(KEY_SHIFT, true)
	var before: Vector3 = game.player.position
	await frames(30)
	check(game.stamina < 65 and game.player.position.distance_to(before) > 1.5, "actual sprint movement spends vigor instead of regenerating it during the effort")
	var mouse := InputEventMouseButton.new()
	mouse.button_index = MOUSE_BUTTON_LEFT
	mouse.position = Vector2(320, 220)
	mouse.pressed = true
	var rounds: int = game.magazine
	root.push_input(mouse, true)
	mouse = mouse.duplicate()
	mouse.pressed = false
	root.push_input(mouse, true)
	await frames(2)
	check(game.magazine == rounds - 1, "effort restrictions do not remove the existing ability to fire while running")
	key(KEY_SHIFT, false)
	key(KEY_D, false)
	await frames(35)
	game.stamina = 40
	key(KEY_D, true)
	await frames(20)
	var moving_gain: float = game.stamina - 40
	key(KEY_D, false)
	game.stamina = 40
	await frames(20)
	check(game.stamina - 40 > moving_gain * 1.5 and moving_gain > 0, "stopping restores vigor faster than walking")
	game.stamina = 0
	var wear: float = game.session.melee_durability
	await tap(KEY_SPACE)
	check(not game.player.attack_pending and game.player.attack_time == 0 and game.session.melee_durability == wear, "exhaustion denies a new common swing without damaging the weapon")
	await frames(65)
	var energy: float = game.stamina
	await tap(KEY_SPACE)
	check(game.player.attack_pending and game.stamina < energy - 8, "recovered vigor funds one real common swing at preparation start")
	var during_swing: float = game.stamina
	await frames(8)
	check(game.stamina <= during_swing + 0.01, "vigor cannot regenerate during melee preparation and impact")
	await frames(30)
	game.stamina = 1
	key(KEY_D, true)
	key(KEY_SHIFT, true)
	await frames(25)
	check(game.player.velocity.length() < game.player.walk_speed * 1.1, "an exhausted sprint falls back to walking rather than repeatedly granting free speed")
	game.session.inventory.water = 1
	await tap(KEY_2)
	check(game.session.inventory.water == 0, "walking after sprint exhaustion permits drinking even if Shift remains held")
	key(KEY_SHIFT, false)
	key(KEY_D, false)
	await frames(30)
	var recovered: float = game.stamina
	key(KEY_D, true)
	key(KEY_SHIFT, true)
	await frames(8)
	check(game.player.velocity.length() > game.player.walk_speed * 1.4 and game.stamina < recovered, "release and recovery permit a later sprint with a fresh vigor cost")
	key(KEY_SHIFT, false)
	key(KEY_D, false)

func modal_effort_flow() -> void:
	await frames(4)
	game.stamina = 50
	game.player.position = Vector3(-1, 0, 9)
	key(KEY_D, true)
	key(KEY_SHIFT, true)
	await frames(8)
	await tap(KEY_ESCAPE)
	var energy: float = game.stamina
	var clock: float = game.session.minute
	var position_before: Vector3 = game.player.position
	await frames(20)
	check(game.paused and game.stamina == energy and game.session.minute == clock and game.player.position == position_before, "pause during sprint freezes vigor time and movement without silently refilling effort")
	await tap(KEY_ESCAPE)
	await frames(8)
	check(not game.paused and game.player.position.distance_to(position_before) > 0.4 and game.stamina < energy, "resuming pause preserves effort costs and movement rather than latching sprint off")
	await tap(KEY_M)
	energy = game.stamina
	clock = game.session.minute
	position_before = game.player.position
	await frames(20)
	check(game.map_open and game.player.position.distance_to(position_before) < 0.01 and game.stamina > energy and game.session.minute > clock, "map stops sprint and allows stationary recovery without pausing the exposed world")
	await tap(KEY_M)
	await frames(8)
	check(not game.map_open and game.player.position.distance_to(position_before) > 0.4 and game.player.sprinting, "closing map restores live controls without leaving stale sprint or effort state")
	key(KEY_SHIFT, false)
	key(KEY_D, false)
