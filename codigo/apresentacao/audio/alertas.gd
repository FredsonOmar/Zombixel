extends Node3D
## Solo presentation only. Read the actor telegraphs after AI and movement.
const Profile = preload("res://dados/audio/perfil_alertas.gd")
enum Cue { QUIET, PURSUIT, CONFIRM, STRIKE }
signal warned(kind: int, source: Node3D, obstructed: bool)
@export var pursuit: AudioStream
@export var confirm: AudioStream
@export var strike: AudioStream
@export var tension_layer: AudioStream
@export var enabled := true
@export var centered := false
@export_range(-60, 0) var level_db := -12.0
@export var pickup_sound: AudioStream
# Presentation only. Keep pickup and impact repetitions independent.
const CONTACT_PITCH := [1.0, 1.018, 0.986, 1.01, 0.98]
const PICKUP_SEQUENCE_MS := 1000
var _last_pickup_ms := 0
var _pickup_index := 0
var _impact_index := 0
var _last_pickup: AudioStream
var _last_impact: AudioStream
var contact := AudioStreamPlayer3D.new()
var caption := ""
var caption_time := 0.0
var voice := AudioStreamPlayer3D.new()
var bed := AudioStreamPlayer.new()
var history := {}
var pending := {}
var cooldown := 0.0
var owner_id := 0
var priority := 0
var intensity := 0.0
var _tension_gain := 1.0
var remaining := 0.0
var session_id := 0
var defaults := {}

func _ready() -> void:
	add_child(contact)
	contact.unit_size = 2.0
	contact.max_distance = Profile.RANGE
	add_child(voice)
	add_child(bed)
	voice.unit_size = 3.0
	voice.max_distance = Profile.RANGE
	voice.max_db = 0
	for k in [1, 2, 3, 4]:
		defaults[k] = Profile.make(k)

# For the existing impact emitter before play(). Never starts a voice.
func impact_pitch(sample: AudioStream) -> float:
	if not enabled or get_parent().network.active or sample == null:
		return 1.0
	_impact_index = (_impact_index + 1) % CONTACT_PITCH.size() if sample == _last_impact else 0
	_last_impact = sample
	return CONTACT_PITCH[_impact_index]

func collected(point: Vector3) -> void:
	var g = get_parent()
	if not enabled or not g.authoritative or g.network.active or g.simulation_paused() or g.campaign.ended:
		return
	contact.stop()
	var sample: AudioStream = pickup_sound if pickup_sound != null else defaults[4]
	var now := Time.get_ticks_msec()
	var repeated := sample == _last_pickup and now - _last_pickup_ms <= PICKUP_SEQUENCE_MS
	_pickup_index = (_pickup_index + 1) % CONTACT_PITCH.size() if repeated else 0
	_last_pickup_ms = now
	_last_pickup = sample
	contact.stream = sample
	contact.pitch_scale = CONTACT_PITCH[_pickup_index]
	contact.global_position = point
	contact.volume_db = level_db - 5.0
	contact.panning_strength = 0.0 if centered else 1.0
	contact.play()

func silence(reset: bool) -> void:
	contact.stop()
	_last_pickup = null
	_last_pickup_ms = 0
	_pickup_index = 0
	_impact_index = 0
	_last_impact = null
	caption = ""
	caption_time = 0.0
	voice.stop()
	bed.stop()
	intensity = 0
	_tension_gain = 1.0
	remaining = 0
	owner_id = 0
	if reset:
		history.clear()
		pending.clear()
		cooldown = 0
		priority = 0
		session_id = 0

