extends RefCounted

const Identity = preload("res://codigo/sistema/campaign_identity.gd")
const MAX_MAP_SNAPSHOT_BYTES: int = 16777216
# Presentation-only correction; authoritative collision never interpolates.
const REMOTE_BLEND_SECONDS := 0.12
const REMOTE_BLEND_MIN_SECONDS := 0.08
const REMOTE_BLEND_MAX_SECONDS := 0.30
const REMOTE_SAMPLE_MIN_MS := 30
const REMOTE_SAMPLE_RESET_MS := 750
const REMOTE_TIMING_META := &"coop_snapshot_timing"
const REMOTE_PREDICTION_META := &"coop_visual_prediction"
const REMOTE_PREDICTION_SECONDS := 0.06
const REMOTE_PREDICTION_MAX_DISTANCE := 0.18
const REMOTE_PREDICTION_HOLD_SECONDS := 0.06
const REMOTE_PREDICTION_RETURN_SECONDS := 0.08
const REMOTE_WORLD_MASK := 1 # Streamed static world geometry, not actors.
const REMOTE_GROUND_TOLERANCE := 0.12
# Each path uses at most six physics queries. Separate budgets prevent
# speculative leads from consuming the ordinary correction allowance.
const REMOTE_CORRECTION_PATHS_PER_FRAME := 32
const REMOTE_PREDICTION_PATHS_PER_FRAME := 16
static var _visual_budget_frame := -1
static var _visual_budget: Dictionary = {}
# Synchronous snapshot dispatch scope; empty means standalone application.
static var _visual_admission: Dictionary = {}
# Main-thread scratch resources only; never cache a collision result.
static var _visual_capsule: CapsuleShape3D
static var _visual_shape_query: PhysicsShapeQueryParameters3D
static var _visual_ray_query: PhysicsRayQueryParameters3D
const REMOTE_BLEND_MAX_DISTANCE := 1.25
const REMOTE_BLEND_MAX_HEIGHT := 0.25
const REMOTE_BLEND_META := &"coop_visual_blend"
const REMOTE_SPRITE_TARGET := &"coop_sprite_target"
const REMOTE_BASE_POSITION := &"coop_base_position"

static func _bounded_integer(value: Variant, minimum: int, maximum: int) -> bool:
	return (value is int or value is float) and is_finite(float(value)) and value >= minimum and value <= maximum and float(value) == floor(float(value))

static func map_snapshot_payload(model: RefCounted) -> Dictionary:
	var document: Dictionary = model.to_dict()
	if var_to_bytes(document).size() < 32768: return document
	var encoded: PackedByteArray = JSON.stringify(document, "", true, true).to_utf8_buffer()
	if encoded.size() > MAX_MAP_SNAPSHOT_BYTES:
		push_error("Conhecimento cartográfico excedeu o limite de sincronização descompactada.")
		return {}
	return {"codec": "map-deflate-json-v1", "size": encoded.size(), "bytes": encoded.compress(FileAccess.COMPRESSION_DEFLATE)}

static func map_snapshot_document(payload: Variant) -> Dictionary:
	if not payload is Dictionary: return {}
	if not payload.has("codec"): return payload
	if payload.size() != 3 or payload.codec != "map-deflate-json-v1" or not _bounded_integer(payload.get("size"), 1, MAX_MAP_SNAPSHOT_BYTES) or not payload.get("bytes") is PackedByteArray: return {}
	var decoded: PackedByteArray = payload.bytes.decompress(int(payload.size), FileAccess.COMPRESSION_DEFLATE)
	if decoded.size() != int(payload.size): return {}
	var parser := JSON.new()
	if parser.parse(decoded.get_string_from_utf8()) != OK or not parser.data is Dictionary: return {}
	return parser.data

