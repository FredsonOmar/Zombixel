extends RefCounted

const VIEW_OFFSET := Vector3(10.0, 16.0, 10.0)
const TARGET_OFFSET := Vector3(0.0, 0.0, -0.2)
const FOLLOW_HALF_LIFE := 0.10
const MAX_LAG := 1.6
const REST_EPSILON := 0.005
const MOVING_DEAD_ZONE := 0.04
const HEIGHT_DEAD_ZONE := 0.12
const MAX_INTEGRATION_STEP := 1.0 / 120.0
const MAX_INTEGRATION_STEPS := 32
const TELEPORT_DISTANCE := 5.0
const TARGET_ID := &"isometric_follow_target_id"
const LAST_TARGET := &"isometric_follow_last_target"
const LAST_MOVEMENT := &"isometric_follow_last_movement"

static func build(parent: Node3D) -> Camera3D:
	var rig := Node3D.new()
	rig.name = "CameraRig"
	parent.add_child(rig)
	var camera := Camera3D.new()
	camera.name = "IsometricCamera"
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 18.5
	camera.near = 0.1
	camera.far = 80.0
	rig.add_child(camera)
	camera.current = true
	return camera

# Existing callers run on the physics tick; an explicit delta also permits
# deterministic testing and future callers with a different update cadence.
static func follow(camera: Camera3D, player: Node3D, delta: float = -1.0) -> void:
	if not is_instance_valid(camera) or not is_instance_valid(player):
		return
	var target := player.global_position + TARGET_OFFSET
	var player_id := player.get_instance_id()
	var previous: Vector3 = camera.get_meta(LAST_TARGET, target)
	var snap := not camera.has_meta(TARGET_ID) or int(camera.get_meta(TARGET_ID, 0)) != player_id
	snap = snap or previous.distance_to(target) >= TELEPORT_DISTANCE
	var step := camera.get_physics_process_delta_time() if delta < 0.0 else delta
	# Spawns and teleports still snap; paused updates must not consume movement.
	if not snap and step <= 0.0:
		return
	var movement := target - previous
	var prior_movement: Vector3 = camera.get_meta(LAST_MOVEMENT, Vector3.ZERO)
	camera.set_meta(LAST_MOVEMENT, Vector3.ZERO if snap else movement)
	camera.set_meta(TARGET_ID, player_id)
	camera.set_meta(LAST_TARGET, target)
	var focus := target
	if not snap:
		focus = camera.global_position - VIEW_OFFSET
		# Sample a sustained trajectory in bounded steps so irregular ticks
		# do not skip across the soft dead-zone transitions.
		var substeps := 1
		if movement.dot(prior_movement) > 0.00000001:
			substeps = clampi(ceili(step / MAX_INTEGRATION_STEP), 1, MAX_INTEGRATION_STEPS)
		var segment := movement / float(substeps)
		for i in range(substeps):
			var sample := target if i == substeps - 1 else previous + segment * float(i + 1)
			focus = _advance_focus(focus, sample, segment, prior_movement, step / float(substeps))
		# Stop sub-centimeter drift only when the tracked target is stationary.
		if previous == target and focus.distance_to(target) <= REST_EPSILON:
			focus = target
	camera.global_position = focus + VIEW_OFFSET
	camera.look_at(focus, Vector3.UP)
	if snap:
		camera.reset_physics_interpolation()

static func _advance_focus(current: Vector3, target: Vector3, movement: Vector3, prior_movement: Vector3, step: float) -> Vector3:
	var decay := log(2.0) * step / FOLLOW_HALF_LIFE
	var weight := 1.0 - exp(-decay)
	# Keep height corrections independent from the horizontal follow.
	var error := target - current
	var planar_error := Vector3(error.x, 0.0, error.z)
	var height_error := error.y
	if movement != Vector3.ZERO:
		planar_error *= smoothstep(MOVING_DEAD_ZONE, MOVING_DEAD_ZONE * 2.0, planar_error.length())
		height_error *= smoothstep(HEIGHT_DEAD_ZONE, HEIGHT_DEAD_ZONE * 2.0, absf(height_error))
	var planar_step := planar_error * weight
	var height_step := height_error * weight
	# Do not pan against new movement on either independent axis.
	var planar_movement := Vector3(movement.x, 0.0, movement.z)
	# Integrate a linearly moving target over the tick, rather than
	# treating each sampled position as an instantaneous step.
	# First movement samples and small dead-zone corrections retain the
	# existing response; only sustained movement uses the correction.
	if decay > 0.0001:
		var correction := 1.0 - weight / decay
		var prior_planar := Vector3(prior_movement.x, 0.0, prior_movement.z)
		if planar_movement.dot(prior_planar) > 0.00000001 and Vector3(error.x, 0.0, error.z).length() >= MOVING_DEAD_ZONE * 2.0:
			planar_step -= planar_movement * correction
		if movement.y * prior_movement.y > 0.00000001 and absf(error.y) >= HEIGHT_DEAD_ZONE * 2.0:
			height_step -= movement.y * correction
	if planar_movement.length_squared() > 0.00000001:
		var direction := planar_movement.normalized()
		var opposing := planar_step.dot(direction)
		if opposing < 0.0:
			planar_step -= direction * opposing
	if absf(movement.y) > 0.0001 and height_step * movement.y < 0.0:
		height_step = 0.0
	var focus := current + planar_step + Vector3.UP * height_step
	return target + (focus - target).limit_length(MAX_LAG)
