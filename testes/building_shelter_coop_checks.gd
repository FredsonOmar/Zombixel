extends SceneTree
## Two production scenes, authenticated ENet, shared shelter/depot and own actions.
var passed: Array[String] = []
var failed: Array[String] = []
var host_game
var client_game
func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)
func frames(n: int = 8) -> void:
	for _i: int in range(n): await process_frame
	# Fixed FPS advances simulation faster than the real ENet send clock.
	if n >= 5 and is_instance_valid(host_game) and is_instance_valid(host_game.network):
		var net = host_game.network
		var deadline := Time.get_ticks_msec() + 3500
		while net.active and (not net._snapshot_pending.is_empty() or not net._snapshot_inflight.is_empty()) and Time.get_ticks_msec() < deadline:
			OS.delay_msec(8)
			await process_frame
func spawn():
	var view := SubViewport.new()
	view.size = Vector2i(640, 360)
	view.own_world_3d = true
	root.add_child(view)
	var game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = false
	game.automatic_persistence = false
	game.seed_override = 17321
	view.add_child(game)
	return game
func run() -> void:
	Engine.max_fps = 60
	create_timer(110).timeout.connect(func(): push_error("BUILDING SHELTER COOP TIMEOUT"); quit(1))
	host_game = spawn()
	client_game = spawn()
	await frames()
	var api: bool = host_game.has_method("shelter_action") and host_game.campaign.has_method("activate_shelter")
	check(api, "production coop scenes expose authoritative building shelter operations")
	if api: await flow()
	client_game.network.close_session()
	host_game.network.close_session()
	await frames(3)
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
func flow() -> void:
	var port: int = 39000 + int(Time.get_ticks_msec() % 1000)
	check(host_game.network.host(port, "shelter-local-fixture", "127.0.0.1") == OK, "opens actual loopback shelter host")
	client_game.join_private("127.0.0.1", port, "shelter-local-fixture")
	for _i: int in range(300):
		await frames(1)
		if host_game.campaign.players.size() == 2 and host_game.campaign.players.has(client_game.local_identity): break
	await frames(12)
	var guest: String = client_game.local_identity
	check(host_game.campaign.players.has(guest) and not client_game.authoritative, "guest authenticates with its own character before any shelter actions")
	if not host_game.campaign.players.has(guest): return
	host_game.set_physics_process(false)
	client_game.set_physics_process(false)
	for actor: CharacterBody3D in host_game.survivors.values(): actor.set_physics_process(false)
	for enemy: CharacterBody3D in host_game.enemies: enemy.set_physics_process(false)
	var building: Dictionary = host_game.campaign.layout.buildings[0]
	var id: String = building.id
	var record: Dictionary = host_game.campaign.players[guest]
	for room: Dictionary in building.rooms:
		var at: Vector3 = host_game.campaign.layout.room_position(building, room)
		host_game.campaign.set_position(guest, at)
	var start: Vector3 = host_game.campaign.layout.room_position(building, building.rooms[0])
	host_game.campaign.set_position(guest, start)
	host_game.survivors[guest].position = start
	host_game.survivors[guest].aim_direction = Vector3.RIGHT
	for kind: String in record.session.inventory: record.session.inventory[kind] = 0
	record.session.inventory.bed = 1
	host_game.refresh_stream(true)
	for enemy: CharacterBody3D in host_game.enemies:
		enemy.set_physics_process(false)
		if host_game._building_contains(building, enemy.position):
			enemy.active = false
			enemy.health = 0
	host_game._publish_snapshots()
	await frames(10)
	check(client_game.shelter_context().checked == building.rooms.size() and not host_game.local_record().inspected_rooms == record.inspected_rooms, "guest receives its real inspection status without copying its room checks to host")
	client_game.shelter_action("place_bed")
	await frames(10)
	host_game._publish_snapshots()
	await frames(10)
	check(host_game.campaign.beds.has(id) and client_game.campaign.beds.has(id) and record.session.inventory.bed == 0 and client_game.session.inventory.bed == 0, "authenticated guest placement consumes only its bed and publishes shared world bed")
	client_game.shelter_action("activate_shelter")
	await frames(10)
	host_game._publish_snapshots()
	await frames(10)
	check(host_game.campaign.shelter.get("building", "") == id and client_game.campaign.shelter.get("building", "") == id and host_game.session.shelter_built and client_game.session.shelter_built, "guest activates one shared team shelter; neither a second private base nor a duplicate depot appears")
	host_game.campaign.enter_shelter(guest)
	record.session.stash.food = 1
	host_game._publish_snapshots()
	await frames(10)
	client_game.shelter_action("abandon_shelter")
	await frames(10)
	check(not host_game.campaign.shelter.is_empty() and record.session.stash.food == 1 and host_game.campaign.beds.has(id), "guest cannot abandon occupied shared depot over authenticated network command")
	client_game.withdraw("food")
	await frames(10)
	client_game.shelter_action("abandon_shelter")
	await frames(10)
	host_game._publish_snapshots()
	await frames(10)
	check(host_game.campaign.shelter.is_empty() and client_game.campaign.shelter.is_empty() and client_game.session.inventory.bed == 1 and not host_game.session.shelter_built, "network withdrawal then abandonment commits once and returns bed only to actor completing abandonment")
	var path := "user://building_shelter_coop_checkpoint.json"
	check(host_game.save_campaign(path) == OK, "production checkpoint saves inspection and returned bed alongside private ENet authority")
	var json := JSON.new()
	var parsed: Error = json.parse(FileAccess.get_file_as_string(path))
	var restored = load("res://codigo/sistema/campaign_state.gd").new()
	check(parsed == OK and restored.apply_dict(json.data.campaign) == OK and restored.players[guest].session.inventory.bed == 1 and restored.players[guest].inspected_rooms == record.inspected_rooms, "actual checkpoint JSON restores guest bed and own inspection receipts without granting a new shelter")