static func enemy_snapshot(enemy: CharacterBody3D) -> Dictionary:
	# Transmit the actual host presentation, not a client approximation of AI.
	var tint: Color = enemy.sprite.modulate
	return {"id": enemy.get_meta("id"), "position": enemy.position, "kind": enemy.infected_type, "health": enemy.health, "active": enemy.active,
		"knockdown_time": enemy.knockdown_time, "stun_time": enemy.stun_time, "attack_pending": enemy.attack_pending, "attack_time": enemy.attack_time,
		"alert_state": enemy.alert_state, "aim_direction": enemy.aim_direction, "facing": enemy.facing, "velocity": enemy.velocity,
		"animation": str(enemy.sprite.animation), "frame": enemy.sprite.frame, "frame_progress": enemy.sprite.frame_progress,
		"sprite_position": enemy.sprite.position, "sprite_rotation": enemy.sprite.rotation.z, "tint": [tint.r, tint.g, tint.b, tint.a],
		"status": enemy.status.text, "status_visible": enemy.status.visible}

# Local monotonic arrival time; never compare clocks across machines.
# Optional explicit timestamp keeps headless tests deterministic.
static func _remote_timing(enemy: CharacterBody3D, arrival_ms: int) -> Dictionary:
	var previous: Dictionary = enemy.get_meta(REMOTE_TIMING_META, {})
	var interval: float = previous.get("interval", 150.0)
	var variation: float = previous.get("variation", 0.0)
	var gap := arrival_ms - int(previous.get("arrival", arrival_ms))
	var reset := not previous.is_empty() and (gap < 0 or gap >= REMOTE_SAMPLE_RESET_MS)
	# Prediction needs the last packet gap, smoothing needs the last accepted sample.
	var sample_ms := int(previous.get("sample_ms", arrival_ms))
	var elapsed := arrival_ms - sample_ms
	if reset:
		sample_ms = arrival_ms
		interval = 150.0
		variation = 0.0
	elif elapsed >= REMOTE_SAMPLE_MIN_MS:
		sample_ms = arrival_ms
		# Ignore same-frame/coalesced arrivals; smooth real arrival variation.
		variation = lerpf(variation, absf(float(elapsed) - interval), 0.25)
		interval = lerpf(interval, float(elapsed), 0.35)
	var seconds := clampf((interval * 0.8 + variation * 0.5) / 1000.0, REMOTE_BLEND_MIN_SECONDS, REMOTE_BLEND_MAX_SECONDS)
	var timing := {"arrival": arrival_ms, "sample_ms": sample_ms, "interval": interval, "variation": variation, "seconds": seconds, "reset": reset, "gap": gap}
	enemy.set_meta(REMOTE_TIMING_META, timing)
	return timing

# Predict only from consistent observed horizontal motion, not from velocity
# alone. The lead is cosmetic and returns to the last authoritative pose.
static func _remote_prediction(motion: Vector3, previous_velocity: Vector3, velocity: Vector3, timing: Dictionary) -> Vector3:
	var gap: int = timing.get("gap", 0)
	if timing.get("reset", true) or gap < REMOTE_SAMPLE_MIN_MS or gap > 250 or float(timing.get("variation", 1000.0)) > 80.0:
		return Vector3.ZERO
	if not motion.is_finite() or not previous_velocity.is_finite() or not velocity.is_finite():
		return Vector3.ZERO
	if absf(motion.y) > 0.05 or absf(previous_velocity.y) > 0.1 or absf(velocity.y) > 0.1:
		return Vector3.ZERO
	var before := Vector3(previous_velocity.x, 0, previous_velocity.z)
	var current := Vector3(velocity.x, 0, velocity.z)
	var observed := Vector3(motion.x, 0, motion.z)
	var speed := current.length()
	var previous_speed := before.length()
	if speed < 0.2 or previous_speed < 0.2 or observed.length() < 0.02:
		return Vector3.ZERO
	if before.normalized().dot(current.normalized()) < 0.96 or observed.normalized().dot(current.normalized()) < 0.96:
		return Vector3.ZERO
	if speed / previous_speed < 0.75 or speed / previous_speed > 1.35:
		return Vector3.ZERO
	var expected := (speed + previous_speed) * 0.5 * float(gap) / 1000.0
	if observed.length() < expected * 0.5 or observed.length() > expected * 1.5:
		return Vector3.ZERO
	return (current * REMOTE_PREDICTION_SECONDS).limit_length(REMOTE_PREDICTION_MAX_DISTANCE)

