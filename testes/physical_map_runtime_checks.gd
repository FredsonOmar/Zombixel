extends SceneTree
## Real production scene; no personal saves or implicit credentials.
var passed: Array[String] = []
var failed: Array[String] = []
var game

func _initialize() -> void: call_deferred("run")
func check(ok: bool, text: String) -> void:
	print(("PASS " if ok else "FAIL ") + text)
	(passed if ok else failed).append(text)
func frames(count: int) -> void:
	for _i in range(count): await physics_frame
	await process_frame
func tap(code: Key) -> void:
	for pressed: bool in [true, false]:
		var event := InputEventKey.new()
		event.keycode = code
		event.physical_keycode = code
		event.pressed = pressed
		Input.parse_input_event(event)
		await frames(2)
func finish() -> void:
	if is_instance_valid(game): game.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
func run() -> void:
	create_timer(80).timeout.connect(func(): push_error("PHYSICAL MAP RUNTIME TIMEOUT"); quit(1))
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = false
	game.seed_override = 17321
	game.automatic_persistence = false
	root.add_child(game)
	current_scene = game
	await frames(8)
	check(game.session.inventory.get("map", 0) == 0, "new protagonist is not silently given a physical map")
	check(game.local_record().map.visited.is_empty() and game.local_record().map.discovered.is_empty(), "without a carried map real initial observation records neither terrain nor important places")
	await tap(KEY_M)
	check(not game.map_open and not game.hud.map_panel.visible, "production M cannot consult remembered geography without carrying a physical map")
	check(game.hud.notice_label.text.to_lower().contains("mapa") and game.hud.notice_label.text.contains("Criação"), "missing physical map has visible fabrication guidance instead of silently opening an empty map")
	var hospital: Dictionary = game.campaign.layout.hospital
	game.player.position = hospital.entrance + Vector3(0, 0.05, 3)
	game.campaign.set_position(game.local_identity, game.player.position)
	game.refresh_stream(true)
	game._observe_nearby()
	check(game.local_record().map.visited.is_empty() and game.local_record().map.discovered.is_empty(), "reaching a real hospital without the item never registers its POI for later consultation")
	check(game.has_method("craft_map") and game.session.has_method("has_map"), "physical map manufacturing is integrated in the production root and inventory model")
	if not game.has_method("craft_map") or not game.session.has_method("has_map"):
		await finish()
		return
	for kind: String in game.session.inventory: game.session.inventory[kind] = 0
	game.session.inventory.paper = 1
	game.session.inventory.pencil = 1
	game.craft_map()
	check(game.session.has_map() and game.session.inventory.paper == 0 and game.session.inventory.pencil == 0 and game.session.inventory.map == 1, "production creation consumes carried paper and pencil once and instantly creates the carried map outside any shelter")
	game._observe_nearby()
	check(game.local_record().map.visited.size() == 1 and not game.local_record().map.discovered.has("hospital"), "carried map records traversal but proximity alone never draws the real hospital")
	var room: Dictionary = hospital.rooms[0]
	var room_center: Vector2 = room.rect.get_center()
	game.player.position = hospital.position + Vector3(room_center.x, int(room.floor) * 3.2, room_center.y)
	game.campaign.set_position(game.local_identity, game.player.position)
	game._observe_nearby()
	check(game.local_record().map.discovered.has("hospital") and not game.local_record().map.get_recorded_interiors("hospital", int(room.floor)).is_empty(), "first physically traversed hospital room records exterior and only walked interior patch")
	var geography: Dictionary = game.local_record().map.to_dict().duplicate(true)
	game.session.inventory.map = 0
	game.player.position += Vector3(48, 0, 48)
	game.campaign.set_position(game.local_identity, game.player.position)
	game._observe_nearby()
	check(game.local_record().map.to_dict() == geography, "movement and observations with map absent do not extend existing cartographic progress")
	game.session.inventory.paper = 1
	game.session.inventory.pen = 1
	game.craft_map()
	check(game.session.has_map() and game.session.inventory.pen == 0, "production creation accepts a consumed pen as the alternative writing material")
	await tap(KEY_M)
	check(game.map_open, "newly crafted replacement map can consult the same individual progress")
	var clock: float = game.campaign.elapsed_minutes
	var at: Vector3 = game.player.position
	var held := InputEventKey.new()
	held.keycode = KEY_D
	held.physical_keycode = KEY_D
	held.pressed = true
	Input.parse_input_event(held)
	await frames(15)
	held.pressed = false
	Input.parse_input_event(held)
	check(game.campaign.elapsed_minutes > clock and game.player.position.distance_to(at) < 0.03, "physical map consultation keeps real world time active while holding the exposed protagonist still")
	var health: float = game.session.health
	game.receive_damage(game.local_identity, 5)
	check(game.session.health < health, "consulting the physical map grants no damage immunity")
	game.session.inventory.map = 0
	game.hud.refresh()
	check(not game.map_open and not game.hud.map_panel.visible, "losing the carried map closes its live interface without deleting remembered progress")
	await finish()
