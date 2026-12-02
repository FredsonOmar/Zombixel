extends SceneTree

var game
var destination := "res://output/validation"

func _initialize() -> void:
	call_deferred("_run")

func frames(count: int) -> void:
	for _i in range(count):
		await physics_frame

func screenshot(name_value: String) -> void:
	RenderingServer.force_draw()
	await RenderingServer.frame_post_draw
	var error := root.get_texture().get_image().save_png(destination.path_join(name_value + ".png"))
	if error != OK:
		push_error("Capture failed: " + error_string(error))
		quit(1)

func key(code: Key, down: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.keycode = code
	event.pressed = down
	Input.parse_input_event(event)

func _run() -> void:
	create_timer(55).timeout.connect(func(): push_error("GRAPHICAL CAPTURE TIMEOUT"); quit(1))
	game = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(game)
	current_scene = game
	await frames(12)
	await screenshot("survival-shelter")
	game.hud.destination_buttons[0].pressed.emit()
	await frames(5)
	for enemy in game.enemies:
		enemy.set_physics_process(false)
	await screenshot("survival-outing")
	key(KEY_D, true)
	for index in range(12):
		await frames(4)
		await screenshot("motion-%02d" % index)
	key(KEY_D, false)
	await frames(3)
	var enemy = game.enemies[0]
	enemy.position = game.player.position + Vector3(1.0, 0, 0)
	game.player.aim_at(enemy.position)
	key(KEY_SPACE, true)
	await frames(2)
	key(KEY_SPACE, false)
	for index in range(10):
		await frames(3)
		await screenshot("motion-%02d" % (12 + index))
	game.session.minute = 18 * 60
	await frames(3)
	await screenshot("survival-night")
	game.player.take_damage(1000)
	await frames(3)
	await screenshot("survival-defeat")
	print("GRAPHICAL CAPTURES COMPLETE ", destination)
	quit(0)
