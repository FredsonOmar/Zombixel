extends SceneTree
## Approved paper map presentation through genuine Control mouse events.
var passed: Array[String] = []
var failed: Array[String] = []
func _initialize() -> void: call_deferred("run")
func check(ok: bool, title: String) -> void:
	(passed if ok else failed).append(title)
	print(("PASS " if ok else "FAIL ") + title)
func pointer(button: MouseButton, at: Vector2) -> void:
	var motion := InputEventMouseMotion.new()
	motion.position = at
	motion.global_position = at
	root.push_input(motion, true)
	await process_frame
	for pressed: bool in [true, false]:
		var e := InputEventMouseButton.new()
		e.position = at
		e.global_position = at
		e.button_index = button
		e.pressed = pressed
		root.push_input(e, true)
		await process_frame
func run() -> void:
	create_timer(45).timeout.connect(func(): push_error("CARTOGRAPHY UI TIMEOUT"); quit(1))
	root.content_scale_size = Vector2i(640, 360)
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	root.size = Vector2i(1280, 720)
	if DisplayServer.get_name() != "headless":
		root.set_flag(Window.FLAG_NO_FOCUS, true)
		root.mouse_passthrough = true
	var model = load("res://codigo/mundo/campaign_map.gd").new()
	var layout = load("res://codigo/mundo/world_layout.gd").new()
	layout.generate(17321)
	model.configure(layout)
	var view = load("res://codigo/mundo/campaign_map_view.gd").new()
	view.model = model
	view.position = Vector2(12, 16)
	root.add_child(view)
	await process_frame
	check(view.size.x >= 600 and view.size.y >= 320, "opened physical paper map occupies almost the entire gameplay viewport")
	check(view.get("_paper_texture") is Texture2D and view.get("_handwriting") is GDScript and view._handwriting.has_method("draw_label"), "paper consultation uses authored worn-sheet artwork and portable handwritten place-name strokes")
	var north: Vector2 = view.world_to_map(Vector2(0, -1000))
	view.heading = 1.8
	view.refresh()
	check(view.world_to_map(Vector2(0, -1000)).is_equal_approx(north), "whole map keeps north up regardless of player heading")
	var anchor: Vector2 = view.position + view.map_content_rect.get_center()
	var before: Vector2 = view.map_to_world(view.map_content_rect.get_center())
	await pointer(MOUSE_BUTTON_WHEEL_UP, anchor)
	check(view.zoom == 1.0 and view.map_to_world(view.map_content_rect.get_center()) == before, "mouse wheel cannot zoom the whole-world map")
	var motion := InputEventMouseMotion.new()
	motion.position = anchor
	motion.relative = Vector2(30, 10)
	motion.button_mask = MOUSE_BUTTON_MASK_MIDDLE
	view._gui_input(motion)
	check(view.map_to_world(view.map_content_rect.get_center()) == before, "drag cannot pan the fixed whole-world map")
	var candidate := Vector2(-2500, -2500)
	var pixel: Vector2 = view.position + view.world_to_map(candidate)
	await pointer(MOUSE_BUTTON_LEFT, pixel)
	check(model.waypoints.is_empty() and view.has_pending_destination, "first real click selects unknown area without revealing or saving it")
	await pointer(MOUSE_BUTTON_LEFT, pixel)
	check(model.waypoints.size() == 1 and model.active_destination == 0, "second real click confirms the single destination")
	for i: int in range(9): model.add_waypoint(Vector2(800 + i * 160, 2200))
	view.refresh()
	candidate = Vector2(2700, -2700)
	pixel = view.position + view.world_to_map(candidate)
	await pointer(MOUSE_BUTTON_LEFT, pixel)
	await pointer(MOUSE_BUTTON_LEFT, pixel)
	check(model.waypoints.size() == 10 and view.get("replacement_pending") == true, "eleventh confirmed point requires explicit replacement choice")
	var choices_fit: bool = true
	for button: Button in view._replacement_buttons:
		choices_fit = choices_fit and Rect2(Vector2.ZERO, view.size).encloses(button.get_rect())
		if not Rect2(Vector2.ZERO, view.size).encloses(button.get_rect()):
			print("CHOICE_BOUNDS ", button.get_rect(), " minimum=", button.get_minimum_size())
	check(choices_fit, "every real replacement button stays within the paper viewport after theme minimum sizing")
	if view.has_method("replace_selected_waypoint"):
		var preserved: Vector2 = model.waypoints[0]
		view.replace_selected_waypoint(4)
		check(model.waypoints.size() == 10 and model.waypoints[0] == preserved and model.waypoints[4].distance_to(candidate) < 0.1 and model.active_destination == 4, "chosen replacement changes only that mark and keeps a single active destination")
	else:
		check(false, "replacement exposes an explicit selectable action")
	check(model.visited.is_empty() and model.discovered.is_empty(), "arbitrary markers never reveal streets buildings or terrain")
	var mini = load("res://codigo/mundo/campaign_map_view.gd").new()
	mini.minimap = true
	mini.model = model
	mini.heading = PI / 2
	mini.position = Vector2(0, 0)
	root.add_child(mini)
	await process_frame
	if model.get("minimap_rotates") != null:
		model.minimap_rotates = false
		mini.refresh()
		check((mini.world_to_map(Vector2(0, -10)) - mini.world_to_map(Vector2.ZERO)).y < 0, "north-up minimap preference keeps north on top")
		model.minimap_rotates = true
		mini.refresh()
		check((mini.world_to_map(Vector2(-10, 0)) - mini.world_to_map(Vector2.ZERO)).y < 0, "rotating minimap preference puts facing direction on top")
	else:
		check(false, "saved minimap orientation preference is available")
	if mini.get("has_physical_map") != null:
		mini.has_physical_map = false
		mini.refresh()
		check(mini.visible and mini.get_display_data().pois.is_empty(), "missing physical item leaves minimap shell visible without cartographic consultation")
	else:
		check(false, "minimap separates shell visibility from carried map consultation")
	mini.queue_free()
	view.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
