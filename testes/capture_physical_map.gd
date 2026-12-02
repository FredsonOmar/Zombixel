extends SceneTree
## Graphical evidence from the real production scene, manufactured with UI input.
var game
var checks: Array[String] = []
var failures: Array[String] = []
func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	print(("PASS " if ok else "FAIL ") + label)
	(checks if ok else failures).append(label)
func frames(count: int) -> void:
	for _i in range(count): await physics_frame
	await process_frame
func click(point: Vector2) -> void:
	for pressed: bool in [true, false]:
		var event := InputEventMouseButton.new()
		event.position = point
		event.button_index = MOUSE_BUTTON_LEFT
		event.pressed = pressed
		root.push_input(event, true)
		await frames(2)
func tap(code: Key) -> void:
	for pressed: bool in [true, false]:
		var event := InputEventKey.new()
		event.keycode = code
		event.physical_keycode = code
		event.pressed = pressed
		root.push_input(event, true)
		await frames(2)
func capture(name: String) -> void:
	await frames(3)
	await RenderingServer.frame_post_draw
	check(root.get_texture().get_image().save_png("res://output/validation/physical-map/" + name + ".png") == OK, "fresh real rendered capture: " + name)
func run() -> void:
	root.set_flag(Window.FLAG_NO_FOCUS, true)
	root.mouse_passthrough = true
	await frames(3)
	create_timer(70).timeout.connect(func(): push_error("PHYSICAL MAP CAPTURE TIMEOUT"); quit(1))
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = false
	game.automatic_persistence = false
	game.seed_override = 17321
	root.add_child(game)
	game.hud.set_details_visible(true)
	current_scene = game
	await frames(8)
	DirAccess.make_dir_recursive_absolute("res://output/validation/physical-map")
	await tap(KEY_M)
	check(not game.map_open and game.hud.notice_label.text.to_lower().contains("mapa"), "real shortcut rejects map consultation and explains missing physical item")
	await tap(KEY_I)
	await click(game.hud.nav_buttons.craft.get_global_rect().get_center())
	check(game.hud.active_tab == "craft" and game.hud.craft_map_button.disabled, "actual inventory navigation opens creation with recipe unavailable without materials")
	game.session.inventory.paper = 1
	game.session.inventory.pencil = 1
	game.hud.refresh()
	await frames(3)
	check(not game.hud.craft_map_button.disabled, "real creation button becomes enabled with carried paper and pencil")
	await capture("creation")
	await click(game.hud.craft_map_button.get_global_rect().get_center())
	check(game.session.has_map() and game.session.inventory.paper == 0 and game.session.inventory.pencil == 0, "actual recipe button invokes authoritative crafting and consumes both materials once")
	game.hud.close_panels()
	var poi: Dictionary = game.campaign.layout.buildings[0]
	game.player.position = poi.entrance
	game.campaign.set_position(game.local_identity, game.player.position)
	game.refresh_stream(true)
	game._observe_nearby()
	await tap(KEY_M)
	var target := Vector2(900, -900)
	var point: Vector2 = game.hud.map_panel.global_position + game.hud.map_panel.world_to_map(target)
	await click(point)
	check(game.local_record().map.waypoints.is_empty(), "first real map click only previews the unknown destination")
	await capture("destination-selected")
	await click(point)
	check(game.local_record().map.waypoints.size() == 1 and game.local_record().map.active_destination == 0, "second real map click confirms exactly one active destination")
	await capture("map-confirmed")
	await tap(KEY_M)
	check(game.hud.compass.visible and not game.hud.map_panel.visible, "real in-world HUD displays only the destination arrow after closing the map")
	await capture("compass")
	game.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": checks, "failed": failures}))
	quit(0 if failures.is_empty() else 1)
