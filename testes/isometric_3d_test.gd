extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []
var game

func _initialize() -> void:
	call_deferred("_run")

func check(value: bool, description: String) -> void:
	print(("PASS " if value else "FAIL ") + description)
	if value:
		passed.append(description)
	else:
		failed.append(description)

func frames(count: int) -> void:
	for _i in range(count):
		await physics_frame

func key(code: Key, pressed: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.keycode = code
	event.pressed = pressed
	Input.parse_input_event(event)

func tap(code: Key) -> void:
	key(code, true)
	await frames(2)
	key(code, false)
	await frames(2)

func _camera_checks() -> void:
	var controller = load("res://codigo/apresentacao/camera_isometrica.gd")
	var rig := Node3D.new()
	root.add_child(rig)
	var actor := Node3D.new()
	rig.add_child(actor)
	actor.position = Vector3(8.0, 0.0, 4.0)
	var camera: Camera3D = controller.build(rig)
	var offset := Vector3(10.0, 16.0, 9.8)
	controller.follow(camera, actor, 1.0 / 60.0)
	check(camera.global_position.is_equal_approx(actor.global_position + offset), "camera snaps to initial spawn")
	var basis := camera.global_basis
	var initial := camera.global_position
	actor.position.x += 1.0
	controller.follow(camera, actor, 1.0 / 60.0)
	check(camera.global_position.x > initial.x and camera.global_position.x < initial.x + 1.0, "camera eases towards a moving actor")
	check(camera.global_basis.is_equal_approx(basis), "camera maintains fixed orientation")
	for i in range(59):
		controller.follow(camera, actor, 1.0 / 60.0)
	check(camera.global_position.distance_to(actor.global_position + offset) < 0.002, "camera settles after stopping")
	check(camera.global_position == actor.global_position + offset, "camera settles exactly without residual drift")
	var walking_camera: Camera3D = controller.build(rig)
	var walker := Node3D.new()
	rig.add_child(walker)
	controller.follow(walking_camera, walker, 1.0 / 60.0)
	var walking_basis := walking_camera.global_basis
	var stable_angle := true
	for i in range(180):
		walker.position += Vector3(0.067, 0.013, 0.035)
		controller.follow(walking_camera, walker, 1.0 / 60.0)
		stable_angle = stable_angle and walking_camera.global_basis == walking_basis
	check(stable_angle, "camera angle stays exactly constant during diagonal uphill movement")
	walking_camera.rotate_y(0.2)
	walker.position.x += 0.1
	controller.follow(walking_camera, walker, 1.0 / 60.0)
	check(walking_camera.global_basis.is_equal_approx(walking_basis), "camera corrects external rotation while moving")
	walking_camera.free()
	walker.free()
	var resting := camera.global_position
	controller.follow(camera, actor, 1.0 / 60.0)
	check(camera.global_position == resting, "camera remains stationary after settling")
	camera.rotate_y(0.2)
	controller.follow(camera, actor, 1.0 / 60.0)
	check(camera.global_basis.is_equal_approx(basis), "settled camera restores externally changed orientation")
	camera.global_position += Vector3.RIGHT
	for i in range(90):
		controller.follow(camera, actor, 1.0 / 60.0)
	check(camera.global_position == resting, "settled camera recovers from external position changes")
	var slow: Camera3D = controller.build(rig)
	var fast: Camera3D = controller.build(rig)
	controller.follow(slow, actor, 1.0 / 30.0)
	controller.follow(fast, actor, 1.0 / 120.0)
	actor.position.z += 1.0
	for i in range(6):
		controller.follow(slow, actor, 1.0 / 30.0)
	for i in range(24):
		controller.follow(fast, actor, 1.0 / 120.0)
	check(slow.global_position.distance_to(fast.global_position) < 0.0001, "camera damping is independent of tick rate")
	for i in range(20):
		actor.position.x += 0.8
		controller.follow(camera, actor, 1.0 / 60.0)
	check(camera.global_position.distance_to(actor.global_position + offset) <= 1.601, "camera lag remains bounded during fast movement")
	actor.position += Vector3(20.0, 0.0, 20.0)
	controller.follow(camera, actor)
	check(camera.global_position.is_equal_approx(actor.global_position + offset), "camera snaps after teleport")
	var replacement := Node3D.new()
	rig.add_child(replacement)
	replacement.position = actor.position + Vector3(0.5, 0.0, 0.0)
	controller.follow(camera, replacement)
	check(camera.global_position.is_equal_approx(replacement.global_position + offset), "camera resets when the tracked actor changes")
	check(camera.projection == Camera3D.PROJECTION_ORTHOGONAL and is_equal_approx(camera.size, 18.5), "camera preserves original orthographic framing")
	# Reversing while the camera still trails must not pan the old way.
	var reversal_ok := true
	var resumes_ok := true
	var reversal_lag_ok := true
	for direction: Vector3 in [Vector3.RIGHT, Vector3.BACK, Vector3(1.0, 0.0, 1.0).normalized()]:
		var turn_camera: Camera3D = controller.build(rig)
		actor.position = Vector3.ZERO
		controller.follow(turn_camera, actor, 1.0 / 60.0)
		for i in range(30):
			actor.position += direction * 0.08
			controller.follow(turn_camera, actor, 1.0 / 60.0)
		var reverse_start := turn_camera.global_position
		for i in range(30):
			var before := turn_camera.global_position
			actor.position -= direction * 0.08
			controller.follow(turn_camera, actor, 1.0 / 60.0)
			reversal_ok = reversal_ok and (turn_camera.global_position - before).dot(direction) <= 0.00001
			reversal_lag_ok = reversal_lag_ok and turn_camera.global_position.distance_to(actor.global_position + offset) <= 1.601
		resumes_ok = resumes_ok and (turn_camera.global_position - reverse_start).dot(direction) < -0.5
	check(reversal_ok, "camera never pans in the old direction after a reversal")
	check(resumes_ok, "camera resumes following after the actor crosses the old focus")
	check(reversal_lag_ok, "camera lag stays bounded throughout cardinal and diagonal reversals")

	# Subtle alternating corrections should not shake the view.
	var jitter_ok := true
	var slow_tracking_ok := true
	var small_stop_ok := true
	for direction: Vector3 in [Vector3.RIGHT, Vector3.BACK, Vector3(1.0, 0.0, 1.0).normalized()]:
		var micro_camera: Camera3D = controller.build(rig)
		actor.position = Vector3.ZERO
		controller.follow(micro_camera, actor, 1.0 / 60.0)
		var origin := micro_camera.global_position
		for i in range(120):
			actor.position = direction * (0.03 if i % 2 == 0 else -0.03)
			controller.follow(micro_camera, actor, 1.0 / 60.0)
			jitter_ok = jitter_ok and micro_camera.global_position.distance_to(origin) < 0.0001
		for i in range(60):
			actor.position += direction * 0.02
			controller.follow(micro_camera, actor, 1.0 / 60.0)
		slow_tracking_ok = slow_tracking_ok and (micro_camera.global_position - origin).dot(direction) > 0.8
		actor.position += direction * 0.03
		for i in range(60):
			controller.follow(micro_camera, actor, 1.0 / 60.0)
		small_stop_ok = small_stop_ok and micro_camera.global_position.is_equal_approx(actor.global_position + offset)
	check(jitter_ok, "camera holds framing through alternating three centimeter corrections")
	check(slow_tracking_ok, "camera tracks sustained slow motion beyond the small dead zone")
	check(small_stop_ok, "camera still settles to exact framing after a small adjustment")

	# Height noise should not disturb lateral tracking or shake the view.
	var level_actor := Node3D.new()
	rig.add_child(level_actor)
	actor.position = Vector3.ZERO
	var level_camera: Camera3D = controller.build(rig)
	var hill_camera: Camera3D = controller.build(rig)
	controller.follow(level_camera, level_actor, 1.0 / 60.0)
	controller.follow(hill_camera, actor, 1.0 / 60.0)
	var height_origin := hill_camera.global_position.y
	var height_noise_ok := true
	var lateral_ok := true
	for i in range(120):
		level_actor.position.x += 0.05
		actor.position = level_actor.position + Vector3.UP * (0.10 if i % 2 == 0 else -0.10)
		controller.follow(level_camera, level_actor, 1.0 / 60.0)
		controller.follow(hill_camera, actor, 1.0 / 60.0)
		height_noise_ok = height_noise_ok and absf(hill_camera.global_position.y - height_origin) < 0.001
		lateral_ok = lateral_ok and absf(hill_camera.global_position.x - level_camera.global_position.x) < 0.001
	check(height_noise_ok, "small alternating height changes do not shake the camera")
	check(lateral_ok, "height noise does not perturb horizontal tracking")
	var ramp_ok := true
	for i in range(60):
		var before := hill_camera.global_position.y
		actor.position += Vector3(0.05, 0.04, 0.0)
		controller.follow(hill_camera, actor, 1.0 / 60.0)
		ramp_ok = ramp_ok and hill_camera.global_position.y >= before - 0.00001
	check(ramp_ok and hill_camera.global_position.y > height_origin + 1.5, "camera follows a sustained uphill ramp monotonically")
	var step_start := hill_camera.global_position.y
	actor.position.y += 0.20
	controller.follow(hill_camera, actor, 1.0 / 60.0)
	check(hill_camera.global_position.y > step_start and hill_camera.global_position.y - step_start < 0.20, "camera eases through a stair rise")
	for i in range(90):
		controller.follow(hill_camera, actor, 1.0 / 60.0)
	check(hill_camera.global_position.is_equal_approx(actor.global_position + offset), "camera settles exactly at the new elevation")

	var descent_ok := true
	for i in range(60):
		var before := hill_camera.global_position.y
		actor.position += Vector3(0.05, -0.04, 0.0)
		controller.follow(hill_camera, actor, 1.0 / 60.0)
		descent_ok = descent_ok and hill_camera.global_position.y <= before + 0.00001
	check(descent_ok and hill_camera.global_position.y < height_origin + 0.8, "camera follows a downhill ramp without upward bounce")
	actor.position.y += 6.0
	controller.follow(hill_camera, actor, 1.0 / 60.0)
	check(hill_camera.global_position.is_equal_approx(actor.global_position + offset), "camera snaps after vertical teleport")

	# Compare the same continuous trajectory sampled at different physics rates.
	var rate_positions: Array[Vector3] = []
	var rate_stops := true
	var rate_bounds := true
	for hz: int in [30, 60, 120]:
		var rate_camera: Camera3D = controller.build(rig)
		actor.position = Vector3.ZERO
		controller.follow(rate_camera, actor, 1.0 / hz)
		for i in range(hz * 2):
			actor.position = Vector3(4.0, 2.0, 2.0) * (float(i + 1) / hz)
			controller.follow(rate_camera, actor, 1.0 / hz)
			rate_bounds = rate_bounds and rate_camera.global_position.distance_to(actor.global_position + offset) <= 1.601
		rate_positions.append(rate_camera.global_position)
		for i in range(hz * 2):
			controller.follow(rate_camera, actor, 1.0 / hz)
		rate_stops = rate_stops and rate_camera.global_position.is_equal_approx(actor.global_position + offset)
	var rate_spread := maxf(rate_positions[0].distance_to(rate_positions[1]), rate_positions[0].distance_to(rate_positions[2]))
	print("Continuous trajectory rate spread (m): ", rate_spread)
	check(rate_spread < 0.015, "continuous ramp tracking agrees within 1.5 cm at 30 60 and 120 Hz")
	check(rate_stops, "all physics rates converge to exact framing after stopping")
	check(rate_bounds, "all physics rates preserve the maximum tracking lag")

	# Compare a repeated irregular schedule against a fixed 120 Hz reference.
	var reference_camera: Camera3D = controller.build(rig)
	var irregular_camera: Camera3D = controller.build(rig)
	actor.position = Vector3.ZERO
	controller.follow(reference_camera, actor, 1.0 / 120.0)
	controller.follow(irregular_camera, actor, 1.0 / 120.0)
	var clock := 0
	var irregular_spread := 0.0
	var irregular_bounds := true
	for cycle in range(12):
		for ticks: int in [1, 3, 2, 15, 1, 6, 4]:
			for i in range(ticks):
				clock += 1
				actor.position = Vector3(4.0, 2.0, 2.0) * (float(clock) / 120.0)
				controller.follow(reference_camera, actor, 1.0 / 120.0)
			controller.follow(irregular_camera, actor, float(ticks) / 120.0)
			irregular_bounds = irregular_bounds and irregular_camera.global_position.distance_to(actor.global_position + offset) <= 1.601
			if cycle >= 2:
				irregular_spread = maxf(irregular_spread, irregular_camera.global_position.distance_to(reference_camera.global_position))
	print("Irregular trajectory maximum spread (m): ", irregular_spread)
	check(irregular_spread < 0.025, "irregular updates including 125 ms spikes agree with fixed rate within 2.5 cm")
	check(irregular_bounds, "irregular updates preserve maximum tracking lag")
	# A zero-duration update must neither move the camera nor consume target history.
	var zero_camera: Camera3D = controller.build(rig)
	var baseline_camera: Camera3D = controller.build(rig)
	actor.position = Vector3.ZERO
	controller.follow(zero_camera, actor, 1.0 / 60.0)
	controller.follow(baseline_camera, actor, 1.0 / 60.0)
	var before_zero := zero_camera.global_position
	actor.position.x = 2.0
	controller.follow(zero_camera, actor, 0.0)
	check(zero_camera.global_position == before_zero, "zero elapsed time does not move an established camera")
	controller.follow(zero_camera, actor, 1.0 / 60.0)
	controller.follow(baseline_camera, actor, 1.0 / 60.0)
	check(zero_camera.global_position.is_equal_approx(baseline_camera.global_position), "zero elapsed time does not consume the next movement sample")

	# A long gap is not a reliable continuous motion sample.
	var resume_camera: Camera3D = controller.build(rig)
	var resume_reference: Camera3D = controller.build(rig)
	actor.position = Vector3.ZERO
	controller.follow(resume_camera, actor, 1.0 / 60.0)
	controller.follow(resume_reference, actor, 1.0 / 60.0)
	for i in range(20):
		actor.position.x += 0.08
		controller.follow(resume_camera, actor, 1.0 / 60.0)
		controller.follow(resume_reference, actor, 1.0 / 60.0)
	var resume_start := resume_camera.global_position
	actor.position.x += 0.20
	controller.follow(resume_camera, actor, 2.0)
	# Reference: fresh motion sample after a gap, with the same previous pose.
	resume_reference.set_meta(controller.LAST_MOVEMENT, Vector3.ZERO)
	controller.follow(resume_reference, actor, 1.0 / 60.0)
	check(resume_camera.global_position.distance_to(resume_start) < 0.20, "long gap does not cause an abrupt pan on the first moving sample")
	check(resume_camera.global_position.is_equal_approx(resume_reference.global_position), "long gap discards stale motion history on resume")
	actor.position.x += 0.08
	resume_reference.set_meta(controller.LAST_MOVEMENT, Vector3.ZERO)
	controller.follow(resume_reference, actor, 1.0 / 60.0)
	controller.follow(resume_camera, actor, 1.0 / 60.0)
	check(resume_camera.global_position.is_equal_approx(resume_reference.global_position), "resume does not reuse displacement accumulated during the gap")
	controller.follow(resume_camera, actor, 2.0)
	check(resume_camera.global_position.is_equal_approx(actor.global_position + offset), "long stationary interval settles camera exactly")
	var next_actor := Node3D.new()
	rig.add_child(next_actor)
	next_actor.position = actor.position + Vector3(0.3, 0.4, 0.0)
	controller.follow(resume_camera, next_actor, 0.0)
	check(resume_camera.global_position.is_equal_approx(next_actor.global_position + offset), "switching tracked actor while paused snaps to the new focus")
	next_actor.position.y += 6.0
	controller.follow(resume_camera, next_actor, 2.0)
	check(resume_camera.global_position.is_equal_approx(next_actor.global_position + offset), "teleport during long gap still snaps immediately")
	next_actor.free()
	var lost_focus_position := resume_camera.global_position
	controller.follow(resume_camera, null, 1.0 / 60.0)
	check(resume_camera.global_position == lost_focus_position, "missing tracked actor leaves camera unchanged")
	controller.follow(resume_camera, actor, 1.0 / 60.0)
	check(resume_camera.global_position.is_equal_approx(actor.global_position + offset), "camera recovers after tracked actor is freed")

	# A camera aligned externally can be settled while retaining old movement.
	var aligned_camera: Camera3D = controller.build(rig)
	var fresh_camera: Camera3D = controller.build(rig)
	actor.position = Vector3.ZERO
	controller.follow(aligned_camera, actor, 1.0 / 60.0)
	actor.position.x += 0.3
	controller.follow(aligned_camera, actor, 1.0 / 60.0)
	aligned_camera.global_position = actor.global_position + controller.TARGET_OFFSET + controller.VIEW_OFFSET
	controller.follow(fresh_camera, actor, 1.0 / 60.0)
	controller.follow(aligned_camera, actor, 2.0)
	check(aligned_camera.get_meta(controller.LAST_MOVEMENT) == Vector3.ZERO, "settled resume clears stale motion even on fast path")
	actor.position.x += 0.3
	controller.follow(aligned_camera, actor, 1.0 / 60.0)
	controller.follow(fresh_camera, actor, 1.0 / 60.0)
	check(aligned_camera.global_position.is_equal_approx(fresh_camera.global_position), "first movement after settled resume matches a fresh sample")

	# Temporary loss of the same actor must reset the tracking history.
	var focus_camera: Camera3D = controller.build(rig)
	actor.position = Vector3.ZERO
	controller.follow(focus_camera, actor, 1.0 / 60.0)
	actor.position.x = 0.8
	controller.follow(focus_camera, actor, 1.0 / 60.0)
	var held_focus := focus_camera.global_position
	controller.follow(focus_camera, null, 1.0 / 60.0)
	check(focus_camera.global_position == held_focus, "temporary target loss preserves the current view")
	actor.position.x = 1.0
	controller.follow(focus_camera, actor, 1.0 / 60.0)
	check(focus_camera.global_position.is_equal_approx(actor.global_position + offset), "reacquiring the same actor resets stale focus")
	var detached_focus := focus_camera.global_position
	rig.remove_child(actor)
	controller.follow(focus_camera, actor, 1.0 / 60.0)
	check(focus_camera.global_position == detached_focus, "actor outside scene tree leaves the view unchanged")
	actor.position = Vector3(2.0, 0.4, 0.0)
	rig.add_child(actor)
	controller.follow(focus_camera, actor, 1.0 / 60.0)
	check(focus_camera.global_position.is_equal_approx(actor.global_position + offset), "reattached actor reacquires exact framing")
	# The camera rig itself can also be temporarily removed from the scene.
	var detached_rig := focus_camera.get_parent()
	rig.remove_child(detached_rig)
	actor.position += Vector3(0.4, 0.2, 0.0)
	controller.follow(focus_camera, actor, 1.0 / 60.0)
	check(not focus_camera.has_meta(controller.TARGET_ID), "detached camera invalidates its tracked identity")
	rig.add_child(detached_rig)
	controller.follow(focus_camera, actor, 1.0 / 60.0)
	check(focus_camera.global_position.is_equal_approx(actor.global_position + offset), "reattached camera rig reacquires exact framing")
	actor.position.x += 0.3
	controller.follow(focus_camera, actor, 1.0 / 60.0)
	check(focus_camera.global_position.x < actor.global_position.x + offset.x, "reattached camera resumes smooth tracking")


	# queue_free is deferred: a dying target must stop influencing the camera now.
	var retiring_actor := Node3D.new()
	rig.add_child(retiring_actor)
	var lifecycle_camera: Camera3D = controller.build(rig)
	controller.follow(lifecycle_camera, retiring_actor, 1.0 / 60.0)
	var lifecycle_start := lifecycle_camera.global_transform
	retiring_actor.position.x = 2.0
	retiring_actor.queue_free()
	controller.follow(lifecycle_camera, retiring_actor, 1.0 / 60.0)
	check(lifecycle_camera.global_transform == lifecycle_start, "queued-for-deletion target cannot move the camera before deletion")
	check(not lifecycle_camera.has_meta(controller.TARGET_ID), "queued-for-deletion target invalidates tracking immediately")
	controller.follow(lifecycle_camera, actor, 1.0 / 60.0)
	check(lifecycle_camera.global_position.is_equal_approx(actor.global_position + offset), "camera acquires replacement during deferred deletion")
	var retiring_camera: Camera3D = controller.build(rig)
	controller.follow(retiring_camera, actor, 1.0 / 60.0)
	var retiring_transform := retiring_camera.global_transform
	retiring_camera.queue_free()
	actor.position.x += 0.6
	controller.follow(retiring_camera, actor, 1.0 / 60.0)
	check(retiring_camera.global_transform == retiring_transform, "queued-for-deletion camera is not updated")

	rig.free()

func _camera_benchmark() -> void:
	var controller = load("res://codigo/apresentacao/camera_isometrica.gd")
	var rig := Node3D.new()
	root.add_child(rig)
	var actor := Node3D.new()
	rig.add_child(actor)
	var camera: Camera3D = controller.build(rig)
	for mode: String in ["idle", "60hz", "125ms"]:
		var samples: Array[float] = []
		var step := 0.125 if mode == "125ms" else 1.0 / 60.0
		for trial in range(4):
			actor.position = Vector3.ZERO
			controller.follow(camera, actor, step)
			var started := Time.get_ticks_usec()
			for i in range(30000):
				if mode != "idle":
					var phase := float(i % 120)
					var distance := (phase if phase <= 60.0 else 120.0 - phase) * step
					actor.position = Vector3(4.0, 2.0, 2.0) * distance
				controller.follow(camera, actor, step)
			var elapsed := float(Time.get_ticks_usec() - started) / 30000.0
			if trial > 0:
				samples.append(elapsed)
		samples.sort()
		print("CAMERA BENCH ", mode, " median_us_per_update=", samples[1], " trials=", samples)
	rig.free()


func _run() -> void:
	if "--camera-benchmark" in OS.get_cmdline_user_args():
		_camera_benchmark()
	_camera_checks()
	if "--camera-only" in OS.get_cmdline_user_args():
		print("RESULT ", JSON.stringify({"passed":passed,"failed":failed}))
		quit(0 if failed.is_empty() else 1)
		return
	create_timer(30).timeout.connect(func(): push_error("ISOMETRIC TEST TIMEOUT"); quit(2))
	var packed := load("res://cenas/prototipos/isometric_3d.tscn") as PackedScene
	game = packed.instantiate()
	root.add_child(game)
	current_scene = game
	await frames(5)
	check(game.player is CharacterBody3D, "new scene runs player as a 3D physics actor")
	check(game.enemies.size() == 3, "new scene spawns the infected group")
	check(game.camera.projection == Camera3D.PROJECTION_ORTHOGONAL, "game camera uses orthographic isometric projection")
	var controller = load("res://codigo/apresentacao/camera_isometrica.gd")
	var game_offset: Vector3 = controller.VIEW_OFFSET + controller.TARGET_OFFSET
	check(game.camera.is_current() and game.camera.global_position.is_equal_approx(game.player.global_position + game_offset), "prototype starts with active camera centered on player")
	var initial_camera_position: Vector3 = game.camera.global_position
	var initial_camera_basis: Basis = game.camera.global_basis
	check(game.player.sprite is AnimatedSprite3D, "pixel-art survivor is animated inside the 3D world")
	check(game.find_child("AbandonedStore", true, false) != null, "scene builds a layered 3D environment")
	for enemy in game.enemies:
		enemy.set_physics_process(false)
	var sprite: AnimatedSprite3D = game.player.sprite
	var atlas_data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/actors/animations.json"))
	var pivot_height := (float(atlas_data["pivot"][1]) - float(atlas_data["size"][1]) * 0.5) * sprite.pixel_size
	check(is_equal_approx(sprite.position.y, pivot_height), "survivor atlas foot pivot aligns with the body origin")
	check(is_equal_approx(game.enemies[0].sprite.position.y, 0.61), "infected retains legacy billboard height")
	check(is_equal_approx(game.player.get_node("GroundingShadow").position.y, 0.035), "ground shadow placement remains unchanged")
	var asphalt: MeshInstance3D = game.get_node("WeatheredAsphalt")
	var floor_shape: CollisionShape3D = game.get_node("GroundCollision").get_child(0)
	var floor_box := floor_shape.shape as BoxShape3D
	var collision_top := floor_shape.global_position.y + floor_box.size.y * 0.5
	check(is_equal_approx(collision_top, 0.005), "physical floor elevation remains unchanged")
	check(is_equal_approx(asphalt.global_position.y, collision_top), "asphalt visual plane matches collision surface")
	check(absf(game.player.global_position.y - collision_top) < 0.015, "settled survivor body remains on the physical floor")
	check(absf(game.player.global_position.y + sprite.position.y - pivot_height - asphalt.global_position.y) < 0.015, "survivor authored foot pivot meets visible asphalt")
	var weapon: MeshInstance3D = game.player.weapon
	var screen_right := Vector3(1, 0, -1).normalized()
	var toward_camera := Vector3(1, 0, 1).normalized()
	for direction in ["south", "east", "north", "west"]:
		var side := -1.0 if direction == "west" else 1.0
		sprite.play("walk_" + direction)
		for i in range(8):
			sprite.set_frame_and_progress(i, 0.0)
			var hand_y := 35.0 - roundf(sin(float(i) * PI / 4.0) * 2.0)
			var expected := screen_right * side * 9.0 * sprite.pixel_size + Vector3.UP * (44.0 - hand_y) * sprite.pixel_size + toward_camera * 0.06
			check(weapon.position.distance_to(expected) < 0.001, "%s frame %d keeps crowbar at authored hand" % [direction, i])
		sprite.play("idle_" + direction)
		check(is_equal_approx(weapon.position.y, 9.0 * sprite.pixel_size), direction + " idle restores resting grip")
	for direction in ["east", "west"]:
		var side := -1.0 if direction == "west" else 1.0
		sprite.play("hurt_" + direction)
		for i in range(3):
			sprite.set_frame_and_progress(i, 0.0)
			var expected_x := side * (7.0 if i < 2 else 9.0) * sprite.pixel_size
			check(is_equal_approx(weapon.position.dot(screen_right), expected_x), direction + " hurt grip follows recoil " + str(i))
		check(weapon.basis.y.dot(screen_right) * side < 0.0, direction + " weapon tilt mirrors direction")
	check(weapon.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "weapon does not cast detached shadow from billboard")
	game.player.animate_actor("idle", Vector2.DOWN)
	var start: Vector3 = game.player.global_position
	key(KEY_D, true)
	await frames(24)
	check(game.player.global_position.distance_to(start) > 0.8, "WASD moves the 3D survivor with collision physics")
	check(sprite.animation == "walk_east", "pixel sprite selects directional walking animation while moving")
	var moving_focus: Vector3 = game.player.global_position + game_offset
	check(game.camera.global_position.distance_to(initial_camera_position) > 0.1 and game.camera.global_position.distance_to(moving_focus) <= 1.601, "prototype camera tracks actual player input within lag limit")
	check(game.camera.global_basis.is_equal_approx(initial_camera_basis), "prototype camera retains its orientation while walking")
	key(KEY_D, false)
	await frames(2)
	Input.action_press("move_right")
	await frames(12)
	Input.action_release("move_right")
	await frames(2)
	check(String(sprite.animation).begins_with("idle"), "releasing movement returns sprite to idle")
	await frames(90)
	check(game.camera.global_position.is_equal_approx(game.player.global_position + game_offset), "prototype camera settles after actual movement input is released")
	var prior_camera_id: int = game.camera.get_instance_id()
	for _i in range(3):
		var item: Node3D = game.pickups[0]
		game.player.global_position = item.global_position + Vector3(0.0, 0.0, 0.55)
		await frames(2)
		await tap(KEY_F)
	check(game.player.supplies == 3 and game.pickups.size() == 1, "F collects three supplies exactly once")
	var enemy: CharacterBody3D = game.enemies[0]
	game.player.facing = Vector2.DOWN
	enemy.global_position = game.player.global_position + Vector3(0.7778,0,0.7778)
	await frames(2)
	await tap(KEY_SPACE)
	check(not weapon.visible, "weapon remains hidden during attack")
	await frames(14)
	check(enemy.health == 25, "melee impact damages the infected in facing direction")
	await frames(20)
	check(weapon.visible, "weapon returns after attack")
	await tap(KEY_SPACE)
	await frames(15)
	check(game.enemies.size() == 2, "second melee hit removes infected")
	game.player.global_position = game.BASE
	await frames(2)
	await tap(KEY_F)
	check(game.finished and game.won, "delivering three supplies completes the expedition")
	await tap(KEY_R)
	await frames(5)
	var fresh = current_scene
	check(fresh != game and fresh.player.health == 100 and fresh.player.supplies == 0 and fresh.enemies.size() == 3, "R restarts a clean 3D expedition")
	check(fresh.camera.get_instance_id() != prior_camera_id and fresh.camera.is_current(), "prototype restart activates a fresh camera")
	check(fresh.camera.global_position.is_equal_approx(fresh.player.global_position + game_offset), "prototype restart restores exact spawn framing")
	print("RESULT ", JSON.stringify({"passed":passed,"failed":failed}))
	quit(0 if failed.is_empty() else 1)
