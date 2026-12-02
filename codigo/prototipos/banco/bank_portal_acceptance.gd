extends RefCounted
## Native acceptance shared by the public suite and the real demo launcher.
var game
var tree: SceneTree
var passed: Array[String] = []
var failed: Array[String] = []
var graphical := false
var evidence := ""
var stats: Dictionary = {}

func check(value: bool, label: String) -> void:
	(passed if value else failed).append(label)
	print(("PASS " if value else "FAIL ") + label)

func frames(count: int = 3) -> void:
	for _i: int in range(count):
		await tree.physics_frame
	await tree.process_frame

func key(code: Key) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.keycode = code
	event.pressed = true
	game.get_viewport().push_input(event, true)
	event = event.duplicate()
	event.pressed = false
	game.get_viewport().push_input(event, true)

func actor_overlaps() -> Array:
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = game.actor_shape.shape
	query.transform = game.actor_shape.global_transform
	query.collision_mask = 1
	query.margin = 0.0
	query.exclude = [game.actor.get_rid()]
	return game.get_world_3d().direct_space_state.intersect_shape(query, 16)

func run(demo) -> Dictionary:
	game = demo
	tree = game.get_tree()
	graphical = DisplayServer.get_name() != "headless"
	var output := OS.get_environment("BANK_PORTAL_EVIDENCE")
	if not output.is_empty():
		evidence = output
		DirAccess.make_dir_recursive_absolute(evidence)
	if graphical and not evidence.is_empty():
		game.capture_dir = evidence.path_join("frames")
		DirAccess.make_dir_recursive_absolute(game.capture_dir)
	await frames(6)
	check(game.initialized and game.native_mesh_count == 517, "actual complete bank28 GLB imported,517 native meshes including seven exterior stair parts")
	check(game.moving_meshes.left.size() == 16 and game.moving_meshes.right.size() == 16, "both rotors own glass, stripes, frames and central pole")
	check(game.rotor_shapes.left.size() == 16 and game.rotor_shapes.right.size() == 16, "moving physical colliders bound to all moving parts")
	var capsule: CapsuleShape3D = game.actor_shape.shape
	check(capsule.radius == float(PackedFloat32Array([0.24])[0]) and capsule.height == float(PackedFloat32Array([0.8])[0]), "capsule dimensions match existing project actor")
	var expected_removed: Array[String] = ["receptiondesk", "receptiontop"]
	for row: int in [1, 2, 3]:
		for seat: int in [1, 2, 3]:
			for part: String in ["back", "backsupport", "backsupport001", "leg", "leg001", "leg002", "leg003", "seat"]:
				expected_removed.append("waitingrightrow%sseat%s%s" % [row, seat, part])
	expected_removed.sort()
	check(game.active_bank_mesh_count == 517 and expected_removed.size() == 74, "complete source28 excludes exactly the approved desk and nine right waiting chairs")
	var left_chairs := 0
	var staff_chairs := 0
	var removed_alive := false
	for mesh: MeshInstance3D in game.find_children("*", "MeshInstance3D", true, false):
		var token: String = game.clean_name(mesh.name)
		removed_alive = removed_alive or token in expected_removed
		if token.begins_with("waitingfront") and token.ends_with("seat"):
			left_chairs += 1
		if token.begins_with("staffcashier") and token.ends_with("seat"):
			staff_chairs += 1
	check(not removed_alive and left_chairs == 16 and staff_chairs == 3, "removed assemblies absent; sixteen left waiting chairs and three staff chairs retained")
	var layout_exact := true
	for mesh: MeshInstance3D in game.fixed_meshes:
		var expected: Transform3D = game.source_fixed_transforms[str(mesh.name)]
		layout_exact = layout_exact and mesh.global_transform == expected
	check(layout_exact, "all retained fixed bank transforms exact; no replacement furniture or layout moves")
	await exterior_stair_contacts()
	for id: String in ["left", "right"]:
		for outside: bool in [false, true]:
			game.reset_actor(id, outside)
			await frames(2)
			check(actor_overlaps().is_empty(), "%s reset %s starts clear of all real colliders" % [id, "outside" if outside else "inside"])
	game.reset_actor("right", true)
	if "--baseline-static" in OS.get_cmdline_user_args():
		for portal: Variant in game.portals.values():
			portal.set_enabled(false)
		var before: Transform3D = game.moving_meshes.right[0].global_transform
		key(KEY_F)
		check(game.portals.right.actor == game.actor, "baseline: nearby interaction must be accepted")
		await frames(120)
		check(game.moving_meshes.right[0].global_transform != before, "baseline: static leaves must move")
		check(game.portals.right.completed_passages == 1, "baseline: capsule passage must complete")
		var baseline_result := {"passed": passed, "failed": failed, "baseline_static": true}
		print("RESULT ", JSON.stringify(baseline_result))
		tree.quit(1)
		return baseline_result
	var fixed: Array[Transform3D] = []
	for mesh: MeshInstance3D in game.fixed_meshes:
		fixed.append(mesh.global_transform)
	# Real collision tests use the same actor shape, not mere aperture raycasts.
	game.actor.global_position = Vector3(-1.0, 1.05, 2.8)
	await frames(1)
	var collision: KinematicCollision3D = game.actor.move_and_collide(Vector3(0, 0, -1.4), true, 0.001)
	check(collision != null, "full capsule blocked by fixed storefront glass")
	game.reset_actor("right", true)
	await frames(3)
	var before_requests: int = game.request_count
	game.actor.global_position = Vector3(0, 0.933, 3.3)
	key(KEY_F)
	check(game.request_count == before_requests + 1 and game.portals.right.phase == "idle" and game.portals.left.phase == "idle", "physical F delivered but distant interaction rejected")
	game.reset_actor("right", true)
	await frames(3)
	if graphical and not evidence.is_empty():
		game.capture_enabled = true
	key(KEY_F)
	check(game.portals.right.actor == game.actor, "physical F starts nearby ENTRY portal")
	var repeated: bool = game.request_nearest()
	check(not repeated, "busy interaction never queues another passage")
	await passage("right", 1, false, true)
	# Return uses current physical endpoint; no reset/reposition between passages.
	var endpoint: Vector3 = game.actor.global_position
	key(KEY_F)
	check(game.actor.global_position == endpoint and game.portals.right.actor == game.actor, "return requested at actual endpoint without teleport/reset")
	await passage("right", 2, true, false)
	game.capture_enabled = false
	await frames(3)
	game.reset_actor("left", false)
	await frames(3)
	if graphical and not evidence.is_empty():
		game.capture_enabled = true
	key(KEY_F)
	check(game.portals.left.actor == game.actor, "nearby EXIT portal accepts interaction from inside")
	await passage("left", 1, true, false)
	endpoint = game.actor.global_position
	key(KEY_F)
	check(game.actor.global_position == endpoint, "EXIT return begins without reset")
	await passage("left", 2, false, false)
	game.capture_enabled = false
	await frames(3)
	await obstruction_flow()
	# Reset is explicit and cancels ownership; it is not counted as traversal.
	game.reset_actor("right", true)
	await frames(3)
	key(KEY_F)
	await frames(30)
	key(KEY_R)
	check(game.portals.right.phase == "idle" and game.portals.right.actor == null and game.portals.right.angle == 0.0 and game.portals.right.completed_passages == 0, "physical R resets rotor and releases actor ownership")
	check(not game.portals.right.paused and not game.portals.left.paused, "reset clears pause flags")
	game.portals.right.set_enabled(false)
	check(not game.portals.right.request_passage(game.actor), "disabled portal rejects new interaction")
	game.portals.right.set_enabled(true)
	check(game.portals.right.request_passage(game.actor), "re-enabled portal starts again")
	game.portals.right.reset()
	check(game.portals.right.actor == null and game.portals.right.phase == "idle", "second reset is idempotent")
	var unchanged := true
	for i: int in range(fixed.size()):
		unchanged = unchanged and game.fixed_meshes[i].global_transform == fixed[i]
	check(unchanged, "all fixed bank meshes remain in exact native transforms")
	if graphical:
		await graphic_controls()
	if graphical and not evidence.is_empty():
		var file := FileAccess.open(evidence.path_join("capture_manifest.json"), FileAccess.WRITE)
		file.store_string(JSON.stringify({"model_sha256": game.MODEL_SHA, "frames": game.capture_records, "kind": "Real drawn native viewport frames, fixed-step QA replay; not measured live FPS", "native_frame_hashes_recorded_at_capture": true}, "  "))
		file.close()
	var result := {"passed": passed, "failed": failed, "graphical": graphical, "model_sha256": game.MODEL_SHA, "stats": stats, "recorded_frames": game.capture_records.size(), "campaign_integrated": false}
	if not evidence.is_empty():
		var file := FileAccess.open(evidence.path_join("native_result.json"), FileAccess.WRITE)
		file.store_string(JSON.stringify(result, "  "))
		file.close()
	print("RESULT ", JSON.stringify(result))
	tree.quit(0 if failed.is_empty() else 1)
	return result