static func _refresh_visual_budget() -> void:
	var frame := Engine.get_process_frames()
	if frame != _visual_budget_frame:
		_visual_budget_frame = frame
		_visual_budget = {"correction_paths": 0, "prediction_paths": 0, "correction_denied": 0, "prediction_denied": 0, "physics_queries": 0, "path_usec": 0, "enemy_samples": 0, "field_writes": 0, "animation_writes": 0, "settled_skips": 0, "visual_position_writes": 0}

static func _reserve_visual_path(prediction: bool) -> bool:
	_refresh_visual_budget()
	var key := "prediction_paths" if prediction else "correction_paths"
	var limit := REMOTE_PREDICTION_PATHS_PER_FRAME if prediction else REMOTE_CORRECTION_PATHS_PER_FRAME
	if int(_visual_budget[key]) >= limit:
		_visual_budget["prediction_denied" if prediction else "correction_denied"] += 1
		return false
	_visual_budget[key] += 1
	return true

static func get_visual_query_stats() -> Dictionary:
	_refresh_visual_budget()
	var result := _visual_budget.duplicate()
	result["frame"] = _visual_budget_frame
	return result

static func push_visual_admission(plan: Dictionary) -> Dictionary:
	var previous := _visual_admission
	_visual_admission = plan
	return previous

static func restore_visual_admission(previous: Dictionary) -> void:
	_visual_admission = previous

static func _visual_admitted(incoming: Dictionary, prediction: bool) -> bool:
	if _visual_admission.is_empty():
		return true
	var selected: Dictionary = _visual_admission.get("prediction" if prediction else "correction", {})
	return selected.has(incoming.get("id"))

static func _prepare_visual_queries() -> void:
	if _visual_capsule == null:
		_visual_capsule = CapsuleShape3D.new()
		_visual_shape_query = PhysicsShapeQueryParameters3D.new()
		_visual_shape_query.shape = _visual_capsule
		_visual_shape_query.collision_mask = REMOTE_WORLD_MASK
		_visual_ray_query = PhysicsRayQueryParameters3D.new()
		_visual_ray_query.collision_mask = REMOTE_WORLD_MASK

# Check a swept capsule at render offsets without moving the authoritative body.
# The slightly raised lower edge avoids ordinary floor contact blocking motion.
static func _visual_path_clear(enemy: CharacterBody3D, start: Vector3, finish: Vector3, require_ground: bool = false) -> bool:
	_refresh_visual_budget()
	var started := Time.get_ticks_usec()
	var clear := _query_visual_path(enemy, start, finish, require_ground)
	_visual_budget.path_usec += Time.get_ticks_usec() - started
	return clear

static func _query_visual_path(enemy: CharacterBody3D, start: Vector3, finish: Vector3, require_ground: bool) -> bool:
	if not enemy.is_inside_tree() or not start.is_finite() or not finish.is_finite():
		return false
	var world := enemy.get_world_3d()
	if world == null:
		return false
	var space := world.direct_space_state
	if space == null:
		return false
	var basis := enemy.global_transform.basis
	var origin := enemy.global_position
	var from := origin + basis * start
	var to := origin + basis * finish
	if not _reserve_visual_path(require_ground):
		return false
	_prepare_visual_queries()
	var radius := 0.24
	var height := 0.70
	var center := Vector3.UP * 0.43
	# Use the actual actor capsule when available; no change to its collision.
	for child in enemy.get_children():
		if child is CollisionShape3D and not child.disabled and child.shape is CapsuleShape3D:
			var scale_abs: Vector3 = child.global_basis.get_scale().abs()
			radius = child.shape.radius * maxf(scale_abs.x, scale_abs.z)
			height = maxf(radius * 2.0, child.shape.height * scale_abs.y - 0.10)
			center = child.global_position - origin + Vector3.UP * 0.03
			break
	# Reset every varying parameter before reusing the shared query.
	if not is_equal_approx(_visual_capsule.radius, radius) or not is_equal_approx(_visual_capsule.height, height):
		_visual_capsule.radius = radius
		_visual_capsule.height = height
	var query := _visual_shape_query
	query.exclude = [enemy.get_rid()]
	query.motion = Vector3.ZERO
	query.transform = Transform3D(Basis.IDENTITY, from + center)
	_visual_budget.physics_queries += 1
	if not space.intersect_shape(query, 1).is_empty():
		return false
	query.motion = to - from
	if not query.motion.is_zero_approx():
		_visual_budget.physics_queries += 1
		var fractions := space.cast_motion(query)
		if fractions.size() != 2 or fractions[0] < 0.999:
			return false
	query.motion = Vector3.ZERO
	query.transform = Transform3D(Basis.IDENTITY, to + center)
	_visual_budget.physics_queries += 1
	if not space.intersect_shape(query, 1).is_empty():
		return false
	# Prediction requires known support under both ends and the midpoint.
	# For corrections, missing streamed geometry at both ends is tolerated.
	var count := 0
	var lowest := INF
	var highest := -INF
	var ray := _visual_ray_query
	ray.exclude = [enemy.get_rid()]
	for point in [from, (from + to) * 0.5, to]:
		ray.from = point + Vector3.UP * 0.25
		ray.to = point - Vector3.UP * 0.35
		_visual_budget.physics_queries += 1
		var hit := space.intersect_ray(ray)
		if hit.is_empty():
			if require_ground:
				return false
			continue
		if hit.normal.y < 0.7:
			return false
		count += 1
		lowest = minf(lowest, hit.position.y)
		highest = maxf(highest, hit.position.y)
		if highest - lowest > REMOTE_GROUND_TOLERANCE:
			return false
	if count == 0:
		return not require_ground
	return count == 3

