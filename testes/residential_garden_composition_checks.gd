extends SceneTree
## Integration contract for the actual residential scene. Headless payloads are
## CPU upload evidence, not GPU readback or a visual-acceptance substitute.
const LAYOUT := "res://dados/mundo/garden_composition.json"
const EPS := 0.0001
var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)

func _payload(node: MultiMeshInstance3D) -> PackedFloat32Array:
	if DisplayServer.get_name() == "headless":
		var payload: Variant = node.get_meta("headless_instance_upload", PackedFloat32Array())
		return payload if payload is PackedFloat32Array else PackedFloat32Array()
	return RenderingServer.multimesh_get_buffer(node.multimesh.get_rid())

func _pose(data: PackedFloat32Array, index: int) -> Transform3D:
	var j: int = index * 16
	return Transform3D(Basis(Vector3(data[j], data[j + 4], data[j + 8]), Vector3(data[j + 1], data[j + 5], data[j + 9]), Vector3(data[j + 2], data[j + 6], data[j + 10])), Vector3(data[j + 3], data[j + 7], data[j + 11]))

func _run() -> void:
	create_timer(180.0).timeout.connect(func():
		failed.append("residential garden composition watchdog timeout")
		print("RESULT ", JSON.stringify({"passed": passed, "failed": failed, "kind": "resource"}))
		quit(1)
	)
	var packed: PackedScene = load("res://cenas/prototipos/residential_quality.tscn")
	if packed == null:
		check(false, "reference scene loads")
		_finish()
		return
	var scene: Node = packed.instantiate()
	root.add_child(scene)
	current_scene = scene
	await process_frame
	await process_frame
	var botany: Node = scene.get_node_or_null("ResidentialBotany")
	var landscape: Node = scene.get_node_or_null("ResidentialLandscape")
	check(botany != null and landscape != null, "reference scene contains actual botanical and landscape roots")
	var camera: Camera3D = scene.get_node_or_null("ResidentialInspectionCamera") as Camera3D
	check(camera != null and camera.current and camera.projection == Camera3D.PROJECTION_ORTHOGONAL and is_equal_approx(camera.size, 20.6), "reference camera remains the active orthographic inspection camera")
	var suns: Array[Node] = scene.find_children("*", "DirectionalLight3D", true, false)
	var lit := false
	for sun: DirectionalLight3D in suns:
		if sun.visible and sun.light_energy > 0.0:
			lit = true
	check(lit and not scene.find_children("*", "WorldEnvironment", true, false).is_empty(), "reference scene retains daylight and world environment")
	check(ProjectSettings.get_setting("application/run/main_scene") == "res://cenas/principal/expedition_campaign.tscn", "configured campaign main scene is unchanged")
	var buffers_ok := botany != null and landscape != null
	var seen := 0
	if buffers_ok:
		for parent: Node in [botany, landscape]:
			for child: Node in parent.get_children():
				if not child is MultiMeshInstance3D:
					continue
				var batch: MultiMeshInstance3D = child
				if batch.multimesh == null:
					buffers_ok = false
					continue
				var mm: MultiMesh = batch.multimesh
				if mm.transform_format != MultiMesh.TRANSFORM_3D or not mm.use_colors or mm.use_custom_data:
					buffers_ok = false
					continue
				var data: PackedFloat32Array = _payload(batch)
				buffers_ok = buffers_ok and data.size() == mm.instance_count * 16
				if DisplayServer.get_name() != "headless":
					buffers_ok = buffers_ok and not batch.has_meta("headless_instance_upload")
				seen += 1
	check(buffers_ok and seen > 0, "shared instance uploads use headless metadata only for headless and real GPU buffers otherwise")
	var details: Array[String] = []
	var composition_ok: bool = _composition(botany, landscape, details)
	for detail: String in details:
		print("COMPOSITION DETAIL ", detail)
	check(composition_ok, "reference scene applies the fixed botanical garden composition")
	scene.free()
	_finish()

