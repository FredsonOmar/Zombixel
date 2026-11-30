extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []

class FixtureLayout extends RefCounted:
	var seed_value: int = 8123
	var bounds: Rect2 = Rect2(-4096, -4096, 8192, 8192)
	var regions: Array[Dictionary] = [
		{"id": "hospital", "type": "hospital", "title": "Hospital Santa Luz", "position": Vector2(500, -500), "radius": 150.0, "danger": 4, "resources": ["medicine", "cure"]},
		{"id": "residential", "type": "residential", "title": "Vila residencial", "position": Vector2(-600, 100), "radius": 850.0, "danger": 2, "resources": ["food", "water"]},
		{"id": "commercial", "type": "commercial", "title": "Centro comercial", "position": Vector2(650, 100), "radius": 780.0, "danger": 3, "resources": ["food", "scrap"]},
		{"id": "forest", "type": "forest", "title": "Mata", "position": Vector2(-1700, 0), "radius": 1200.0, "danger": 1, "resources": ["water"]}]
	var buildings: Array[Dictionary] = [
		{"id": "hospital", "type": "hospital", "title": "Hospital Santa Luz", "position": Vector3(500, 0, -500), "size": Vector2(48, 48), "floors": 2,
		"rooms": [{"id": "west_0", "rect": Rect2(-20, -20, 15, 15), "floor": 0}, {"id": "east_0", "rect": Rect2(5, -20, 15, 15), "floor": 0}, {"id": "west_1", "rect": Rect2(-20, -20, 15, 15), "floor": 1}]},
		{"id": "shop", "type": "shop", "title": "Mercearia", "position": Vector3(0, 0, 0), "size": Vector2(24, 24), "floors": 1,
		"rooms": [{"id": "sales_0", "rect": Rect2(-10, -10, 20, 20), "floor": 0}]}]
	var containers: Dictionary = {"medical": {"id": "medical", "position": Vector3(487, 0, -513), "district": "hospital", "kind": "medical", "contents": {"cure": 1}, "interval": 720.0, "building": "hospital", "room": "west_0"}}

func _initialize() -> void:
	call_deferred("_run")

func check(value: bool, message: String) -> void:
	(passed if value else failed).append(message)
	print(("PASS " if value else "FAIL ") + message)

func finish() -> void:
	print("RESULT " + JSON.stringify({"passed": passed, "failed": failed}))
	quit(1 if not failed.is_empty() else 0)

