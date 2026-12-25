extends Node3D
## One local soundscape per campaign. No microphone, network, or gameplay noise.
## Call set_context() from the local player/world; no implicit scene discovery.
const Profile = preload("res://dados/audio/perfil_ambiente.gd")

var _rng := RandomNumberGenerator.new()
var _beds: Array = []
var _event: AudioStreamPlayer3D
var _listener: AudioListener3D
var _water_target := Vector3.ZERO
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
	for i in range(Profile.BEDS.size()):
		var source = Profile.BEDS[i]
		var stream: AudioStreamWAV = source.duplicate()
		stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
		stream.loop_begin = 0
		stream.loop_end = roundi(stream.get_length() * stream.mix_rate)
		var bed = _make_player(stream) if i < 2 else _make_spatial_player(stream, true)
		bed.pitch_scale = _rng.randf_range(0.94, 1.06)
		_beds.append(bed)
	_event = _make_spatial_player(null, false)
	_listener = AudioListener3D.new()
	_listener.name = "LocalListener"
	add_child(_listener)
	_listener.make_current()
	_event_clock = _next_event_delay()

func _make_player(stream: AudioStream) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.stream = stream
	p.bus = Profile.BUS
	p.volume_db = -80.0
	add_child(p)
	return p

func _make_spatial_player(stream: AudioStream, water: bool) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.stream = stream
	p.bus = Profile.BUS
	p.volume_db = -80.0
	p.max_db = 0.0
	p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_DISABLED if water else AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
	p.unit_size = Profile.EVENT_UNIT_SIZE
	p.max_distance = 0.0 if water else Profile.EVENT_RADIUS
	p.attenuation_filter_cutoff_hz = 20500.0 if water else 5000.0
	add_child(p)
	return p

## Follow the local actor at physics rate, with stereo axes aligned to the screen.
func set_listener_pose(actor_position: Vector3, camera_basis: Basis) -> void:
	if not is_instance_valid(_listener):
		return
	var right := camera_basis.x
	right.y = 0.0
	right = right.normalized() if right.length_squared() > 0.0001 else Vector3.RIGHT
	_listener.global_transform = Transform3D(Basis(right, Vector3.UP, right.cross(Vector3.UP)), actor_position + Vector3.UP * Profile.EAR_HEIGHT)

## The water bed has manual smoothstep attenuation; the engine supplies direction only.
func set_world_context(weights: Vector3, bodies: Array, night: bool) -> Error:
	if not is_instance_valid(_listener):
		return ERR_UNCONFIGURED
	var ear := _listener.global_position
	var point := Vector2(ear.x, ear.z)
	var nearest := nearest_water_point(point, bodies)
	var amount := 0.0
	if nearest.is_finite():
		amount = 1.0 - smoothstep(0.0, Profile.WATER_RADIUS, point.distance_to(nearest))
	var err := set_context(weights, amount, night)
	if err == OK and amount > 0.0:
		_water_target = Vector3(nearest.x, ear.y, nearest.y)
		if _levels.z < 0.001 or _beds[2].global_position.distance_to(_water_target) > Profile.WATER_RADIUS:
			_beds[2].global_position = _water_target
	return err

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
static func nearest_water_point(point: Vector2, bodies: Array) -> Vector2:
	var nearest := Vector2.INF
	var best := INF
	for body in bodies:
		var rect: Rect2 = body.rect
		var candidate := point.clamp(rect.position, rect.end)
		var distance := point.distance_squared_to(candidate)
		if distance < best:
			best = distance
			nearest = candidate
	return nearest

static func water_proximity(point: Vector2, bodies: Array) -> float:
	var nearest := nearest_water_point(point, bodies)
	return 1.0 - smoothstep(0.0, Profile.WATER_RADIUS, point.distance_to(nearest)) if nearest.is_finite() else 0.0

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
		var bed = _beds[i]
		bed.volume_db = linear_to_db(maxf(_levels[i], 0.0001))
		if not bed.playing:
			bed.play(_rng.randf_range(0.0, bed.stream.get_length() * 0.95))
	_beds[2].global_position = _beds[2].global_position.lerp(_water_target, 1.0 - exp(-delta / Profile.WATER_PAN_SECONDS))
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
	var angle := _rng.randf_range(0.0, TAU)
	var radius := _rng.randf_range(Profile.EVENT_MIN_DISTANCE, Profile.EVENT_MAX_DISTANCE)
	var offset := Vector3(cos(angle) * radius, 1.5 if group == 0 else -1.0, sin(angle) * radius)
	_event.global_position = _listener.global_position + offset
	_event.play()