func _composition(botany: Node, landscape: Node, errors: Array[String]) -> bool:
	if botany == null or landscape == null:
		errors.append("Missing actual scene roots")
		return false
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(LAYOUT)) if FileAccess.file_exists(LAYOUT) else null
	if not parsed is Dictionary:
		errors.append("Missing or invalid layout: " + LAYOUT)
		return false
	var layout: Dictionary = parsed
	var rng := RandomNumberGenerator.new()
	rng.seed = 17321
	var measured := 0
	for spec: Dictionary in [{"name": "shrub_02", "key": "shrubs", "count": 28, "low": 0.45, "high": 0.76}, {"name": "fern_02", "key": "ferns", "count": 72, "low": 0.80, "high": 1.45}]:
		var entries: Variant = layout.get(spec.key)
		if not entries is Array or entries.size() != int(spec.count):
			errors.append("Layout count invalid for " + str(spec.key))
			return false
		var source_path: String = "res://assets/residential_quality/plants/%s/%s_1k.gltf" % [spec.name, spec.name]
		var source_resource: PackedScene = load(source_path)
		if source_resource == null:
			errors.append("Missing source " + source_path)
			return false
		var source: Node = source_resource.instantiate()
		var variants: Array[Node] = source.find_children("*", "MeshInstance3D", true, false)
		if variants.is_empty():
			errors.append("No source variants for " + str(spec.name))
			source.free()
			return false
		var found := 0
		for variant: int in variants.size():
			var source_mesh: MeshInstance3D = variants[variant]
			var node: MultiMeshInstance3D = botany.get_node_or_null("%s_%d" % [spec.name, variant]) as MultiMeshInstance3D
			var expected_count: int = 0
			for index: int in range(variant, int(spec.count), variants.size()):
				expected_count += 1
			if node == null or node.multimesh == null or node.multimesh.mesh == null:
				errors.append("Missing plant batch %s_%d" % [spec.name, variant])
				continue
			var mm: MultiMesh = node.multimesh
			var data: PackedFloat32Array = _payload(node)
			if mm.instance_count != expected_count or data.size() != expected_count * 16:
				errors.append("Plant count or payload mismatch " + str(node.name))
				continue
			for instance: int in expected_count:
				var index: int = instance * variants.size() + variant
				var original_scale: float = rng.randf_range(float(spec.low), float(spec.high))
				var original_basis: Basis = Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * original_scale) * source_mesh.basis
				rng.randf_range(-1.35, 1.35)
				rng.randf_range(-1.05, 1.05)
				var original_color: Color = Color.WHITE.lerp(Color(0.79, 0.86, 0.67), rng.randf() * 0.45)
				var item: Variant = entries[index]
				if not item is Dictionary or not item.has_all(["x", "z", "height", "yaw_delta"]):
					errors.append("Invalid plant layout entry %s[%d]" % [spec.key, index])
					continue
				var valid := true
				for field: String in ["x", "z", "height", "yaw_delta"]:
					valid = valid and typeof(item[field]) in [TYPE_FLOAT, TYPE_INT] and is_finite(float(item[field]))
				if not valid or float(item.height) <= 0.0:
					errors.append("Nonfinite or invalid plant layout entry")
					continue
				var basis: Basis = Basis(Vector3.UP, float(item.yaw_delta)) * original_basis
				var initial: AABB = Transform3D(basis, Vector3.ZERO) * source_mesh.mesh.get_aabb()
				if initial.size.y <= EPS:
					errors.append("Degenerate source mesh")
					continue
				basis = basis.scaled(Vector3.ONE * float(item.height) / initial.size.y)
				var pose: Transform3D = _pose(data, instance)
				var box: AABB = pose * mm.mesh.get_aabb()
				var same_basis := true
				for axis: int in 3:
					same_basis = same_basis and pose.basis[axis].distance_to(basis[axis]) <= EPS
				var color := Color(data[instance * 16 + 12], data[instance * 16 + 13], data[instance * 16 + 14], data[instance * 16 + 15])
				if not same_basis or not color.is_equal_approx(original_color) or pose.basis.determinant() <= 0.0 or absf(box.position.y - 0.025) > EPS or absf(box.size.y - float(item.height)) > EPS or absf(box.get_center().x - float(item.x)) > EPS or absf(box.get_center().z - float(item.z)) > EPS or box.position.x < -11.55 - EPS or box.end.x > 1.5 + EPS or box.position.z < -8.35 - EPS or box.end.z > 8.65 + EPS:
					errors.append("Plant mismatch %s[%d]" % [spec.key, index])
				measured += 1
				found += 1
		if found != int(spec.count):
			errors.append("Measured %d of %d plants for %s" % [found, spec.count, spec.key])
		source.free()
	if measured != 100:
		errors.append("Expected 100 measured plants, found %d" % measured)
	for variant: int in 3:
		var leaf: MultiMeshInstance3D = landscape.get_node_or_null("ShrubLeaves%d" % variant) as MultiMeshInstance3D
		if leaf == null or leaf.visible:
			errors.append("Procedural shrub leaves %d missing or visible" % variant)
	var branch: MultiMeshInstance3D = landscape.get_node_or_null("WoodyBranches") as MultiMeshInstance3D
	if branch == null or branch.multimesh == null:
		errors.append("Missing woody branch batch")
	else:
		var data: PackedFloat32Array = _payload(branch)
		if branch.multimesh.instance_count != 378 or data.size() != 378 * 16:
			errors.append("Expected 378 hedge branch instances and their complete payload")
		else:
			for i: int in 378:
				var z: float = _pose(data, i).origin.z
				if not is_finite(z) or (z > -7.0 and z < 7.0):
					errors.append("Branch %d is outside hedge rows" % i)
	print("COMPOSITION METRICS measured_plants=", measured, " payload=", "headless_upload" if DisplayServer.get_name() == "headless" else "gpu_readback")
	return errors.is_empty()

func _finish() -> void:
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed, "kind": "resource"}))
	quit(0 if failed.is_empty() else 1)
