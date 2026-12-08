extends SceneTree
var passed: Array[String] = []
var failed: Array[String] = []
func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	print(("PASS " if ok else "FAIL ") + label)
	(passed if ok else failed).append(label)
func write_json(path: String, data: Dictionary) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify(data))
	file.close()
func make_game():
	var game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.automatic_persistence = false
	game.start_in_developer_mode = false
	game.seed_override = 812
	root.add_child(game)
	game.set_physics_process(false)
	return game
func run() -> void:
	create_timer(60).timeout.connect(func(): push_error("DEVELOPER RESTORATION TIMEOUT"); quit(1))
	var game = make_game()
	check(game.has_method("set_developer_mode"), "developer restoration uses the actual production transition")
	if not game.has_method("set_developer_mode"):
		game.free()
		print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
		quit(1)
		return
	var guest_id := "e".repeat(32)
	var guest: Dictionary = game.campaign.add_player(guest_id)
	game._spawn_survivors()
	var normal_position: Vector3 = guest.position
	var id: String = str(game.campaign.layout.buildings[0].id) + "_guard"
	for existing: CharacterBody3D in game.enemies:
		if existing.get_meta("id") == id:
			game.enemies.erase(existing)
			existing.get_parent().get_parent().free()
			break
	game._spawn_enemy_record(id, game.player.position + Vector3(4, 0, 0), "walker", 42)
	var enemy: CharacterBody3D = game.enemies.back()
	enemy.attack_pending = true
	enemy.attack_time = 0.4
	var enemy_position: Vector3 = enemy.position
	check(game.set_developer_mode(true), "review fixture enters detached DEV while a close threat and another persistent survivor exist")
	game.survivors[guest_id].position += Vector3(40, 0, 0)
	check(game.set_developer_mode(false), "review fixture can return to the preserved normal campaign")
	check(game.survivors[guest_id].position == normal_position and game.campaign.players[guest_id].position == normal_position, "every non-local survivor actor is restored before a normal tick can copy sandbox movement into progress")
	var same_enemy := false
	for restored: CharacterBody3D in game.enemies:
		if restored.get_meta("id") == id:
			same_enemy = restored == enemy and restored.position == enemy_position and restored.health == 42 and restored.attack_pending and restored.attack_time == 0.4
	check(same_enemy, "nearby attacking enemy returns as the same live actor with exact position health and pending attack, bypassing only new-spawn exclusion")
	game.queue_free()
	await process_frame
	await _credentials()
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
func _credentials() -> void:
	var path := "res://output/validation/dev-credential-fixture.json"
	var fixture: Dictionary = {"version": 1, "credentials": {"127.0.0.1:27970": {"identity": "a".repeat(32), "token": "b".repeat(64)}}}
	write_json(path, fixture)
	var original: String = FileAccess.get_file_as_string(path)
	var game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = true
	game.credentials_path = path
	game.seed_override = 812
	game.automatic_persistence = true
	root.add_child(game)
	game.set_physics_process(false)
	check(game.is_developer_mode() and game.saved_credentials.is_empty() and FileAccess.get_file_as_string(path) == original, "explicit developer startup never reads or writes even the explicit isolated credential fixture")
	check(game.set_developer_mode(false) and game.automatic_persistence and game.saved_credentials == fixture.credentials, "returning to normal loads skipped existing reconnect endpoints before permitting persistence")
	check(game.save_saved_credentials() == OK and JSON.parse_string(FileAccess.get_file_as_string(path)).credentials == fixture.credentials, "subsequent normal credential writes preserve every existing reconnect identity")
	game.automatic_persistence = false
	game.queue_free()
	await process_frame
	var broken: String = "{broken fixture"
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(broken)
	file.close()
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = true
	game.credentials_path = path
	game.seed_override = 812
	root.add_child(game)
	game.set_physics_process(false)
	check(not game.set_developer_mode(false) and game.is_developer_mode() and not game.automatic_persistence and game.notice_text.contains("credenciais"), "failed deferred credential read keeps the developer sandbox and reports failure instead of enabling unsafe normal writes")
	game.save_saved_credentials()
	check(FileAccess.get_file_as_string(path) == broken, "failed credential restoration cannot overwrite the original invalid fixture with an empty store")
	game.queue_free()
	await process_frame
	DirAccess.remove_absolute(path)
