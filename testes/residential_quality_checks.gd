extends SceneTree
## Scene integration, not a claim that assertions establish reference-level art.
var passed: Array[String] = []
var failed: Array[String] = []
func _initialize() -> void: call_deferred("_run")
func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)
func _run() -> void:
	create_timer(180).timeout.connect(func(): push_error("RESIDENTIAL QUALITY TIMEOUT"); quit(1))
	var scene = load("res://cenas/prototipos/residential_quality.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await process_frame
	await process_frame
	check(not scene.find_children("*", "WorldEnvironment", true, false).is_empty(), "quality scene owns a real lit 3D world rather than a screenshot background")
	check(scene.camera != null and scene.camera.projection == Camera3D.PROJECTION_ORTHOGONAL, "reference framing uses a real oblique orthographic camera")
	var framing_safe := true
	var viewport_size := root.get_visible_rect().size
	# The far end of the roof may leave the reference crop; its street-facing
	# gable, door, scaffold and garden must remain readable in the same view.
	for anchor: Vector3 in [Vector3(2, 9.5, -3.5), Vector3(5, 1.5, 2), Vector3(1.0, 2.2, -1.65), Vector3(-7, 0.4, -1), Vector3(11.5, 4.65, 9)]:
		var normalized: Vector2 = scene.camera.unproject_position(anchor) / viewport_size
		framing_safe = framing_safe and Rect2(0.02, 0.02, 0.96, 0.96).has_point(normalized)
	check(framing_safe, "default view includes the street gable entrance scaffold garage and garden without clipping their inspection anchors")
	check(scene.get_node_or_null("ResidentialSite") != null and scene.residence != null and scene.landscape != null, "street house garden and fence are integrated into one actual scene")
	check(scene.get_node_or_null("ResidentialBotany") != null, "reference view includes genuine broad-leaf shrubs ferns and groundcover")
	var peripheral: MultiMeshInstance3D = scene.get_node("NeighbourhoodGrass")
	var upload: PackedFloat32Array = peripheral.get_meta("headless_instance_upload", peripheral.multimesh.buffer)
	var front_yard := 0
	var approach_clear := true
	for index in peripheral.multimesh.instance_count:
		var x: float = upload[index * 16 + 3]
		var z: float = upload[index * 16 + 11]
		if x > 2.4 and x < 7.4 and z > 5 and z < 10: front_yard += 1
		# Grass mesh can lean 0.32m beyond its origin; reserve the walking
		# rectangle plus that radius, not only its nominal centreline.
		approach_clear = approach_clear and not Rect2(-12.7, 8.7, 18.65, 1.9).has_point(Vector2(x, z)) and not Rect2(4.05, 1.7, 1.9, 8.25).has_point(Vector2(x, z))
	check(front_yard > 50, "front lawn outside the main garden uses real grass instead of an empty soil rectangle")
	check(approach_clear, "peripheral lawn preserves both legs of the real perimeter approach")
	var pbr: bool = not scene.materials.is_empty()
	for key: String in ["asphalt", "concrete", "soil", "wood"]:
		var material: StandardMaterial3D = scene.materials.get(key)
		pbr = pbr and material != null and material.albedo_texture != null and material.normal_enabled and material.normal_texture != null and material.roughness_texture != null
	check(pbr, "distinct scanned surfaces retain real color normal and roughness maps")
	check(scene.materials.roof.albedo_texture != null and not scene.materials.roof.uv1_triplanar and scene.materials.roof.uv1_scale == Vector3.ONE, "individual shingles sample real scan interiors through their own UVs rather than a second triplanar tile grid")
	check(scene.find_children("*", "SpriteBase3D", true, false).is_empty(), "reference scene does not substitute pixel sprites for 3D objects")
	check(ProjectSettings.get_setting("application/run/main_scene") == "res://cenas/principal/expedition_campaign.tscn", "quality production preserves the configured campaign and its progression")
	var original_size: float = scene.view_size
	var wheel := InputEventMouseButton.new()
	wheel.position = Vector2(320, 180)
	wheel.global_position = wheel.position
	wheel.button_index = MOUSE_BUTTON_WHEEL_UP
	wheel.pressed = true
	root.push_input(wheel, true)
	await process_frame
	check(scene.view_size < original_size and is_equal_approx(scene.camera.size, scene.view_size), "real viewport wheel input changes the actual orthographic zoom")
	var before: float = scene.azimuth
	var press := InputEventMouseButton.new()
	press.position = Vector2(320, 180)
	press.global_position = press.position
	press.button_index = MOUSE_BUTTON_LEFT
	press.pressed = true
	root.push_input(press, true)
	var motion := InputEventMouseMotion.new()
	motion.position = Vector2(380, 190)
	motion.global_position = motion.position
	motion.relative = Vector2(60, 10)
	root.push_input(motion, true)
	await process_frame
	press.pressed = false
	root.push_input(press, true)
	check(scene.azimuth != before and not scene.dragging, "paired pointer drag orbits the actual camera and release ends ownership")
	var day_direction: Vector3 = scene.lighting.sun.rotation_degrees
	var day_energy: float = scene.lighting.sun.light_energy
	var towards_sun: Vector3 = scene.lighting.sun.global_basis.z
	check(towards_sun.dot(Vector3.LEFT) > 0.15 and towards_sun.dot(Vector3.BACK) > 0.15 and absf(day_direction.x) < 55, "reference afternoon directly lights both street-visible facades instead of burying one in shade")
	check(towards_sun.dot(Vector3.BACK) > towards_sun.dot(Vector3.LEFT) * 2.0, "entrance facade receives stronger direct light while the scaffold facade remains readable")
	scene.set_time(870.0)
	check(scene.lighting.sun.rotation_degrees.is_equal_approx(day_direction), "reapplying the same lighting time cannot rotate the calibrated sun again")
	scene.set_time(1020.0)
	check(not scene.lighting.sun.rotation_degrees.is_equal_approx(day_direction) and scene.lighting.sun.light_energy < day_energy, "evening moves the real sun lower and reduces direct irradiance")
	scene.set_time(0.0)
	check(scene.lighting.sun.light_energy == 0 and scene.lighting.moon.light_energy > 0, "night inspection switches actual sun and moon light instead of a blue overlay")
	scene.set_time(870.0)
	scene.reset_view()
	check(is_equal_approx(scene.camera.size, original_size) and scene.lighting.sun.light_energy > 0, "daylight and original reference framing restore without rebuilding assets")
	var sunlight_before: Transform3D = scene.lighting.sun.transform
	var floor_input := InputEventKey.new()
	floor_input.keycode = KEY_I
	floor_input.physical_keycode = KEY_I
	floor_input.pressed = true
	root.push_input(floor_input, true)
	await process_frame
	check(scene.interior_view == "GroundFloor" and not scene.residence.get_node("Roof").visible and scene.residence.get_node("Interior/GroundFloor").visible and not scene.residence.get_node("Interior/UpperFloor").visible, "real I input reveals actual furnished ground-floor cutaway")
	check(not scene.residence.get_node("Interior/Ceilings").visible and scene.residence.get_node("GarageDoor").visible, "cutaway hides only ceiling inspection layers and retains approved garage gate")
	root.push_input(floor_input, true)
	await process_frame
	check(scene.interior_view == "UpperFloor" and scene.residence.get_node("Interior/UpperFloor").visible and not scene.residence.get_node("Interior/GroundFloor").visible, "second I input reveals actual upper floor")
	floor_input.physical_keycode = KEY_R
	floor_input.keycode = KEY_R
	root.push_input(floor_input, true)
	await process_frame
	check(scene.interior_view == "Exterior" and scene.residence.get_node("Roof").visible and scene.residence.get_node("Furniture/UpperFloor").visible and scene.lighting.sun.transform == sunlight_before and is_equal_approx(scene.camera.size, original_size), "real R input restores original exterior and sunlight without losing interior")
	scene.free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
