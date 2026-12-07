extends SceneTree
## Accepted residential plan: real construction and native collision queries.
var passed: Array[String] = []
var failed: Array[String] = []
func _initialize() -> void:
	call_deferred("run")
func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)
func finish() -> void:
	print("RESULT " + JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
func ray(space: PhysicsDirectSpaceState3D, a: Vector3, b: Vector3) -> Dictionary:
	return space.intersect_ray(PhysicsRayQueryParameters3D.create(a, b, 1))
func point(x: float, y: float, depth: float) -> Vector3:
	return Vector3(x + 2.0, y, depth - 9.0)
func walk(body: CharacterBody3D, target: Vector3, frames: int = 300) -> bool:
	for tick in range(frames):
		var delta_xz: Vector3 = target - body.position
		delta_xz.y = 0.0
		if delta_xz.length() < 0.10:
			return true
		body.velocity = delta_xz.normalized() * 2.2 + Vector3.DOWN * 1.5
		body.move_and_slide()
		await physics_frame
	return false
func run() -> void:
	create_timer(100.0).timeout.connect(func(): push_error("RESIDENTIAL INTERIOR TEST TIMEOUT"); quit(1))
	var holder := Node3D.new()
	root.add_child(holder)
	var factory: GDScript = load("res://codigo/mundo/residencial/residential_house_detail.gd")
	var materials: Dictionary = load("res://codigo/mundo/residencial/residential_materials.gd").create()
	var house: Node3D = factory.build(holder, materials)
	var interior: Node3D = house.get_node_or_null("Interior")
	check(interior != null, "default residential house builds the approved interior")
	if interior == null:
		holder.free()
		finish()
		return
	await physics_frame
	await physics_frame
	var space: PhysicsDirectSpaceState3D = root.world_3d.direct_space_state
	check(interior.get_node_or_null("GroundFloor") != null and interior.get_node_or_null("UpperFloor") != null and interior.get_node_or_null("Stairs") != null, "ground floor upper floor and connected U stair are authored")
	check(interior.get_node_or_null("Ceilings/UpperCeiling") != null and interior.get_node_or_null("Ceilings/GarageCeiling") != null and interior.get_node_or_null("Garage/Envelope") != null, "occupied rooms and workshop include actual ceilings and internal wall finish")
	check(house.get_node_or_null("Furniture/GroundFloor/Kitchen") != null and house.get_node_or_null("Furniture/GroundFloor/LivingRoom") != null and house.get_node_or_null("Furniture/Garage/Workbench") != null, "kitchen living room and relocated workshop bench are populated")
	check(house.get_node_or_null("Furniture/UpperFloor/BedroomMain") != null and house.get_node_or_null("Furniture/UpperFloor/Bedroom2") != null and house.get_node_or_null("Furniture/UpperFloor/Bedroom3") != null, "all three approved bedrooms have actual furniture")
	check(ray(space, point(7.5, 1.3, 10.7), point(7.5, 1.3, 11.4)).is_empty(), "direct corridor workshop doorway is physically open")
	check(not ray(space, point(8.2, 1.3, 10.7), point(8.2, 1.3, 11.4)).is_empty(), "shared wall remains solid beside new workshop doorway")
	check(ray(space, point(1.3, 1.2, 4.0), point(1.3, 1.2, 4.7)).is_empty(), "living to kitchen opening is clear")
	check(not ray(space, point(3.6, 1.2, 4.0), point(3.6, 1.2, 4.7)).is_empty(), "partition beside kitchen opening is solid")
	check(ray(space, point(7.8, 1.3, 6.65), point(8.3, 1.3, 6.65)).is_empty(), "ground bathroom doorway is clear")
	check(ray(space, point(7.8, 4.3, 6.65), point(8.3, 4.3, 6.65)).is_empty(), "upper bathroom doorway is clear")
	check(ray(space, point(7.8, 1.3, 8.45), point(8.3, 1.3, 8.45)).is_empty(), "laundry access is clear")
	check(ray(space, point(4.2, 4.2, 2.85), point(4.6, 4.2, 2.85)).is_empty(), "bedroom two doorway is clear")
	check(ray(space, point(5.9, 4.2, 2.85), point(6.3, 4.2, 2.85)).is_empty(), "bedroom three doorway is clear")
	check(ray(space, point(4.2, 4.2, 5.05), point(4.6, 4.2, 5.05)).is_empty(), "main bedroom doorway is clear")
	var sampled_floors: bool = true
	for at: Vector3 in [point(2.8, 0, 4.9), point(7.5, 0, 8.9), point(9.2, 0, 8.4), point(6.9, 0, 14.0)]:
		sampled_floors = sampled_floors and not ray(space, at + Vector3.UP * 0.8, at - Vector3.UP).is_empty()
	check(sampled_floors, "native floor support exists in circulation laundry and workshop")
	var stair_open: bool = true
	for x: float in [4.98, 6.4]:
		for depth: float in [6.0, 7.5, 9.0]:
			var hit: Dictionary = ray(space, point(x, 3.65, depth), point(x, 2.98, depth))
			if not hit.is_empty() and house.get_node("Shell/UpperFloorSlab").is_ancestor_of(hit.collider):
				stair_open = false
	check(stair_open, "stair aperture cuts the real upper slab rather than hiding its visual")
	# At handrail height, protect the exposed ends without blocking the upper exit.
	var guard_y: float = 3.22 + 0.95
	check(not ray(space, point(4.98, guard_y, 5.30), point(4.98, guard_y, 5.75)).is_empty(), "upper approach cannot fall into the descending flight opening")
	check(not ray(space, point(6.40, guard_y, 10.65), point(6.40, guard_y, 10.20)).is_empty(), "rear stairwell edge has a physical upper-floor guard")
	check(ray(space, point(6.40, guard_y, 5.30), point(6.40, guard_y, 5.75)).is_empty(), "upper stair exit retains its unobstructed opening")
	var actor := CharacterBody3D.new()
	actor.floor_snap_length = 0.35
	actor.floor_constant_speed = true
	actor.collision_layer = 2
	actor.collision_mask = 1
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.23
	capsule.height = 1.8
	shape.shape = capsule
	actor.add_child(shape)
	holder.add_child(actor)
	actor.position = point(4.98, 1.22, 5.25)
	await physics_frame
	var stair_ascended: bool = await walk(actor, point(4.98, 0, 9.65), 230)
	stair_ascended = stair_ascended and await walk(actor, point(6.4, 0, 9.65), 120)
	stair_ascended = stair_ascended and await walk(actor, point(6.4, 0, 5.30), 230)
	check(stair_ascended and actor.position.y > 4.0 and actor.position.y < 4.25, "real capsule walks both stair flights and landing to upper floor without teleport")
	var descended: bool = await walk(actor, point(6.4, 0, 9.65), 230)
	descended = descended and await walk(actor, point(4.98, 0, 9.65), 120)
	descended = descended and await walk(actor, point(4.98, 0, 5.25), 230)
	check(descended and actor.position.y < 1.4 and actor.position.y > 1.1, "same capsule descends and returns to ground floor")
	actor.position = point(7.5, 1.23, 10.5)
	actor.velocity = Vector3.ZERO
	await physics_frame
	var entered_workshop: bool = await walk(actor, point(7.5, 0, 12.4), 150)
	check(entered_workshop and actor.position.z > 3.25, "native capsule passes from house corridor into workshop with bench out of the route")
	actor.free()
	check(ProjectSettings.get_setting("application/run/main_scene") == "res://cenas/principal/expedition_campaign.tscn", "interior does not replace campaign entry or player controller")
	var hoop: Node3D = house.get_node("GarageBasketballHoop")
	check(hoop.position == Vector3(2.6, -0.21, -0.075) and hoop.get_child_count() == 5, "approved exterior hoop placement and assembly retained")
	var rebuilt: Node3D = factory.build(holder, materials)
	check(rebuilt.get_node_or_null("Interior") != null and rebuilt.get_node_or_null("Furniture") != null, "fresh reconstruction includes complete interior again")
	holder.free()
	await process_frame
	finish()
