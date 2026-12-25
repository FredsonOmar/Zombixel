extends Node
## Real opt-in microphone capture; PCM16 mono / 24000 Hz / <=20 ms packets.
## start_capture() is the only place that creates/plays AudioStreamMicrophone.
## No monitor echo: capture effect precedes the muted private bus's output.
## World connects transport.voice_playback -> playback(), NEVER host uplink
## voice_received. World alone authorizes proximity/radio audience and charge.
## V = proximity PTT, B = radio PTT (B wins). stop_capture() revokes consent.
## OS privacy denial may return silence; human microphone/latency validation is
## separate from synthetic Dummy-driver tests. No capture runs in those tests.

signal error_occurred(reason: String)
signal capture_changed(enabled: bool)
signal packet_sent(bytes: int, via_radio: bool)

const AudioProfile = preload("res://dados/audio/perfil_voz.gd")
const SAMPLE_RATE := 24000
const FRAMES_PER_PACKET := 480
const MAX_PEERS := 8
var transport: Node
var transmitting := false
var radio := false
var capturing := false
var last_error := ""
var _capture: AudioEffectCapture
var _mic: AudioStreamPlayer
var _bus_name := ""
var _previous_input := false
var _proximity_held := false
var _radio_held := false
var _speakers: Dictionary = {}
var _last_audio: Dictionary = {}
var _gain_state: Dictionary = {} # peer -> Vector3(current, target, remaining frames)

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS

func start_capture() -> Error:
	if capturing:
		return OK
	if not is_inside_tree() or DisplayServer.get_name() == "headless" or AudioServer.get_driver_name() == "Dummy":
		return _fail(ERR_UNAVAILABLE, "Microphone unavailable in headless/Dummy mode")
	# Consent is explicit and runtime-only, never a saved project-wide opt-in.
	_previous_input = bool(ProjectSettings.get_setting("audio/driver/enable_input", false))
	ProjectSettings.set_setting("audio/driver/enable_input", true)
	_bus_name = "CampaignMic_%d" % get_instance_id()
	AudioServer.add_bus()
	var index := AudioServer.bus_count - 1
	AudioServer.set_bus_name(index, _bus_name)
	_capture = AudioEffectCapture.new()
	_capture.buffer_length = AudioProfile.CAPTURE_BUFFER_SECONDS
	AudioServer.add_bus_effect(index, _capture)
	AudioServer.set_bus_mute(index, true)
	_mic = AudioStreamPlayer.new()
	_mic.name = "OptInMicrophone"
	_mic.stream = AudioStreamMicrophone.new()
	_mic.bus = _bus_name
	add_child(_mic)
	_mic.play()
	if not _mic.playing:
		stop_capture()
		return _fail(ERR_CANT_OPEN, "Microphone did not start; check OS audio permissions")
	capturing = true
	capture_changed.emit(true)
	return OK

func stop_capture() -> void:
	var was_capturing := capturing
	capturing = false
	transmitting = false
	radio = false
	_proximity_held = false
	_radio_held = false
	if is_instance_valid(_mic):
		_mic.stop()
		_mic.queue_free()
	_mic = null
	_capture = null
	if not _bus_name.is_empty():
		var index := AudioServer.get_bus_index(_bus_name)
		if index >= 0:
			AudioServer.remove_bus(index)
		_bus_name = ""
		ProjectSettings.set_setting("audio/driver/enable_input", _previous_input)
	if was_capturing:
		capture_changed.emit(false)

func _input(event: InputEvent) -> void:
	if not capturing or not event is InputEventKey or event.echo:
		return
	var key: int = event.physical_keycode if event.physical_keycode else event.keycode
	if key == KEY_V:
		_proximity_held = event.pressed
	elif key == KEY_B:
		_radio_held = event.pressed
	else:
		return
	var next_transmitting := _proximity_held or _radio_held
	var next_radio := _radio_held
	# Discard samples captured before a press or a change of audience.
	if _capture != null and (next_transmitting != transmitting or next_radio != radio):
		_capture.clear_buffer()
	transmitting = next_transmitting
	radio = next_radio

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		if _capture != null:
			_capture.clear_buffer()
		_proximity_held = false
		_radio_held = false
		transmitting = false
		radio = false

func _process(_delta: float) -> void:
	# Stale playback streams are bounded and discarded without touching capture.
	var now := Time.get_ticks_msec()
	for id in _speakers.keys():
		if now - int(_last_audio[id]) > AudioProfile.SPEAKER_IDLE_MSEC:
			_speakers[id].stop()
			_speakers[id].queue_free()
			_speakers.erase(id)
			_last_audio.erase(id)
			_gain_state.erase(id)
	if not capturing or _capture == null:
		return
	if not transmitting or not is_instance_valid(transport) or not transport.active:
		_capture.clear_buffer() # Never transmit buffered private audio after PTT.
		return
	var input_frames := int(round(AudioServer.get_mix_rate() / 50.0))
	for _packet_index in range(4):
		if not _capture.can_get_buffer(input_frames):
			break
		var source := _capture.get_buffer(input_frames)
		var frames := PackedVector2Array()
		frames.resize(FRAMES_PER_PACKET)
		# Capture runs at the bus/output mix rate; wire and playback use 24 kHz.
		for i in range(FRAMES_PER_PACKET):
			var at := float(i) * float(input_frames) / FRAMES_PER_PACKET
			var left := int(at)
			frames[i] = source[left].lerp(source[mini(left + 1, input_frames - 1)], at - left)
		var pcm := encode_pcm(frames)
		var result: Error = transport.send_voice(pcm, radio)
		if result != OK:
			_fail(result, "Voice uplink rejected: " + str(transport.last_error))
			break
		packet_sent.emit(pcm.size(), radio)

