extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []
var game

func _initialize() -> void:
	call_deferred("_run")

func check(value: bool, message: String) -> void:
	print(("PASS " if value else "FAIL ") + message)
	if value:
		passed.append(message)
	else:
		failed.append(message)

func frames(count: int) -> void:
	for _i in range(count):
		await physics_frame

func key(code: Key, pressed: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = pressed
	Input.parse_input_event(event)

func tap(code: Key) -> void:
	key(code, true)
	await frames(2)
	key(code, false)
	await frames(2)

func finish() -> void:
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func same_saved_map(actual: Dictionary, expected: Dictionary) -> bool:
	# Godot's full-precision JSON parser can shift a timestamp by one ULP.
	# Normalize only those timestamps after a tight absolute comparison; all
	# fog, IDs, observations, destinations and other values remain exact.
	var compared: Dictionary = actual.duplicate(true)
	for field: String in ["containers", "observations"]:
		for id: String in expected.state[field]:
			if not compared.state[field].has(id): return false
			var minute: float = float(compared.state[field][id].minute)
			var saved_minute: float = float(expected.state[field][id].minute)
			if not is_finite(minute) or absf(minute - saved_minute) > 0.000000000001: return false
			compared.state[field][id].minute = expected.state[field][id].minute
	return compared == expected

func _run() -> void:
	create_timer(90).timeout.connect(func(): push_error("FULL CAMPAIGN RUNTIME TIMEOUT"); quit(1))
	check(ResourceLoader.exists("res://cenas/principal/expedition_campaign.tscn"), "full campaign has a real playable scene without replacing preserved legacy scenes")
	if failed.size() > 0:
		finish()
		return
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = false
	game.seed_override = 20261024
	game.automatic_persistence = false
	root.add_child(game)
	game.hud.set_details_visible(true)
	current_scene = game
	await frames(8)
	check(not game.session.shelter_built and not game.session.in_shelter and game.campaign.shelter.is_empty(), "new protagonist starts outdoors without a built shelter stash workshop or safe rest")
	check(game.camera.projection == Camera3D.PROJECTION_ORTHOGONAL and game.player.sprite is AnimatedSprite3D, "main campaign retains oblique 3D projection and animated pixel-art actors")
	check(game.campaign.layout.seed_value == 20261024 and game.hud.seed_label.text.contains("20261024"), "actual world seed is visible and reproducible")
	check(not game.session.has_map(), "new campaign grants no free physical map before the explicit cartography fixture")
	check(game.session.add_item("paper", 1) == 1 and game.session.add_item("pencil", 1) == 1, "cartography fixture carries one paper and one pencil within backpack capacity")
	game.command({"op": "craft_map"})
	await frames(3)
	check(game.session.has_map() and game.session.inventory.paper == 0 and game.session.inventory.pencil == 0 and game.session.bag_count() <= 12, "production recipe consumes the fixture materials and carries the crafted physical map")
	check(not game.hud.minimap.model == null and game.hud.minimap.minimap, "live HUD includes the rotating individual minimap")
	var before: Vector3 = game.player.position
	key(KEY_D, true)
	await frames(20)
	key(KEY_D, false)
	await frames(3)
	check(game.player.position.distance_to(before) > 0.5, "real mapped movement works on generated ground with physical collision")
	var clock: float = game.campaign.minute
	await tap(KEY_M)
	before = game.player.position
	key(KEY_D, true)
	await frames(15)
	key(KEY_D, false)
	check(game.map_open and game.campaign.minute > clock and game.player.position.distance_to(before) < 0.02, "campaign map leaves time active while stopping the exposed protagonist")
	await tap(KEY_M)
	await tap(KEY_K)
	clock = game.campaign.minute
	await frames(15)
	check(game.skills_open and game.campaign.minute == clock, "complete skill trees pause actual campaign time")
	await tap(KEY_K)
	await tap(KEY_T)
	check(game.local_record().sleeping and not game.session.in_shelter, "T begins interruptible outdoor camping instead of granting shelter rest")
	await tap(KEY_T)
	check(not game.local_record().sleeping, "camping can be interrupted through the same production control")
	var container_id: String = game.campaign.containers.keys()[0]
	var container: Dictionary = game.campaign.containers[container_id]
	game.player.position = container.position + Vector3(0.7, 0.1, 0)
	game.campaign.set_position(game.local_identity, game.player.position)
	game.refresh_stream(true)
	await frames(5)
	for kind in game.session.inventory:
		if kind != "map": game.session.inventory[kind] = 0
	var count: int = game.session.bag_count()
	await tap(KEY_F)
	check(game.session.bag_count() > count and game.session.bag_count() <= 12 and game.session.has_map() and game.local_record().map.containers.has(container_id), "real interaction loots a discovered shared container and updates only observed knowledge")
	# Storage/save regression: explicitly stage a cleared real building and a
	# carried bed. No recipe cost is assumed and no free ground base is created.
	game.set_physics_process(false)
	game.player.set_physics_process(false)
	var building: Dictionary = game.campaign.layout.buildings[0]
	var bed_room: Dictionary = building.rooms[0]
	var at: Vector3 = game.campaign.layout.room_position(building, bed_room)
	game.player.position = at
	for room: Dictionary in building.rooms:
		game.campaign.set_position(game.local_identity, game.campaign.layout.room_position(building, room))
	game.campaign.set_position(game.local_identity, at)
	game.refresh_stream(true)
	for enemy: CharacterBody3D in game.enemies:
		enemy.set_physics_process(false)
		if game._building_contains(building, enemy.position):
			enemy.active = false
			enemy.health = 0
			game.infected_state[str(enemy.get_meta("id"))] = {"dead": true, "health": 0, "position": enemy.position, "kind": enemy.infected_type}
	for saved: Dictionary in game.infected_state.values():
		var point: Variant = saved.position
		if point is Array: point = Vector3(point[0], point[1], point[2])
		if game._building_contains(building, point):
			saved.dead = true
			saved.health = 0
	var status: Dictionary = game.campaign.shelter_status(game.local_identity, building.id)
	check(status.checked == status.total and status.total > 0 and not game._building_has_infected(building.id), "storage fixture physically checks every real room and explicitly clears the chosen building")
	for kind: String in game.session.inventory:
		if kind != "map": game.session.inventory[kind] = 0
	game.session.inventory.bed = 1 # Direct carried-item fixture; production placement must consume it.
	game.player.aim_direction = Vector3.RIGHT
	game.shelter_action("place_bed")
	await frames(4)
	await tap(KEY_H)
	game.shelter_action("activate_shelter")
	check(game.hud.active_tab == "shelter" and not game.campaign.shelter.is_empty() and game.session.shelter_built and game.session.inventory.bed == 0 and game.campaign.beds.has(building.id), "H opens shelter controls and explicit activation uses the cleared building and consumed carried bed")
	game.hud.close_panels()
	await tap(KEY_F)
	check(game.session.in_shelter, "built shelter can be entered but the initial return never supplied these facilities")
	game.set_physics_process(true)
	game.player.set_physics_process(true)
	game.session.inventory.food = 2
	var stash_before: int = game.session.stash.food
	game.hud.show_tab("stock")
	game.hud.prepare_transfer()
	for quantity: SpinBox in game.hud.quantity_inputs.values(): quantity.value = 0
	game.hud.quantity_inputs.food.value = 2
	check(game.session.stash.food == stash_before and game.session.inventory.food == 2, "batch preview does not silently deposit the backpack before confirmation")
	game.hud.confirm_button.pressed.emit()
	await frames(3)
	check(game.session.stash.food == stash_before + 2 and game.session.inventory.food == 0, "explicit batch confirmation transfers selected resources into the limited shared stash")
	game.hud.close_panels()
	var checkpoint := "res://output/validation/full-runtime-v3.json"
	game.combat.magazine = 1
	var saved: Dictionary = {"xp": game.session.xp, "map": game.local_record().map.to_dict().duplicate(true), "stash": game.session.stash.duplicate(true), "weapons": game.session.weapons.duplicate(true), "magazine": game.combat.magazine}
	check(game.save_campaign(checkpoint) == OK, "full campaign saves a new-format checkpoint without overwriting legacy saves")
	var seed: int = game.campaign.layout.seed_value
	game.session.xp += 5
	game.session.stash.food = 0
	game.session.weapons.firearm = {}
	game.combat.magazine = 0
	check(game.load_campaign(checkpoint) == OK and game.campaign.layout.seed_value == seed and game.session.xp == saved.xp and same_saved_map(game.local_record().map.to_dict(), saved.map) and game.session.stash == saved.stash and game.session.weapons == saved.weapons and game.combat.magazine == saved.magazine, "main runtime restores seed XP individual map shared stash weapon instances and magazine rather than only regenerating the seed")
	await frames(4)
	DirAccess.remove_absolute(checkpoint)
	DirAccess.remove_absolute(checkpoint + ".host.json")
	if DisplayServer.get_name() != "headless":
		await process_frame
		RenderingServer.force_draw()
		check(root.get_texture().get_image().save_png("res://output/validation/full-campaign-runtime.png") == OK, "graphical runtime produces a fresh inspectable campaign frame")
	finish()
