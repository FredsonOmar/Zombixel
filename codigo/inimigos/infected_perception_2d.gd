extends RefCounted
## Shared 2D obstacle visibility. Only the world collision layer blocks sight.
static func has_clear_path(actor: CharacterBody2D, target: CharacterBody2D) -> bool:
	if not is_instance_valid(target) or not target.is_inside_tree() or target.is_queued_for_deletion():
		return false
	if actor.global_position.is_equal_approx(target.global_position):
		return true
	var ray := PhysicsRayQueryParameters2D.create(actor.global_position, target.global_position, 1, [actor.get_rid(), target.get_rid()])
	ray.hit_from_inside = true
	return actor.get_world_2d().direct_space_state.intersect_ray(ray).is_empty()
