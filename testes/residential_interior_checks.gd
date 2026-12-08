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
	# Finish geometry must remain decorative and respect existing collision apertures.
	var switches: Array[Node] = interior.find_children("LightSwitch*", "Node3D", true, false)
	var outlets: Array[Node] = interior.find_children("WallOutlet*", "Node3D", true, false)
	check(switches.size() == 10 and outlets.size() == 7, "authored switches and outlets are distributed across floors")
	for fixture in switches + outlets:
		var normal: Vector3 = fixture.global_basis.z
		var center: Vector3 = fixture.global_position
		check(not ray(space, center + normal * 0.04, center - normal * 0.16).is_empty(), "electrical fitting is backed by a solid wall: %s" % fixture.get_path())
		check(fixture.find_children("*", "CollisionShape3D", true, false).is_empty(), "electrical fitting does not obstruct navigation: %s" % fixture.get_path())
	var threshold_count: int = interior.find_children("FinishThreshold*", "MeshInstance3D", true, false).size()
	check(threshold_count == 10, "all ten partition openings receive flush finish strips")
	check(interior.find_children("DoorCasing*", "MeshInstance3D", true, false).size() == 66, "eleven framed openings have two-sided casing")
	for floor_name: String in ["GroundFloor", "UpperFloor", "Garage"]:
		var envelope: Node = interior.get_node(floor_name + "/Envelope")
		check(not envelope.find_children("SkirtingCap*", "MeshInstance3D", true, false).is_empty(), "perimeter walls have profiled skirting: " + floor_name)
	var upper_finishes: Array[Node] = interior.get_node("UpperFloor").find_children("FloorFinish*", "Node3D", false, false)
	var bathroom_count: int = 0
	var no_stair_overlap: bool = true
	var floor_shades: Dictionary = {}
	for finish_group in upper_finishes:
		if finish_group.get_meta("tiles", false):
			bathroom_count += 1
			check(finish_group.get_meta("area") == Rect2(8.06, 4.36, 2.68, 3.0), "upper bathroom uses dedicated ceramic floor finish")
		for board in finish_group.get_children():
			var rect := Rect2(Vector2(board.position.x-2.0,board.position.z+9.0)-Vector2(board.mesh.size.x,board.mesh.size.z)*0.5,Vector2(board.mesh.size.x,board.mesh.size.z))
			no_stair_overlap = no_stair_overlap and not rect.intersects(Rect2(4.35,5.55,2.70,4.85))
			floor_shades[board.mesh.material.albedo_color] = true
			no_stair_overlap = no_stair_overlap and board.get_child_count() == 0
	check(bathroom_count == 1 and no_stair_overlap, "decorative floor remains outside stair opening with no collision")
	check(floor_shades.size() >= 6, "upper floors have restrained deterministic material variation")
	var textured_boards: bool = true
	for finish_group in upper_finishes:
		for board in finish_group.get_children():
			var finish_material: StandardMaterial3D = board.mesh.material
			textured_boards = textured_boards and finish_material.normal_enabled and finish_material.normal_texture != null and finish_material.roughness_texture != null
	check(textured_boards, "interior boards and tiles reuse the real scan normal and roughness maps")
	var decorative_only: bool = true
	for pattern: String in ["DoorCasing*", "FinishThreshold*", "SkirtingCap*"]:
		for detail in interior.find_children(pattern, "MeshInstance3D", true, false):
			decorative_only = decorative_only and detail.get_child_count() == 0
	check(decorative_only, "added casings thresholds and skirting caps do not create invisible collision")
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
	# Use the actual isometric actor capsule dimensions for the door network.
	capsule.radius = 0.24
	capsule.height = 0.80
	for route: Array in [
		["kitchen / living", 0.30, Vector2(1.45, 3.55), Vector2(1.45, 5.0)],
		["kitchen / dining", 0.30, Vector2(4.75, 2.15), Vector2(6.55, 2.15)],
		["dining / hall", 0.30, Vector2(6.85, 3.65), Vector2(6.85, 5.0)],
		["ground bathroom", 0.30, Vector2(7.5, 6.65), Vector2(9.3, 6.65)],
		["laundry", 0.30, Vector2(7.5, 8.45), Vector2(9.3, 8.45)],
		["bedroom two", 3.22, Vector2(5.2, 2.85), Vector2(3.0, 2.85)],
		["bedroom three", 3.22, Vector2(5.2, 2.85), Vector2(7.5, 2.85)],
		["main bedroom", 3.22, Vector2(5.0, 5.05), Vector2(3.2, 5.05)],
		["upper bathroom", 3.22, Vector2(7.5, 6.65), Vector2(9.3, 6.65)],
		["linen room", 3.22, Vector2(7.5, 10.25), Vector2(9.3, 10.25)],
	]:
		var a: Vector2 = route[2]
		var b: Vector2 = route[3]
		var floor_y: float = route[1]
		actor.position = point(a.x, floor_y + 0.42, a.y)
		actor.velocity = Vector3.ZERO
		await physics_frame
		var outbound: bool = await walk(actor, point(b.x, 0, b.y), 100)
		check(outbound and absf(actor.position.y - floor_y - 0.4) < 0.08, "%s: capsule enters room" % route[0])
		var inbound: bool = await walk(actor, point(a.x, 0, a.y), 100)
		check(inbound and absf(actor.position.y - floor_y - 0.4) < 0.08, "%s: capsule returns to origin" % route[0])
	# A short actor must not squeeze between the upper guard posts.
	var guard_depth: float = 5.65 + (10.43 - 5.65) * 4.5 / 9.0
	actor.position = point(7.50, 3.64, guard_depth)
	actor.velocity = Vector3.ZERO
	await physics_frame
	var crossed_guard: bool = await walk(actor, point(6.55, 0, guard_depth), 100)
	check(not crossed_guard and actor.position.x > point(7.08, 0, guard_depth).x and actor.position.y > 3.55, "short capsule is stopped by stairwell guard before falling")
	# Walk the entrance from ground level, not a horizontal cast above the steps.
	var exterior := StaticBody3D.new()
	var exterior_shape := CollisionShape3D.new()
	var exterior_box := BoxShape3D.new()
	exterior_box.size = Vector3(5.0, 0.20, 4.0)
	exterior_shape.shape = exterior_box
	exterior.add_child(exterior_shape)
	holder.add_child(exterior)
	exterior.position = Vector3(5.0, -0.10, 4.0)
	await physics_frame
	actor.position = Vector3(5.0, 0.42, 3.9)
	actor.velocity = Vector3.ZERO
	await physics_frame
	var entered_house: bool = await walk(actor, Vector3(5.0, 0, 1.25), 180)
	check(entered_house and absf(actor.position.y - 0.70) < 0.08, "main entry ascends from exterior ground to house floor")
	var exited_house: bool = await walk(actor, Vector3(5.0, 0, 3.9), 180)
	check(entered_house and exited_house and absf(actor.position.y - 0.40) < 0.08, "main entry descends to exterior ground after entering")
	actor.position = point(7.5, 0.67, 12.4)
	actor.velocity = Vector3.ZERO
	await physics_frame
	var returned_house: bool = await walk(actor, point(7.5, 0, 10.5), 150)
	check(returned_house and absf(actor.position.y - 0.70) < 0.08, "workshop threshold ascends back to house floor")
	# The taller inspection capsule must use the same ramp and door geometry.
	capsule.radius = 0.23
	capsule.height = 1.80
	actor.position = Vector3(5.0, 0.92, 3.9)
	actor.velocity = Vector3.ZERO
	await physics_frame
	var tall_entered: bool = await walk(actor, Vector3(5.0, 0, 1.25), 180)
	check(tall_entered and absf(actor.position.y - 1.20) < 0.08, "tall capsule ascends the same entrance")
	var tall_exited: bool = await walk(actor, Vector3(5.0, 0, 3.9), 180)
	check(tall_entered and tall_exited and absf(actor.position.y - 0.90) < 0.08, "tall capsule returns to exterior after entering")
	var continuous_support: bool = true
	for z: float in [3.12, 2.88, 2.60, 2.35]:
		var hit: Dictionary = ray(space, Vector3(5.0, 0.8, z), Vector3(5.0, -0.1, z))
		var expected: float = (3.19 - z) / 0.87 * 0.30
		continuous_support = continuous_support and not hit.is_empty() and absf(hit.position.y - expected) < 0.025
	check(continuous_support, "ramp collider follows the continuous visible concrete incline")
	exterior.free()
	# All nine authored hinged leaves retain a collision that follows the pose.
	actor.position = Vector3(-20, 5, -20)
	var doors: Array[Node] = get_nodes_in_group("residential_swing_doors")
	check(doors.size() == 9, "eight room doors and workshop door are dynamic")
	var expected_hinges: Array[Vector3] = [
		point(5.6, 0.30, 1.7), point(8.0, 0.30, 6.2), point(8.0, 0.30, 8.0),
		point(4.4, 3.22, 2.4), point(6.1, 3.22, 2.4), point(4.4, 3.22, 4.6),
		point(8.0, 3.22, 6.2), point(8.0, 3.22, 9.8), point(7.05, 0.30, 11.0),
	]
	for door in doors:
		var matches: bool = false
		for expected in expected_hinges:
			if door.global_position.distance_to(expected) < 0.001:
				matches = true
				expected_hinges.erase(expected)
				break
		check(matches, "hinge remains at unique authored doorway: %s" % door.get_path())
		var center: Vector3 = door.global_position + Basis(Vector3.UP, door.closed_angle) * Vector3(0.425, 1.05, 0)
		var normal: Vector3 = Basis(Vector3.UP, door.closed_angle) * Vector3.BACK
		door.request_open(false)
		for frame_index in range(50):
			await physics_frame
		var hit: Dictionary = ray(space, center - normal * 0.35, center + normal * 0.35)
		check(absf(door.rotation.y - door.closed_angle) < 0.01 and hit.get("collider") == door, "closed leaf blocks its doorway: %s" % door.get_path())
		door.request_open(true)
		for frame_index in range(50):
			await physics_frame
		check(absf(door.rotation.y - door.open_angle) < 0.01 and ray(space, center - normal * 0.35, center + normal * 0.35).is_empty(), "reopened leaf clears doorway: %s" % door.get_path())
	if not doors.is_empty():
		var door = doors[0]
		var pivot: Vector3 = door.global_position
		var mid: float = lerpf(door.open_angle, door.closed_angle, 0.5)
		actor.position = pivot + Basis(Vector3.UP, mid) * Vector3(0.62, 0.90, 0)
		await physics_frame
		door.request_open(false)
		for frame_index in range(60):
			await physics_frame
		check(door.obstructed and absf(door.rotation.y - door.closed_angle) > 0.1, "door pauses before striking an actor in its swing")
		actor.position = Vector3(-20, 5, -20)
		await physics_frame
		for frame_index in range(60):
			await physics_frame
		check(not door.obstructed and absf(door.rotation.y - door.closed_angle) < 0.01, "door completes closing after actor clears swing")
		door.request_open(true)
		for frame_index in range(60):
			await physics_frame
		check(absf(door.rotation.y - door.open_angle) < 0.01, "door returns to original open pose")
	# Partial opening, lock semantics and handle animation on every hinge direction.
	for door in doors:
		var label: String = str(door.get_path())
		check(not door.set_locked(true) and not door.locked, "open door rejects locking: " + label)
		check(door.toggle_ajar(), "partial opening command accepted: " + label)
		for frame_index in range(8):
			await physics_frame
		check(door.lever.rotation.z > 0.15 and door.openness() < 0.99 and door.openness() > 0.5, "lever moves during slow swing: " + label)
		for frame_index in range(50):
			await physics_frame
		check(absf(door.openness() - 0.5) < 0.002 and absf(door.lever.rotation.z) < 0.002, "door settles at 45 degrees and handle returns: " + label)
		var center: Vector3 = door.to_global(Vector3(0.425, 1.05, 0))
		var normal: Vector3 = door.global_basis.z
		check(ray(space, center - normal * 0.15, center + normal * 0.15).get("collider") == door, "partial leaf has physical collision: " + label)
		door.request_open(false)
		for frame_index in range(50):
			await physics_frame
		check(door.set_locked(true) and door.locked, "closed door accepts lock: " + label)
		check(not door.request_open(true) and not door.toggle_ajar(), "locked door rejects open and ajar commands: " + label)
		for frame_index in range(40):
			await physics_frame
		check(door.openness() < 0.002 and door.target_fraction == 0.0, "locked door remains physically closed: " + label)
		door.set_locked(false)
		door.request_fraction(1.0, 1.2)
		for frame_index in range(12):
			await physics_frame
		check(door.openness() > 0.10 and door.openness() < 0.20, "slow opening uses requested angular speed: " + label)
		door.request_fraction(1.0, 2.4)
		for frame_index in range(60):
			await physics_frame
		check(door.openness() > 0.998 and not door.locked, "unlocked door returns to open pose: " + label)
	actor.position = Vector3(-20,5,-20)
	var windows: Array[Node] = house.get_node("WindowAssemblies").get_children()
	check(windows.size() == 18, "all eighteen original facade apertures have operable sashes")
	var floors: Dictionary = {"GroundFloor":0,"UpperFloor":0}
	for window in windows:
		floors[window.floor_name] += 1
		var center: Vector3 = window.to_global(Vector3(window.width*0.25,-window.height*0.25,0))
		var normal: Vector3 = window.global_basis.z
		check(ray(space,center-normal*0.23,center+normal*0.23).get("collider") == window.sash, "closed pane blocks lower aperture: "+str(window.get_path()))
		window.toggle()
		window.toggle_curtain()
	for i in range(65):
		await physics_frame
	check(floors["GroundFloor"] == 9 and floors["UpperFloor"] == 9, "windows classified by their actual floor")
	for window in windows:
		var center: Vector3 = window.to_global(Vector3(window.width*0.25,-window.height*0.25,0))
		var normal: Vector3 = window.global_basis.z
		check(absf(window.sash.rotation.x+1.05)<0.01 and ray(space,center-normal*0.23,center+normal*0.23).is_empty(), "open sash clears lower aperture: "+str(window.get_path()))
		check(window.curtain_fraction > 0.99 and window.curtain_panels[0].scale.x > 0.99, "curtain deploys: "+str(window.get_path()))
		window.toggle()
		window.toggle_curtain()
	for i in range(65):
		await physics_frame
	for window in windows:
		window.set_broken(true)
	await physics_frame
	await physics_frame
	for window in windows:
		var center: Vector3 = window.to_global(Vector3(window.width*0.25,-window.height*0.25,0))
		var normal: Vector3 = window.global_basis.z
		check(window.broken and window.glass_shape.disabled and window.shards.visible and not window.pane.visible and ray(space,center-normal*0.23,center+normal*0.23).is_empty(), "broken pane removes only glass collision: "+str(window.get_path()))
		check(not ray(space,window.global_position-normal*0.20,window.global_position+normal*0.20).is_empty(), "sash mullion remains solid after glass breaks")
		window.set_wear(1.0)
		check(window.trim_material.albedo_color != window.original_trim and window.curtain_fraction < 0.01, "local weathering and retracted curtain: "+str(window.get_path()))
		window.set_wear(0.0)
		window.set_broken(false)
	await physics_frame
	await physics_frame
	for window in windows:
		var center: Vector3 = window.to_global(Vector3(window.width*0.25,-window.height*0.25,0))
		var normal: Vector3 = window.global_basis.z
		check(not window.glass_shape.disabled and window.pane.visible and ray(space,center-normal*0.23,center+normal*0.23).get("collider") == window.sash, "restored pane regains collision")
	if not windows.is_empty():
		var window = windows[0]
		var sample: Vector3 = window.to_global(Vector3(window.width*0.25,-window.height*0.25,0))
		actor.position = sample
		await physics_frame
		window.toggle()
		for i in range(12):
			await physics_frame
		check(window.obstructed and absf(window.sash.rotation.x)<0.01, "window motion pauses when actor occupies sash sweep")
		window.set_broken(true)
		await physics_frame
		await physics_frame
		check(not window.set_broken(false) and window.broken, "glass cannot be restored through an occupying actor")
		actor.position = Vector3(-20,5,-20)
		await physics_frame
		for i in range(65):
			await physics_frame
		check(not window.obstructed and absf(window.sash.rotation.x+1.05)<0.01, "window resumes after actor clears sweep")
		window.toggle()
		for i in range(65):
			await physics_frame
		check(window.set_broken(false), "restoration succeeds after actor leaves")
		await physics_frame
		await physics_frame
	actor.free()
	# Explicit opt-in: the default architectural model owns no runtime lights.
	check(house.find_children("*", "Light3D", true, false).is_empty(), "architecture stays light-free before inspection controller is installed")
	var lighting_script: GDScript = load("res://codigo/mundo/residencial/residential_room_lighting.gd")
	var lighting = lighting_script.install(house)
	check(lighting_script.install(house) == lighting, "room lighting installation is idempotent")
	check(lighting.switches.size() == 10 and house.find_children("RoomLight", "OmniLight3D", true, false).size() == 13, "ten circuits feed thirteen physical luminaires")
	for key: String in lighting.requested:
		check(not lighting.is_energized(key), "circuit starts off: " + key)
		check(lighting.toggle_circuit(key), "switch responds: " + key)
		var exclusive: bool = true
		for other: String in lighting.requested:
			for fixture: Dictionary in lighting.fixtures[other]:
				exclusive = exclusive and fixture.light.visible == (key == other) and fixture.surface.emission_enabled == (key == other)
				exclusive = exclusive and fixture.light.shadow_enabled and fixture.light.omni_range > 0.0
				exclusive = exclusive and fixture.holder.find_children("*", "CollisionShape3D", true, false).is_empty()
		check(exclusive, "only selected circuit lights and diffuser activate with shadows: " + key)
		check(lighting.switches[key].get_node("Rocker").rotation.x > 0.0, "rocker reflects requested power: " + key)
		lighting.set_power(false)
		check(not lighting.is_energized(key) and lighting.requested[key], "outage preserves requested switch state: " + key)
		var all_dark: bool = true
		for fixture: Dictionary in lighting.fixtures[key]:
			all_dark = all_dark and not fixture.light.visible and not fixture.surface.emission_enabled
		check(all_dark, "outage disables light and visible emission: " + key)
		lighting.set_power(true)
		check(lighting.is_energized(key), "restoration resumes requested circuit: " + key)
		lighting.toggle_circuit(key)
	check(not lighting.toggle_circuit("unknown"), "invalid circuit safely rejected")
	lighting.set_power(false)
	lighting.toggle_circuit("garage")
	check(not lighting.is_energized("garage") and lighting.requested["garage"], "switch may be changed during blackout")
	lighting.set_power(true)
	check(lighting.is_energized("garage"), "changed switch takes effect on power restoration")
	lighting.toggle_circuit("garage")
	lighting.toggle_circuit("bedroom_two")
	var upper_floor: Node3D = interior.get_node("UpperFloor")
	var bedroom_light: OmniLight3D = lighting.fixtures["bedroom_two"][0].light
	upper_floor.hide()
	check(lighting.is_energized("bedroom_two") and not bedroom_light.is_visible_in_tree(), "cutaway hides upper lights without mutating circuit state")
	upper_floor.show()
	check(bedroom_light.is_visible_in_tree(), "returning to upper floor restores requested visibility")
	lighting.toggle_circuit("bedroom_two")
	check(lighting.breaker_handles.size() == 10 and lighting.breaker_indicators.size() == 10, "distribution panel contains ten independent breakers")
	var panel: Node3D = interior.get_node("Garage/DistributionPanel")
	check(not ray(space, panel.global_position + Vector3.RIGHT * 0.05, panel.global_position - Vector3.RIGHT * 0.20).is_empty(), "distribution panel is mounted to a real wall")
	var technologies: Dictionary = {}
	for key: String in lighting.fixtures:
		for fixture: Dictionary in lighting.fixtures[key]:
			technologies[fixture.technology] = true
	check(technologies.size() == 3, "incandescent fluorescent and LED fixture families are present")
	lighting.set_process(false)
	lighting.toggle_circuit("garage")
	lighting.toggle_circuit("bath_ground")
	check(lighting.toggle_breaker("garage") and not lighting.is_energized("garage") and lighting.is_energized("bath_ground"), "breaker isolates only its own circuit")
	check(lighting.requested["garage"] and lighting.breaker_handles["garage"].rotation.x < 0.0, "open breaker preserves switch request and moves its handle")
	check(lighting.toggle_breaker("garage") and lighting.is_energized("garage"), "breaker reconnect restores requested light")
	for key: String in lighting.requested:
		lighting.set_fault(key, true)
		check(lighting.faults[key] and not lighting.breaker_closed[key] and not lighting.is_energized(key), "fault trips local breaker: " + key)
		check(not lighting.toggle_breaker(key), "active fault rejects unsafe reset: " + key)
		lighting.set_fault(key, false)
		check(not lighting.breaker_closed[key] and not lighting.is_energized(key), "repair leaves breaker isolated until reset: " + key)
		check(lighting.toggle_breaker(key) and lighting.supply_available(key), "manual reset restores supply: " + key)
	check(lighting.is_energized("garage") and lighting.is_energized("bath_ground"), "requested circuits recover independently")
	var fluorescent: Dictionary = lighting.fixtures["garage"][0]
	lighting.set_unstable("garage",true)
	var before: float = fluorescent.light.light_energy
	lighting.advance_power(0.53)
	var after: float = fluorescent.light.light_energy
	check(absf(before-after) > 0.001 and after >= fluorescent.energy*0.60-0.001 and after <= fluorescent.energy*0.96+0.001, "damaged lamp varies within bounded intensity")
	check(is_equal_approx(lighting.fixtures["bath_ground"][0].light.light_energy, lighting.fixtures["bath_ground"][0].energy), "instability does not spread to healthy circuit")
	lighting.set_unstable("garage",false)
	check(is_equal_approx(fluorescent.light.light_energy,fluorescent.energy), "repair restores nominal light energy")
	check(lighting.emergency.size() == 3 and house.find_children("EmergencyLight","OmniLight3D",true,false).size() == 3, "three battery emergency luminaires installed")
	lighting.set_fault("garage",true)
	for unit: Dictionary in lighting.emergency:
		check(unit.light.visible == (unit.circuit == "garage") and unit.surface.emission_enabled == unit.light.visible, "local outage activates only its emergency unit: " + unit.circuit)
	lighting.set_fault("garage",false)
	lighting.toggle_breaker("garage")
	lighting.set_power(false)
	for unit: Dictionary in lighting.emergency:
		check(unit.light.visible and unit.charge > 0.0, "global blackout activates charged emergency unit: " + unit.circuit)
	lighting.advance_power(121.0)
	for unit: Dictionary in lighting.emergency:
		check(not unit.light.visible and unit.charge == 0.0, "emergency battery exhausts after demo duration: " + unit.circuit)
	lighting.set_power(true)
	lighting.advance_power(60.0)
	for unit: Dictionary in lighting.emergency:
		check(not unit.light.visible and is_equal_approx(unit.charge,15.0), "battery recharges under mains without emitting: " + unit.circuit)
	lighting.set_power(false)
	lighting.advance_power(10.0)
	for unit: Dictionary in lighting.emergency:
		check(unit.light.visible and is_equal_approx(unit.charge,5.0), "partial charge provides proportional emergency runtime: " + unit.circuit)
	lighting.set_power(true)
	lighting.toggle_circuit("garage")
	lighting.toggle_circuit("bath_ground")
	var weather_script: GDScript = load("res://codigo/mundo/residencial/residential_room_weathering.gd")
	var before_collisions: int = house.find_children("*","CollisionShape3D",true,false).size()
	var weather = weather_script.install(house)
	check(weather_script.install(house) == weather, "weathering installation is idempotent")
	check(weather.room_levels.size() == 13 and weather.patches.size() >= 30 and weather.boards.size() >= 100, "weathering covers authored rooms and existing surfaces")
	var room_coverage: Dictionary = {}
	var kinds: Dictionary = {}
	var bounded: bool = true
	var clean: bool = true
	for patch: Dictionary in weather.patches:
		room_coverage[patch.room] = true
		kinds[patch.kind] = true
		var wall_size: Vector3 = patch.wall.mesh.size
		var mesh: MeshInstance3D = patch.mesh
		var extent: Vector2 = mesh.mesh.size*0.5
		var center: Vector3 = mesh.position
		var tangent: Vector3 = mesh.basis.x
		bounded = bounded and absf(center.dot(tangent))+extent.x <= absf(wall_size.dot(tangent))*0.5+0.001
		bounded = bounded and absf(center.y)+extent.y <= wall_size.y*0.5+0.001
		clean = clean and not mesh.visible
	check(room_coverage.size() == 13 and kinds.size() == 3, "all room types receive wall degradation and three patch families")
	check(bounded and clean, "weather patches fit the original wall segments and start hidden")
	weather.set_profile(2)
	var active_count: int = 0
	for patch: Dictionary in weather.patches:
		if patch.mesh.visible:
			active_count += 1
	check(active_count == weather.patches.size(), "abandoned profile enables authored patches")
	check(weather.severity("laundry") > weather.severity("bedroom_two"), "wet service rooms have heavier degradation")
	var aged_count: int = 0
	var original_maps: bool = true
	for board: Dictionary in weather.boards:
		if board.mesh.material_override != null:
			aged_count += 1
			original_maps = original_maps and board.mesh.material_override.normal_texture == board.base.normal_texture
	check(aged_count > 100 and original_maps, "floor aging preserves original relief maps")
	weather.set_room_level("laundry",0.0)
	var isolated: bool = true
	for patch: Dictionary in weather.patches:
		if patch.room == "laundry":
			isolated = isolated and not patch.mesh.visible
		elif patch.room == "bath_ground":
			isolated = isolated and patch.mesh.visible
	check(isolated, "room-specific restoration does not alter neighboring rooms")
	weather.set_profile(0)
	var restored: bool = true
	for board: Dictionary in weather.boards:
		restored = restored and board.mesh.material_override == board.original
	for patch: Dictionary in weather.patches:
		restored = restored and not patch.mesh.visible
	check(restored, "clean profile restores original materials and hides all weathering")
	check(house.find_children("*","CollisionShape3D",true,false).size() == before_collisions, "weathering creates no structural collision")
	check(not weather.set_profile(9) and not weather.set_room_level("unknown",0.2), "invalid weathering inputs rejected")
	weather.set_profile(1)
	var mild_strength: float = weather.severity("bath_ground")
	weather.set_profile(2)
	check(weather.severity("bath_ground") > mild_strength and mild_strength > 0.0, "worn and abandoned profiles have distinct positive severity")
	var textures_valid: bool = true
	for kind: String in weather.patch_textures:
		var img: Image = weather.patch_textures[kind].get_image()
		var opaque_pixels: int = 0
		for y in range(0,img.get_height(),4):
			for x in range(0,img.get_width(),4):
				if img.get_pixel(x,y).a > 0.10:
					opaque_pixels += 1
		textures_valid = textures_valid and opaque_pixels > 0 and opaque_pixels < 1024 and img.get_pixel(0,0).a == 0.0
	check(textures_valid, "procedural patches contain visible detail and transparent edges")
	weather.set_profile(0)
	var climate_script: GDScript = load("res://codigo/mundo/residencial/residential_indoor_climate.gd")
	var climate = climate_script.install(house,weather)
	climate.set_process(false)
	check(climate_script.install(house,weather) == climate, "climate install is idempotent")
	check(climate.zones.size() == 18 and climate.rooms.size() == 13, "climate tracks every aperture and authored room")
	var mapped: bool = true
	var wet_geometry: int = 0
	var geometry_safe: bool = true
	for zone: Dictionary in climate.zones:
		mapped = mapped and not zone.room.is_empty()
		if zone.visual != null:
			wet_geometry += 1
			var bounds: Rect2 = weather.ROOMS[zone.room][1]
			bounds.position += Vector2(2,-9)
			for vertex: Vector3 in zone.visual.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
				geometry_safe = geometry_safe and bounds.has_point(Vector2(vertex.x,vertex.z))
				geometry_safe = geometry_safe and (zone.floor != "UpperFloor" or not Rect2(6.35,-3.45,2.70,4.85).has_point(Vector2(vertex.x,vertex.z)))
	check(mapped and wet_geometry == 18 and geometry_safe, "wet surfaces follow real rooms and exclude stair void")
	var zone: Dictionary = climate.zones[0]
	var window = zone.window
	var normal := Vector2(zone.normal.x,zone.normal.z)
	climate.set_weather(1.0,-normal)
	climate.advance(60.0)
	check(climate.stored_litres() == 0.0 and climate.received_litres == 0.0, "sealed glazing excludes rainfall")
	window.toggle()
	for i in range(65):
		await physics_frame
	climate.advance(60.0)
	check(zone.water > 0.0 and zone.visual.visible and climate.rooms[zone.room].ventilation > 0.0, "open windward window admits rain and ventilates")
	var isolated_rain: bool = true
	for other: Dictionary in climate.zones:
		if other.window != window:
			isolated_rain = isolated_rain and other.water == 0.0
	check(isolated_rain, "water stays localized to exposed aperture")
	check(climate.rooms[zone.room].humidity > 0.40, "rain and ventilation increase local humidity")
	var wet_material: Material = zone.visual.mesh.surface_get_material(0)
	weather.set_profile(2)
	check(zone.visual.visible and zone.visual.mesh.surface_get_material(0) == wet_material, "wet overlay remains independent of room aging profile")
	weather.set_profile(0)
	var fold: MeshInstance3D = window.curtain_panels[0].get_child(0)
	check(absf(fold.position.z-0.013)>0.0001 or absf(fold.rotation.x)>0.0001, "wind animates fabric through open window")
	var wet_before: float = zone.water
	climate.set_weather(0.0,-normal)
	climate.advance(30.0)
	check(zone.water < wet_before and zone.water >= 0.0, "dry ventilation gradually removes retained water")
	var before_leeward: float = climate.received_litres
	climate.set_weather(1.0,normal)
	climate.advance(30.0)
	var leeward: float = climate.received_litres-before_leeward
	var before_windward: float = climate.received_litres
	climate.set_weather(1.0,-normal)
	climate.advance(30.0)
	check(climate.received_litres-before_windward > leeward*5.0, "windward rain ingress exceeds leeward ingress")
	check(not climate.set_weather(NAN,Vector2.ZERO) and climate.rain == 1.0, "nonfinite weather inputs leave last valid state intact")
	window.toggle()
	for i in range(65):
		await physics_frame
	window.set_broken(true)
	await physics_frame
	climate.set_weather(1.0,-normal)
	var incoming_before: float = climate.received_litres
	climate.advance(3600.0)
	check(climate.received_litres > incoming_before and zone.water == climate.CAPACITY_LITRES and climate.overflow_litres > 0.0, "broken closed window admits rain with bounded storage and accounted overflow")
	check(absf(climate.received_litres-climate.evaporated_litres-climate.overflow_litres-climate.stored_litres())<0.0001, "water budget conserves received retained evaporated and excess litres")
	window.set_broken(false)
	await physics_frame
	climate.set_weather(0.0,Vector2.ZERO)
	climate.advance(3600.0)
	check(climate.stored_litres() == 0.0 and not zone.visual.visible, "drying removes wet overlay without replacing floor material")
	check(absf(fold.position.z-0.013)<0.0001 and absf(fold.rotation.x)<0.0001, "sealed calm window restores curtain rest pose")
	check(house.find_children("*","CollisionShape3D",true,false).size() == before_collisions, "climate creates no additional collision")
	print("CLIMATE_COUNTS zones=",climate.zones.size()," wet_geometry=",wet_geometry," rooms=",climate.rooms.size())
	check(ProjectSettings.get_setting("application/run/main_scene") == "res://cenas/principal/expedition_campaign.tscn", "interior does not replace campaign entry or player controller")
	var hoop: Node3D = house.get_node("GarageBasketballHoop")
	check(hoop.position == Vector3(2.6, -0.21, -0.075) and hoop.get_child_count() == 5, "approved exterior hoop placement and assembly retained")
	var rebuilt: Node3D = factory.build(holder, materials)
	check(rebuilt.get_node_or_null("Interior") != null and rebuilt.get_node_or_null("Furniture") != null, "fresh reconstruction includes complete interior again")
	var second = lighting_script.install(rebuilt)
	second.toggle_circuit("garage")
	check(second.is_energized("garage") and not lighting.is_energized("garage"), "separate residences own independent electrical state")
	second.set_power(false)
	check(lighting.powered and not second.powered, "outage is local to its own residence")
	var other_weather = weather_script.install(rebuilt)
	var deterministic: bool = weather.patches.size() == other_weather.patches.size()
	if deterministic:
		for i in range(weather.patches.size()):
			var a: Dictionary = weather.patches[i]
			var b: Dictionary = other_weather.patches[i]
			deterministic = deterministic and a.room == b.room and a.kind == b.kind and a.mesh.transform.is_equal_approx(b.mesh.transform)
	check(deterministic, "equal seeds reproduce patch locations and types")
	other_weather.set_profile(2)
	check(weather.profile == 0 and not weather.patches[0].mesh.visible and other_weather.patches[0].mesh.visible, "weathering states and materials are independent between houses")
	var other_climate = climate_script.install(rebuilt,other_weather)
	other_climate.set_weather(1.0,Vector2.RIGHT)
	check(climate.rain == 0.0 and other_climate.rain == 1.0 and other_climate.stored_litres() == 0.0, "climate and water reservoirs are owned per house")
	print("WEATHER_COUNTS patches=",weather.patches.size()," boards=",weather.boards.size()," rooms=",room_coverage.size())
	holder.free()
	await process_frame
	finish()
