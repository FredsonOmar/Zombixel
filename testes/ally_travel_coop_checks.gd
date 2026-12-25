extends SceneTree
var passed: Array[String] = []
var failed: Array[String] = []
var host_game
var client_game
func _initialize() -> void: call_deferred("run")
func check(ok: bool, text: String) -> void:
	(passed if ok else failed).append(text)
	print(("PASS " if ok else "FAIL ") + text)
func frames(n: int = 8) -> void:
	for i in range(n): await process_frame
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
	game.automatic_persistence = false
	game.start_in_developer_mode = false
	game.seed_override = 17321
	view.add_child(game)
	return game
func run() -> void:
	Engine.max_fps = 60
	create_timer(90).timeout.connect(func(): push_error("ALLY COOP TIMEOUT"); quit(1))
	host_game = spawn()
	client_game = spawn()
	await frames()
	var port: int = 39500 + int(Time.get_ticks_msec() % 1000)
	check(host_game.network.host(port, "allies-isolated-fixture", "127.0.0.1") == OK, "actual ENet host opens for NPC authority test")
	client_game.join_private("127.0.0.1", port, "allies-isolated-fixture")
	for i in range(300):
		await frames(1)
		if host_game.campaign.players.has(client_game.local_identity): break
	await frames(10)
	var guest: String = client_game.local_identity
	check(host_game.campaign.players.has(guest) and not client_game.authoritative, "guest authenticates using existing session authority")
	if host_game.campaign.players.has(guest): await flow(guest)
	client_game.network.close_session()
	host_game.network.close_session()
	await frames(3)
	host_game.get_parent().queue_free()
	client_game.get_parent().queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
func flow(guest: String) -> void:
	host_game.set_physics_process(false)
	client_game.set_physics_process(false)
	for actor in host_game.survivors.values(): actor.set_physics_process(false)
	for enemy in host_game.enemies: enemy.set_physics_process(false)
	var origin: Vector3 = host_game.campaign.players[guest].position
	check(host_game.register_existing_ally("guest_npc", "Aliada convidada", guest, origin + Vector3(1, 0, 0)), "host registers existing NPC linked to authenticated guest, not host")
	host_game._publish_snapshots()
	await frames(12)
	check(client_game.allies.records.has("guest_npc") and client_game.ally_runtime.nodes.has("guest_npc") and client_game.ally_context().rows.size() == 1, "owner receives persistent roster, physical NPC and actionable status over real snapshots")
	host_game.ally_action("send", "guest_npc")
	check(host_game.allies.records.guest_npc.state == "following", "host cannot command another owner's ally through local UI API")
	host_game.allies.send("guest_npc", guest, origin + Vector3(0, 0, 8))
	host_game.allies.update_position("guest_npc", origin + Vector3(0, 0, 8))
	host_game.allies.arrive("guest_npc", origin + Vector3(0, 0, 8))
	host_game.ally_runtime.dispose()
	host_game.ally_runtime.refresh()
	host_game._publish_snapshots()
	await frames(12)
	client_game.ally_action("call_radio", "guest_npc")
	await frames(10)
	check(host_game.allies.records.guest_npc.state == "waiting", "authenticated guest command still rejects inactive radio at host")
	var owner = host_game.campaign.players[guest].session
	owner.inventory.radio = 1
	owner.radio_charge = 100
	owner.set_radio_on(true)
	host_game._publish_snapshots()
	await frames(12)
	client_game.ally_action("call_radio", "guest_npc")
	await frames(10)
	host_game._publish_snapshots()
	await frames(12)
	check(host_game.allies.records.guest_npc.state == "returning" and client_game.allies.records.guest_npc.state == "returning", "guest radio command is host-authorized and replicated without client-side travel simulation")
	var original: Dictionary = host_game.allies.to_dict()
	host_game._network_command(9999, {"op": "ally", "action": "send", "ally_id": "guest_npc", "identity": guest})
	check(host_game.allies.to_dict() == original, "unregistered peer cannot spoof ally owner with payload identity")
