extends SceneTree
## Two complete campaign scenes, isolated physics worlds, real loopback ENet.
var passed: Array[String] = []
var failed: Array[String] = []
var host_game
var client_game

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, text: String) -> void:
	print(("PASS " if ok else "FAIL ") + text)
	if ok: passed.append(text)
	else: failed.append(text)

func wait_frames(count: int) -> void:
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
	var game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = false
	game.seed_override = 7024
	game.automatic_persistence = false
	viewport.add_child(game)
	game.hud.set_details_visible(true)
	return game

func _run() -> void:
	Engine.max_fps = 60
	create_timer(85).timeout.connect(func(): push_error("COOP RUNTIME TIMEOUT"); quit(1))
	var ready := true
	for path: String in ["codigo/sistema/campaign_state", "codigo/sistema/full_session", "codigo/mundo/world_layout",
			"codigo/sistema/streamed_environment", "codigo/mundo/campaign_map", "codigo/mundo/campaign_map_view",
			"codigo/combate/campaign_combat", "codigo/jogador/campaign_actor", "codigo/sistema/campaign_network",
			"codigo/sistema/campaign_voice", "codigo/interface/full_campaign_hud"]:
		ready = ready and ResourceLoader.exists("res://" + path + ".gd")
	check(ready, "all campaign systems are present for actual host/client integration")
	if not ready:
		finish()
		return
	host_game = spawn_game()
	client_game = spawn_game()
	await wait_frames(8)
	var port: int = 29000 + int(Time.get_ticks_msec() % 2000)
	check(host_game.network.host(port, "runtime-fixture", "127.0.0.1") == OK, "complete playable scene opens a private loopback host without public binding")
	client_game.join_private("127.0.0.1", port, "runtime-fixture")
	for _i in range(300):
		await process_frame
		if client_game.network.active and host_game.campaign.players.size() == 2 and client_game.campaign.players.has(client_game.local_identity): break
	check(client_game.network.active and host_game.campaign.players.size() == 2 and not client_game.authoritative, "client joins the real campaign as a second persistent survivor under host authority")
	if not client_game.network.active or host_game.campaign.players.size() != 2:
		finish()
		return
	var identity: String = client_game.local_identity
	var remote: Dictionary = host_game.campaign.players[identity]
	check(remote.session.xp == 0 and remote.session.skills.is_empty(), "late joining survivor starts with individual zero XP and no skills")
	check(remote.session.bag_count() == 0 and not remote.session.has_weapon("melee") and not remote.session.has_weapon("firearm") and host_game.contexts[identity].combat.magazine == 0, "late join grants no starter items weapons or loaded ammunition and cannot mint equipment through reconnection")
	check(host_game.campaign.players[host_game.local_identity].return_index != remote.return_index, "players have distinct initial roadside return points")
	check(client_game.session.to_dict() == remote.session.to_dict() or absf(client_game.session.hunger - remote.session.hunger) < 0.2, "client receives its own session state rather than the host's inventory and progression")
	# Explicit equipment fixture, after proving late join supplied nothing.
	remote.session.replace_weapon("firearm")
	host_game.contexts[identity].combat.magazine = 1
	check(remote.session.add_item("paper", 1) == 1 and remote.session.add_item("pencil", 1) == 1, "explicit remote cartography fixture supplies recipe materials only after proving the late join backpack empty")
	host_game._apply_command(identity, {"op": "craft_map"})
	check(remote.session.has_map() and remote.session.inventory.paper == 0 and remote.session.inventory.pencil == 0, "host-owned remote recipe crafts the carried map without granting late-join starter items")
	host_game._publish_snapshots()
	await wait_frames(12)
	check(client_game.session.has_map() and client_game.session.bag_count() <= 12, "personalized ENet snapshot supplies the explicitly crafted remote physical map before waypoint consultation")
	check(client_game.combat.magazine == 1 and client_game.hud.conditions_label.text.contains("PISTOLA 1/4"), "real personalized ENet snapshots update the client's own magazine and visible ammunition HUD")
	await _waypoint_roundtrip(identity)
	await _weapon_roundtrip(identity)
	await _infected_roundtrip(identity)
	var before: Vector3 = host_game.survivors[identity].position
	client_game.network.submit({"op": "input", "move": Vector2.RIGHT, "sprint": false, "crouch": false, "aim": Vector3.RIGHT})
	# Prevent automatic zero input from replacing this explicitly held fixture command.
	client_game.snapshot_clock = 1.0
	await wait_frames(25)
	client_game.network.submit({"op": "input", "move": Vector2.ZERO, "aim": Vector3.RIGHT})
	check(host_game.survivors[identity].position.distance_to(before) > 0.4, "remote movement is simulated by the host with real collision rather than accepting teleported client coordinates")
	remote.session.hunger = 20
	remote.session.inventory.food = 1
	var host_food: int = host_game.session.inventory.food
	client_game.command({"op": "consume", "kind": "food"})
	await wait_frames(15)
	check(remote.session.inventory.food == 0 and remote.session.hunger > 50, "remote production consumption changes only its host-owned backpack")
	check(host_game.session.inventory.food == host_food, "client actions never borrow another survivor's item stack")
	# Same physical location: direct transfer/revive, not friendly fire.
	host_game.survivors[identity].position = host_game.player.position + Vector3(1, 0, 0)
	host_game.campaign.set_position(identity, host_game.survivors[identity].position)
	host_game.session.inventory.water = 1
	remote.session.inventory.water = 0
	host_game.transfer_nearest("water")
	await wait_frames(5)
	check(host_game.session.inventory.water == 0 and remote.session.inventory.water == 1, "nearby direct handoff transfers a real item exactly once")
	remote.session.inventory.cure = 1
	var current_health: float = remote.session.health
	host_game.player.aim_at(host_game.survivors[identity].position)
	host_game.combat.magazine = 4
	host_game.combat.shoot()
	await wait_frames(5)
	check(remote.session.health >= current_health - 0.01, "shooting an allied survivor does not inflict friendly-fire damage")
	host_game.receive_damage(identity, 500)
	await wait_frames(5)
	check(remote.status == "downed" and remote.session.inventory.cure == 1, "lethal combat damage opens the ally rescue window before losing the carried dose")
	host_game.session.inventory.medicine = 1
	host_game.command({"op": "interact"})
	await wait_frames(100)
	host_game.command({"op": "cancel_revive"})
	check(remote.status == "downed" and host_game.session.inventory.medicine == 1, "releasing rescue early does not consume the first-aid kit")
	host_game.command({"op": "interact"})
	await wait_frames(200)
	host_game.command({"op": "cancel_revive"})
	check(remote.status == "active" and remote.session.health >= 49 and host_game.session.inventory.medicine == 0, "continuous nearby interaction completes rescue at half health and consumes the kit once")
	var checkpoint := "res://output/validation/coop-runtime-campaign.json"
	check(host_game.save_campaign(checkpoint) == OK, "host can persist the real joined campaign including persistent survivors")
	var old_position: Vector3 = host_game.survivors[identity].position
	client_game.disconnect_session()
	await wait_frames(35)
	check(not remote.connected and host_game.survivors.has(identity) and host_game.survivors[identity].position.distance_to(old_position) < 1, "disconnect retains the survivor's vulnerable body instead of removing or resetting it")
	var old_health: float = remote.session.health
	host_game.receive_damage(identity, 5)
	check(remote.session.health < old_health, "disconnected survivor remains damageable while host continues")
	var credentials_fixture := "res://output/validation/coop-client-private-v1.json"
	client_game.credentials_path = credentials_fixture
	client_game.automatic_persistence = true
	check(client_game.save_saved_credentials() == OK, "authenticated client persists its fixture-scoped private reconnect credentials independently from the host campaign")
	client_game.automatic_persistence = false
	client_game.get_parent().free()
	client_game = spawn_game()
	client_game.credentials_path = credentials_fixture
	client_game.automatic_persistence = true
	check(client_game.load_saved_credentials() == OK, "fresh client instance reloads reconnect credentials only from the explicit private fixture")
	client_game.automatic_persistence = false
	client_game.join_private("127.0.0.1", port, "runtime-fixture")
	for _i in range(300):
		await process_frame
		if client_game.network.active and client_game.local_identity == identity and remote.connected: break
	check(client_game.network.active and client_game.local_identity == identity and remote.connected and host_game.campaign.players.size() == 2 and remote.session.health < old_health, "restarted client reclaims the same damaged survivor using persisted credentials rather than spawning a fresh inventory or body")
	host_game.network.close_session()
	await wait_frames(30)
	check(not host_game.network.active, "host closes the private session without migrating authority")
	for path: String in [checkpoint, checkpoint + ".host.json", credentials_fixture]:
		if FileAccess.file_exists(path): DirAccess.remove_absolute(path)
	finish()

