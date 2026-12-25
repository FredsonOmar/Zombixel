extends RefCounted
## Local coordination, scoped to the actor's physics world. No global target sharing.
const ALERT_RADIUS := 4.5
const ALERT_COOLDOWN := 5.0
const SEPARATION_RADIUS := 1.25
const SAMPLE_INTERVAL := 0.2
const MAX_NEIGHBORS := 24

var announced := false
var alert_cooldown := 0.0
var sample_remaining := 0.0
var lateral_bias := 0.0
var sphere := SphereShape3D.new()

func tick(delta: float) -> void:
	alert_cooldown = maxf(0.0, alert_cooldown - delta)
	sample_remaining = maxf(0.0, sample_remaining - delta)

func neighbors(actor: CharacterBody3D, radius: float) -> Array[CharacterBody3D]:
	sphere.radius = radius
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = sphere
	query.transform = Transform3D(Basis.IDENTITY, actor.global_position + Vector3(0, 0.4, 0))
	query.collision_mask = 4
	query.exclude = [actor.get_rid()]
	var result: Array[CharacterBody3D] = []
	for hit: Dictionary in actor.get_world_3d().direct_space_state.intersect_shape(query, MAX_NEIGHBORS):
		var other = hit.collider
		if is_instance_valid(other) and other is CharacterBody3D and other.has_method("receive_horde_alert") and not other.is_player and other.active and not other.is_queued_for_deletion() and not result.has(other):
			result.append(other)
	return result

func observe(actor: CharacterBody3D, confirmed: bool) -> void:
	if not confirmed:
		announced = false
		return
	if announced:
		return
	announced = true
	if alert_cooldown > 0.0:
		return
	alert_cooldown = ALERT_COOLDOWN
	for other: CharacterBody3D in neighbors(actor, ALERT_RADIUS):
		other.receive_horde_alert(actor.global_position)

func can_receive(actor: CharacterBody3D, origin: Vector3) -> bool:
	if not origin.is_finite() or actor.global_position.distance_to(origin) > ALERT_RADIUS:
		return false
	var height := Vector3(0, 0.4, 0)
	var ray := PhysicsRayQueryParameters3D.create(actor.global_position + height, origin + height, 1)
	ray.hit_from_inside = true
	return actor.get_world_3d().direct_space_state.intersect_ray(ray).is_empty()

func adjust(actor: CharacterBody3D, desired: Vector3, steering) -> Vector3:
	# Keep the persistent wall detour and the attack direction independent of the crowd.
	if desired.length_squared() < 0.01 or steering.side != 0.0:
		lateral_bias = 0.0
		sample_remaining = 0.0
		return desired
	var lateral := desired.cross(Vector3.UP).normalized()
	if sample_remaining <= 0.0:
		sample_remaining = SAMPLE_INTERVAL
		lateral_bias = 0.0
		for other: CharacterBody3D in neighbors(actor, SEPARATION_RADIUS):
			var offset := other.global_position - actor.global_position
			if absf(offset.y) > 0.8:
				continue
			offset.y = 0.0
			var distance := offset.length()
			if distance < 0.01 or distance >= SEPARATION_RADIUS:
				continue
			var toward := offset / distance
			# Actors behind us can follow; those in front or beside us need space.
			if toward.dot(desired) < -0.25:
				continue
			var side := -toward.dot(lateral)
			if absf(side) < 0.15:
				side = 1.0 if actor.get_instance_id() < other.get_instance_id() else -1.0
			lateral_bias += signf(side) * (1.0 - distance / SEPARATION_RADIUS)
		lateral_bias = clampf(lateral_bias * 1.8, -1.2, 1.2)
	if absf(lateral_bias) < 0.05:
		return desired
	var candidate := (desired + lateral * lateral_bias).normalized()
	# A narrow doorway takes precedence over lateral separation.
	return candidate if steering._clear(actor, candidate, 0.8) else desired