func _physics_process(delta: float) -> void:
	var g = get_parent()
	if not enabled or not g.authoritative or g.network.active or g.session == null or g.campaign.ended or not is_instance_valid(g.player) or not g.player.active or g.session.health <= 0:
		silence(true)
		return
	if session_id != g.session.get_instance_id():
		silence(true)
		session_id = g.session.get_instance_id()
	var record: Dictionary = g.local_record()
	if record.status != "active" or record.sleeping or not str(record.get("carried_by", "")).is_empty():
		silence(true)
		return
	if g.simulation_paused():
		silence(false)
		return
	caption_time -= delta
	if caption_time <= 0.0:
		caption = ""
	var origin: Vector3 = g.player.global_position
	var states := {}
	var next_pending := {}
	var best := Cue.QUIET
	var nearest := Profile.RANGE
	var target
	var pressure := 0.0
	cooldown = maxf(0, cooldown - delta)
	remaining -= delta
	for enemy in g.enemies:
		if not is_instance_valid(enemy) or not enemy.is_inside_tree() or not enemy.active or enemy.health <= 0 or enemy.stun_time > 0 or enemy.knockdown_time > 0:
			continue
		var distance := origin.distance_to(enemy.global_position)
		if distance >= Profile.RANGE:
			continue
		var kind := Cue.QUIET
		if enemy.attack_pending:
			kind = Cue.STRIKE
		elif enemy.alert_state == "confirm":
			kind = Cue.CONFIRM
		elif enemy.alert_state == "chase":
			kind = Cue.PURSUIT
		if kind == Cue.QUIET:
			continue
		var id: int = enemy.get_instance_id()
		states[id] = kind
		pressure = maxf(pressure, 1.0 - distance / Profile.RANGE)
		if id == owner_id:
			voice.global_position = enemy.global_position + Vector3.UP
		if pending.get(id) != kind:
			if kind == history.get(id, 0) or (kind == Cue.PURSUIT and history.has(id)):
				continue
		# Carry only cooldown-blocked cues still observed in this frame.
		if cooldown > 0 and kind <= priority:
			next_pending[id] = kind
			continue
		if kind > best or (kind == best and distance < nearest):
			target = enemy
			nearest = distance
			best = kind
	history = states
	pending = next_pending
	if remaining <= 0 or not states.has(owner_id):
		voice.stop()
		owner_id = 0
	if best > 0:
		_emit_warning(target, best, origin)
	# Only the optional ambience yields to warnings. No changes to other buses.
	if cooldown > 0 or g.get_node("CriticalPulse").playing:
		_tension_gain = 0.22
	else:
		# Restore full gain over 0.6 seconds, independent of enemy distance.
		_tension_gain = move_toward(_tension_gain, 1.0, delta * 1.3)
	pressure *= _tension_gain
	intensity = move_toward(intensity, pressure, delta * (4.0 if pressure > 0 else 0.8))
	if bed.stream != tension_layer:
		bed.stop()
		bed.stream = tension_layer
	if intensity <= 0 or tension_layer == null:
		bed.stop()
	else:
		bed.volume_db = -26.0 + linear_to_db(intensity)
		if not bed.playing:
			bed.play()

func _emit_warning(enemy, kind: int, origin: Vector3) -> void:
	var point: Vector3 = enemy.global_position + Vector3.UP
	var ray := PhysicsRayQueryParameters3D.create(origin + Vector3.UP, point, 1, [get_parent().player.get_rid(), enemy.get_rid()])
	var blocked := not get_world_3d().direct_space_state.intersect_ray(ray).is_empty()
	voice.stop()
	voice.global_position = point
	voice.panning_strength = 0.0 if centered else 1.0
	voice.volume_db = level_db - (8.0 if blocked else 0.0)
	voice.attenuation_filter_cutoff_hz = 1250.0 if blocked else 12000.0
	voice.attenuation_filter_db = -16.0 if blocked else -3.0
	var sample: AudioStream = [null, pursuit, confirm, strike][kind]
	voice.stream = sample if sample != null else defaults[kind]
	voice.play()
	owner_id = enemy.get_instance_id()
	priority = kind
	cooldown = Profile.GAP
	remaining = minf(0.35, voice.stream.get_length()) if voice.stream.get_length() > 0 else 0.35
	var lateral := (point - origin).dot(get_parent().camera.global_basis.x)
	var side := "à esquerda" if lateral < -0.75 else "à direita" if lateral > 0.75 else "perto"
	caption = ["", "Perseguição", "Alerta", "Golpe"][kind] + " " + side
	if blocked:
		caption += " · som abafado"
	caption_time = 0.85
	warned.emit(kind, enemy, blocked)
