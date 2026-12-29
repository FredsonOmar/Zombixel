extends SceneTree
var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)

func tick() -> void:
	await physics_frame
	await process_frame

func _run() -> void:
	var game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = false
	game.automatic_persistence = false
	game.seed_override = 812
	root.add_child(game)
	await tick()
	var pulse: AudioStreamPlayer = game.get_node("CriticalPulse")
	game.receive_damage(game.local_identity, 64.0)
	await tick()
	check(not pulse.playing and game.session.health > 35.0, "quiet above threshold")
	game.receive_damage(game.local_identity, 2.0)
	await tick()
	check(pulse.playing and game.session.health <= 35.0, "campaign hit triggers pulse below 35")
	var wav := pulse.stream as AudioStreamWAV
	check(wav.loop_mode == AudioStreamWAV.LOOP_DISABLED and is_equal_approx(wav.get_length(), 2.2), "finite recovery cue")
	var pcm := wav.data
	var peaks := [0, 0, 0, 0]
	for i in range(0, pcm.size(), 2):
		var t := float(i) / (2 * wav.mix_rate)
		var index := int(t >= 0.48) + int(t >= 1.06) + int(t >= 1.76)
		peaks[index] = maxi(peaks[index], absi(pcm.decode_s16(i)))
	print("PCM peaks ", peaks)
	check(peaks[0] < 32767 and peaks[0] > peaks[1] and peaks[1] > peaks[2] and peaks[2] > peaks[3] and peaks[3] > 0, "four fading beats")
	game.paused = true
	await tick()
	check(not pulse.playing, "pause stops pulse")
	game.paused = false
	await tick()
	game.receive_damage(game.local_identity, 2.0)
	await tick()
	check(not pulse.playing, "no replay while still critical")
	game.session.health = 50.0
	await tick()
	game.receive_damage(game.local_identity, 20.0)
	await tick()
	check(pulse.playing, "new crossing after recovery")
	game.receive_damage(game.local_identity, 50.0)
	await tick()
	check(not pulse.playing, "downed ends cue")
	game.free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
