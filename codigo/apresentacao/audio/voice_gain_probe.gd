extends SceneTree
## Focused audio probe: godot --headless --path . --script res://codigo/apresentacao/audio/voice_gain_probe.gd
const Voice = preload("res://codigo/sistema/campaign_voice.gd")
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
	var voice := Voice.new()
	root.add_child(voice)
	var n := voice._gain_ramp_frames()
	check(n == 192, "8 ms at 24 kHz")
	var a := PackedVector2Array()
	a.resize(n / 2)
	a.fill(Vector2.ONE)
	var state := voice._apply_gain_ramp(a, 0.0, 1.0, n)
	check(is_equal_approx(a[0].x, 1.0 / n) and is_equal_approx(a[-1].x, 0.5), "bounded linear onset")
	check(is_equal_approx(state.x, 0.5) and int(state.y) == n / 2, "short packet preserves unfinished ramp")
	var b := PackedVector2Array()
	b.resize(n / 2)
	b.fill(Vector2.ONE)
	state = voice._apply_gain_ramp(b, state.x, 1.0, int(state.y))
	check(is_equal_approx(b[0].x, 0.5 + 1.0 / n) and is_equal_approx(b[-1].x, 1.0) and state.y == 0, "next packet continues without discontinuity")
	b.fill(Vector2.ONE)
	state = voice._apply_gain_ramp(b, 1.0, 0.25, n)
	check(b[0].x < 1.0 and is_equal_approx(b[-1].x, 0.625), "distance attenuation interpolates downward")
	b.fill(Vector2.ONE)
	state = voice._apply_gain_ramp(b, state.x, 0.0, n)
	check(b.count(Vector2.ZERO) == b.size() and state == Vector2.ZERO, "zero gain mutes all new samples immediately")
	var pcm := voice.encode_pcm(PackedVector2Array([Vector2.ONE]))
	check(voice.playback(2, pcm, 1.0) == OK and voice.playback(3, pcm, 0.25) == OK, "independent peers enter real generator")
	check(is_equal_approx(voice._gain_state[2].x, 1.0 / n) and is_equal_approx(voice._gain_state[3].x, 0.25 / n), "per-peer gain isolated")
	check(voice.playback(2, pcm, 1.0) == OK and is_equal_approx(voice._gain_state[2].x, 2.0 / n), "playback continues ramp")
	voice._last_audio[2] = Time.get_ticks_msec() - 200
	check(voice.playback(2, pcm, 1.0) == OK and is_equal_approx(voice._gain_state[2].x, 1.0 / n), "gap resets gain onset")
	voice._last_audio[2] = Time.get_ticks_msec() - 2100
	voice._process(0.0)
	check(not voice._gain_state.has(2) and voice._gain_state.has(3), "idle cleanup removes only expired peer state")
	check(not voice.capturing, "microphone remains disabled")
	voice.queue_free()
	await process_frame
	OS.delay_msec(150)
	print("RESULT audio_gain passed=", passed, " failed=", failed)
	quit(0 if failed == 0 and passed > 0 else 1)
