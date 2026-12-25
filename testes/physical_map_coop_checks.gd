extends SceneTree
## Two complete playable scenes over real loopback ENet, personal maps and death.
var passed: Array[String] = []
var failed: Array[String] = []
var host_game
var client_game

func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	print(("PASS " if ok else "FAIL ") + label)
	(passed if ok else failed).append(label)
func frames(count: int) -> void:
	for _i in range(count): await process_frame
	# Fixed FPS advances simulation faster than the real ENet send clock.
	if count >= 5 and is_instance_valid(host_game) and is_instance_valid(host_game.network):
		var net = host_game.network
		var deadline := Time.get_ticks_msec() + 3500
		while net.active and (not net._snapshot_pending.is_empty() or not net._snapshot_inflight.is_empty()) and Time.get_ticks_msec() < deadline:
			OS.delay_msec(8)
			await process_frame
func spawn_game():
	var viewport := SubViewport.new()
	viewport.size = Vector2i(640, 360)
	viewport.own_world_3d = true
	root.add_child(viewport)
	var scene = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	scene.start_in_developer_mode = false
	scene.seed_override = 17321
	scene.automatic_persistence = false
	viewport.add_child(scene)
	return scene
func map_click(point: Vector2) -> void:
	for pressed: bool in [true, false]:
		var event := InputEventMouseButton.new()
		event.position = point
		event.button_index = MOUSE_BUTTON_LEFT
		event.pressed = pressed
		client_game.get_viewport().push_input(event, true)
		await frames(2)
func finish() -> void:
	if is_instance_valid(client_game): client_game.network.close_session()
	if is_instance_valid(host_game): host_game.network.close_session()
	await frames(3)
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
func run() -> void:
	Engine.max_fps = 60
	create_timer(85).timeout.connect(func(): push_error("PHYSICAL MAP COOP TIMEOUT"); quit(1))
	host_game = spawn_game()
	client_game = spawn_game()
	await frames(5)
	check(host_game.session.has_method("craft_map"), "production inventory supports physical cartography before coop acceptance")
	if not host_game.session.has_method("craft_map"):
		await finish()
		return
	var port: int = 35000 + int(Time.get_ticks_msec() % 1000)
	check(host_game.network.host(port, "physical-map-fixture", "127.0.0.1") == OK, "physical map coop opens an actual loopback-only ENet host")
	client_game.join_private("127.0.0.1", port, "physical-map-fixture")
	for _i in range(300):
		await frames(1)
		if host_game.campaign.players.size() == 2 and client_game.local_identity == client_game.network.local_identity and not client_game.authoritative: break
	await frames(15)
	var id: String = client_game.local_identity
	check(host_game.campaign.players.has(id) and client_game.network.active, "second real scene authenticates as its own persistent survivor")
	if not host_game.campaign.players.has(id):
		await finish()
		return
	var remote: Dictionary = host_game.campaign.players[id]
	check(not remote.session.has_map() and remote.map.visited.is_empty() and remote.map.discovered.is_empty(), "late guest without map records neither its spawn terrain nor important places")
	client_game.hud.show_tab("map")
	await frames(4)
	check(not client_game.map_open, "real client cannot open the map without the carried item")
	client_game.network.submit({"op": "waypoints", "points": [Vector2.ZERO], "active": 0})
	await frames(8)
	check(remote.map.waypoints.is_empty(), "authenticated but mapless client cannot forge a saved destination on the host")
	remote.session.inventory.paper = 1
	remote.session.inventory.pen = 1
	host_game._publish_snapshots()
	await frames(10)
	client_game.craft_map()
	await frames(16)
	check(remote.session.has_map() and client_game.session.has_map() and remote.session.inventory.paper == 0 and remote.session.inventory.pen == 0, "client crafting command consumes only its host-owned materials and replicates the resulting physical item")
	check(not host_game.session.has_map(), "guest fabrication does not grant a map to the host")
	client_game.set_minimap_orientation(true)
	await frames(16)
	check(remote.map.minimap_rotates and client_game.local_record().map.minimap_rotates and not host_game.local_record().map.minimap_rotates, "authenticated minimap orientation survives snapshots without changing host settings")
	client_game.hud.show_tab("map")
	await frames(8)
	var model = client_game.local_record().map
	var point := Vector2(900, -900)
	var screen: Vector2 = client_game.hud.map_panel.global_position + client_game.hud.map_panel.world_to_map(point)
	var host_before: Dictionary = host_game.local_record().map.to_dict()
	var fog: Dictionary = remote.map.visited.duplicate(true)
	var pois: Dictionary = remote.map.discovered.duplicate(true)
	await map_click(screen)
	await frames(12)
	check(remote.map.waypoints.is_empty() and not remote.map.has_active_destination(), "first actual client map click only selects and cannot commit or replicate an unconfirmed destination")
	await map_click(screen)
	await frames(30)
	check(remote.map.waypoints.size() == 1 and remote.map.active_destination == 0 and model.waypoints == remote.map.waypoints and model.active_destination == 0, "second actual client click confirms one active destination which survives repeated authoritative snapshots")
	check(remote.map.visited == fog and remote.map.discovered == pois and host_game.local_record().map.to_dict() == host_before, "unknown destination reveals no geography and never edits another player's map")
	client_game.hud.close_panels()
	await frames(6)
	check(client_game.hud.compass.visible, "client active destination enables the real direction-only HUD compass")
	# Ordinary death preserves the data, not the physical carried object.
	var progress: Dictionary = remote.map.to_dict().duplicate(true)
	host_game.receive_damage(id, 500)
	host_game.campaign.tick(16.0)
	host_game.sync_actor(id)
	host_game._publish_snapshots()
	await frames(16)
	check(not remote.session.has_map() and remote.map.to_dict() == progress, "ordinary guest death drops the physical map while preserving explored terrain POIs active destination and saved points")
	check(not client_game.session.has_map() and not client_game.hud.compass.visible and not client_game.hud.map_panel.visible, "death snapshot removes consultation and compass without wiping personal map progress")
	remote.session.inventory.paper = 1
	remote.session.inventory.pencil = 1
	client_game.craft_map()
	await frames(16)
	check(remote.session.has_map() and client_game.local_record().map.active_destination == 0, "guest can manufacture another map after ordinary death and recover its same active destination")
	await _personal_loot(id)
	await _legacy_navigation(id)
	await _large_cartography(id)
	await finish()