func _run() -> void:
	create_timer(65).timeout.connect(func(): push_error("CAMPAIGN MAP TIMEOUT"); quit(1))
	if not ResourceLoader.exists("res://codigo/mundo/campaign_map.gd"):
		check(false, "campaign map model exists for per-survivor exploration")
		finish()
		return
	var model: RefCounted = load("res://codigo/mundo/campaign_map.gd").new()
	model.configure(FixtureLayout.new())
	check(model.get_known_regions().is_empty() and model.visited.is_empty() and model.discovered.is_empty(), "new map starts blank without preknown district names or locations")
	check(model.visit(Vector3(0, 0, 80)) == 1 and model.visited.size() == 1 and not model.terrain_visited(Vector2(0, 80)), "walking retains an occupied-cell receipt without terrain grid revelation")
	check(model.visit(Vector3(1, 0, 81)) == 0 and not model.terrain_visited(Vector2(50, 80)), "repeated visits do not reveal adjacent cells")
	check(model.visit(Vector3(1000, 0, 1000)) == 1 and not model.terrain_visited(Vector2(500, 540)), "teleport or discontinuous travel never fills a path")
	check(model.visit(Vector3(NAN, 0, 0)) == 0 and model.visit(Vector3(5000, 0, 0)) == 0, "invalid and out-of-world visits cannot alter knowledge")
	var other: RefCounted = load("res://codigo/mundo/campaign_map.gd").new()
	other.configure(FixtureLayout.new())
	check(other.visited.is_empty(), "survivors have independent fog state")
	model.configure(FixtureLayout.new())
	model.visit(Vector3(540, 0, -500))
	check(model.discovered.is_empty() and model.rooms.is_empty(), "nearby hospital reveals neither exterior nor unvisited interior")
	check(not model.discovered.has("shop"), "remote POIs are not exposed by district knowledge")
	model.visit(Vector3(487, 0, -513))
	check(model.rooms.size() == 1 and model.get_discovered_rooms("hospital", 0).size() == 1 and model.get_discovered_rooms("hospital", 1).is_empty(), "entering one ground-floor room reveals that room only")
	model.visit(Vector3(487, 3.2, -513))
	check(model.rooms.size() == 2 and model.get_discovered_rooms("hospital", 1).size() == 1, "rooms on matching upper floors reveal even within an already visited terrain cell")
	var pois: Dictionary = model.get_discovered_pois()
	check(pois.hospital.footprint == Rect2(476, -524, 48, 48) and not pois.hospital.has("rooms") and pois.hospital.has("looted"), "presentation exposes explored POI footprint identity and loot state without room plan")
	pois.hospital.title = "changed"
	check(model.get_discovered_pois().hospital.title != "changed", "presentation snapshots cannot mutate world definitions")
	check(model.add_waypoint(Vector2(2100, 2100)) and model.add_waypoint(Vector2(-1900, 1100)) and model.waypoints.size() == 2, "multiple free waypoints may occupy unexplored terrain")
	check(not model.add_waypoint(Vector2(INF, 0)) and not model.add_waypoint(Vector2(5000, 0)), "invalid waypoint coordinates are rejected")
	model.remove_waypoint(-1)
	model.remove_waypoint(99)
	check(model.waypoints.size() == 2, "invalid removal does not remove an unrelated waypoint")
	model.remove_waypoint(0)
	check(model.waypoints == [Vector2(-1900, 1100)], "indexed removal preserves other waypoint order")
	if not model.has_method("observe_container") or not model.has_method("apply_dict"):
		check(false, "observed-state and transactional JSON checkpoint APIs exist")
		finish()
		return
	model.observe_container("medical", true, 960.0)
	model.observe_region("hospital", "movimento observado", 960.0)
	check(model.containers.medical.looted and model.containers.medical.minute == 960.0 and other.containers.is_empty(), "container observation belongs only to the explicit observing map")
	check(model.get_container_observations(960.0).medical.stale == false and model.get_container_observations(2000.0).medical.stale, "observed container status displays timestamps and becomes stale without refreshing")
	model.layout.containers.medical.contents = {"cure": 2}
	check(model.containers.medical.looted and model.containers.medical.minute == 960.0, "world refill never leaks a new unlooted status into remote map knowledge")
	model.observe_container("medical", false, 2000.0)
	check(not model.containers.medical.looted and model.containers.medical.minute == 2000.0, "only a new explicit observation updates a refilled container")
	check(model.get_region_observations(1200.0).hospital.stale and model.get_region_observations(960.0).hospital.activity == "movimento observado", "activity is a stale-able historical observation not a live threat radar")
	var remembered: Dictionary = model.to_dict()
	model.observe_container("missing", true, 2100.0)
	model.observe_container("medical", true, NAN)
	model.observe_container("medical", true, 1800.0)
	model.observe_region("missing", "hidden", 2100.0)
	check(model.to_dict() == remembered, "unknown IDs and invalid or older observation times do not mutate knowledge")
	var encoded: String = JSON.stringify(model.to_dict(), "", false, true)
	var decoded: Dictionary = JSON.parse_string(encoded)
	check(other.apply_dict(decoded) == OK and other.to_dict() == model.to_dict(), "full JSON encode-parse roundtrip restores individual fog rooms waypoints and observations")
	var detached: Dictionary = other.to_dict()
	detached.state.containers.medical.looted = true
	check(not other.containers.medical.looted, "serialized nested dictionaries are detached from live map state")
	var before: Dictionary = other.to_dict()
	var malformed: Dictionary = decoded.duplicate(true)
	malformed.state.waypoints.append([5000, 0])
	check(other.apply_dict(malformed) == ERR_INVALID_DATA and other.to_dict() == before, "invalid late waypoint rejects entire checkpoint transactionally")
	malformed = decoded.duplicate(true)
	malformed.state.visited["01,2"] = true
	check(other.apply_dict(malformed) == ERR_INVALID_DATA and other.to_dict() == before, "noncanonical visited-cell keys cannot bypass validation")
	malformed = decoded.duplicate(true)
	malformed.state.rooms["hospital:9:secret"] = true
	check(other.apply_dict(malformed) == ERR_INVALID_DATA and other.to_dict() == before, "nonexistent floor and room IDs reject without partial mutation")
	malformed = decoded.duplicate(true)
	malformed.state.containers.medical.minute = -1
	check(other.apply_dict(malformed) == ERR_INVALID_DATA and other.to_dict() == before, "invalid container observation timestamp rejects whole checkpoint")
	malformed = decoded.duplicate(true)
	malformed.layout.seed = 9999
	check(other.apply_dict(malformed) == ERR_INVALID_DATA and other.to_dict() == before, "checkpoint from a different configured layout is rejected")
	model.observe_container("medical", false, 2000.123456789)
	model.observe_region("hospital", "atividade histórica", 2000.333333333)
	var fractional: Dictionary = JSON.parse_string(JSON.stringify(model.to_dict(), "", false, true))
	check(other.apply_dict(fractional) == OK and absf(float(other.containers.medical.minute) - 2000.123456789) < 0.00000001 and absf(float(other.observations.hospital.minute) - 2000.333333333) < 0.00000001, "fractional observation timers survive full-precision JSON within floating-point tolerance")
	before = other.to_dict()
	var invalid_cases: Array = [
		{"path": ["version"], "value": true},
		{"path": ["version"], "value": 1.5},
		{"path": ["state", "visited"], "value": null},
		{"path": ["state", "visited", "-1,0"], "value": true},
		{"path": ["state", "discovered", "secret_poi"], "value": true},
		{"path": ["state", "containers", "medical", "looted"], "value": 1},
		{"path": ["state", "containers", "medical", "minute"], "value": INF},
		{"path": ["state", "observations", "hospital", "activity"], "value": []},
		{"path": ["state", "observations", "hospital", "minute"], "value": -1},
		{"path": ["state", "waypoints"], "value": [[false, 0]]},
		{"path": ["layout", "bounds"], "value": [-4096, -4096, 1, 1]}]
	var rejected: bool = true
	for example: Dictionary in invalid_cases:
		malformed = before.duplicate(true)
		var target: Dictionary = malformed
		for index: int in range(example.path.size() - 1):
			target = target[example.path[index]]
		target[example.path[-1]] = example.value
		rejected = rejected and other.apply_dict(malformed) == ERR_INVALID_DATA and other.to_dict() == before
	check(rejected, "malformed numeric types null state unknown IDs nonfinite times and mismatched bounds all reject atomically")
	var unconfigured: RefCounted = load("res://codigo/mundo/campaign_map.gd").new()
	check(unconfigured.apply_dict(decoded) != OK, "restore requires configure(layout) before applying knowledge")
	model.layout.regions[0]["enemy_positions"] = [Vector2(500, -500)]
	model.layout.regions[0]["rooms"] = [{"id": "hidden"}]
	check(model.get_known_regions().is_empty(), "even injected layout metadata cannot expose preknown district or enemy information")
	model.configure(FixtureLayout.new())
	check(model.visited.is_empty() and model.rooms.is_empty() and model.waypoints.is_empty() and model.containers.is_empty() and model.observations.is_empty(), "configure resets exploration for a new campaign")
	_waypoint_signal_checks()
	await _generated_layout_checks()
	await _view_checks(model)
	finish()

