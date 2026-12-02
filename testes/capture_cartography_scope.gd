extends SceneTree
## Actual production UI and rendered main scene; exploration positions are staged.
var game
var passed: Array[String] = []
var failed: Array[String] = []
const OUTPUT := "res://output/validation/cartography-scope/"
func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)
func frames(n: int) -> void:
	for i: int in range(n): await physics_frame
	await process_frame
func click(at: Vector2) -> void:
	var motion := InputEventMouseMotion.new()
	motion.position = at
	motion.global_position = at
	root.push_input(motion, true)
	await process_frame
	for pressed: bool in [true, false]:
		var event := InputEventMouseButton.new()
		event.position = at
		event.global_position = at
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
func capture(label: String) -> void:
	await frames(3)
	RenderingServer.force_draw()
	var image: Image = root.get_texture().get_image()
	check(not image.is_empty() and image.save_png(OUTPUT + label + ".png") == OK, "fresh production render: " + label)
	if label == "01-no-map":
		var rect: Rect2 = game.hud.minimap.get_global_rect().grow(-8)
		var scale: Vector2 = Vector2(image.get_size()) / Vector2(640, 360)
		var readable: int = 0
		for y: int in range(int(rect.position.y * scale.y), int(rect.end.y * scale.y)):
			for x: int in range(int(rect.position.x * scale.x), int(rect.end.x * scale.x)):
				if image.get_pixel(x, y).r > 0.45: readable += 1
		check(readable > 40, "no-map guidance is visibly rendered above the opaque minimap canvas")
func stage(at: Vector3) -> void:
	game.player.position = at
	game.campaign.set_position(game.local_identity, at)
	game._observe_nearby()
func run() -> void:
	root.set_flag(Window.FLAG_NO_FOCUS, true)
	root.mouse_passthrough = true
	root.content_scale_size = Vector2i(640, 360)
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	root.size = Vector2i(1280, 720)
	create_timer(100).timeout.connect(func(): push_error("CARTOGRAPHY CAPTURE TIMEOUT"); quit(1))
	DirAccess.make_dir_recursive_absolute(OUTPUT)
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = false
	game.automatic_persistence = false
	game.seed_override = 17321
	root.add_child(game)
	current_scene = game
	await frames(8)
	check(game.hud.minimap.visible and not game.hud.minimap.has_physical_map, "actual normal HUD keeps an empty no-map minimap shell")
	await capture("01-no-map")
	await tap(KEY_I)
	await click(game.hud.nav_buttons.craft.get_global_rect().get_center())
	game.session.inventory.paper = 1
	game.session.inventory.pencil = 1
	game.hud.refresh()
	await capture("02-recipe")
	var clock: float = game.campaign.elapsed_minutes
	await click(game.hud.craft_map_button.get_global_rect().get_center())
	check(game.session.has_map() and game.session.inventory.paper == 0 and game.session.inventory.pencil == 0 and game.campaign.elapsed_minutes > clock, "actual recipe click consumes existing materials instantly while world time continues")
	game.hud.close_panels()
	game.player.set_physics_process(false)
	var layout = game.campaign.layout
	var map = game.local_record().map
	var road: Dictionary = layout.road_segments[0]
	var delta: Vector2 = road.b - road.a
	var along: Vector2 = delta.normalized()
	for distance: int in range(0, mini(220, int(delta.length())), 2):
		var point: Vector2 = road.a + along * distance
		stage(Vector3(point.x, layout.height_at(point), point.y))
	var building: Dictionary = layout.buildings[0]
	var room: Dictionary = building.rooms[0]
	var point: Vector2 = room.rect.position + Vector2(0.9, 0.9)
	stage(building.position + Vector3(point.x, int(room.floor) * 3.2, point.y))
	game.refresh_stream(true)
	check(not map.get_recorded_streets().is_empty() and map.discovered.has(building.id) and not map.get_recorded_interiors(building.id, int(room.floor)).is_empty(), "staged real scene positions record only street sections and traversed room patches")
	await capture("03-interior-minimap")
	await tap(KEY_M)
	var target := Vector2(2600, -2600)
	var at: Vector2 = game.hud.map_panel.global_position + game.hud.map_panel.world_to_map(target)
	await click(at)
	check(map.waypoints.is_empty() and game.hud.map_panel.has_pending_destination, "first actual paper-map click selects without committing")
	await click(at)
	check(map.waypoints.size() == 1 and map.active_destination == 0 and game.map_open and not game.simulation_paused(), "second actual click confirms one destination without stopping world")
	await capture("04-paper-map")
	for i: int in range(9): map.add_waypoint(Vector2(-3000 + i * 650, 2600))
	game.hud.refresh()
	target = Vector2(-2500, -2500)
	at = game.hud.map_panel.global_position + game.hud.map_panel.world_to_map(target)
	await click(at)
	await click(at)
	check(map.waypoints.size() == 10 and game.hud.map_panel.replacement_pending, "real eleventh destination confirmation opens explicit replacement choices")
	await capture("05-replacement")
	await click(game.hud.map_panel._replacement_buttons[3].get_global_rect().get_center())
	check(map.waypoints.size() == 10 and map.active_destination == 3 and not game.hud.map_panel.replacement_pending, "real numbered choice replaces exactly selected mark")
	await tap(KEY_M)
	await click(game.hud.map_settings_button.get_global_rect().get_center())
	check(game.hud.active_tab == "settings" and not game.simulation_paused(), "actual gear opens personal minimap settings without pausing world")
	await capture("06-settings")
	game.set_minimap_orientation(false)
	game.hud.close_panels()
	await capture("07-gameplay")
	game.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