func _large_cartography(id: String) -> void:
	var remote: Dictionary = host_game.campaign.players[id]
	var count: int = 0
	for road: Dictionary in host_game.campaign.layout.road_segments:
		var length: float = road.a.distance_to(road.b)
		var direction: Vector2 = (road.b - road.a).normalized()
		for distance: int in range(0, int(length), 2):
			var point: Vector2 = road.a + direction * distance
			remote.map.visit(Vector3(point.x, 0, point.y))
			count += 1
			if count >= 8704: break
		if count >= 8704: break
	var document: Dictionary = remote.map.to_dict()
	check(var_to_bytes(document).size() > host_game.network.MAX_SNAPSHOT_BYTES, "real explored street knowledge fixture exceeds unchanged network packet cap")
	var before: Dictionary = client_game.local_record().map.to_dict()
	host_game._publish_snapshots()
	await frames(25)
	check(client_game.local_record().map.to_dict() == document and before != document, "large accumulated map survives real ENet snapshots without truncating any knowledge or freezing guest updates")

func _legacy_navigation(id: String) -> void:
	var remote: Dictionary = host_game.campaign.players[id]
	remote.map.waypoints.clear()
	for i: int in range(160): remote.map.waypoints.append(Vector2(i, i))
	remote.map.active_destination = -1
	host_game._publish_snapshots()
	await frames(14)
	var personal = client_game.local_record().map
	check(personal.waypoints.size() == 160 and personal.active_destination == -1, "real personalized ENet snapshot preserves all valid legacy points beyond the new-addition cap")
	personal.set_active_destination(159)
	await frames(22)
	check(remote.map.active_destination == 159 and personal.active_destination == 159 and remote.map.waypoints.size() == 160, "guest can activate a preserved high-index legacy point without host rejection or truncation")
	var forged: Array[Vector2] = personal.waypoints.duplicate()
	forged.append(Vector2(2000, 2000))
	client_game.network.submit({"op": "waypoints", "points": forged, "active": 160})
	await frames(10)
	check(remote.map.waypoints.size() == 160 and remote.map.active_destination == 159, "legacy navigation allowance cannot be forged into unbounded new point growth")