func passage(id: String, target_count: int, outside_end: bool, exercise_pause: bool) -> void:
	var portal = game.portals[id]
	game.capture_context = "%s_pass_%s" % [id, target_count]
	var previous: Vector3 = game.actor.global_position
	var maximum_step := 0.0
	var progress_seen := false
	var moved_mesh := false
	var paused_once := false
	var overlaps := 0
	var first_overlap := ""
	var start_transform: Transform3D = game.moving_meshes[id][0].global_transform
	var n := 0
	while portal.completed_passages < target_count and n < 1600:
		await frames(1)
		n += 1
		var at: Vector3 = game.actor.global_position
		maximum_step = maxf(maximum_step, at.distance_to(previous))
		previous = at
		progress_seen = progress_seen or portal.progress > 0.02
		moved_mesh = moved_mesh or game.moving_meshes[id][0].global_transform != start_transform
		var hits: Array = actor_overlaps()
		if not hits.is_empty():
			overlaps += 1
			if first_overlap.is_empty():
				first_overlap = "%s at%s phase%s" % [hits[0].collider.get_parent().name, at, portal.phase]
		if exercise_pause and not paused_once and portal.phase == "rotate" and portal.progress > 0.15:
			key(KEY_P)
			var a: float = portal.angle
			var p: Vector3 = game.actor.global_position
			await frames(12)
			check(portal.paused and portal.angle == a and game.actor.global_position == p, "physical P freezes actor and rotor during passage")
			key(KEY_P)
			check(not portal.paused, "physical P resumes same passage")
			paused_once = true
	stats[id + "_pass_%s" % target_count] = {"frames": n, "maximum_step": maximum_step, "overlap_frames": overlaps, "first_overlap": first_overlap, "endpoint": [game.actor.position.x, game.actor.position.y, game.actor.position.z], "phase": portal.phase, "notice": portal.notice, "progress": portal.progress}
	check(portal.completed_passages == target_count and portal.phase == "idle", "%s passage%s reaches completion, not timeout" % [id, target_count])
	check(progress_seen and moved_mesh, "%s passage%s progresses and actual leaf meshes move" % [id, target_count])
	check(maximum_step < 0.045, "%s passage%s continuous swept actor motion, no teleport" % [id, target_count])
	check(overlaps == 0, "%s passage%s capsule never overlaps actual door/shell colliders: %s" % [id, target_count, first_overlap])
	var expected_side: bool = game.actor.position.z > game.CENTERS[id].z if outside_end else game.actor.position.z < game.CENTERS[id].z
	check(expected_side and absf(game.actor.position.z - game.CENTERS[id].z) > 1.05, "%s passage%s capsule fully clears opposite opening" % [id, target_count])
	await frames(8)

