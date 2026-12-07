extends SceneTree

var passed := 0
var failed := 0
var passed_labels: Array[String] = []
var failed_labels: Array[String] = []
var watchdog_deadline_ms := 0

func check(ok: bool, label: String) -> void:
	if ok:
		passed += 1
		passed_labels.append(label)
		print("PASS ", label)
	else:
		failed += 1
		failed_labels.append(label)
		print("FAIL ", label)

func _initialize() -> void:
	# Fixed-fps frames advance simulated time faster than the audio thread.
	watchdog_deadline_ms = Time.get_ticks_msec() + 15000
	call_deferred("run")

func _process(_delta: float) -> bool:
	if Time.get_ticks_msec() >= watchdog_deadline_ms:
		check(false, "network/audio unit watchdog")
		finish()
	return false

func run() -> void:
	check(FileAccess.file_exists("res://codigo/sistema/campaign_network.gd"), "private ENet campaign transport exists")
	if failed:
		call_deferred("finish")
		return
	var transport = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(transport)
	check(transport.host(0, "test-code", "127.0.0.1") == ERR_INVALID_PARAMETER, "invalid listening port rejected")
	check(transport.join("127.0.0.1", 27970, "") == ERR_INVALID_PARAMETER, "empty access code rejected before connection")
	check(transport.MAX_PLAYERS == 8, "eight total includes host")
	check(transport.has_method("send_snapshot"), "host supports recipient-private snapshots")
	if transport.has_method("send_snapshot"):
		check(transport.send_snapshot(2, {"map": {}}) == ERR_UNAUTHORIZED, "inactive client cannot publish private snapshots")
	check(transport.join("127.0.0.1", 27970, "code", "1".repeat(32)) == ERR_UNAUTHORIZED, "identity alone never reclaims an existing survivor")
	check(transport.import_identity_registry({"bad": "0".repeat(64)}) == ERR_INVALID_DATA, "malformed identity registry rejected atomically")
	var identity := "a".repeat(32)
	var hash_value := "token".sha256_text()
	check(transport.import_identity_registry({identity: hash_value}) == OK, "private reconnect registry restores before hosting")
	var detached: Dictionary = transport.export_identity_registry()
	detached.clear()
	check(transport.export_identity_registry().size() == 1, "exported private registry cannot mutate host credentials")
	var overfull: Dictionary = {}
	for i in range(8):
		overfull[("%032x" % i)] = hash_value
	check(transport.import_identity_registry(overfull) == ERR_INVALID_PARAMETER and transport.export_identity_registry().size() == 1, "registry caps seven persistent guests, not only connected sockets")
	transport.local_identity = identity
	check(transport.import_identity_registry({identity: hash_value}) == ERR_INVALID_DATA, "host identity cannot occupy a guest registry slot")
	transport.local_identity = ""
	check(not transport._valid({"value": NAN}) and not transport._valid({"value": Vector3(INF, 0, 0)}), "nonfinite command and snapshot values rejected")
	check(not transport._valid({"resource": Resource.new()}), "objects and resource loading never accepted as packet values")
	var nested: Dictionary = {}
	for i in range(14):
		nested = {"child": nested}
	check(not transport._valid(nested), "deep packet nesting rejected")
	var messages: Array = []
	transport.command_received.connect(func(id, data): messages.append([id, data]))
	transport._packet(123, var_to_bytes({"type": "command", "data": {"action": "forged"}}))
	check(messages.is_empty(), "unauthenticated packet never reaches world commands")
	transport._rate(27, "command", 1)
	check(not transport._rate(27, "command", 1) and transport._rate(28, "command", 1), "sender quotas are isolated")
	transport._disconnected(27)
	check(not transport._rates.has("27:command"), "disconnect removes sender rate accounting")
	transport.queue_free()
	await process_frame
	await reconnect_lifecycle_checks()
	check(FileAccess.file_exists("res://codigo/sistema/campaign_voice.gd"), "opt-in capture and generator voice implementation exists")
	if FileAccess.file_exists("res://codigo/sistema/campaign_voice.gd"):
		await voice_checks()
	# Allow the audio thread to release generator playback after node disposal.
	var release_deadline_ms := Time.get_ticks_msec() + 150
	while Time.get_ticks_msec() < release_deadline_ms:
		await process_frame
	call_deferred("finish")

