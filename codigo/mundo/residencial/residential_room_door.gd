extends AnimatableBody3D
## Authored swing door. Default open pose preserves the accepted room layout.
const WIDTH := 0.85
const HEIGHT := 2.04
const THICKNESS := 0.035
const SPEED := 2.4
const ACTOR_MASK := 2 | 4
var closed_angle: float
var open_angle: float
var target_open: bool = true
var obstructed: bool = false
var safety_shape := BoxShape3D.new()

func configure(closed: float, opened: float) -> void:
	closed_angle = closed
	open_angle = opened
	rotation.y = opened
	sync_to_physics = false
	safety_shape.size = Vector3(WIDTH + 0.02, HEIGHT, THICKNESS + 0.02)
	set_physics_process(false)

func request_open(value: bool) -> void:
	target_open = value
	set_physics_process(true)

func toggle() -> void:
	request_open(not target_open)

func _physics_process(delta: float) -> void:
	var goal: float = open_angle if target_open else closed_angle
	# Avoid wraparound for the left-hinged leaves.
	var step: float = move_toward(rotation.y, goal, SPEED * delta)
	var travel: float = absf(step - rotation.y)
	if travel < 0.0001:
		obstructed = false
		set_physics_process(false)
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
		set_physics_process(false)
