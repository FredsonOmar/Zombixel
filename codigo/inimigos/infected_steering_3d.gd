extends RefCounted
## Local wall following for the campaign's existing physical movement.
## The caller owns the perceived destination; steering never changes it.
const PROBE := 0.8
const CLEARANCE := 0.26
const SAMPLE_TIME := 0.8
var side: float = 0.0
var heading := Vector3.ZERO
var goal := Vector3.ZERO
var sample_position := Vector3.ZERO
var sample_time := 0.0
var tracking := false
var body_recovery := false

func reset() -> void:
	side = 0.0
	heading = Vector3.ZERO
	tracking = false
	sample_time = 0.0
	body_recovery = false

func _clear(actor: CharacterBody3D, direction: Vector3, distance: float) -> bool:
	var start := actor.global_position + Vector3(0, 0.4, 0)
	var lateral := direction.cross(Vector3.UP) * CLEARANCE
	var query := PhysicsRayQueryParameters3D.create(start, start + direction * distance, 1)
	query.hit_from_inside = true
	var space := actor.get_world_3d().direct_space_state
	for shift: Vector3 in [Vector3.ZERO, lateral, -lateral]:
		query.from = start + shift
		query.to = query.from + direction * distance
		if not space.intersect_ray(query).is_empty():
			return false
	return true

func _local_clear(actor: CharacterBody3D, direction: Vector3, distance: float) -> bool:
	if not _clear(actor, direction, distance):
		return false
	# Only add a body sweep after measured blockage, e.g. another infected
	# or a low obstacle that the existing step solver could not traverse.
	if body_recovery:
		var raised := actor.global_transform.translated(Vector3.UP * 0.03)
		return not actor.test_move(raised, direction * distance)
	return true

func direction(actor: CharacterBody3D, destination: Vector3, delta: float, preferred_side: float = 0.0) -> Vector3:
	var offset := destination - actor.global_position
	offset.y = 0.0
	var distance := offset.length()
	if distance < 0.35:
		reset()
		return Vector3.ZERO
	var direct := offset / distance
	if not tracking or Vector2(goal.x - destination.x, goal.z - destination.z).length() > 0.75:
		reset()
		tracking = true
		goal = destination
		sample_position = actor.global_position
	sample_time += delta
	if sample_time >= SAMPLE_TIME:
		var travel := actor.global_position - sample_position
		if Vector2(travel.x, travel.z).length() < 0.12:
			side = -side if side != 0.0 else 1.0
			heading = direct
			body_recovery = true
		sample_position = actor.global_position
		sample_time = 0.0
	var probe := minf(PROBE, distance)
	if side == 0.0 and _local_clear(actor, direct, probe):
		return direct
	if side != 0.0 and _local_clear(actor, direct, minf(distance, 4.0)) and _clear(actor, direct, distance):
		side = 0.0
		heading = Vector3.ZERO
		body_recovery = false
		return direct
	if side == 0.0:
		# Recheck the recent side before changing walls. Never prefer a retreat.
		if preferred_side != 0.0:
			for angle: float in [45.0, 60.0, 90.0]:
				var turn := direct.rotated(Vector3.UP, deg_to_rad(angle) * preferred_side)
				if _local_clear(actor, turn, PROBE):
					side = preferred_side
					heading = turn
					return heading
		# Select a side once, preferring the smallest available turn.
		for angle: float in [45.0, 60.0, 90.0, 120.0, 150.0]:
			for sign_value: float in [1.0, -1.0]:
				if sign_value == preferred_side and angle <= 90.0:
					continue
				var candidate := direct.rotated(Vector3.UP, deg_to_rad(angle) * sign_value)
				if _local_clear(actor, candidate, PROBE):
					side = sign_value
					heading = candidate
					return heading
		return Vector3.ZERO
	# Keep the same wall on the same side. At corners, turn toward it only
	# when there is clearance for the capsule, instead of aiming at the goal
	# again every frame and bouncing against the same face.
	for angle: float in [-60.0, -45.0, -30.0, -15.0, 0.0, 15.0, 30.0, 45.0, 60.0, 90.0, 120.0, 150.0, 180.0]:
		var candidate := heading.rotated(Vector3.UP, deg_to_rad(angle) * side)
		if _local_clear(actor, candidate, PROBE):
			heading = candidate
			return heading
	return Vector3.ZERO
