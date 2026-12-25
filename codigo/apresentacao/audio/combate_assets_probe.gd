extends SceneTree
const Profile = preload("res://dados/audio/perfil_combate.gd")
var passed := 0
var failed := 0

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, label: String) -> void:
	if ok:
		passed += 1
		print("PASS ", label)
	else:
		failed += 1
		print("FAIL ", label)

func run() -> void:
	var bus := AudioServer.get_bus_index(Profile.BUS)
	check(bus >= 0, "dedicated effects bus")
	check(Profile.SAMPLES.size() == 6, "six effect families")
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.current = true
	root.audio_listener_enable_3d = true
	var emitter := AudioStreamPlayer3D.new()
	root.add_child(emitter)
	emitter.bus = Profile.BUS
	emitter.position = Vector3(2, 0, -2)
	emitter.unit_size = 3.0
	for kind in Profile.SAMPLES:
		var samples: Array = Profile.SAMPLES[kind]
		check(samples.size() == 3, "three variants " + kind)
		for stream in samples:
			check(stream is AudioStreamWAV and stream.format == AudioStreamWAV.FORMAT_16_BITS and stream.mix_rate == 24000 and not stream.stereo and stream.get_length() > 0.1, "PCM " + kind)
		check(Profile.GAIN[kind] <= 0.0 and Profile.RANGE[kind] > 0.0, "bounded profile " + kind)
		emitter.stream = samples[0]
		emitter.volume_db = Profile.GAIN[kind]
		emitter.max_distance = Profile.RANGE[kind]
		emitter.play()
		var peak := -200.0
		for i in range(9):
			OS.delay_msec(20)
			await process_frame
			peak = maxf(peak, maxf(AudioServer.get_bus_peak_volume_left_db(bus, 0), AudioServer.get_bus_peak_volume_right_db(bus, 0)))
		check(peak > -100.0 and peak <= 0.0, "mixer " + kind + " " + str(peak))
		emitter.stop()
	emitter.queue_free()
	camera.queue_free()
	await process_frame
	OS.delay_msec(150)
	print("EFFECTS: %d passed, %d failed" % [passed, failed])
	quit(1 if failed else 0)
