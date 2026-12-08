extends AnimatableBody3D
## Authored swing door. Default open pose preserves the accepted room layout.
const WIDTH := 0.85
const HEIGHT := 2.04
const THICKNESS := 0.035
const SPEED := 2.4
const ACTOR_MASK := 2 | 4
var closed_angle: float
var open_angle: float
var target_fraction: float = 1.0
var locked: bool = false
var motion_speed: float = SPEED
var lever: Node3D
var lever_time: float = 0.0
var obstructed: bool = false
var safety_shape := BoxShape3D.new()

func configure(closed: float, opened: float) -> void:
	closed_angle = closed
	open_angle = opened
	rotation.y = opened
	sync_to_physics = false
	safety_shape.size = Vector3(WIDTH + 0.02, HEIGHT, THICKNESS + 0.02)
	set_physics_process(false)

func openness() -> float:
	return clampf(inverse_lerp(closed_angle, open_angle, rotation.y), 0.0, 1.0)

func set_locked(value: bool) -> bool:
	# A lock can engage only when the leaf is completely closed and stationary.
	if value and (openness() > 0.001 or target_fraction > 0.0):
		return false
	locked = value
	return true

func request_fraction(value: float, speed: float = SPEED) -> bool:
	if not is_finite(value) or not is_finite(speed):
		return false
	var fraction: float = clampf(value, 0.0, 1.0)
	# Pulling the handle of a locked door still gives feedback, without moving it.
	lever_time = 0.24
	set_physics_process(true)
	if locked and fraction > 0.0:
		return false
	target_fraction = fraction
	motion_speed = clampf(speed, 0.6, 3.0)
	return true

func request_open(value: bool) -> bool:
	return request_fraction(1.0 if value else 0.0)

func toggle() -> bool:
	return request_open(target_fraction < 0.99)

func toggle_ajar() -> bool:
	return request_fraction(0.0 if is_equal_approx(target_fraction, 0.5) else 0.5, 1.2)

func _physics_process(delta: float) -> void:
	lever_time = maxf(0.0, lever_time - delta)
	if is_instance_valid(lever):
		lever.rotation.z = 0.38 * sin(PI * lever_time / 0.24)
	var goal: float = lerpf(closed_angle, open_angle, target_fraction)
	# Avoid wraparound for the left-hinged leaves.
	var step: float = move_toward(rotation.y, goal, motion_speed * delta)
	var travel: float = absf(step - rotation.y)
	if travel < 0.0001:
		obstructed = false
		set_physics_process(lever_time > 0.0)
		return
	# Inflate the current leaf by its maximum tip displacement for the next
	# angular increment. This conservatively covers the swept volume.
	var padding: float = WIDTH * travel + 0.015
	safety_shape.size = Vector3(WIDTH + padding * 2.0, HEIGHT + 0.02, THICKNESS + padding * 2.0)
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = safety_shape
	query.transform = global_transform * Transform3D(Basis.IDENTITY, Vector3(WIDTH * 0.5, 1.05, 0))
	query.collision_mask = ACTOR_MASK
	query.exclude = [get_rid()]
	obstructed = not get_world_3d().direct_space_state.intersect_shape(query, 1).is_empty()
	if obstructed:
		return
	rotation.y = step
	if is_equal_approx(step, goal):
		set_physics_process(lever_time > 0.0)