static func apply_enemy_snapshot(enemy: CharacterBody3D, incoming: Dictionary, arrival_ms: int = -1) -> void:
	_refresh_visual_budget()
	_visual_budget.enemy_samples += 1
	var timing := _remote_timing(enemy, Time.get_ticks_msec() if arrival_ms < 0 else arrival_ms)
	var previous_position: Vector3 = enemy.position
	var previous_health: float = enemy.health
	var previous_velocity: Vector3 = enemy.velocity
	var previous_alert: String = enemy.alert_state
	var previous_animation: String = str(enemy.sprite.animation)
	var previous_prediction: Vector3 = enemy.get_meta(REMOTE_PREDICTION_META, Vector3.ZERO)
	var was_active: bool = enemy.active
	var was_busy: bool = enemy.attack_pending or enemy.attack_time > 0.0 or enemy.knockdown_time > 0.0 or enemy.stun_time > 0.0
	var had_snapshot := enemy.has_meta(REMOTE_SPRITE_TARGET)
	var previous_target: Vector3 = enemy.get_meta(REMOTE_SPRITE_TARGET, enemy.sprite.position)
	var visual_offset: Vector3 = enemy.sprite.position - previous_target
	var previous_tween: Tween = enemy.get_meta(REMOTE_BLEND_META, null) if enemy.has_meta(REMOTE_BLEND_META) else null
	# Compare live properties, not just the last wire record: external changes
	# and newly constructed replicas must still converge to authority.
	if enemy.is_physics_processing():
		enemy.set_physics_process(false)
		_visual_budget.field_writes += 1
	if enemy.position != incoming.position:
		enemy.position = incoming.position
		_visual_budget.field_writes += 1
	if enemy.health != int(incoming.health):
		enemy.health = int(incoming.health)
		_visual_budget.field_writes += 1
	var next_active: Variant = incoming.get("active", enemy.health > 0)
	if enemy.active != next_active:
		enemy.active = next_active
		_visual_budget.field_writes += 1
	var next_knockdown_time: Variant = incoming.get("knockdown_time", 0.0)
	if enemy.knockdown_time != next_knockdown_time:
		enemy.knockdown_time = next_knockdown_time
		_visual_budget.field_writes += 1
	var next_stun_time: Variant = incoming.get("stun_time", 0.0)
	if enemy.stun_time != next_stun_time:
		enemy.stun_time = next_stun_time
		_visual_budget.field_writes += 1
	var next_attack_pending: Variant = incoming.get("attack_pending", false)
	if enemy.attack_pending != next_attack_pending:
		enemy.attack_pending = next_attack_pending
		_visual_budget.field_writes += 1
	var next_attack_time: Variant = incoming.get("attack_time", 0.0)
	if enemy.attack_time != next_attack_time:
		enemy.attack_time = next_attack_time
		_visual_budget.field_writes += 1
	var next_alert_state: Variant = str(incoming.get("alert_state", "idle"))
	if enemy.alert_state != next_alert_state:
		enemy.alert_state = next_alert_state
		_visual_budget.field_writes += 1
	var next_aim_direction: Variant = incoming.get("aim_direction", enemy.aim_direction)
	if enemy.aim_direction != next_aim_direction:
		enemy.aim_direction = next_aim_direction
		_visual_budget.field_writes += 1
	var next_facing: Variant = incoming.get("facing", enemy.facing)
	if enemy.facing != next_facing:
		enemy.facing = next_facing
		_visual_budget.field_writes += 1
	var next_velocity: Variant = incoming.get("velocity", Vector3.ZERO)
	if enemy.velocity != next_velocity:
		enemy.velocity = next_velocity
		_visual_budget.field_writes += 1
	var animation: String = str(incoming.get("animation", "idle_south"))
	if enemy.sprite.sprite_frames.has_animation(animation):
		if enemy.sprite.animation != animation:
			enemy.sprite.play(animation)
			_visual_budget.animation_writes += 1
		var frame := int(incoming.get("frame", 0))
		var progress := float(incoming.get("frame_progress", 0.0))
		if enemy.sprite.frame != frame or not is_equal_approx(enemy.sprite.frame_progress, progress):
			enemy.sprite.set_frame_and_progress(frame, progress)
			_visual_budget.animation_writes += 1
	var sprite_target: Vector3 = incoming.get("sprite_position", previous_target)
	if not had_snapshot or sprite_target != previous_target:
		enemy.set_meta(REMOTE_SPRITE_TARGET, sprite_target)
	var rotation_z := float(incoming.get("sprite_rotation", 0.0))
	if not is_equal_approx(enemy.sprite.rotation.z, rotation_z):
		enemy.sprite.rotation.z = rotation_z
		_visual_budget.field_writes += 1
	var tint: Array = incoming.get("tint", [1.0, 1.0, 1.0, 1.0])
	var color := Color(tint[0], tint[1], tint[2], tint[3])
	if enemy.sprite.modulate != color:
		enemy.sprite.modulate = color
		_visual_budget.field_writes += 1
	var label_text := str(incoming.get("status", ""))
	if enemy.status.text != label_text:
		enemy.status.text = label_text
		_visual_budget.field_writes += 1
	var label_visible: bool = incoming.get("status_visible", enemy.infected_type != "special")
	if enemy.status.visible != label_visible:
		enemy.status.visible = label_visible
		_visual_budget.field_writes += 1
	# First sight, teleports, level changes and combat transitions are immediate.
	# Smooth only horizontal render offsets; keep the host's pose height exact.
	var step: Vector3 = previous_position - enemy.position
	var offset := Vector3(step.x + visual_offset.x, 0.0, step.z + visual_offset.z)
	var is_busy: bool = enemy.attack_pending or enemy.attack_time > 0.0 or enemy.knockdown_time > 0.0 or enemy.stun_time > 0.0
	var small_step := absf(step.y) <= REMOTE_BLEND_MAX_HEIGHT and Vector2(step.x, step.z).length() <= REMOTE_BLEND_MAX_DISTANCE
	var can_blend: bool = had_snapshot and enemy.is_inside_tree() and was_active and enemy.active and not was_busy and not is_busy and previous_health == float(enemy.health) and not timing.reset and small_step and offset.length() <= REMOTE_BLEND_MAX_DISTANCE and offset.length_squared() > 0.000001
	# A repeated position (e.g. another player's state changed) must not
	# restart the current correction or extend its convergence deadline.
	var stable_pose: bool = previous_alert == enemy.alert_state and enemy.alert_state in ["idle", "investigate"] and previous_animation == animation
	var lead := Vector3.ZERO
	if can_blend:
		can_blend = _visual_admitted(incoming, false) and _visual_path_clear(enemy, offset, Vector3.ZERO)
	var allow_prediction := _visual_admitted(incoming, true)
	if can_blend and stable_pose and allow_prediction:
		lead = _remote_prediction(-step, previous_velocity, enemy.velocity, timing)
		if not lead.is_zero_approx():
			# The tween follows a direct chord, not two separate segments.
			if not _visual_path_clear(enemy, offset, lead, true) or not _visual_path_clear(enemy, Vector3.ZERO, lead, true):
				lead = Vector3.ZERO
	# Do not extend an existing prediction on duplicate arrivals; a stop,
	# direction change or danger cancels any pending predicted displacement.
	if can_blend and previous_tween != null and previous_tween.is_running() and step.is_zero_approx() and sprite_target.is_equal_approx(previous_target):
		var keep_prediction: bool = previous_prediction.is_zero_approx() or (allow_prediction and stable_pose and previous_velocity.is_equal_approx(enemy.velocity) and _visual_path_clear(enemy, offset, previous_prediction, true) and _visual_path_clear(enemy, Vector3.ZERO, previous_prediction, true))
		if keep_prediction:
			# Existing tween still owns every attachment; avoid resetting transforms.
			return
	if previous_tween != null and previous_tween.is_valid():
		previous_tween.kill()
	if enemy.has_meta(REMOTE_BLEND_META):
		enemy.remove_meta(REMOTE_BLEND_META)
	if enemy.has_meta(REMOTE_PREDICTION_META):
		enemy.remove_meta(REMOTE_PREDICTION_META)
	# No tween, no residual offset and all attachments already at their
	# targets: avoid rebuilding target dictionaries or rewriting transforms.
	if not can_blend and had_snapshot and _visuals_settled(enemy, sprite_target):
		_visual_budget.settled_skips += 1
		return
	_blend_enemy_visuals(enemy, sprite_target, offset if can_blend else Vector3.ZERO, timing.seconds, lead)