func _waypoint_signal_checks() -> void:
	var model: RefCounted = load("res://codigo/mundo/campaign_map.gd").new()
	check(model.has_signal("waypoints_changed"), "map exposes a waypoint-change signal for authority forwarding")
	if not model.has_signal("waypoints_changed"):
		return
	var zero_arguments: bool = false
	for definition: Dictionary in model.get_signal_list():
		if definition.name == "waypoints_changed":
			zero_arguments = definition.args.is_empty()
	check(zero_arguments, "waypoints_changed has zero arguments")
	var snapshots: Array = []
	var capture: Callable = func(): snapshots.append(model.waypoints.duplicate())
	model.connect("waypoints_changed", capture)
	check(not model.add_waypoint(Vector2.ZERO) and snapshots.is_empty(), "unconfigured waypoint addition is silent")
	model.configure(FixtureLayout.new())
	check(snapshots.is_empty(), "initial map configuration does not request waypoint forwarding")
	var first: Vector2 = Vector2(2100, 2100)
	var second: Vector2 = Vector2(-1900, 1100)
	check(model.add_waypoint(first) and snapshots == [[first]], "successful waypoint addition emits once after the destination is stored")
	check(model.add_waypoint(second) and snapshots == [[first], [first, second]], "each addition emits the complete ordered waypoint list without changing earlier snapshots")
	var before: Dictionary = model.to_dict()
	var invalid_additions: bool = true
	for point: Vector2 in [Vector2(NAN, 0), Vector2(INF, 0), Vector2(5000, 0)]:
		invalid_additions = not model.add_waypoint(point) and invalid_additions
	check(invalid_additions and model.to_dict() == before and snapshots.size() == 2, "failed waypoint additions never emit or alter the forwarded list")
	for index: int in [-1, 2, 99]:
		model.remove_waypoint(index)
	check(model.to_dict() == before and snapshots.size() == 2, "invalid waypoint removals are silent and preserve every destination")
	model.remove_waypoint(0)
	check(model.waypoints == [second] and snapshots.size() == 3 and snapshots[2] == [second], "valid indexed removal emits once after preserving the remaining waypoint order")
	model.remove_waypoint(0)
	check(model.waypoints.is_empty() and snapshots.size() == 4 and snapshots[3].is_empty(), "removing the last waypoint emits the empty destination list exactly once")
	model.remove_waypoint(0)
	check(snapshots.size() == 4, "removal from an empty waypoint list does not emit")
	var restored: Dictionary = before.duplicate(true)
	restored.state.waypoints = [[25, 50]]
	restored.state.active_destination = 0
	check(model.apply_dict(restored) == OK and model.waypoints == [Vector2(25, 50)] and snapshots.size() == 4, "applying a changed authority snapshot never echoes a waypoint-change signal")
	var after_restore: Dictionary = model.to_dict()
	var malformed: Dictionary = restored.duplicate(true)
	malformed.state.waypoints = [[5000, 0]]
	check(model.apply_dict(malformed) == ERR_INVALID_DATA and model.to_dict() == after_restore and snapshots.size() == 4, "rejected map snapshot never emits a waypoint-change signal")
	model.configure(FixtureLayout.new())
	model.configure(null)
	check(model.waypoints.is_empty() and snapshots.size() == 4, "campaign reconfiguration and null layout resets remain silent")
	model.configure(FixtureLayout.new())
	check(model.add_waypoint(first) and snapshots.size() == 5 and snapshots[4] == [first], "waypoint-change forwarding remains connected after campaign restart")
	model.disconnect("waypoints_changed", capture)

