extends SceneTree

var game
var target_path := "res://output/validation"
var motion_durations: Array[float] = []
var previous_motion_frame := 0

func _initialize() -> void:
	call_deferred("_run")

func frames(count: int) -> void:
	for _i in range(count):
		await physics_frame

func capture(label: String) -> void:
	RenderingServer.force_draw()
	await RenderingServer.frame_post_draw
	var error := root.get_texture().get_image().save_png(target_path.path_join(label + ".png"))
	if error != OK:
		push_error("Campaign capture failed: " + error_string(error))
		quit(1)
	if label.begins_with("campaign-motion-"):
		var now := Engine.get_physics_frames()
		motion_durations.append((now - previous_motion_frame) * 1000.0 / 60.0)
		previous_motion_frame = now

func key(code: Key, pressed: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.keycode = code
	event.pressed = pressed
	Input.parse_input_event(event)

func tap(code: Key) -> void:
	key(code, true)
	await frames(2)
	key(code, false)
	await frames(2)

func _run() -> void:
	create_timer(60).timeout.connect(func(): push_error("Campaign capture timeout"); quit(1))
	game = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(game)
	current_scene = game
	await frames(6)
	await capture("campaign-home")
	game.start_outing()
	for enemy in game.enemies:
		enemy.set_physics_process(false)
	game.player.position = Vector3(-5, 0, 8)
	Input.action_press("move_right")
	Input.action_press("move_down")
	await frames(70)
	Input.action_release("move_right")
	Input.action_release("move_down")
	await frames(3)
	game.exploration.set_waypoint(Vector2(13, 12))
	await tap(KEY_M)
	await capture("campaign-map")
	await tap(KEY_M)
	game.session.award_xp("explore", 80)
	await tap(KEY_K)
	await capture("campaign-skills")
	await tap(KEY_K)
	game.player.position = Vector3(0, 0, 9)
	game.player.aim_at(Vector3(4, 0, 9))
	var special = game.find_infected("special")
	if special == null:
		special = game.spawn_special(Vector3(4, 0, 9))
	special.position = Vector3(4, 0, 9)
	special.set_physics_process(false)
	await frames(4)
	await capture("campaign-special")
	previous_motion_frame = Engine.get_physics_frames()
	for index in range(12):
		if index == 0:
			key(KEY_Q, true)
		if index == 1:
			key(KEY_Q, false)
		await frames(3)
		await capture("campaign-motion-%02d" % index)
	var victim = game.find_infected("walker")
	victim.position = game.player.position + Vector3(1, 0, 0)
	victim.aim_at(victim.position + Vector3(1, 0, 0))
	victim.alert_state = "idle"
	key(KEY_CTRL, true)
	await tap(KEY_E)
	victim.alert_state = "chase"
	await frames(3)
	await capture("campaign-struggle")
	previous_motion_frame = Engine.get_physics_frames()
	for index in range(12, 36):
		if game.melee.mode == "struggle":
			await tap(KEY_E)
		elif is_instance_valid(victim) and victim.knockdown_time > 0 and game.melee.mode == "idle":
			await tap(KEY_E)
		await frames(3)
		await capture("campaign-motion-%02d" % index)
	key(KEY_CTRL, false)
	await frames(80)
	game.session.try_infect(0)
	game.player.position = game.BASE + Vector3(0, 0, 0.6)
	game.interact_nearest()
	await frames(3)
	if not game.is_home():
		push_error("Infected shelter capture did not return to shelter")
		quit(1)
		return
	await capture("campaign-infected-home")
	game.session.infection = 99.9999
	await frames(5)
	await capture("campaign-permadeath")
	var manifest := FileAccess.open(target_path.path_join("campaign-motion.json"), FileAccess.WRITE)
	if manifest == null:
		push_error("Cannot write motion timing manifest")
		quit(1)
		return
	manifest.store_string(JSON.stringify({"frames": 36, "durations_ms": motion_durations}))
	manifest.close()
	print("CAMPAIGN GRAPHICAL CAPTURES COMPLETE")
	quit(0)