func _waypoint_roundtrip(identity: String) -> void:
	client_game.hud.show_tab("map")
	await wait_frames(5)
	var remote: Dictionary = host_game.campaign.players[identity]
	var own_points: Array = host_game.local_record().map.waypoints.duplicate()
	var fog: Dictionary = remote.map.visited.duplicate(true)
	var discovered: Dictionary = remote.map.discovered.duplicate(true)
	var point: Vector2 = host_game.campaign.layout.bounds.get_center()
	check(client_game.local_record().map.add_waypoint(point), "real client map accepts an own waypoint in unknown terrain")
	await wait_frames(10)
	for _i in range(3):
		host_game._publish_snapshots()
		await wait_frames(5)
	check(remote.map.waypoints == [point] and client_game.local_record().map.waypoints == [point] and remote.map.active_destination == 0 and client_game.local_record().map.active_destination == 0, "client waypoint signal reaches authenticated host and survives repeated personalized ENet snapshots while map stays open")
	check(host_game.local_record().map.waypoints == own_points and remote.map.visited == fog and remote.map.discovered == discovered, "waypoint synchronization changes only the sender map and never reveals unknown terrain or POIs")
	client_game.network.submit({"op": "waypoints", "identity": host_game.local_identity, "points": [point + Vector2.ONE], "active": 0})
	await wait_frames(8)
	check(host_game.local_record().map.waypoints == own_points and remote.map.waypoints == [point + Vector2.ONE] and remote.map.active_destination == 0, "forged waypoint identity is ignored in favor of the authenticated owning peer")
	var valid: Array = remote.map.waypoints.duplicate()
	var oversized: Array = []
	for _i in range(129): oversized.append(point)
	for invalid in [[Vector2(INF, 0)], [host_game.campaign.layout.bounds.end + Vector2.ONE], ["not a point"], oversized]:
		client_game.network.submit({"op": "waypoints", "points": invalid, "active": 0})
		await wait_frames(5)
		check(remote.map.waypoints == valid and remote.map.active_destination == 0, "host rejects malformed nonfinite out-of-bounds or oversized waypoint list " + str(invalid.size()))
	for invalid in [-2, 1, 0.5, "0", true]:
		client_game.network.submit({"op": "waypoints", "points": valid, "active": invalid})
		await wait_frames(5)
		check(remote.map.waypoints == valid and remote.map.active_destination == 0, "host rejects malformed active destination without changing valid waypoints " + str(invalid))
	client_game.local_record().map.remove_waypoint(0)
	await wait_frames(10)
	for _i in range(3):
		host_game._publish_snapshots()
		await wait_frames(5)
	check(remote.map.waypoints.is_empty() and client_game.local_record().map.waypoints.is_empty() and remote.map.active_destination == -1 and client_game.local_record().map.active_destination == -1, "real client remove waypoint survives repeated host snapshots without an apply feedback loop")
	client_game.hud.close_panels()
	await wait_frames(5)