func _generated_layout_checks() -> void:
	if not ResourceLoader.exists("res://codigo/mundo/world_layout.gd"):
		print("INFO fixture layout used; generated-world integration is checked when WorldLayout is available")
		return
	var generated: RefCounted = load("res://codigo/mundo/world_layout.gd").new()
	generated.generate(17321)
	var model: RefCounted = load("res://codigo/mundo/campaign_map.gd").new()
	model.configure(generated)
	var hospital: Dictionary = generated.hospital
	var room: Dictionary = hospital.rooms[0]
	var room_center: Vector2 = room.rect.get_center()
	var at: Vector3 = hospital.position + Vector3(room_center.x, int(room.floor) * 3.2, room_center.y)
	model.visit(at)
	check(model.discovered.has(str(hospital.id)) and model.get_discovered_rooms(str(hospital.id), int(room.floor)).has(str(room.id)), "actual generated hospital rooms use building-local rectangles and floor-aware discovery")
	var twin: RefCounted = load("res://codigo/mundo/campaign_map.gd").new()
	twin.configure(generated)
	check(twin.apply_dict(JSON.parse_string(JSON.stringify(model.to_dict(), "", false, true))) == OK and twin.rooms == model.rooms, "actual generated world map restores after a JSON transaction without altering layout or loot")

