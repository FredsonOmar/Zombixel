extends SceneTree
const Preview = preload("res://assets/3d/mapas/colecao_vila_preview.gd")

func _initialize() -> void:
	call_deferred("_run")

func ray(space: PhysicsDirectSpaceState3D, point: Vector3, axis: Vector3, excluded: Array[RID]) -> Dictionary:
	var q := PhysicsRayQueryParameters3D.create(point+axis*.20,point-axis*.20,1,excluded)
	return space.intersect_ray(q)

func _run() -> void:
	var checks := 0
	var failures := 0
	for optimized in [false,true]:
		var preview := Preview.new()
		root.add_child(preview)
		if not preview.build(optimized) or preview.moving_colliders.size() != 3:
			quit(1)
			return
		var space := preview.get_world_3d().direct_space_state
		var closed: Dictionary = {}
		for fraction in [0.0,0.5,1.0,0.5,0.0]:
			preview.set_preview_fraction(fraction)
			await physics_frame
			await physics_frame
			for entry in preview.moving_colliders:
				var body: AnimatableBody3D = entry["body"]
				var pivot: Node3D = entry["pivot"]
				var panel := body.get_child(0) as CollisionShape3D
				var center := panel.global_position
				var axis := (pivot.global_basis * (entry["axis"] as Vector3)).normalized()
				var excluded: Array[RID] = []
				for static_body in preview.colliders:
					excluded.append(static_body.get_rid())
				for other in preview.moving_colliders:
					if other["body"] != body:
						excluded.append(other["body"].get_rid())
				var hit := ray(space,center,axis,excluded)
				var ok: bool = hit.get("collider") == body
				checks += 1
				if not ok:
					failures += 1
				if fraction == 0.0 and not closed.has(entry["id"]):
					closed[entry["id"]] = {"center":center,"axis":axis}
				elif fraction == 1.0:
					var old: Dictionary = closed[entry["id"]]
					var old_hit := ray(space,old["center"],old["axis"],excluded)
					var clear := old_hit.is_empty()
					checks += 1
					if not clear:
						failures += 1
					print(entry["id"]," OLD_POSITION_CLEAR=",clear)
				elif fraction == 0.0:
					checks += 1
					if center.distance_to(closed[entry["id"]]["center"]) > .0001:
						failures += 1
				print("OPTIMIZED=",optimized," PROP=",entry["id"]," FRACTION=",fraction," HIT=",ok)
		preview.queue_free()
		await process_frame
		await physics_frame
	print("DYNAMIC_COLLISION_CHECKS=",checks," FAILURES=",failures)
	print("DYNAMIC_COLLISION_VALIDATION=", "PASS" if failures == 0 and checks == 42 else "FAIL")
	quit(0 if failures == 0 and checks == 42 else 1)
