extends RefCounted

const VIEW_OFFSET := Vector3(10.0, 16.0, 10.0)
const TARGET_OFFSET := Vector3(0.0, 0.0, -0.2)
const FOLLOW_HALF_LIFE := 0.10
const MAX_LAG := 1.6
const REST_EPSILON := 0.005
const MOVING_DEAD_ZONE := 0.04
const TELEPORT_DISTANCE := 5.0
const TARGET_ID := &"isometric_follow_target_id"
const LAST_TARGET := &"isometric_follow_last_target"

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
	camera.set_meta(TARGET_ID, player_id)
	camera.set_meta(LAST_TARGET, target)
	var focus := target
	if not snap:
		var step := camera.get_physics_process_delta_time() if delta < 0.0 else delta
		var weight := 1.0 - exp(-log(2.0) * step / FOLLOW_HALF_LIFE)
		var current := camera.global_position - VIEW_OFFSET
		# Ignore tiny moving-target corrections without introducing a jump
		# at the edge of the dead zone. At rest, converge to the exact target.
		var error := target - current
		if previous != target:
			error *= smoothstep(MOVING_DEAD_ZONE, MOVING_DEAD_ZONE * 2.0, error.length())
		focus = current + error * weight
		# During a reversal, let the actor catch up instead of panning
		# against its new motion. Keep smoothing perpendicular to that motion.
		var movement := target - previous
		if movement.length_squared() > 0.00000001:
			var direction := movement.normalized()
			var opposing := (focus - current).dot(direction)
			if opposing < 0.0:
				focus -= direction * opposing
		focus = target + (focus - target).limit_length(MAX_LAG)
		# Stop sub-centimeter drift only when the tracked target is stationary.
		if previous == target and focus.distance_to(target) <= REST_EPSILON:
			focus = target
	camera.global_position = focus + VIEW_OFFSET
	camera.look_at(focus, Vector3.UP)
	if snap:
		camera.reset_physics_interpolation()
