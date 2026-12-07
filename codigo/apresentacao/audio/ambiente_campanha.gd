extends Node
## One local soundscape per campaign. No microphone, network, or gameplay noise.
## Call set_context() from the local player/world; no implicit scene discovery.
const Profile = preload("res://dados/audio/perfil_ambiente.gd")

var _rng := RandomNumberGenerator.new()
var _beds: Array[AudioStreamPlayer] = []
var _event: AudioStreamPlayer
var _weights := Vector3.ZERO
var _water := 0.0
var _night := false
var _has_context := false
var _levels := Vector3.ZERO
var _gust := 1.0
var _gust_target := 1.0
var _gust_clock := 0.0
var _event_clock := 0.0
var _last_variant := Vector3i(-1, -1, -1)

func _ready() -> void:
	_rng.randomize()
	if AudioServer.get_bus_index(Profile.BUS) < 0:
		push_error("Ambiente: missing audio bus")
		set_process(false)
		return
	for source in Profile.BEDS:
		var stream: AudioStreamWAV = source.duplicate()
		stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
		stream.loop_begin = 0
		stream.loop_end = roundi(stream.get_length() * stream.mix_rate)
		var bed := _make_player(stream)
		bed.pitch_scale = _rng.randf_range(0.94, 1.06)
		_beds.append(bed)
	_event = _make_player(null)
	_event_clock = _next_event_delay()

func _make_player(stream: AudioStream) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.stream = stream
	p.bus = Profile.BUS
	p.volume_db = -80.0
	add_child(p)
	return p

## weights = forest, field, urban; water = 0..1 near a water body.
func set_context(weights: Vector3, water: float, night: bool) -> Error:
	if not weights.is_finite() or not is_finite(water):
		return ERR_INVALID_PARAMETER
	var clean := weights.clamp(Vector3.ZERO, Vector3.ONE)
	var total := clean.x + clean.y + clean.z
	if total <= 0.0:
		return ERR_INVALID_PARAMETER
	_weights = clean / total
	_water = clampf(water, 0.0, 1.0)
	_night = night
	_has_context = true
	return OK

## Layout water rectangles are in X/Z world metres, not chunk-local coordinates.
static func water_proximity(point: Vector2, bodies: Array) -> float:
	var amount := 0.0
	for body in bodies:
		var rect: Rect2 = body.rect
		var distance := point.distance_to(point.clamp(rect.position, rect.end))
		amount = maxf(amount, 1.0 - smoothstep(0.0, Profile.WATER_RADIUS, distance))
	return amount

func _process(delta: float) -> void:
	if not _has_context or _beds.size() != Profile.BEDS.size():
		return
	_gust_clock -= delta
	if _gust_clock <= 0.0:
		_gust_clock = _rng.randf_range(4.0, 11.0)
		_gust_target = _rng.randf_range(0.65, 1.0)
	var blend := 1.0 - exp(-delta / Profile.FADE_SECONDS)
	_gust = lerpf(_gust, _gust_target, blend)
	var target := Vector3(
		(0.45 * _weights.x + _weights.y + 0.32 * _weights.z) * _gust,
		_weights.x * _gust,
		_water
	) * Profile.BED_GAINS
	_levels = _levels.lerp(target, blend)
	for i in range(_beds.size()):
		var bed := _beds[i]
		bed.volume_db = linear_to_db(maxf(_levels[i], 0.0001))
		if not bed.playing:
			bed.play(_rng.randf_range(0.0, bed.stream.get_length() * 0.95))
	_event_clock -= delta
	if _event_clock <= 0.0:
		_event_clock = _next_event_delay()
		if not _event.playing:
			_play_event()

func _next_event_delay() -> float:
	return _rng.randf_range(Profile.EVENT_MIN_SECONDS, Profile.EVENT_MAX_SECONDS)

func _event_group() -> int:
	if _rng.randf() < _weights.z:
		return 2
	return 1 if _night else 0

func _choose_variant(group: int) -> int:
	var count: int = Profile.EVENTS[group].size()
	var previous := _last_variant[group]
	var index := _rng.randi_range(0, count - 1)
	if count > 1 and previous >= 0:
		index = _rng.randi_range(0, count - 2)
		if index >= previous:
			index += 1
	_last_variant[group] = index
	return index

func _play_event() -> void:
	var group := _event_group()
	_event.stream = Profile.EVENTS[group][_choose_variant(group)]
	_event.pitch_scale = _rng.randf_range(0.90, 1.10)
	_event.volume_db = linear_to_db(Profile.EVENT_GAIN * _rng.randf_range(0.55, 1.0))
	_event.play()