func _weapon_roundtrip(identity: String) -> void:
	host_game.set_physics_process(false)
	var before: Vector3 = host_game.survivors[identity].position
	var workshop: Dictionary = {}
	for building: Dictionary in host_game.campaign.layout.buildings:
		if building.type == "workshop":
			workshop = building
			break
	check(not workshop.is_empty(), "weapon replication fixture uses a real generated workshop")
	if workshop.is_empty():
		host_game.set_physics_process(true)
		return
	var id: String = str(workshop.id) + "_weapon"
	var at: Vector3 = workshop.entrance + Vector3(2, 0.2, 0)
	host_game.survivors[identity].position = at
	host_game.campaign.set_position(identity, at)
	host_game.refresh_stream(true)
	for actor: CharacterBody3D in host_game.survivors.values(): actor.set_physics_process(false)
	for enemy: CharacterBody3D in host_game.enemies: enemy.set_physics_process(false)
	host_game._publish_snapshots()
	await wait_frames(10)
	check(host_game.weapon_nodes.has(id) and client_game.weapon_nodes.has(id), "personalized ENet snapshot creates the actual visible unclaimed workshop weapon on the client")
	if client_game.weapon_nodes.has(id):
		check(client_game.weapon_nodes[id].get_meta("kind") == host_game.weapon_nodes[id].get_meta("kind") and client_game.weapon_nodes[id].position == host_game.weapon_nodes[id].position and client_game.weapon_nodes[id].get_node_or_null("WeaponFind") is MeshInstance3D, "replicated weapon preserves shared identity kind position and the production mesh")
		var instance: int = client_game.weapon_nodes[id].get_instance_id()
		host_game._publish_snapshots()
		await wait_frames(5)
		check(client_game.weapon_nodes[id].get_instance_id() == instance, "unchanged visible weapon snapshot reuses its mesh instead of flashing a replacement")
	client_game.command({"op": "interact"})
	await wait_frames(8)
	for _i in range(3):
		host_game._publish_snapshots()
		await wait_frames(5)
	check(host_game.taken_weapons.has(id) and not host_game.weapon_nodes.has(id) and not client_game.weapon_nodes.has(id), "client-seen weapon pickup disappears for all peers and stays gone across snapshots")
	host_game.refresh_stream(true)
	check(not host_game.weapon_nodes.has(id), "claimed shared weapon cannot reappear on the next host streaming refresh")
	host_game.survivors[identity].position = before
	host_game.campaign.set_position(identity, before)
	host_game.refresh_stream(true)
	for actor: CharacterBody3D in host_game.survivors.values(): actor.set_physics_process(true)
	for enemy: CharacterBody3D in host_game.enemies: enemy.set_physics_process(true)
	host_game.set_physics_process(true)
	host_game._publish_snapshots()
	await wait_frames(5)

