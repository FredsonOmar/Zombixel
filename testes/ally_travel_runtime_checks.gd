extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []
var game

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)

func finish() -> void:
	game.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func run() -> void:
	create_timer(60).timeout.connect(func(): push_error("ALLY RUNTIME TIMEOUT"); quit(1))
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.automatic_persistence = false
	game.start_in_developer_mode = false
	game.seed_override = 17321
	root.add_child(game)
	for i in range(3): await physics_frame
	game.set_physics_process(false)
	game.player.set_physics_process(false)
	check(game.has_method("ally_action") and game.has_method("ally_context") and game.has_method("register_existing_ally"), "production root integrates explicit NPC ally travel commands and status")
	if not game.has_method("register_existing_ally"):
		await finish()
		return
	var owner: String = game.local_identity
	var point: Vector3 = game.player.position + Vector3(1, 0, 0)
	check(game.register_existing_ally("travel_fixture", "Aliada provisória", owner, point), "existing-ally adapter registers a fixture without adding recruitment gameplay")
	check(game.allies.records.travel_fixture.state == "following" and game.allies.records.size() == 1, "registered ally starts following without populating unrelated NPCs")
	var path := "res://.regression/state/ally-runtime-checkpoint.json"
	DirAccess.make_dir_recursive_absolute("res://.regression/state")
	check(game.save_campaign(path) == OK, "NPC roster writes inside the existing atomic campaign checkpoint")
	if not FileAccess.file_exists(path):
		await finish()
		return
	var document: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	check(document.version == 2 and document.has("allies") and document.campaign.version == 6, "checkpoint envelope versions allies without replacing the campaign shelter schema")
	check(game.load_campaign(path) == OK and game.allies.records.has("travel_fixture") and game.allies.records.travel_fixture.position.distance_to(point) < 0.01, "JSON file reload restores surviving ally identity and physical location")
	var before: Dictionary = game.allies.to_dict()
	document.allies.records.travel_fixture.owner = "unknown-owner"
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify(document, "", true, true))
	file.close()
	var actor = game.player
	check(game.load_campaign(path) == ERR_INVALID_DATA and game.allies.to_dict() == before and game.player == actor, "invalid ally ownership rejects whole checkpoint before replacing campaign or actors")
	game.campaign.damage(owner, 1000)
	game.campaign.tick(16)
	game.sync_actor(owner)
	check(game.allies.records.has("travel_fixture") and game.allies.records.travel_fixture.state != "dead", "ordinary protagonist death never clears surviving NPC roster")
	check(game.save_campaign(path) == OK and game.load_campaign(path) == OK and game.allies.records.has("travel_fixture"), "surviving ally persists through ordinary death checkpoint reload")
	check(game.set_developer_mode(true) and game.register_existing_ally("sandbox_only", "Sandbox", owner, game.player.position + Vector3(1, 0, 0)), "DEV can stage a separate ally roster without mutating normal campaign")
	check(game.allies.records.has("dev_travel_ally"), "explicit DEV sandbox provides one visibly provisional ally for interaction testing")
	check(game.set_developer_mode(false) and game.allies.records.has("travel_fixture") and not game.allies.records.has("sandbox_only"), "leaving DEV restores normal ally state without fixture leakage")
	document = JSON.parse_string(FileAccess.get_file_as_string(path))
	document.erase("allies")
	document.version = 1
	file = FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify(document, "", true, true))
	file.close()
	check(game.load_campaign(path) == OK and game.allies.records.is_empty(), "historical version-one checkpoint loads with empty NPC roster, never invented allies")
	check(game.register_existing_ally("world_reset", "Persistida", owner, game.player.position + Vector3(1, 0, 0)), "normal roster remains usable after historical migration")
	game.session.infection = 100
	game.session.permadead = true
	game.session.health = 0
	game.campaign.tick(0.01)
	check(game.campaign.ended and game.load_campaign(path) == ERR_UNAUTHORIZED, "terminal infection uses existing ended-campaign gate and cannot reload surviving allies from old run")
	current_scene = game
	var input := InputEventKey.new()
	input.keycode = KEY_N
	input.physical_keycode = KEY_N
	input.pressed = true
	root.push_input(input, true)
	await physics_frame
	input = input.duplicate()
	input.pressed = false
	root.push_input(input, true)
	await physics_frame
	input = input.duplicate()
	input.pressed = true
	root.push_input(input, true)
	await physics_frame
	await physics_frame
	var fresh = current_scene
	check(fresh != game and not fresh.campaign.ended and not fresh.allies.records.has("world_reset"), "confirmed existing new-world flow discards old recruited NPCs after terminal infection")
	game = fresh
	game.automatic_persistence = false
	await finish()
