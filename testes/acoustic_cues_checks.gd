extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)

func _run() -> void:
	create_timer(80.0).timeout.connect(func(): push_error("Acoustic timeout"); quit(1))
	var game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.automatic_persistence = false
	game.seed_override = 17321
	root.add_child(game)
	await physics_frame
	await process_frame
	game.set_physics_process(false)
	var cues = game.get_node("AcousticCues")
	cues.set_physics_process(false)
	for enemy in game.enemies.duplicate():
		game.damage_enemy(enemy, 10000)
	cues.silence(true)
	var origin: Vector3 = game.player.global_position
	var right: Vector3 = game.camera.global_basis.x
	game._spawn_enemy_record("warning", origin + right * 2, "walker", 100)
	var target = game.enemies.back()
	target.alert_state = "chase"
	cues._physics_process(0.01)
	check(cues.caption.contains("direita") and cues.voice.stream == cues.defaults[1], "pursuit right")
	var prior: float = cues.cooldown
	cues._physics_process(0.05)
	check(cues.cooldown < prior, "persistent pursuit does not restart")
	target.global_position = origin - right * 2
	target.alert_state = "confirm"
	cues._physics_process(0.01)
	check(cues.caption.contains("esquerda") and cues.voice.stream == cues.defaults[2], "confirmation left")
	target.attack_pending = true
	cues._physics_process(0.01)
	check(cues.caption.begins_with("Golpe") and cues.voice.stream == cues.defaults[3], "strike overrides cooldown")
	cues.collected(origin)
	check(cues.contact.stream == cues.defaults[4] and cues.voice.playing, "pickup leaves warning intact")
	game.paused = true
	cues._physics_process(0.1)
	check(cues.caption.is_empty() and not cues.voice.playing and not cues.contact.playing, "pause clears cues")
	game.paused = false
	cues._physics_process(0.1)
	check(cues.caption.is_empty(), "no duplicate after pause")
	target.attack_pending = false
	target.alert_state = "chase"
	cues._physics_process(0.5)
	var pressure: float = cues.intensity
	game.get_node("CriticalPulse").play()
	cues._physics_process(0.5)
	check(pressure > cues.intensity and cues.intensity > 0, "pressure yields to critical pulse")
	var box_id: String = game.campaign.containers.keys()[0]
	game.player.position = game.campaign.layout.containers[box_id].position
	game.local_record().position = game.player.position
	game.refresh_stream(true)
	var record: Dictionary = game.local_record()
	record.position = game.container_nodes[box_id].position
	record.loot[box_id].remaining = {"water": 1}
	game.session.inventory.food = game.session.capacity
	game._interact(game.local_identity)
	check(not cues.contact.playing and not record.loot[box_id].remaining.is_empty(), "full bag stays silent")
	game.session.inventory.food = 0
	game._interact(game.local_identity)
	check(record.loot[box_id].remaining.is_empty() and cues.contact.playing, "successful pickup plays")
	cues.contact.stop()
	game._interact(game.local_identity)
	check(not cues.contact.playing, "empty box stays silent")
	game.local_record().status = "downed"
	cues._physics_process(0.1)
	check(cues.history.is_empty() and cues.intensity == 0, "downed resets")
	game.free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
