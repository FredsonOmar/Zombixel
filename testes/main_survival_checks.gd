extends SceneTree

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var passed: Array[String] = []
	var failed: Array[String] = []
	var text := "configured main scene opens the generated survival campaign while preserving the compact prototype"
	var ok := str(ProjectSettings.get_setting("application/run/main_scene")) == "res://cenas/principal/expedition_campaign.tscn" and ResourceLoader.exists("res://cenas/prototipos/survival_prototype.tscn")
	print(("PASS " if ok else "FAIL ") + text)
	if ok:
		passed.append(text)
	else:
		failed.append(text)
	await _check_fractional_health(passed, failed)
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _check(ok: bool, label: String, passed: Array[String], failed: Array[String]) -> void:
	print(("PASS " if ok else "FAIL ") + label)
	(passed if ok else failed).append(label)

func _check_fractional_health(passed: Array[String], failed: Array[String]) -> void:
	var scene := load("res://cenas/prototipos/survival_prototype.tscn") as PackedScene
	if scene == null:
		_check(false, "survival prototype loads", passed, failed)
		return
	var world = scene.instantiate()
	root.add_child(world)
	current_scene = world
	await physics_frame
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	var session = world.session
	session.health = 60.75
	world.player.health = 60
	session.hunger = 30.0
	world.consume("food")
	_check(is_equal_approx(session.health, 60.75) and session.hunger == 65.0, "food preserves fractional health", passed, failed)
	session.health = 60.75
	world.consume("medicine")
	_check(is_equal_approx(session.health, 95.75) and world.player.health == 95, "medicine preserves fractional healing and updates actor", passed, failed)
	world.start_outing()
	session.health = 80.75
	world.player.health = 80
	world.player.position = world.BASE + Vector3(0, 0, 0.6)
	world.interact_nearest()
	_check(world.is_home() and is_equal_approx(session.health, 80.75), "returning to shelter preserves fractional health", passed, failed)
	session.health = 80.75
	var path := "res://output/validation/task23-health-fixture.json"
	if FileAccess.file_exists(path) or FileAccess.file_exists(path + ".tmp"):
		_check(false, "health test refuses existing fixture", passed, failed)
	else:
		var saved: bool = world.save_game(path) == OK
		_check(saved and is_equal_approx(session.health, 80.75), "checkpoint save preserves live fractional health", passed, failed)
		if saved:
			session.health = 40.0
			world.player.health = 40
			_check(world.load_game(path) == OK and is_equal_approx(world.session.health, 80.75) and world.player.health == 80, "checkpoint reload restores precise health and actor display", passed, failed)
			_check(DirAccess.remove_absolute(path) == OK, "health test removes its owned fixture", passed, failed)
	world.player.health = 42
	world.consume("water")
	_check(world.session.health == 42.0, "external integer damage remains authoritative on mismatch", passed, failed)
	world.queue_free()
	await process_frame
