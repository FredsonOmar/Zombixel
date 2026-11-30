extends "res://testes/ally_travel_rescue_checks.gd"
## Graphical captures of the same verified production encounter, not generated art.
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
	var point: Vector3 = game.allies.records.rescue_fixture.position
	game.camera.position = point + Vector3(8, 10, 8)
	game.camera.look_at(point + Vector3(0, 0.6, 0), Vector3.UP)
	if label != "05-human-captors": game.hud.show_tab("allies")
	game.hud.refresh()
	for i in range(3): await process_frame
	RenderingServer.force_draw()
	check(root.get_texture().get_image().save_png(OUTPUT + label + ".png") == OK, "actual graphical rescue capture: " + label)
	game.hud.close_panels()
