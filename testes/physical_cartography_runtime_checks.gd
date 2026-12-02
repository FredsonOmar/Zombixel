extends SceneTree
var passed: Array[String] = []
var failed: Array[String] = []
var game
func _initialize() -> void: call_deferred("run")
func check(ok: bool, title: String) -> void:
	(passed if ok else failed).append(title)
	print(("PASS " if ok else "FAIL ") + title)
func frames(n: int) -> void:
	for i: int in range(n): await physics_frame
	await process_frame
func run() -> void:
	create_timer(65).timeout.connect(func(): push_error("CARTOGRAPHY RUNTIME TIMEOUT"); quit(1))
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = false
	game.automatic_persistence = false
	game.seed_override = 17321
	root.add_child(game)
	current_scene = game
	await frames(5)
	game.hud.set_details_visible(false)
	game.hud.refresh()
	check(game.hud.minimap.visible, "minimap shell is always visible in ordinary play even before crafting")
	check(game.hud.minimap.get("has_physical_map") == false, "empty minimap does not consult cartography without physical map")
	check(game.has_method("set_minimap_orientation") and game.hud.get("map_settings_button") is Button, "actual settings control and authoritative orientation command are integrated")
	if game.has_method("set_minimap_orientation"):
		game.set_minimap_orientation(false)
		check(game.local_record().map.get("minimap_rotates") == false and not game.simulation_paused(), "north-up setting changes without pausing world or requiring physical map")
		game.set_minimap_orientation(true)
		check(game.local_record().map.get("minimap_rotates") == true, "rotating setting restores player-facing minimap")
	game.session.inventory.paper = 1
	game.session.inventory.pencil = 1
	game.craft_map()
	game.hud.refresh()
	check(game.session.has_map() and game.session.inventory.paper == 0 and game.session.inventory.pencil == 0, "existing operational recipe is reused atomically without a new manufacturing count")
	check(game.hud.minimap.visible and game.hud.minimap.get("has_physical_map") == true, "craft restores actual minimap consultation without details toggle")
	game.hud.show_tab("map")
	var old_time: float = game.campaign.elapsed_minutes
	await frames(4)
	check(game.map_open and not game.simulation_paused() and game.campaign.elapsed_minutes > old_time, "opened near-full-screen paper map leaves real world clock active")
	var old_health: float = game.session.health
	game.receive_damage(game.local_identity, 5)
	check(game.session.health < old_health, "paper map consultation does not grant invulnerability")
	game.hud.close_panels()
	check(game.hud.get("craft_recipe_thumbnail") is TextureRect and game.hud.craft_recipe_thumbnail.texture != null, "real creation menu includes a loaded recipe thumbnail without encoded new quantities")
	var loaded_icons: bool = game.hud.get("item_icons") is Dictionary
	for kind: String in ["map", "paper", "pencil", "pen"]:
		loaded_icons = loaded_icons and game.hud.item_icons.has(kind) and game.hud.item_icons[kind].texture != null
	check(loaded_icons, "inventory reuses loaded visible icons for all four physical cartography items")
	var has_loot_api: bool = game.campaign.has_method("get_personal_container")
	check(has_loot_api, "root can access owner-specific container state")
	if has_loot_api:
		for id: String in game.container_nodes:
			var record: Dictionary = game.campaign.get_personal_container(game.local_identity, id)
			var holder: Node3D = game.container_nodes[id]
			check(holder.has_node("Lid") and holder.has_node("Contents"), "streamed physical container has lid and visible contents")
			game.player.position = record.position
			game.campaign.set_position(game.local_identity, record.position)
			for kind: String in game.session.inventory: game.session.inventory[kind] = 0
			game.campaign.loot(game.local_identity, id)
			game.refresh_stream(true)
			var empty: bool = game.campaign.get_personal_container(game.local_identity, id).remaining.is_empty()
			check(holder.get_meta("empty", false) == empty and holder.get_node("Contents").visible == not empty, "real streamed container reflects personal empty-open state rather than shared ally stock")
			break
	game.session.inventory.map = 1
	game.campaign._drop_bag(game.local_record())
	game._refresh_shared_props()
	var visible_map_prop: bool = false
	for id: String in game.bag_nodes:
		visible_map_prop = visible_map_prop or game.bag_nodes[id].has_node("Cartography_map")
	check(visible_map_prop, "physical map lost with carried items has its actual folded model beside the recoverable world bag")
	_test_continuous_recording()
	game.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _test_continuous_recording() -> void:
	game.set_physics_process(false)
	game.player.set_physics_process(false)
	for enemy: CharacterBody3D in game.enemies: enemy.set_physics_process(false)
	var model = game.local_record().map
	model.configure(game.campaign.layout)
	game.session.inventory.map = 1
	var road: Dictionary = game.campaign.layout.road_segments[0]
	var direction: Vector2 = (road.b - road.a).normalized()
	var speed: float = 5.94
	# Sample actual authority tick cadence, not an interpolated teleport path.
	for tick: int in range(900):
		var point: Vector2 = road.a + direction * (0.1 + tick * speed / 60.0)
		game.player.position = Vector3(point.x, game.campaign.layout.height_at(point), point.y)
		game._physics_process(1.0 / 60.0)
	var cells: Dictionary = model.to_dict().state.street_cells.get("0", {})
	var complete: bool = true
	for cell: int in range(44): complete = complete and cells.has(str(cell))
	check(complete, "normal authority physics records every continuously sprinted street section despite slower world observation cadence")
	model.configure(game.campaign.layout)
	for tick: int in range(120):
		var point: Vector2 = road.a + direction * (0.1 + tick * 9.5 / 60.0)
		game.player.position = Vector3(point.x, game.campaign.layout.height_at(point), point.y)
		game._physics_process(1.0 / 60.0)
	cells = model.to_dict().state.street_cells.get("0", {})
	complete = true
	for cell: int in range(9): complete = complete and cells.has(str(cell))
	check(complete, "authority physics also records continuous sections at the production dodge speed without bridging teleport gaps")
	var before: Dictionary = model.to_dict()
	game.session.inventory.map = 0
	game.player.position = Vector3(100, 0, 100)
	game._physics_process(1.0 / 60.0)
	check(model.to_dict() == before, "per-frame cartography still never records after physical item loss")
