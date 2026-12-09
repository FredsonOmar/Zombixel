extends SceneTree
## Real campaign scene, isolated save-free fixture. No network or microphone.
const Ambience = preload("res://codigo/apresentacao/audio/ambiente_campanha.gd")
var passed := 0
var failed := 0

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, description: String) -> void:
	print(("PASS " if ok else "FAIL ") + description)
	if ok:
		passed += 1
	else:
		failed += 1

func _spawn():
	var game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.seed_override = 7024
	game.automatic_persistence = false
	game.start_in_developer_mode = false
	root.add_child(game)
	game.paused = true
	return game

func _wait_update() -> void:
	for i in range(24):
		await physics_frame

func _matches(game) -> bool:
	var p := Vector2(game.player.global_position.x, game.player.global_position.z)
	var expected: Vector3 = game.campaign.layout.biome_weights(p)
	return game.local_ambience._weights.is_equal_approx(expected) and is_equal_approx(game.local_ambience._water, Ambience.water_proximity(p, game.campaign.layout.water))

func _run() -> void:
	create_timer(60).timeout.connect(func(): push_error("AMBIENCE INTEGRATION TIMEOUT"); quit(1))
	var game = _spawn()
	var sound = game.get_node_or_null("LocalAmbience")
	check(sound != null and sound == game.local_ambience, "campaign owns exactly one named local ambience")
	if sound == null:
		quit(1)
		return
	check(sound._has_context and _matches(game), "initial local spawn context is applied")
	check(sound._listener.is_current() and sound._listener.global_position.is_equal_approx(game.player.global_position + Vector3.UP * 1.5), "active listener at local actor ear height")
	await _wait_update()
	check(sound.get_child_count() == 5 and sound._beds[0].playing, "four bounded players, listener and running bed")
	var city: Vector2 = game.campaign.layout.city.get_center()
	game.player.position = Vector3(city.x, game.player.position.y, city.y)
	game.campaign.minute = 720
	await _wait_update()
	check(_matches(game) and sound._weights.z > 0.9 and not sound._night, "periodic context follows urban daytime")
	var body: Dictionary = game.campaign.layout.water[0]
	var shore: Vector2 = body.rect.get_center()
	game.player.position = Vector3(shore.x, game.player.position.y, shore.y)
	game.campaign.minute = 1080
	game.authoritative = false
	await _wait_update()
	check(_matches(game) and is_equal_approx(sound._water, 1.0) and sound._night, "non-authoritative presentation follows local water and dusk")
	game.campaign.minute = 360
	await _wait_update()
	check(not sound._night, "dawn boundary matches campaign")
	check(game.get_node("LocalAmbience") == sound and sound.get_child_count() == 5, "context changes never recreate the players")
	game.queue_free()
	await process_frame
	check(not is_instance_valid(sound), "campaign teardown releases ambience")
	game = _spawn()
	check(game.local_ambience._has_context and _matches(game), "new campaign starts with fresh context")
	game.queue_free()
	await process_frame
	OS.delay_msec(150)
	print("RESULT %d passed, %d failed" % [passed, failed])
	quit(0 if failed == 0 else 1)