func reconnect_lifecycle_checks() -> void:
	var script = load("res://codigo/sistema/campaign_network.gd")
	var host = script.new()
	var client = script.new()
	root.add_child(host)
	root.add_child(client)
	var port := 31000 + int(Time.get_ticks_msec() % 1000)
	var closed: Array = []
	client.session_closed.connect(func(reason): closed.append(reason))
	check(host.host(port, "retry-fixture", "127.0.0.1") == OK, "retry fixture opens loopback host")
	check(client.join("127.0.0.1", port, "retry-fixture") == OK, "first join starts")
	client._server_left()
	client.close_session()
	check(client.join("127.0.0.1", port, "retry-fixture") == OK, "new join starts before old deferred callback")
	var deadline := Time.get_ticks_msec() + 2500
	while (not client.active or host.peers.size() != 2) and Time.get_ticks_msec() < deadline:
		await process_frame
	check(client.active and host.peers.size() == 2 and closed.size() == 1, "old host departure cannot close replacement connection")
	if client.active:
		var credentials: Dictionary = client.get_local_credentials()
		client.close_session()
		deadline = Time.get_ticks_msec() + 2500
		while host.peers.size() > 1 and Time.get_ticks_msec() < deadline:
			await process_frame
		check(host.peers.size() == 1, "host releases socket but retains survivor")
		check(client.join("127.0.0.1", port, "retry-fixture", credentials.identity) == OK, "same client retries with saved token")
		deadline = Time.get_ticks_msec() + 2500
		while (not client.active or host.peers.size() != 2) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(client.active and host.peers.size() == 2 and client.get_local_credentials() == credentials and host.export_identity_registry().size() == 1, "reconnection restores original credentials without duplicate survivor")
		client._server_left()
		await process_frame
		await process_frame
		check(not client.active and closed.size() == 3, "current session departure still closes normally")
	client.queue_free()
	host.queue_free()
	await process_frame

func voice_checks() -> void:
	var script = load("res://codigo/sistema/campaign_voice.gd")
	if script == null or not script.can_instantiate():
		check(false, "voice script loads")
		return
	var voice = script.new()
	root.add_child(voice)
	check(not voice.capturing and not voice.transmitting and voice.get_child_count() == 0, "voice creation never starts a microphone")
	check(AudioServer.has_method("get_driver_name"), "capture availability uses a supported audio-driver query")
	var pcm := PackedByteArray([0, 128, 0, 0, 255, 127])
	var frames: PackedVector2Array = voice.decode_pcm(pcm, 0.5)
	check(frames.size() == 3 and is_equal_approx(frames[0].x, -0.5) and is_equal_approx(frames[2].y, 0.5), "PCM16 little-endian decode and bounded gain")
	check(voice.decode_pcm(PackedByteArray([1])).is_empty(), "odd PCM rejected")
	check(voice.encode_pcm(PackedVector2Array([Vector2(-1, -1), Vector2.ZERO, Vector2.ONE])) == pcm, "mono PCM16 encode preserves endpoints")
	check(voice.playback(2, pcm) == OK, "synthetic PCM enters real generator playback without capture")
	check(voice.get_node_or_null("Voice_2") != null and voice.get_node("Voice_2").stream is AudioStreamGenerator, "playback uses AudioStreamGenerator")
	check(voice.get_node_or_null("Voice_2") != null and voice.get_node("Voice_2").bus == &"Voz" and AudioServer.get_bus_index(&"Voz") > 0, "received voice routes through the configured project voice bus")
	check(is_equal_approx(voice.proximity_gain(0.0), 1.0) and is_equal_approx(voice.proximity_gain(11.0), 0.5) and voice.proximity_gain(22.0) == 0.0, "local audio profile preserves the existing proximity gain curve")
	voice.stop_capture()
	check(not voice.capturing and not voice.transmitting, "explicit capture stop is safe before opt-in")
	var key := InputEventKey.new()
	key.physical_keycode = KEY_V
	key.pressed = true
	voice._input(key)
	check(not voice.transmitting, "PTT never grants microphone consent")
	# Input-state fixture only: no AudioStreamMicrophone is created or played.
	voice.capturing = true
	voice._input(key)
	check(voice.transmitting and not voice.radio, "V holds proximity PTT")
	key.physical_keycode = KEY_B
	voice._input(key)
	check(voice.transmitting and voice.radio, "B holds radio PTT and wins over V")
	key.pressed = false
	voice._input(key)
	check(voice.transmitting and not voice.radio, "releasing B returns to still-held V")
	key.physical_keycode = KEY_V
	voice._input(key)
	check(not voice.transmitting, "releasing final PTT key ends transmission")
	key.pressed = true
	voice._input(key)
	voice._notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	check(not voice.transmitting and not voice.radio, "focus loss cancels PTT so it cannot stick")
	voice.stop_capture()
	voice.queue_free()
	await process_frame
	await synthetic_capture_check()
	await voice_mix_check(script)