func exterior_stair_contacts() -> void:
	var parts: Array[MeshInstance3D] = []
	var bodies := 0
	var triangle_shape := false
	for mesh: MeshInstance3D in game.fixed_meshes:
		if game.clean_name(mesh.name).begins_with("27"):
			parts.append(mesh)
			for body: StaticBody3D in mesh.find_children("*", "StaticBody3D", true, false):
				bodies += 1
				for shape: CollisionShape3D in body.find_children("*", "CollisionShape3D", true, false):
					if game.clean_name(mesh.name) == "27closedfivetreadstair":
						triangle_shape = shape.shape is ConcavePolygonShape3D
	check(parts.size() == 7 and bodies == 7, "all seven exterior stair and rail meshes have fixed physical colliders")
	check(triangle_shape, "actual concave five-tread collision, not a convex hull or substitute ramp")
	var samples := 0
	var levels_ok := true
	var space: PhysicsDirectSpaceState3D = game.get_world_3d().direct_space_state
	for step: int in range(5):
		var z := 5.65 - 0.3 * step
		var height := 0.155 * (step + 1)
		for x: float in [0.6, 1.62, 3.05, 3.65, 5.5]:
			var query := PhysicsRayQueryParameters3D.create(Vector3(x, 2.5, z), Vector3(x, -0.1, z), 1)
			var hit: Dictionary = space.intersect_ray(query)
			if hit.is_empty():
				levels_ok = false
			else:
				var pos: Vector3 = hit.position
				levels_ok = levels_ok and absf(pos.y - height) < 0.00001 and game.clean_name(hit.collider.get_parent().name) == "27closedfivetreadstair"
				samples += 1
	check(levels_ok and samples == 25, "twenty-five native first-hit samples match all five real tread heights")
	var landing := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(3.05, 2.5, 4.15), Vector3(3.05, 0, 4.15), 1))
	var landing_ok := false
	if not landing.is_empty():
		var pos: Vector3 = landing.position
		landing_ok = absf(pos.y - 0.93) < 0.00001 and game.clean_name(landing.collider.get_parent().name) == "25groundsupportedentrylanding"
	check(landing_ok and levels_ok, "sixth rise reaches unchanged930mm landing without an extra step")
	# Sweep the actual project capsule against the lowest riser. No resizing,
	# teleport, collision deletion or new automatic climbing controller.
	var pose := Transform3D(Basis.IDENTITY, Vector3(3.05, 0.401, 6.18))
	var fractions: PackedFloat32Array = space.cast_motion(_capsule_query(pose, Vector3(0, 0, -0.7)))
	check(fractions.size() == 2 and fractions[0] < 1.0, "project capsule sweep physically detects exterior stair front")
	var above := Transform3D(Basis.IDENTITY, Vector3(3.05, 1.331, 4.00))
	var down: PackedFloat32Array = space.cast_motion(_capsule_query(above, Vector3(0, -0.2, 0)))
	check(down.size() == 2 and down[0] < 1.0, "project capsule has physical support on arrival landing")
	stats["exterior_stairs"] = {"meshes": parts.size(), "fixed_bodies": bodies, "tread_first_hit_samples": samples, "levels_correct": levels_ok, "landing_correct": landing_ok, "front_capsule_sweep": Array(fractions), "landing_capsule_sweep": Array(down), "automatic_climbing_added": false}
	if graphical and not evidence.is_empty():
		var target: Vector3 = game.camera_target
		var distance: float = game.camera_distance
		var pitch: float = game.camera_pitch
		var yaw: float = game.camera_yaw
		game.camera_target = Vector3(3.05, 1.15, 3.9)
		game.camera_distance = 12.0
		game.camera_pitch = 0.42
		game.camera_yaw = 0.22
		game._update_camera()
		await frames(3)
		await RenderingServer.frame_post_draw
		var path := evidence.path_join("native_exterior_stairs.png")
		game.get_viewport().get_texture().get_image().save_png(path)
		stats["exterior_stairs_capture_sha256"] = FileAccess.get_sha256(path)
		game.camera_target = target
		game.camera_distance = distance
		game.camera_pitch = pitch
		game.camera_yaw = yaw
		game._update_camera()

