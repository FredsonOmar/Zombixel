extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []

class InputObserver extends Node:
	var mouse_presses: int = 0
	var map_keys: int = 0
	func _unhandled_input(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.pressed:
			mouse_presses += 1
		if event is InputEventKey and event.pressed and event.keycode == KEY_M:
			map_keys += 1

func _initialize() -> void:
	call_deferred("_run")

func check(value: bool, label: String) -> void:
	if value:
		passed.append(label)
		print("PASS ", label)
	else:
		failed.append(label)
		print("FAIL ", label)

func _finish() -> void:
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _run() -> void:
	create_timer(30.0).timeout.connect(func(): quit(1))
	if not FileAccess.file_exists("res://codigo/mundo/exploration_map.gd"):
		check(false, "exploration map model exists")
		_finish()
		return
	var script = load("res://codigo/mundo/exploration_map.gd")
	_test_terrain(script)
	_test_navigation(script)
	_test_persistence(script)
	await _test_panel(script)
	_finish()

func _test_terrain(script) -> void:
	var map = script.new()
	check(map.visited.is_empty() and map.discovered.is_empty() and not map.has_waypoint,
		"new map starts without terrain, places or waypoint")
	check(map.BOUNDS == Rect2(-17.0, -14.0, 34.0, 30.0) and map.cell_size == 1.0,
		"map matches the existing continuous world bounds")
	check(map.visit(Vector3(-8.25, 99.0, 5.25)) == 1 and map.visited.size() == 1,
		"visit reveals only the actual one metre terrain cell")
	check(map.visited.has("8,19") and map.terrain_visited(Vector2(-8.9, 5.9)),
		"terrain cells are bounds-relative x,z indices and ignore height")
	check(not map.terrain_visited(Vector2(-7.9, 5.9)), "adjacent terrain stays unknown without radar reveal")
	check(map.visit(Vector3(-8.8, 0.0, 5.9)) == 0 and map.visited.size() == 1,
		"revisiting the same cell does not award new terrain")
	check(map.visit(Vector3(11.5, 0.0, 1.5)) == 1 and map.visited.size() == 2,
		"travelling reveals destination only, not intervening terrain")
	var count: int = map.visited.size()
	for point in [Vector3(-17.01, 0, 0), Vector3(17, 0, 0), Vector3(0, 0, -14.01),
			Vector3(0, 0, 16), Vector3(NAN, 0, 0), Vector3(0, 0, INF)]:
		check(map.visit(point) == 0 and map.visited.size() == count,
			"invalid or outside visit cannot reveal terrain: " + str(point))
	check(map.visit(Vector3(-17, 0, -14)) == 1 and map.visited.has("0,0"),
		"minimum world corner is included")
	check(map.visit(Vector3(16.999, 0, 15.999)) == 1 and map.visited.has("33,29"),
		"last terrain cell is included without an extra edge cell")

func _test_navigation(script) -> void:
	var map = script.new()
	for method in ["set_waypoint", "clear_waypoint", "get_discovered_pois"]:
		if not map.has_method(method):
			check(false, "exploration navigation provides " + method)
			return
	check(map.get_discovered_pois().is_empty(), "new map exposes no undiscovered landmark details")
	var unknown := Vector2(13.2, 12.2)
	check(map.set_waypoint(unknown) and map.has_waypoint and map.waypoint == unknown,
		"arbitrary unknown terrain accepts an exact waypoint")
	check(map.visited.is_empty() and map.discovered.is_empty(),
		"waypoint placement never reveals terrain or landmarks")
	for point in [Vector2(17, 0), Vector2(-17.1, 0), Vector2(0, 16), Vector2(INF, 0)]:
		check(not map.set_waypoint(point) and map.waypoint == unknown and map.has_waypoint,
			"invalid waypoint preserves existing destination: " + str(point))
	map.clear_waypoint()
	check(not map.has_waypoint and map.waypoint == Vector2.ZERO, "clearing removes waypoint without exploration")
	map.visit(Vector3(-10.9, 0, 5.1))
	check(map.discovered.is_empty(), "landmark remains hidden outside discovery radius")
	check(map.visit(Vector3(-10.1, 0, 5.1)) == 0 and map.discovered == {"shelter": true},
		"entering landmark radius inside an old cell discovers without terrain reward")
	var known: Dictionary = map.get_discovered_pois()
	check(known.keys() == ["shelter"] and known.shelter.position == Vector2(-8, 5)
		and known.shelter.radius == 2.6 and not known.shelter.title.is_empty(),
		"known landmark exposes stable id, title, position and radius only after proximity")
	known.shelter.title = "changed copy"
	check(map.get_discovered_pois().shelter.title != "changed copy",
		"landmark presentation dictionary cannot mutate production landmark definitions")
	for id in ["residential", "clinic", "industrial"]:
		var poi: Dictionary = map.POIS[id]
		map.visit(Vector3(poi.position.x, 0, poi.position.y))
	check(map.discovered.size() == 4 and map.get_discovered_pois().size() == 4,
		"all four landmarks discover by visiting their physical positions")
	check(map.POIS.residential.position == Vector2(-5, 1)
		and map.POIS.clinic.position == Vector2(3, -3.5)
		and map.POIS.industrial.position == Vector2(11, 1),
		"landmark coordinates match existing world districts")
	map.visit(Vector3(11, 0, 1))
	check(map.discovered.size() == 4, "revisiting landmarks cannot duplicate discoveries")
	var restarted = script.new()
	check(restarted.visited.is_empty() and restarted.discovered.is_empty() and not restarted.has_waypoint,
		"new campaign starts with no retained exploration or waypoint")

func _test_persistence(script) -> void:
	var map = script.new()
	for method in ["to_dict", "apply_dict"]:
		if not map.has_method(method):
			check(false, "exploration persistence provides " + method)
			return
	map.visit(Vector3(-8, 0, 5))
	map.set_waypoint(Vector2(13.25, 10.75))
	var document: Dictionary = map.to_dict()
	check(document.model == "exploration_map" and document.version == 2
		and document.state.keys().size() == 4 and not document.state.has("pois"),
		"exploration checkpoint contains only versioned knowledge and navigation state")
	var restored = script.new()
	var decoded: Dictionary = JSON.parse_string(JSON.stringify(document))
	check(restored.apply_dict(decoded) == OK and restored.to_dict() == document,
		"JSON roundtrip restores terrain, discoveries and arbitrary waypoint")
	document.state.visited["29,18"] = true
	document.state.discovered.clinic = true
	document.state.waypoint[0] = -12.0
	check(not map.visited.has("29,18") and not map.discovered.has("clinic")
		and map.waypoint.x == 13.25, "serialized checkpoint owns detached nested dictionaries and arrays")
	var loaded: Dictionary = map.to_dict()
	restored.apply_dict(loaded)
	loaded.state.visited.clear()
	loaded.state.discovered.clear()
	loaded.state.waypoint[1] = -4.0
	check(restored.to_dict() == map.to_dict(), "restored checkpoint does not retain caller container aliases")
	var invalid_documents: Array[Dictionary] = [{}, {"model": "wrong", "version": 1, "state": {}},
		{"model": "exploration_map", "version": 3, "state": map.to_dict().state}]
	for key in ["-1,0", "34,0", "0,30", "01,0", "1.0,0", "0,0,0", "x,z", 3]:
		var invalid: Dictionary = map.to_dict()
		invalid.state.visited[key] = true
		invalid_documents.append(invalid)
	for value in [false, 1, "true", null]:
		var invalid: Dictionary = map.to_dict()
		invalid.state.visited["0,0"] = value
		invalid_documents.append(invalid)
	for id in ["enemy", "unknown", 1]:
		var invalid: Dictionary = map.to_dict()
		invalid.state.discovered[id] = true
		invalid_documents.append(invalid)
	for pair in [["visited", []], ["discovered", {"clinic": false}], ["has_waypoint", 1],
			["waypoint", [17, 0]], ["waypoint", [0, 16]], ["waypoint", [NAN, 0]],
			["waypoint", [0, INF]], ["waypoint", ["0", 0]], ["waypoint", [0]],
			["waypoint", Vector2.ZERO]]:
		var invalid: Dictionary = map.to_dict()
		invalid.state[pair[0]] = pair[1]
		invalid_documents.append(invalid)
	var before: Dictionary = restored.to_dict()
	for index in invalid_documents.size():
		check(restored.apply_dict(invalid_documents[index]) == ERR_INVALID_DATA
			and restored.to_dict() == before,
			"malformed exploration checkpoint rejects atomically #" + str(index))
	var empty = script.new()
	check(restored.apply_dict(empty.to_dict()) == OK and restored.visited.is_empty()
		and restored.discovered.is_empty() and not restored.has_waypoint,
		"explicit fresh checkpoint clears old campaign knowledge and navigation")
	var old: Dictionary = {"model": "exploration_map", "version": 1, "state": {"visited": {"6,10": true}, "discovered": {"shelter": true}, "waypoint": [13, 12], "has_waypoint": true}}
	check(restored.apply_dict(old) == OK and restored.terrain_visited(Vector2(-8.5, 5.5)) and restored.visited.has("8,19") and restored.waypoint == Vector2(13, 12), "old road-only map migrates its walked cells into the full ground footprint without moving the waypoint")

func _test_panel(model_script) -> void:
	if not FileAccess.file_exists("res://codigo/interface/exploration_map_panel.gd"):
		check(false, "exploration map panel exists")
		return
	var panel_script = load("res://codigo/interface/exploration_map_panel.gd")
	if panel_script == null or not panel_script.can_instantiate():
		check(false, "map panel compiles and can instantiate")
		return
	var map = model_script.new()
	var panel = panel_script.new()
	panel.model = map
	panel.player_position = Vector2(-8, 5)
	var observer := InputObserver.new()
	root.add_child(observer)
	root.add_child(panel)
	await process_frame
	check(not panel.visible and not paused, "map panel starts closed without pausing the world")
	check(panel.position == Vector2(36, 88) and panel.size == Vector2(568, 222),
		"map panel leaves the top HUD and lower controls unobstructed at 640 by 360")
	check(panel.mouse_filter == Control.MOUSE_FILTER_STOP and panel.focus_mode == Control.FOCUS_NONE,
		"map surface consumes pointer input without taking keyboard focus")
	check(is_equal_approx(panel.map_content_rect.size.aspect(), map.BOUNDS.size.aspect()),
		"terrain chart preserves world x,z aspect ratio")
	for point in [Vector2(-15, -5), Vector2(-8, 5), Vector2(14.99, 13.99), Vector2(0, 0)]:
		check(panel.map_to_world(panel.world_to_map(point)).distance_to(point) < 0.0001,
			"map local and world coordinates roundtrip: " + str(point))
	panel.show()
	panel.refresh()
	await process_frame
	check(panel.marker_rect.has_point(panel.world_to_map(panel.player_position)),
		"player marker uses supplied live x,z coordinate")
	panel.player_position = Vector2(9, 9)
	panel.refresh()
	check(panel.marker_rect.get_center().distance_to(panel.world_to_map(Vector2(9, 9))) < 0.001,
		"refresh moves the marker while the active world moves")
	var destination := Vector2(12.4, 12.1)
	await _pointer_click(panel.position + panel.world_to_map(destination), MOUSE_BUTTON_LEFT)
	check(map.has_waypoint and map.waypoint.distance_to(destination) < 0.0001,
		"real viewport left click marks arbitrary unknown terrain")
	check(map.visited.is_empty() and map.discovered.is_empty(), "UI marking does not discover terrain or places")
	check(observer.mouse_presses == 0, "map click never reaches unhandled gameplay shooting input")
	await _pointer_click(panel.position + Vector2(350, 120), MOUSE_BUTTON_LEFT)
	check(map.waypoint.distance_to(destination) < 0.0001 and observer.mouse_presses == 0,
		"legend clicks are consumed without placing destinations")
	await _pointer_click(panel.position + panel.world_to_map(destination), MOUSE_BUTTON_RIGHT)
	check(not map.has_waypoint and observer.mouse_presses == 0, "real right click clears destination and stays consumed")
	var close_button: Button = panel.get_node("CloseButton")
	check(close_button.focus_mode == Control.FOCUS_NONE and close_button.mouse_filter == Control.MOUSE_FILTER_STOP,
		"close button consumes input without stealing the map hotkey")
	var close_count := [0]
	panel.close_requested.connect(func(): close_count[0] += 1; panel.hide())
	await _pointer_click(panel.position + close_button.position + close_button.size * 0.5, MOUSE_BUTTON_LEFT)
	check(close_count[0] == 1 and not panel.visible and not paused and observer.mouse_presses == 0,
		"real close click emits one request without waypoint placement, shooting or pause")
	panel.show()
	var key := InputEventKey.new()
	key.keycode = KEY_M
	key.pressed = true
	root.push_input(key, true)
	check(observer.map_keys == 1, "M remains available to parent unhandled input after closing and reopening")
	map.visit(Vector3(-8, 0, 5))
	map.set_waypoint(destination)
	panel.refresh()
	await process_frame
	if DisplayServer.get_name() != "headless":
		RenderingServer.force_draw(false)
		var image := root.get_texture().get_image()
		DirAccess.make_dir_recursive_absolute("res://output/validation")
		check(image != null and not image.is_empty()
			and image.save_png("res://output/validation/exploration-map.png") == OK,
			"graphical viewport produces a fresh exploration map inspection capture")
	panel.queue_free()
	observer.queue_free()
	await process_frame

func _pointer_click(point: Vector2, button: MouseButton) -> void:
	var move := InputEventMouseMotion.new()
	move.position = point
	move.global_position = point
	root.push_input(move, true)
	for pressed in [true, false]:
		var event := InputEventMouseButton.new()
		event.position = point
		event.global_position = point
		event.button_index = button
		event.pressed = pressed
		root.push_input(event, true)
		await process_frame