func _pointer(button: MouseButton, point: Vector2) -> void:
	var motion: InputEventMouseMotion = InputEventMouseMotion.new()
	motion.position = point
	motion.global_position = point
	root.push_input(motion, true)
	await process_frame
	for pressed: bool in [true, false]:
		var event: InputEventMouseButton = InputEventMouseButton.new()
		event.position = point
		event.global_position = point
		event.button_index = button
		event.pressed = pressed
		root.push_input(event, true)
		await process_frame

func _view_checks(model: RefCounted) -> void:
	if not ResourceLoader.exists("res://codigo/mundo/campaign_map_view.gd"):
		check(false, "world map and rotating minimap view exists")
		return
	# Keep the desktop user's real moving pointer out of this deterministic GUI
	# fixture. push_input(..., true) still exercises the genuine Control pipeline.
	if DisplayServer.get_name() != "headless":
		root.set_flag(Window.FLAG_NO_FOCUS, true)
		root.mouse_passthrough = true
	root.content_scale_size = Vector2i(640, 360)
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	root.size = Vector2i(1280, 720)
	await process_frame
	await process_frame
	var view: Control = load("res://codigo/mundo/campaign_map_view.gd").new()
	view.model = model
	view.position = Vector2(18, 124)
	root.add_child(view)
	view.refresh()
	var mini: Control = load("res://codigo/mundo/campaign_map_view.gd").new()
	mini.minimap = true
	mini.model = model
	mini.position = Vector2(517, 10)
	mini.player_position = Vector3(487, 3.2, -513)
	root.add_child(mini)
	mini.refresh()
	await process_frame
	check(view.size == Vector2(616, 328) and mini.size == Vector2(105, 105), "world paper nearly fills 640x360 and minimap retains its compact HUD footprint")
	var north: Vector2 = view.world_to_map(Vector2(0, -100))
	view.heading = PI / 2.0
	view.refresh()
	check(view.world_to_map(Vector2(0, -100)).is_equal_approx(north), "world map remains north-up independent of player heading")
	var player: Vector2 = Vector2(mini.player_position.x, mini.player_position.z)
	var centered: Vector2 = mini.world_to_map(player)
	model.minimap_rotates = true
	mini.heading = PI / 2.0
	mini.refresh()
	var west: Vector2 = mini.world_to_map(player + Vector2(-10, 0)) - centered
	check(centered.is_equal_approx(Vector2(52.5, 52.5)) and absf(west.x) < 0.01 and west.y < 0, "minimap follows player and rotates world so forward remains screen-up")
	check(mini.map_to_world(mini.world_to_map(player + Vector2(12, 25))).distance_to(player + Vector2(12, 25)) < 0.01, "minimap coordinate projection is invertible after rotation")
	var bounded_names: bool = mini.has_method("poi_label_rect")
	if bounded_names:
		for at: Vector2 in [Vector2(53, 53), Vector2(5, 5), Vector2(100, 100)]:
			var name_rect: Rect2 = mini.poi_label_rect(at, "Casa com quintal")
			bounded_names = mini.map_content_rect.encloses(name_rect) and not name_rect.intersects(Rect2(at - Vector2.ONE * 5, Vector2.ONE * 10)) and bounded_names
	check(bounded_names, "minimap POI names stay inside the cartographic viewport without clipping or overlapping their icon")
	var a: Vector2 = Vector2(2100, 2100)
	var b: Vector2 = Vector2(-1700, 1200)
	await _pointer(MOUSE_BUTTON_LEFT, view.position + view.world_to_map(a))
	check(model.waypoints.is_empty() and view.get("has_pending_destination") == true, "first 2x-stretched pointer click selects a candidate without adding or activating a destination")
	await _pointer(MOUSE_BUTTON_LEFT, view.position + view.world_to_map(a) + Vector2(7, 0))
	check(model.waypoints.size() == 1 and model.waypoints[0].distance_to(a) < 0.1 and model.active_destination == 0, "second click within eight logical pixels confirms the original candidate under 2x stretch")
	await _pointer(MOUSE_BUTTON_LEFT, view.position + view.world_to_map(b))
	var changed: Vector2 = b + Vector2(650, 0)
	await _pointer(MOUSE_BUTTON_LEFT, view.position + view.world_to_map(changed))
	check(model.waypoints.size() == 1 and view.get("pending_destination") is Vector2 and view.get("pending_destination").distance_to(changed) < 0.1, "clicking elsewhere changes the pending candidate instead of confirming the old point")
	await _pointer(MOUSE_BUTTON_LEFT, view.position + view.world_to_map(b))
	await _pointer(MOUSE_BUTTON_LEFT, view.position + view.world_to_map(b))
	check(model.waypoints.size() == 2 and model.waypoints[0].distance_to(a) < 0.1 and model.waypoints[1].distance_to(b) < 0.1, "two-click confirmation adds multiple unknown-terrain waypoints without painting a route")
	await _pointer(MOUSE_BUTTON_LEFT, view.position + view.world_to_map(a))
	check(model.active_destination == 1 and model.waypoints.size() == 2, "one click on a saved point selects it without changing active navigation")
	await _pointer(MOUSE_BUTTON_LEFT, view.position + view.world_to_map(a) + Vector2(3, 0))
	check(model.active_destination == 0 and model.waypoints.size() == 2, "confirming a saved point activates it without duplicating the waypoint")
	await _pointer(MOUSE_BUTTON_RIGHT, view.position + view.world_to_map(a) + Vector2(2, 0))
	check(model.waypoints.size() == 1 and model.waypoints[0].distance_to(b) < 0.1, "right click removes the closest waypoint and preserves every other destination")
	await _pointer(MOUSE_BUTTON_LEFT, view.position + Vector2(500, 70))
	check(model.waypoints.size() == 1, "legend/sidebar clicks do not place a destination or leak to gameplay")
	await _pointer(MOUSE_BUTTON_LEFT, mini.position + Vector2(40, 40))
	check(model.waypoints.size() == 1, "passive HUD minimap does not create world-map destinations")
	await _pointer(MOUSE_BUTTON_LEFT, view.position + view.world_to_map(a))
	view.hide()
	check(view.get("has_pending_destination") == false, "hiding the map clears its unconfirmed candidate")
	await _pointer(MOUSE_BUTTON_LEFT, view.position + view.world_to_map(a))
	check(model.waypoints.size() == 1, "hidden world map cannot intercept or create waypoints")
	view.show()
	await _pointer(MOUSE_BUTTON_LEFT, view.position + view.world_to_map(a))
	var replacement: RefCounted = load("res://codigo/mundo/campaign_map.gd").new()
	replacement.configure(model.layout)
	view.model = replacement
	check(view.get("has_pending_destination") == false, "swapping observer map immediately clears an unconfirmed destination")
	view.model = model
	view.refresh()
	model.visit(Vector3(487, 0, -513))
	model.visit(Vector3(487, 3.2, -513))
	model.observe_container("medical", true, 960.0)
	model.observe_region("hospital", "atividade observada", 960.0)
	view.minute = 1200.0
	view.player_position = Vector3(487, 3.2, -513)
	view.refresh()
	mini.refresh()
	check(view.get_display_data().containers.is_empty() and view.get_display_data().regions.is_empty() and view.get_display_data().pois.hospital.looted, "map presentation shows only discovered POIs and individually known building loot state without exact container markers or preknown districts")
	var safe: Dictionary = view.get_display_data()
	check(not safe.has("enemies") and not safe.has("allies") and not safe.has("bags") and not safe.has("route") and safe.containers.is_empty() and not safe.pois.hospital.has("rooms") and safe.pois.hospital.get("footprint") is Rect2, "world-map presentation contains only explored exterior footprint without enemy ally bag route hidden loot or interior feed")
	if not view.has_method("get_region_label_rects"):
		check(false, "known district labels have explicit nonoverlapping placement")
		view.queue_free()
		mini.queue_free()
		return
	var labels: Dictionary = view.get_region_label_rects()
	var no_overlap: bool = labels.is_empty()
	for id: String in labels:
		no_overlap = no_overlap and view.map_content_rect.encloses(labels[id])
		for other_id: String in labels:
			if id != other_id:
				no_overlap = no_overlap and not labels[id].intersects(labels[other_id])
	check(no_overlap and mini.get_region_label_rects().is_empty(), "blank map has no preknown region callouts in either world map or minimap")
	var zoom_anchor: Vector2 = view.world_to_map(Vector2(500, -500))
	var before_zoom: Vector2 = view.map_to_world(zoom_anchor)
	await _pointer(MOUSE_BUTTON_WHEEL_UP, view.position + zoom_anchor)
	check(view.zoom == 1.0 and view.map_to_world(zoom_anchor).distance_to(before_zoom) < 0.1 and model.waypoints.size() == 1, "mouse wheel preserves whole-world fit without zoom or creating a waypoint")
	view.player_position = Vector3(487, 0, -513)
	view.zoom = 128.0
	view.map_center = Vector2(500, -500)
	view.refresh()
	var hover: InputEventMouseMotion = InputEventMouseMotion.new()
	hover.position = view.position + view.world_to_map(Vector2(487, -513))
	hover.global_position = hover.position
	root.push_input(hover, true)
	await process_frame
	check(view.get_hovered_container().is_empty(), "container exact location and timestamp cannot be inspected through the simplified map")
	var initial_center: Vector2 = view.map_center
	await _pointer(MOUSE_BUTTON_MIDDLE, view.position + view.map_content_rect.get_center())
	var middle: InputEventMouseButton = InputEventMouseButton.new()
	middle.position = view.position + view.map_content_rect.get_center()
	middle.button_index = MOUSE_BUTTON_MIDDLE
	middle.pressed = true
	root.push_input(middle, true)
	await process_frame
	var drag: InputEventMouseMotion = InputEventMouseMotion.new()
	drag.position = middle.position + Vector2(12, 0)
	drag.relative = Vector2(12, 0)
	drag.button_mask = MOUSE_BUTTON_MASK_MIDDLE
	root.push_input(drag, true)
	await process_frame
	middle.pressed = false
	root.push_input(middle, true)
	await process_frame
	check(view.map_center == initial_center and model.waypoints.size() == 1, "middle-button drag cannot pan the fixed whole-world map or edit destinations")
	view.zoom = 1.0
	view.map_center = Vector2.ZERO
	view.refresh()
	if DisplayServer.get_name() != "headless":
		await process_frame
		RenderingServer.force_draw(false)
		var image: Image = root.get_texture().get_image()
		check(not image.is_empty() and image.save_png("res://output/validation/campaign-map-full.png") == OK, "graphical viewport renders map and minimap into a real capture")
		view.zoom = 128.0
		view.map_center = Vector2(500, -500)
		view.refresh()
		hover.position = view.position + view.world_to_map(Vector2(487, -513))
		hover.global_position = hover.position
		root.push_input(hover, true)
		await process_frame
		RenderingServer.force_draw(false)
		var zoomed: Image = root.get_texture().get_image()
		check(not zoomed.is_empty() and zoomed.save_png("res://output/validation/campaign-map-pois.png") == OK, "graphical zoom renders POI icon and building name without remembered room or container drawings")
	view.zoom = 1.0
	view.map_center = Vector2.ZERO
	for i: int in range(127):
		model.add_waypoint(Vector2(i, 0))
	view.refresh()
	var excess_point: Vector2 = view.position + view.world_to_map(Vector2(-3000, -3000))
	await _pointer(MOUSE_BUTTON_LEFT, excess_point)
	await _pointer(MOUSE_BUTTON_LEFT, excess_point)
	check(model.waypoints.size() == 10 and view.replacement_pending and str(view.get("navigation_notice")).contains("Limite"), "eleventh confirmed waypoint requests explicit replacement instead of silently exceeding ten")
	view.queue_free()
	mini.queue_free()
	await process_frame
