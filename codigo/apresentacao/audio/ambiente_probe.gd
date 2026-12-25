extends SceneTree
const Ambient = preload("res://codigo/apresentacao/audio/ambiente_campanha.gd")
const Profile = preload("res://dados/audio/perfil_ambiente.gd")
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

func stereo_peak(bus: int) -> Vector2:
	# Allow mixer smoothing to settle before measuring each position.
	for i in range(8):
		OS.delay_msec(35)
		await process_frame
	var peak := Vector2(-200, -200)
	for i in range(8):
		OS.delay_msec(35)
		await process_frame
		peak.x = maxf(peak.x, AudioServer.get_bus_peak_volume_left_db(bus, 0))
		peak.y = maxf(peak.y, AudioServer.get_bus_peak_volume_right_db(bus, 0))
	return peak

func run() -> void:
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.make_current()
	root.audio_listener_enable_3d = true
	var audio := Ambient.new()
	root.add_child(audio)
	audio.set_process(false)
	audio._rng.seed = 42
	check(AudioServer.get_bus_index(Profile.BUS) >= 0 and AudioServer.get_bus_index("Voz") >= 0, "separate ambience and voice buses")
	check(audio._beds.size() == 3 and audio.get_child_count() == 5, "bounded player count")
	check(audio._beds[0] is AudioStreamPlayer and audio._beds[1] is AudioStreamPlayer and audio._beds[2] is AudioStreamPlayer3D and audio._event is AudioStreamPlayer3D and audio._listener.is_current(), "two diffuse beds, two spatial emitters, one listener")
	check(not audio._beds[0].playing, "no playback without world context")
	check(audio.set_context(Vector3.ZERO, 0, false) == ERR_INVALID_PARAMETER, "reject zero biome weights")
	check(audio.set_context(Vector3(1, 1, 0), NAN, false) == ERR_INVALID_PARAMETER, "reject nonfinite water")
	check(audio.set_context(Vector3(1, 1, 0), 2, false) == OK and audio._weights == Vector3(0.5, 0.5, 0) and audio._water == 1, "normalize biome and clamp water")
	var bodies := [{"rect": Rect2(0, 0, 10, 10)}]
	check(Ambient.water_proximity(Vector2(5, 5), bodies) == 1.0, "water inside rectangle")
	check(Ambient.water_proximity(Vector2(10 + Profile.WATER_RADIUS, 5), bodies) == 0.0 and Ambient.water_proximity(Vector2.ZERO, []) == 0.0, "water absent or beyond radius")
	check(is_equal_approx(Ambient.water_proximity(Vector2(10 + Profile.WATER_RADIUS / 2, 5), bodies), 0.5), "smooth water falloff")
	audio.set_listener_pose(Vector3(30, 0, 5), Basis.IDENTITY)
	check(audio._listener.global_position == Vector3(30, Profile.EAR_HEIGHT, 5), "listener follows actor, not camera")
	check(Ambient.nearest_water_point(Vector2(30, 5), bodies) == Vector2(10, 5), "nearest water edge")
	check(audio.set_world_context(Vector3(1, 0, 0), bodies, false) == OK and audio._water_target == Vector3(10, Profile.EAR_HEIGHT, 5), "water emitter placed at nearest edge")
	check(audio._beds[2].attenuation_model == AudioStreamPlayer3D.ATTENUATION_DISABLED and audio._beds[2].max_distance == 0, "water has no double distance attenuation")
	audio.set_context(Vector3(1, 0, 0), 1, false)
	audio._process(0.1)
	check(audio._levels.y > 0 and audio._levels.y < Profile.BED_GAINS.y and audio._levels.z < Profile.BED_GAINS.z, "gradual fade in")
	var valid_loops := true
	for bed in audio._beds:
		var stream: AudioStreamWAV = bed.stream
		valid_loops = valid_loops and bed.playing and stream.loop_mode == AudioStreamWAV.LOOP_FORWARD and stream.loop_end == stream.data.size() / 2
	check(valid_loops, "real imported PCM beds loop with correct bounds")
	var wind = audio._beds[0]
	wind.stop()
	wind.play(wind.stream.get_length() - 0.04)
	for i in range(8):
		OS.delay_msec(35)
		await process_frame
	check(wind.playing and wind.get_playback_position() < 1.0, "wind actually wraps through loop end")
	audio._process(15.0)
	var forest: Vector3 = audio._levels
	audio.set_context(Vector3(0, 0, 1), 0, true)
	audio._process(0.1)
	check(audio._levels.y > 0 and audio._levels.y < forest.y and audio._levels.z > 0 and audio._levels.z < forest.z, "gradual biome and water fade out")
	audio._process(20.0)
	check(audio._levels.y < 0.001 and audio._levels.z < 0.001 and audio._levels.x > 0, "city retains wind but no forest or water")
	check(audio._event_group() == 2, "urban event group")
	audio.set_context(Vector3(1, 0, 0), 0, true)
	check(audio._event_group() == 1, "night fauna group")
	audio.set_context(Vector3(0, 1, 0), 0, false)
	check(audio._event_group() == 0, "day fauna group")
	var variants_ok := true
	var delays_ok := true
	for group in range(3):
		var last := -1
		for i in range(50):
			var variant := audio._choose_variant(group)
			variants_ok = variants_ok and variant != last and variant >= 0 and variant < Profile.EVENTS[group].size()
			last = variant
			var delay := audio._next_event_delay()
			delays_ok = delays_ok and delay >= Profile.EVENT_MIN_SECONDS and delay <= Profile.EVENT_MAX_SECONDS
	check(variants_ok, "no immediate repeated variant in each group")
	check(delays_ok, "bounded random intervals")
	audio._event.stop()
	audio._event_clock = 0
	audio._process(0.01)
	check(audio._event.playing and Profile.EVENTS[0].has(audio._event.stream), "scheduled day event plays")
	var event_pos: Vector3 = audio._event.global_position
	var offset: Vector3 = event_pos - audio._listener.global_position
	check(Vector2(offset.x, offset.z).length() >= Profile.EVENT_MIN_DISTANCE and Vector2(offset.x, offset.z).length() <= Profile.EVENT_MAX_DISTANCE, "event within configured spatial ring")
	check(audio._event.attenuation_model == AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE and audio._event.max_distance == Profile.EVENT_RADIUS, "event uses distance attenuation")
	audio.set_listener_pose(Vector3(33, 0, 5), Basis(Vector3.UP, PI / 2))
	check(audio._event.global_position == event_pos and audio._listener.global_basis.x.is_equal_approx(Vector3.FORWARD), "event remains world-fixed while listener moves and rotates")
	var active_stream: AudioStream = audio._event.stream
	audio._event_clock = 0
	audio._process(0.01)
	check(audio._event.stream == active_stream and audio.get_child_count() == 5, "no overlap or player growth")
	var bus := AudioServer.get_bus_index(Profile.BUS)
	var peak := -200.0
	for i in range(12):
		OS.delay_msec(35)
		await process_frame
		peak = maxf(peak, AudioServer.get_bus_peak_volume_left_db(bus, 0))
	check(peak > -75.0 and peak < 0.0, "real ambience bus signal below clipping")
	print("AMBIENCE PEAK ", peak, " dBFS (Dummy)")
	# A sustained synthetic stress signal on Voz, not microphone input.
	var stress := AudioStreamWAV.new()
	stress.format = AudioStreamWAV.FORMAT_16_BITS
	stress.mix_rate = 24000
	var samples := PackedByteArray()
	samples.resize(48000)
	for i in range(24000):
		samples.encode_s16(i * 2, roundi(sin(TAU * 440.0 * i / 24000.0) * 32000.0))
	stress.data = samples
	stress.loop_mode = AudioStreamWAV.LOOP_FORWARD
	stress.loop_end = 24000
	var loud: Array[AudioStreamPlayer] = []
	for i in range(3):
		var p := AudioStreamPlayer.new()
		p.bus = &"Voz"
		p.stream = stress
		root.add_child(p)
		p.play()
		loud.append(p)
	var master_peak := -200.0
	for i in range(12):
		OS.delay_msec(35)
		await process_frame
		master_peak = maxf(master_peak, AudioServer.get_bus_peak_volume_left_db(0, 0))
	check(master_peak > -6.0 and master_peak < 0.0, "master stays below clipping with ambience and loud voice bus")
	print("MIXED PEAK ", master_peak, " dBFS (Dummy)")
	for p in loud:
		p.stop()
		p.queue_free()
	for bed in audio._beds:
		bed.stop()
	audio._event.stop()
	audio.set_listener_pose(Vector3.ZERO, Basis.IDENTITY)
	audio._event.stream = stress
	audio._event.volume_db = -18.0
	audio._event.pitch_scale = 1.0
	audio._event.global_position = audio._listener.global_position + Vector3.RIGHT * 10.0
	audio._event.play()
	var right := await stereo_peak(bus)
	audio._event.global_position = audio._listener.global_position + Vector3.LEFT * 10.0
	var left := await stereo_peak(bus)
	audio._event.global_position = audio._listener.global_position + Vector3.LEFT * 30.0
	var far := await stereo_peak(bus)
	print("SPATIAL PEAK L/R right=", right, " left=", left, " far=", far)
	check(right.y > right.x + 3.0 and left.x > left.y + 3.0, "actual mixer pans left and right")
	check(left.x > far.x + 6.0 and far.x > -75.0, "actual mixer attenuates distant source")
	audio._event.stop()
	audio.queue_free()
	await process_frame
	OS.delay_msec(150)
	print("RESULT ambience passed=", passed, " failed=", failed)
	quit(0 if failed == 0 and passed > 0 else 1)
