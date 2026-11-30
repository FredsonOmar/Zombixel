extends "res://testes/ally_travel_solo_checks.gd"
## Same production traversal, with separate graphical evidence in an isolated copy.
const OUTPUT := "res://output/validation/ally-travel/"
func run() -> void:
	root.set_flag(Window.FLAG_NO_FOCUS, true)
	root.mouse_passthrough = true
	root.content_scale_size = Vector2i(640, 360)
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	root.size = Vector2i(1280, 720)
	DirAccess.make_dir_recursive_absolute(OUTPUT)
	await super.run()
func capture(label: String) -> void:
	game.camera.position = game.player.position + Vector3(9, 12, 9)
	game.camera.look_at(game.player.position + Vector3(0, 0.6, 0), Vector3.UP)
	if label == "03-solo-danger" or label == "04-rescued-to-shelter": game.hud.show_tab("allies")
	game.hud.refresh()
	await frames(4)
	RenderingServer.force_draw()
	check(root.get_texture().get_image().save_png(OUTPUT + label + ".png") == OK, "real graphical ally travel capture: " + label)
	if label != "01-conversation": game.hud.close_panels()
	if label == "03-solo-danger":
		var point: Vector3 = game.allies.records[id].position
		game.camera.position = point + Vector3(9, 12, 9)
		game.camera.look_at(point + Vector3(0, 0.6, 0), Vector3.UP)
		await frames(3)
		RenderingServer.force_draw()
		check(root.get_texture().get_image().save_png(OUTPUT + "03b-physical-threats.png") == OK, "separate actual world capture shows physical encounter actors")
