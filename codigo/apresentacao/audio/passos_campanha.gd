extends Node3D
## Local presentation only. No gameplay noise or network messages.
const Profile = preload("res://dados/audio/perfil_passos.gd")
const STEP_CUTOFF_HZ := 6500.0
const WALL_CUTOFF_HZ := 2800.0
const WALL_LOSS_DB := 3.0
var _pool: Array[AudioStreamPlayer3D] = []
var _tracks: Dictionary = {}
var _lia_track: Dictionary = {}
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
		emitter.attenuation_filter_cutoff_hz = STEP_CUTOFF_HZ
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
			if crossing.type != "shallow": return "agua"
	for body: Dictionary in layout.water:
		if body.rect.has_point(p) and (body.type != "river" or layout.river_depth_at(p) > 0.0):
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
	if str(collider.name).begins_with("PhysicalStairFlight_"):
		return "concreto"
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

# Arm only after seeing support in this session. On contact move_and_slide
# may have cleared vertical velocity, so use the last airborne reading.
static func _landed(track: Dictionary, actor: CharacterBody3D, delta: float) -> bool:
	if actor.is_on_floor():
		var landed := float(track.get("air_time", 0.0)) >= Profile.LAND_AIR_SECONDS and float(track.get("down_speed", 0.0)) >= Profile.LAND_DOWN_SPEED
		track.air_time = 0.0
		track.down_speed = 0.0
		return landed
	if track.has("air_time"):
		track.air_time += delta
		track.down_speed = -actor.velocity.y
	return false

func update_survivors(survivors: Dictionary, records: Dictionary, layout, listener: Vector3, delta: float, paused: bool, authoritative: bool, ally_runtime: Node3D = null) -> void:
	var game = get_parent()
	var solo: bool = authoritative and game != null and game.has_method("simulation_paused") and not game.network.active
	if paused or (solo and game.simulation_paused()):
		for emitter in _pool:
			if emitter.playing:
				emitter.stop()
		_tracks.clear()
		_lia_track.clear()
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
		var local_solo: bool = solo and actor == game.player
		if local_solo and (game.session == null or game.session.health <= 0.0):
			_tracks.erase(id)
			continue
		var p := actor.global_position
		var track: Dictionary = _tracks.get(id, {})
		var session_id: int = game.session.get_instance_id() if local_solo else 0
		if track.get("actor", 0) != actor.get_instance_id() or track.get("session_id", 0) != session_id:
			track = {"actor": actor.get_instance_id(), "position": p, "session_id": session_id}
			_tracks[id] = track
			if local_solo:
				if actor.is_on_floor():
					track.air_time = 0.0
				continue
		var previous: Vector3 = track.position
		# A warp changes the transform outside the last physics movement.
		# Rebase without carrying a fall or partial stride across that boundary.
		var landing := false
		if local_solo:
			var motion := p - previous
			var offset := motion - actor.get_position_delta()
			if motion.length() > Profile.MAX_JUMP or offset.length() > 0.04:
				# The actor lifts itself before move_and_slide on stairs.
				# Keep its stride, but never count that lift as a landing.
				if not actor.is_on_floor() or offset.y <= 0.0 or offset.y > 0.29 or Vector2(offset.x, offset.z).length() > 0.04:
					_tracks.erase(id)
					continue
				track.air_time = 0.0
				track.down_speed = 0.0
			else:
				landing = _landed(track, actor, delta)
		var elapsed: float = float(track.get("elapsed", 0.0)) + delta
		var speed := Vector2(p.x - previous.x, p.z - previous.z).length() / maxf(elapsed, 0.001)
		var running: bool = actor.sprinting if authoritative else speed > float(actor.walk_speed) * 1.2
		var crouching: bool = actor.crouching if authoritative else false
		var step := advance(track, p, delta, running, crouching)
		if not landing and (not step or (local_solo and not actor.is_on_floor())):
			continue
		_play_supported_step(actor, layout, running, crouching, track, landing, local_solo)
	_update_lia(ally_runtime if solo else null, layout, listener, delta)

func _update_lia(runtime: Node3D, layout, listener: Vector3, delta: float) -> void:
	var lia: CharacterBody3D
	var running := false
	if is_instance_valid(runtime) and runtime.state != null and not runtime.state.ended:
		for id: String in runtime.nodes:
			var record: Dictionary = runtime.state.records.get(id, {})
			if id != "lia_recruit" and record.get("name", "") != "Lia":
				continue
			if record.get("owner", "") != runtime.world.local_identity:
				continue
			lia = runtime.nodes[id]
			running = runtime.motion_status.get(id, "") == "fleeing"
			break
	if not is_instance_valid(lia) or not lia.is_inside_tree() or not lia.active or not lia.is_on_floor() or lia.global_position.distance_to(listener) > Profile.RANGE:
		_lia_track.clear()
		return
	var p := lia.global_position
	var previous: Vector3 = _lia_track.get("position", p)
	if _lia_track.get("actor", 0) != lia.get_instance_id() or (p - previous - lia.get_position_delta()).length() > 0.04:
		_lia_track = {"actor": lia.get_instance_id(), "position": p}
		return
	if advance(_lia_track, p, delta, running, false):
		_play_supported_step(lia, layout, running, false, _lia_track, false, false, true)

func _play_supported_step(actor: CharacterBody3D, layout, running: bool, crouching: bool, track: Dictionary, landing: bool, local_solo: bool, is_lia: bool = false) -> void:
	var p := actor.global_position
	# Remote snapshots do not run CharacterBody3D physics; ray-test their support too.
	var query := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 0.35, p - Vector3.UP * 0.45, 1, [actor.get_rid()])
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty() or hit.normal.y < 0.55:
		track.distance = 0.0
		return
	var surface := surface_at(Vector2(p.x, p.z), layout, support_surface(hit.collider))
	_play_step(hit.position, surface, running, crouching, track, landing, local_solo, actor if is_lia else null)

func _play_step(position: Vector3, surface: String, running: bool, crouching: bool, track: Dictionary, landing: bool = false, local_solo: bool = false, lia: CharacterBody3D = null) -> bool:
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
	if landing:
		emitter.volume_db = Profile.LAND_CROUCH_DB if crouching else Profile.LAND_DB
		emitter.pitch_scale = _rng.randf_range(0.94, 0.99)
	else:
		if local_solo and crouching:
			emitter.pitch_scale = _rng.randf_range(0.95, 1.05)
		else:
			emitter.pitch_scale = _rng.randf_range(0.92, 1.08) * (1.07 if running else 1.0)
		emitter.volume_db = -20.0 if crouching else (-9.0 if running else -14.0)
	# Every branch above sets a fresh base volume, even after a muffled step.
	emitter.attenuation_filter_cutoff_hz = STEP_CUTOFF_HZ
	if lia != null:
		var player: CharacterBody3D = get_parent().player
		var ray := PhysicsRayQueryParameters3D.create(player.global_position + Vector3.UP,
			lia.global_position + Vector3.UP, 1, [player.get_rid(), lia.get_rid()])
		if not get_world_3d().direct_space_state.intersect_ray(ray).is_empty():
			emitter.volume_db -= WALL_LOSS_DB
			emitter.attenuation_filter_cutoff_hz = WALL_CUTOFF_HZ
	emitter.play()
	return true

func _exit_tree() -> void:
	for emitter in _pool:
		if is_instance_valid(emitter):
			emitter.stop()