func _personal_loot(id: String) -> void:
	var remote: Dictionary = host_game.campaign.players[id]
	var building: Dictionary = host_game.campaign.layout.buildings[0]
	var ids: Array[String] = []
	for box_id: String in host_game.campaign.containers:
		if host_game.campaign.containers[box_id].building == building.id: ids.append(box_id)
	check(not ids.is_empty(), "personal loot-state fixture uses actual containers belonging to one generated POI")
	if ids.is_empty(): return
	for kind: String in host_game.session.inventory: host_game.session.inventory[kind] = 0
	host_game.session.inventory.map = 1
	var room: Dictionary = building.rooms[0]
	var center: Vector2 = room.rect.get_center()
	var inside: Vector3 = building.position + Vector3(center.x, int(room.floor) * 3.2, center.y)
	host_game.player.position = inside
	host_game.survivors[id].position = inside + Vector3(1, 0, 0)
	host_game.campaign.set_position(host_game.local_identity, host_game.player.position)
	host_game.campaign.set_position(id, host_game.survivors[id].position)
	host_game._observe_nearby()
	var before: Dictionary = host_game.local_record().map.containers.duplicate(true)
	for box_id: String in ids:
		var box: Dictionary = host_game.campaign.get_personal_container(id, box_id)
		for kind: String in remote.session.inventory: remote.session.inventory[kind] = 0
		remote.session.inventory.map = 1
		host_game.survivors[id].position = box.position
		host_game.campaign.set_position(id, box.position)
		host_game._observe_nearby()
		host_game.campaign.loot(id, box_id)
	host_game._publish_snapshots()
	await frames(16)
	check(remote.map.get_discovered_pois()[building.id].looted and client_game.local_record().map.get_discovered_pois()[building.id].looted, "guest personally emptying all containers marks that POI looted on its replicated personal map")
	check(host_game.local_record().map.containers == before and not host_game.local_record().map.get_discovered_pois()[building.id].looted, "nearby ally loot never changes the host POI indicator even with both carrying maps")
	check(client_game.local_record().loot == remote.loot and not host_game.campaign.get_personal_container(host_game.local_identity, ids[0]).remaining.is_empty(), "real ENet snapshot replicates only guest personal loot and leaves host's same container full")
	var rendered: Node3D = client_game.container_nodes.get(ids[0])
	check(rendered != null and rendered.get_meta("empty", false) and not rendered.get_node("Contents").visible and rendered.get_node("Lid").rotation_degrees.x > 90, "guest actually sees its personally emptied box open and empty after snapshots")
	var first_due: float = INF
	for box_id: String in ids: first_due = minf(first_due, remote.loot[box_id].next_refill)
	# Advance the refill subsystem's real clock, not corrupt canonical deadlines.
	host_game.set_physics_process(false)
	host_game.campaign.elapsed_minutes = first_due
	host_game.campaign.minute = fposmod(960.0 + first_due, 1440.0)
	for record: Dictionary in host_game.campaign.players.values():
		record.session.elapsed_minutes = first_due
		record.session.minute = host_game.campaign.minute
	host_game.campaign._refill()
	host_game._publish_snapshots()
	await frames(12)
	check(ids.size() == 1 or (remote.map.get_discovered_pois()[building.id].looted and client_game.local_record().map.get_discovered_pois()[building.id].looted), "partial personal refill preserves faded building in host and client map")
	var all_due: float = first_due
	for box_id: String in ids:
		if remote.loot[box_id].remaining.is_empty(): all_due = maxf(all_due, remote.loot[box_id].next_refill)
	host_game.campaign.elapsed_minutes = all_due
	host_game.campaign.minute = fposmod(960.0 + all_due, 1440.0)
	for record: Dictionary in host_game.campaign.players.values():
		record.session.elapsed_minutes = all_due
		record.session.minute = host_game.campaign.minute
	host_game.campaign._refill()
	host_game._publish_snapshots()
	await frames(12)
	check(not remote.map.get_discovered_pois()[building.id].looted and not client_game.local_record().map.get_discovered_pois()[building.id].looted, "only full associated personal refill restores normal map appearance over real ENet")
	rendered = client_game.container_nodes.get(ids[0])
	check(rendered != null and not rendered.get_meta("empty", true) and rendered.get_node("Contents").visible and rendered.get_node("Lid").rotation_degrees.x == 0, "guest rendered container automatically closes when its personal stock refills")
