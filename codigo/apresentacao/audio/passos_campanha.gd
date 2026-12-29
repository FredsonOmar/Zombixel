extends Node3D
## Local presentation only. No gameplay noise or network messages.
const Profile = preload("res://dados/audio/perfil_passos.gd")
var _pool: Array[AudioStreamPlayer3D] = []
var _tracks: Dictionary = {}
var _rng := RandomNumberGenerator.new()

func _ready() -> void:
	_rng.randomize()
	for i in range(Profile.POOL_SIZE):
		var emitter := AudioStreamPlayer3D.new()
		emitter.name = "Step%d" % i
		emitter.bus = Profile.BUS
		emitter.unit_size = 3.0
		emitter.max_distance = Profile.RANGE
		emitter.max_db = 0.0
		emitter.attenuation_filter_cutoff_hz = 6500.0
		add_child(emitter)
		_pool.append(emitter)

## Classify the actual support first; road overlays are visual-only.
static func surface_at(p: Vector2, layout, support: String = "") -> String:
	if Profile.SAMPLES.has(support):
		return support
	for crossing: Dictionary in layout.crossings:
		if crossing.rect.has_point(p):
			if crossing.type == "bridge": return "concreto"
			if crossing.type == "footbridge": return "metal"
			return "agua"
	for body: Dictionary in layout.water:
		if body.rect.has_point(p):
			return "agua"
	for road: Dictionary in layout.chunk_data(layout.chunk_key(p)).roads:
		var rect := Rect2(road.a, Vector2.ZERO).expand(road.b).grow(float(road.width) * 0.5)
		if rect.has_point(p):
			return "terra" if road.get("type", "road") == "trail" else "asfalto"
	if layout.city.has_point(p):
		return "concreto"
	var weights: Vector3 = layout.biome_weights(p)
	return "grama" if weights.x >= weights.y else "terra"

static func support_surface(collider: Node) -> String:
	if not is_instance_valid(collider):
		return ""
	if collider.has_meta("audio_surface"):
		return str(collider.get_meta("audio_surface"))
	for child: Node in collider.get_children():
		if child is MeshInstance3D:
			var label := str(child.name)
			if label.begins_with("Floor") or label.begins_with("BridgeDeck") or label.begins_with("Stair"):
				return "concreto"
			if label.begins_with("FootbridgeRamp"):
				return "metal"
			if label.begins_with("ShallowFord") or label.begins_with("ChannelBed"):
				return "agua"
	return ""

## Pure distance accumulator: standing, respawn, teleport and vertical jumps reset.
static func advance(track: Dictionary, position: Vector3, delta: float, running: bool, crouching: bool) -> bool:
	var previous: Vector3 = track.get("position", position)
	track.position = position
	var movement := position - previous
	var distance := Vector2(movement.x, movement.z).length()
	track.elapsed = float(track.get("elapsed", 0.0)) + delta
	if distance > Profile.MAX_JUMP or absf(movement.y) > 0.6 or track.elapsed > 0.35:
		track.distance = 0.0
		track.elapsed = 0.0
		return false
	if distance < 0.002:
		return false
	track.elapsed = 0.0
	var stride: float = Profile.CROUCH_STRIDE if crouching else (Profile.RUN_STRIDE if running else Profile.WALK_STRIDE)
	track.distance = float(track.get("distance", 0.0)) + distance
	if track.distance < stride:
		return false
	track.distance = fmod(track.distance, stride)
	return true

func update_survivors(survivors: Dictionary, records: Dictionary, layout, listener: Vector3, delta: float, paused: bool, authoritative: bool) -> void:
	if paused:
		for emitter in _pool:
			if emitter.playing:
				emitter.stop()
		_tracks.clear()
		return
	for id in _tracks.keys():
		if not survivors.has(id):
			_tracks.erase(id)
	for id in survivors:
		var actor: CharacterBody3D = survivors[id]
		var record: Dictionary = records.get(id, {})
		if not is_instance_valid(actor) or not actor.is_inside_tree() or not actor.active or record.get("status", "active") != "active" or record.get("sleeping", false) or not str(record.get("carried_by", "")).is_empty() or actor.global_position.distance_to(listener) > Profile.RANGE:
			_tracks.erase(id)
			continue
		var p := actor.global_position
		var track: Dictionary = _tracks.get(id, {})
		if track.get("actor", 0) != actor.get_instance_id():
			track = {"actor": actor.get_instance_id(), "position": p}
			_tracks[id] = track
		var previous: Vector3 = track.position
		var elapsed: float = float(track.get("elapsed", 0.0)) + delta
		var speed := Vector2(p.x - previous.x, p.z - previous.z).length() / maxf(elapsed, 0.001)
		var running: bool = actor.sprinting if authoritative else speed > float(actor.walk_speed) * 1.2
		var crouching: bool = actor.crouching if authoritative else false
		if not advance(track, p, delta, running, crouching):
			continue
		# Remote snapshots do not run CharacterBody3D physics; ray-test their support too.
		var query := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 0.35, p - Vector3.UP * 0.45, 1, [actor.get_rid()])
		var hit := get_world_3d().direct_space_state.intersect_ray(query)
		if hit.is_empty() or hit.normal.y < 0.55:
			track.distance = 0.0
			continue
		var surface := surface_at(Vector2(p.x, p.z), layout, support_surface(hit.collider))
		_play_step(hit.position, surface, running, crouching, track)

func _play_step(position: Vector3, surface: String, running: bool, crouching: bool, track: Dictionary) -> bool:
	var emitter: AudioStreamPlayer3D
	for candidate in _pool:
		if not candidate.playing:
			emitter = candidate
			break
	if emitter == null:
		return false
	var samples: Array = Profile.SAMPLES[surface]
	var index := _rng.randi_range(0, samples.size() - 1)
	if track.get("surface", "") == surface and track.get("variant", -1) == index:
		index = (index + _rng.randi_range(1, samples.size() - 1)) % samples.size()
	track.surface = surface
	track.variant = index
	emitter.stream = samples[index]
	emitter.global_position = position
	emitter.pitch_scale = _rng.randf_range(0.92, 1.08) * (1.07 if running else 1.0)
	emitter.volume_db = -20.0 if crouching else (-9.0 if running else -14.0)
	emitter.play()
	return true

func _exit_tree() -> void:
	for emitter in _pool:
		if is_instance_valid(emitter):
			emitter.stop()