func proximity_gain(distance: float) -> float:
	return clampf(1.0 - distance / AudioProfile.PROXIMITY_FALLOFF_METRES, 0.0, 1.0)

func playback(peer_id: int, pcm: PackedByteArray, gain: float = 1.0) -> Error:
	if not is_inside_tree() or peer_id <= 0 or not is_finite(gain) or pcm.is_empty() or pcm.size() > FRAMES_PER_PACKET * 2 or pcm.size() % 2:
		return _fail(ERR_INVALID_DATA, "Invalid bounded PCM voice playback")
	if not _speakers.has(peer_id):
		if _speakers.size() >= MAX_PEERS:
			return _fail(ERR_OUT_OF_MEMORY, "Too many voice speakers")
		if AudioServer.get_bus_index(AudioProfile.VOICE_BUS) < 0:
			return _fail(ERR_UNCONFIGURED, "Voice playback bus unavailable")
		var player := AudioStreamPlayer.new()
		player.name = "Voice_%d" % peer_id
		player.bus = AudioProfile.VOICE_BUS
		var generator := AudioStreamGenerator.new()
		generator.mix_rate = SAMPLE_RATE
		generator.buffer_length = AudioProfile.PLAYBACK_BUFFER_SECONDS
		player.stream = generator
		add_child(player)
		player.play()
		_speakers[peer_id] = player
		_last_audio[peer_id] = Time.get_ticks_msec()
	var output: AudioStreamGeneratorPlayback = _speakers[peer_id].get_stream_playback()
	# Each mono PCM16 frame occupies two bytes. Check capacity before decoding.
	if output == null or not output.can_push_buffer(pcm.size() >> 1):
		return _fail(ERR_BUSY, "Voice playback buffer full; dropping stale packet")
	var frames := decode_pcm(pcm)
	var now := Time.get_ticks_msec()
	var target := clampf(gain, 0.0, 1.0)
	var prior: Vector3 = _gain_state.get(peer_id, Vector3(0.0, -1.0, 0.0))
	var previous := prior.x
	var remaining := int(prior.z)
	if now - int(_last_audio[peer_id]) > AudioProfile.GAIN_RESET_GAP_MSEC:
		previous = 0.0
		remaining = _gain_ramp_frames()
	# A new target starts a fresh short ramp; smaller PCM packets continue it.
	if not is_equal_approx(target, prior.y):
		remaining = _gain_ramp_frames()
	var state := _apply_gain_ramp(frames, previous, target, remaining)
	if not output.push_buffer(frames):
		return _fail(ERR_CANT_CREATE, "Voice generator refused PCM buffer")
	_gain_state[peer_id] = Vector3(state.x, target, state.y)
	_last_audio[peer_id] = now
	return OK

func _gain_ramp_frames() -> int:
	return maxi(1, int(round(SAMPLE_RATE * AudioProfile.GAIN_RAMP_SECONDS)))

func _apply_gain_ramp(frames: PackedVector2Array, previous: float, target: float, remaining: int) -> Vector2:
	# Zero gain mutes the new packet immediately, rather than fading it in.
	if target <= 0.0:
		frames.fill(Vector2.ZERO)
		return Vector2.ZERO
	if remaining == 0 and target == 1.0 and not frames.is_empty():
		return Vector2(1.0, 0.0)
	for i in range(frames.size()):
		if remaining > 0:
			previous += (target - previous) / float(remaining)
			remaining -= 1
		else:
			previous = target
		frames[i] *= previous
	return Vector2(previous, remaining)

func encode_pcm(frames: PackedVector2Array) -> PackedByteArray:
	var pcm := PackedByteArray()
	if frames.is_empty() or frames.size() > FRAMES_PER_PACKET:
		return pcm
	pcm.resize(frames.size() * 2)
	for i in range(frames.size()):
		if not frames[i].is_finite():
			return PackedByteArray()
		var mono := clampf((frames[i].x + frames[i].y) * 0.5, -1.0, 1.0)
		pcm.encode_s16(i * 2, int(round(mono * (32768.0 if mono < 0.0 else 32767.0))))
	return pcm

func decode_pcm(pcm: PackedByteArray, gain: float = 1.0) -> PackedVector2Array:
	var frames := PackedVector2Array()
	if not is_finite(gain) or pcm.is_empty() or pcm.size() > FRAMES_PER_PACKET * 2 or pcm.size() % 2:
		return frames
	frames.resize(pcm.size() / 2)
	for i in range(frames.size()):
		var sample := pcm.decode_s16(i * 2)
		var mono := clampf(float(sample) / (32768.0 if sample < 0 else 32767.0) * clampf(gain, 0.0, 1.0), -1.0, 1.0)
		frames[i] = Vector2(mono, mono)
	return frames

func _exit_tree() -> void:
	stop_capture()
	for player in _speakers.values():
		player.stop()
	_speakers.clear()
	_last_audio.clear()
	_gain_state.clear()

func _fail(code: Error, reason: String) -> Error:
	last_error = reason
	error_occurred.emit(reason)
	return code