static func _visuals_settled(enemy: CharacterBody3D, sprite_target: Vector3) -> bool:
	if enemy.sprite.position != sprite_target:
		return false
	for node in enemy.get_children():
		if node is Node3D and (node == enemy.status or node.name == "GroundingShadow" or node is Sprite3D):
			if not node.has_meta(REMOTE_BASE_POSITION) or node.position != node.get_meta(REMOTE_BASE_POSITION):
				return false
	return true

static func _blend_enemy_visuals(enemy: CharacterBody3D, sprite_target: Vector3, offset: Vector3, duration: float, lead: Vector3 = Vector3.ZERO) -> void:
	# Keep the shadow and awareness label attached to the same rendered silhouette.
	var targets: Dictionary = {enemy.sprite: sprite_target}
	var attachments: Array = [enemy.get_node_or_null("GroundingShadow"), enemy.status]
	# Special infected have additional Sprite3D claws directly under the body.
	for child in enemy.get_children():
		if child is Sprite3D:
			attachments.append(child)
	for node in attachments:
		if node is Node3D:
			if not node.has_meta(REMOTE_BASE_POSITION):
				node.set_meta(REMOTE_BASE_POSITION, node.position)
			targets[node] = node.get_meta(REMOTE_BASE_POSITION)
	var tween: Tween
	if not offset.is_zero_approx():
		tween = enemy.create_tween().set_parallel(true)
		enemy.set_meta(REMOTE_BLEND_META, tween)
	for node: Node3D in targets:
		var target: Vector3 = targets[node]
		var visual_position := target + offset
		if node.position != visual_position:
			node.position = visual_position
			_visual_budget.visual_position_writes += 1
		if tween != null:
			tween.tween_property(node, "position", target + lead, duration).set_trans(Tween.TRANS_LINEAR)
	if tween != null and not lead.is_zero_approx():
		enemy.set_meta(REMOTE_PREDICTION_META, lead)
		# If no newer authoritative sample arrives, the lead expires on its own.
		tween.chain().tween_interval(REMOTE_PREDICTION_HOLD_SECONDS)
		var first := true
		for node: Node3D in targets:
			var track := tween.chain() if first else tween.parallel()
			track.tween_property(node, "position", targets[node], REMOTE_PREDICTION_RETURN_SECONDS).set_trans(Tween.TRANS_LINEAR)
			first = false

static func credential_data_valid(data: Variant) -> bool:
	return Identity.credential_data_valid(data)