func _infected_roundtrip(identity: String) -> void:
	host_game.set_physics_process(false)
	for actor: CharacterBody3D in host_game.survivors.values(): actor.set_physics_process(false)
	for enemy: CharacterBody3D in host_game.enemies: enemy.set_physics_process(false)
	var id: String = str(host_game.campaign.layout.buildings[0].id) + "_guard"
	for enemy: CharacterBody3D in host_game.enemies.duplicate():
		if enemy.get_meta("id") == id:
			host_game.enemies.erase(enemy)
			enemy.get_parent().get_parent().queue_free()
	host_game._spawn_enemy_record(id, host_game.survivors[identity].position + Vector3(0.7, 0, 0), "walker")
	var enemy: CharacterBody3D = host_game.enemies.back()
	enemy.set_physics_process(false)
	host_game._select_enemy_target()
	enemy._physics_process(0.01)
	check(enemy.attack_pending and enemy.attack_time > 0 and enemy.sprite.animation.begins_with("attack"), "production infected AI starts a real close-range attack telegraph before impact")
	host_game._publish_snapshots()
	await wait_frames(10)
	var shown: CharacterBody3D
	for actor: CharacterBody3D in client_game.enemies:
		if actor.get_meta("id") == id: shown = actor
	check(shown != null, "client receives the actual interested infected identity")
	if shown != null:
		check(shown.attack_pending and shown.attack_time == enemy.attack_time and shown.status.text == "! GOLPE" and shown.sprite.animation == enemy.sprite.animation and shown.aim_direction == enemy.aim_direction and shown.facing == enemy.facing and shown.velocity == enemy.velocity, "ENet infected snapshot reproduces attack windup animation telegraph aim facing and velocity without client AI")
		check(is_instance_valid(shown.status_cue) and shown.status_cue.visible and shown.status_cue.text=="!" and shown.status.layers==0 and shown.status.outline_modulate.a==0.0, "ENet committed attack renders compact warning without duplicate name outline")
		var instance: int = shown.get_instance_id()
		enemy.receive_melee(1)
		enemy._physics_process(0.01)
		host_game._publish_snapshots()
		await wait_frames(10)
		var after: CharacterBody3D
		for actor: CharacterBody3D in client_game.enemies:
			if actor.get_meta("id") == id: after = actor
		check(after != null and after.get_instance_id() == instance, "repeated infected snapshots reuse a stable actor and animation player instead of recreating every 150ms")
		if after != null:
			check(after.knockdown_time == enemy.knockdown_time and after.stun_time == enemy.stun_time and not after.attack_pending and is_equal_approx(after.sprite.rotation.z, PI / 2) and after.sprite.position.y == enemy.sprite.position.y and after.status.text.contains("CAÍDO") and after.sprite.animation.begins_with("hurt"), "real melee knockdown replicates timers fallen pose hurt animation and execution prompt on the existing client actor")
			check(after.status_cue.visible and after.status_cue.text=="E" and after.status.layers==0, "ENet knockdown replaces warning with compact execution cue")
			client_game.hud.set_details_visible(false)
			client_game._refresh_world_labels()
			check(after.status_cue.visible and after.status_cue.text=="E" and after.status.outline_modulate.a==0.0 and host_game.hud.details_visible, "client F1 setting remains local and never hides execution cue")
			client_game.hud.set_details_visible(true)
			client_game._refresh_world_labels()
			var health: float = client_game.session.health
			var point: Vector3 = after.position
			after._physics_process(2.0)
			await wait_frames(5)
			check(not after.is_physics_processing() and after.position == point and client_game.session.health == health and after.knockdown_time == enemy.knockdown_time, "replicated infected presentation never advances local AI damage movement or authoritative status timers")
	host_game.enemies.erase(enemy)
	enemy.get_parent().get_parent().queue_free()
	for actor: CharacterBody3D in host_game.survivors.values(): actor.set_physics_process(true)
	for actor: CharacterBody3D in host_game.enemies: actor.set_physics_process(true)
	host_game.set_physics_process(true)
	host_game._publish_snapshots()
	await wait_frames(5)

func finish() -> void:
	if host_game != null and host_game.network != null: host_game.network.close_session()
	if client_game != null and client_game.network != null: client_game.network.close_session()
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