func voice_mix_check(voice_script: GDScript) -> void:
	var voice: Node = voice_script.new()
	root.add_child(voice)
	var master := AudioServer.get_bus_index(&"Master")
	var capture := AudioEffectCapture.new()
	capture.buffer_length = 0.5
	var effect_index := AudioServer.get_bus_effect_count(master)
	AudioServer.add_bus_effect(master, capture)
	var samples := PackedVector2Array()
	samples.resize(480)
	samples.fill(Vector2(0.5, 0.5))
	var pcm: PackedByteArray = voice.encode_pcm(samples)
	var received := true
	for _packet in range(5):
		for peer in range(2, 5):
			var result: Error = voice.playback(peer, pcm)
			received = received and result == OK
		OS.delay_msec(17)
		await process_frame
	OS.delay_msec(120)
	var peak := 0.0
	var captured := capture.get_buffer(capture.get_frames_available())
	for frame in captured:
		peak = maxf(peak, maxf(absf(frame.x), absf(frame.y)))
	check(received and not voice.capturing, "three simultaneous synthetic peers reach playback without microphone consent")
	check(peak > 0.7 and peak < 0.95, "actual master mix limits three overlapping voices below full scale")
	voice.queue_free()
	AudioServer.remove_bus_effect(master, effect_index)
	await process_frame

func synthetic_capture_check() -> void:
	# Exercise actual AudioEffectCapture on a muted bus with synthetic playback,
	# not a microphone; this verifies monitor muting does not suppress capture.
	AudioServer.add_bus()
	var bus := AudioServer.bus_count - 1
	AudioServer.set_bus_name(bus, "SyntheticCaptureCheck")
	var capture := AudioEffectCapture.new()
	capture.buffer_length = 0.2
	AudioServer.add_bus_effect(bus, capture)
	AudioServer.set_bus_mute(bus, true)
	var player := AudioStreamPlayer.new()
	var generator := AudioStreamGenerator.new()
	generator.mix_rate = AudioServer.get_mix_rate()
	generator.buffer_length = 0.2
	player.stream = generator
	player.bus = "SyntheticCaptureCheck"
	root.add_child(player)
	player.play()
	var output: AudioStreamGeneratorPlayback = player.get_stream_playback()
	var samples := PackedVector2Array()
	samples.resize(2400)
	samples.fill(Vector2(0.25, 0.25))
	check(output.push_buffer(samples), "synthetic source enters actual audio mixer")
	var observed := false
	# Wait for real mixer work, not accelerated SceneTreeTimer time.
	var capture_deadline_ms := Time.get_ticks_msec() + 1000
	while not observed and Time.get_ticks_msec() < capture_deadline_ms:
		await process_frame
		var count := capture.get_frames_available()
		if count > 0:
			for frame in capture.get_buffer(count):
				if absf(frame.x) > 0.1:
					observed = true
	check(observed and AudioServer.is_bus_mute(bus), "actual AudioEffectCapture retains synthetic samples with monitor muted")
	player.stop()
	player.queue_free()
	await process_frame
	AudioServer.remove_bus(bus)

func finish() -> void:
	print("RESULT ", JSON.stringify({"passed": passed_labels, "failed": failed_labels}))
	quit(1 if failed else 0)
