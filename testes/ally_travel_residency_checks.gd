extends SceneTree
## Real world streaming with the full cooperative player set plus independent NPCs.
var passed: Array[String] = []
var failed: Array[String] = []
var game
func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)
func supported(point: Vector3) -> bool:
	var query := PhysicsRayQueryParameters3D.create(point + Vector3(0, 1, 0), point - Vector3(0, 1, 0), 1)
	return not game.get_world_3d().direct_space_state.intersect_ray(query).is_empty()
func run() -> void:
	RenderingServer.render_loop_enabled = false
	create_timer(100).timeout.connect(func(): push_error("ALLY RESIDENCY TIMEOUT"); quit(1))
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.automatic_persistence = false
	game.start_in_developer_mode = false
	game.seed_override = 17321
	root.add_child(game)
	for i in range(3): await physics_frame
	game.set_physics_process(false)
	game.player.set_physics_process(false)
	for enemy in game.enemies.duplicate(): game.damage_enemy(enemy, 10000)
	for i in range(7):
		var owner: String = ("%032d" % (i + 1))
		game.campaign.add_player(owner)
		game.campaign.players[owner].position = game.player.position
	check(game.campaign.players.size() == 8, "fixture retains all eight existing cooperative player slots")
	var far_building: Dictionary = {}
	for building: Dictionary in game.campaign.layout.buildings:
		if building.position.distance_to(game.player.position) > 500:
			far_building = building
			break
	var distant: Vector3 = far_building.entrance + Vector3(0, 0, 8)
	check(not supported(distant), "independent distant NPC starts outside the player's streamed collision interest")
	for i in range(32):
		var point: Vector3 = distant if i == 0 else game.player.position + Vector3(2, 0, 0)
		check(game.register_existing_ally("resident_%d" % i, "Provisório", game.local_identity, point), "bounded NPC adapter registers existing ally %d without consuming human slots" % i)
	game.refresh_stream(true)
	for enemy in game.enemies: enemy.set_physics_process(false)
	await physics_frame
	check(game.environment_stream.building_nodes.has(far_building.id) and supported(distant), "full human party plus NPC roster streams real distant floors and buildings")
	check(supported(game.player.position) and game.campaign.players.size() == 8, "NPC interest preserves player floor support and cooperative slot ownership")
	var npc = game.ally_runtime.nodes.resident_0
	var before: Vector3 = npc.position
	for i in range(8):
		npc.drive(1.0 / 60.0, Vector3.RIGHT, 2.6)
		await physics_frame
	check(npc.is_on_floor() and absf(npc.position.y - before.y) < 0.2 and npc.position.distance_to(before) > 0.05, "far NPC walks on its streamed collider instead of falling when human party is full")
	game.allies.records.clear()
	game.ally_runtime.refresh()
	game.refresh_stream(true)
	await physics_frame
	check(not game.environment_stream.building_nodes.has(far_building.id) and not supported(distant), "removing NPC interest releases its distant collision without retaining stale chunks")
	game.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