func _capsule_query(pose: Transform3D, motion: Vector3) -> PhysicsShapeQueryParameters3D:
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = game.actor_shape.shape
	query.transform = pose
	query.motion = motion
	query.collision_mask = 1
	query.margin = 0.0
	return query

func obstruction_flow() -> void:
	game.reset_actor("right", true)
	await frames(3)
	key(KEY_F)
	var portal = game.portals.right
	for _i: int in range(300):
		await frames(1)
		if portal.phase == "step_up":
			break
	var wall := StaticBody3D.new()
	wall.collision_layer = 5
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(0.7, 1.0, 0.07)
	shape.shape = box
	wall.add_child(shape)
	game.add_child(wall)
	wall.global_position = game.CENTERS.right + Vector3(0, 0.45, 0.68)
	await frames(100)
	check(portal.blocked and portal.completed_passages == 0 and portal.phase != "idle", "physical obstruction stops passage and never reports success")
	var position: Vector3 = game.actor.global_position
	var angle: float = portal.angle
	await frames(12)
	check(game.actor.global_position == position and portal.angle == angle, "obstruction holds actor and rotor without creeping")
	wall.queue_free()
	await frames(3)
	await passage("right", 1, false, false)
	check(not portal.blocked, "cleared physical obstruction allows same passage to finish")

func graphic_controls() -> void:
	var before: int = game.request_count
	var buttons: Array[Node] = game.find_children("*", "Button", true, false)
	check(buttons.size() == 5, "five actual demo UI controls present")
	var button: Button = buttons[0]
	var center: Vector2 = button.get_global_rect().get_center()
	var event := InputEventMouseButton.new()
	event.button_index = MOUSE_BUTTON_LEFT
	event.position = center
	event.pressed = true
	game.get_viewport().push_input(event, true)
	event = event.duplicate()
	event.pressed = false
	game.get_viewport().push_input(event, true)
	await frames(2)
	check(game.request_count == before + 1, "actual viewport mouse click invokes passage UI")
	game.reset_actor()
	var fit := true
	for item: Button in buttons:
		fit = fit and game.get_viewport().get_visible_rect().encloses(item.get_global_rect())
	check(fit, "all buttons fit actual native viewport")
	var camera_at: Vector3 = game.camera.position
	key(KEY_C)
	await frames(2)
	check(game.camera.position != camera_at, "physical C switches camera framing")
	if not evidence.is_empty():
		await RenderingServer.frame_post_draw
		var overview := evidence.path_join("native_layout_overview.png")
		game.get_viewport().get_texture().get_image().save_png(overview)
		stats["layout_overview_sha256"] = FileAccess.get_sha256(overview)
	key(KEY_C)
	await frames(2)
	if not evidence.is_empty():
		await RenderingServer.frame_post_draw
		var path := evidence.path_join("native_portals_ready.png")
		game.get_viewport().get_texture().get_image().save_png(path)
		stats["ready_capture_sha256"] = FileAccess.get_sha256(path)
