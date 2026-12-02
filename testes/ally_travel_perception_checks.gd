extends SceneTree
var passed: Array[String] = []
var failed: Array[String] = []
var game
func _initialize() -> void: call_deferred("run")
func check(ok: bool, text: String) -> void:
	(passed if ok else failed).append(text)
	print(("PASS " if ok else "FAIL ") + text)
func run() -> void:
	create_timer(45).timeout.connect(func(): push_error("ALLY PERCEPTION TIMEOUT"); quit(1))
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.automatic_persistence = false
	game.start_in_developer_mode = false
	game.seed_override = 17321
	root.add_child(game)
	for i in range(3): await physics_frame
	game.set_physics_process(false)
	game.player.set_physics_process(false)
	for enemy in game.enemies.duplicate(): game.damage_enemy(enemy, 10000)
	var origin: Vector3 = game.player.position
	var npc_point: Vector3 = origin + Vector3(0, 0, 3)
	check(game.register_existing_ally("sighted_ally", "Aliada", game.local_identity, npc_point), "perception fixture uses real physical NPC")
	var building: Dictionary = game.campaign.layout.buildings[0]
	game._spawn_enemy_record(building.id + "_guard", npc_point + Vector3(1, 0, 0), "walker", 50)
	var enemy = game.enemies.back()
	enemy.set_physics_process(false)
	game._select_enemy_target()
	check(enemy.home.player == game.ally_runtime.nodes.sighted_ally, "existing infected authority can target closer NPC rather than only player characters")
	var seen: bool = enemy.can_see_player()
	check(seen, "existing infected perception accepts reused NPC actor without player-only crouch API")
	var health: int = game.allies.records.sighted_ally.health
	enemy.home.enemy_attack(enemy)
	check(game.allies.records.sighted_ally.health == health - 12 and game.session.health == 100, "existing infected attack damages persisted NPC once, not its human owner")
	game.player.controlled_locally = false
	game.player.network_input = {"move": Vector2.ZERO, "crouch": true}
	check(enemy.can_see_player(), "human owner's crouch cannot hide an independently traveling NPC")
	var before: Vector3 = game.allies.records.sighted_ally.position
	game.ally_runtime.tick(0.016)
	check(game.ally_runtime.motion_status.sighted_ally == "fleeing" and game.allies.records.sighted_ally.position.distance_to(before) < 0.15, "real spotted NPC flees by continuous physical motion instead of teleport")
	game.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
