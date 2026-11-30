extends RefCounted
## Apply once to a freshly built residential scene. No source resources are edited.

const LAYOUT := "res://assets/residential_quality/garden_composition.json"
const EPS := 0.00001
const STRIDE := 16

static func _single(root: Node, label: String, errors: Array) -> Node:
	var found: Array[Node] = []
	if root.name == label:
		found.append(root)
	found.append_array(root.find_children(label, "", true, false))
	if found.size() != 1:
		errors.append("Expected exactly one %s, found %d" % [label, found.size()])
		return null
	return found[0]

static func _snapshot(node: Node, errors: Array) -> Dictionary:
	if not (node is MultiMeshInstance3D):
		errors.append("Expected MultiMeshInstance3D")
		return {}
	var mm: MultiMesh = node.multimesh
	if mm == null or mm.mesh == null or mm.transform_format != MultiMesh.TRANSFORM_3D or not mm.use_colors or mm.use_custom_data:
		errors.append("%s: expected 3D MultiMesh with mesh and colors, without custom data" % node.name)
		return {}
	var data: PackedFloat32Array
	if DisplayServer.get_name() == "headless":
		var payload: Variant = node.get_meta("headless_instance_upload", null)
		if not (payload is PackedFloat32Array):
			errors.append("%s: missing headless source payload" % node.name)
			return {}
		data = payload
	else:
		data = RenderingServer.multimesh_get_buffer(mm.get_rid())
	if data.is_empty() or data.size() != mm.instance_count * STRIDE:
		errors.append("%s: source buffer unavailable or wrong length" % node.name)
		return {}
	return {"node": node, "mm": mm, "buffer": data}

static func _fail(errors: Array) -> bool:
	for error in errors:
		push_error("Garden composition: " + str(error))
	return false

static func apply(scene: Node3D) -> bool:
	var errors: Array = []
	if scene == null or not is_instance_valid(scene):
		return _fail(["A live scene root is required"])
	if not FileAccess.file_exists(LAYOUT):
		return _fail(["Missing layout: " + LAYOUT])
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(LAYOUT)) != OK or not (json.data is Dictionary):
		return _fail(["Invalid layout JSON: " + json.get_error_message()])
	var layout: Dictionary = json.data
	var botany: Node = _single(scene, "ResidentialBotany", errors)
	var landscape: Node = _single(scene, "ResidentialLandscape", errors)
	if not errors.is_empty():
		return _fail(errors)
	var records: Array[Dictionary] = []
	var leaves: Array[Node] = []
	for spec in [{"key": "shrubs", "prefix": "shrub_02_", "count": 28}, {"key": "ferns", "prefix": "fern_02_", "count": 72}]:
		var key: String = spec["key"]
		if not layout.has(key) or not (layout[key] is Array) or layout[key].size() != int(spec["count"]):
			errors.append("Layout %s must contain exactly %d entries" % [key, spec["count"]])
			continue
		var entries: Array = layout[key]
		var matching: int = 0
		for child in botany.get_children():
			if child is MultiMeshInstance3D and String(child.name).begins_with(spec["prefix"]):
				matching += 1
		if matching != 4:
			errors.append("%s must have four direct batches" % key)
			continue
		var total: int = 0
		for variant in 4:
			var source: Node = _single(botany, str(spec["prefix"]) + str(variant), errors)
			if source == null or source.get_parent() != botany:
				errors.append("Missing direct batch for %s variant %d" % [key, variant])
				continue
			var rec: Dictionary = _snapshot(source, errors)
			if rec.is_empty():
				continue
			var mm: MultiMesh = rec["mm"]
			var original: PackedFloat32Array = rec["buffer"]
			var desired: PackedFloat32Array = original.duplicate()
			total += mm.instance_count
			for instance in mm.instance_count:
				var index: int = instance * 4 + variant
				if index >= entries.size() or not (entries[index] is Dictionary):
					errors.append("%s instance %d has no layout entry %d" % [key, instance, index])
					continue
				var item: Dictionary = entries[index]
				var valid: bool = true
				for field in ["x", "z", "height", "yaw_delta"]:
					if not item.has(field) or not (typeof(item[field]) in [TYPE_INT, TYPE_FLOAT]) or not is_finite(float(item.get(field, NAN))):
						valid = false
				if not valid or float(item.get("height", 0.0)) <= 0.0:
					errors.append("%s[%d] needs finite x,z,yaw_delta and positive height" % [key, index])
					continue
				var j: int = instance * STRIDE
				var basis: Basis = Basis(Vector3(original[j], original[j+4], original[j+8]), Vector3(original[j+1], original[j+5], original[j+9]), Vector3(original[j+2], original[j+6], original[j+10]))
				basis = Basis(Vector3.UP, float(item["yaw_delta"])) * basis
				var bounds: AABB = Transform3D(basis, Vector3.ZERO) * mm.mesh.get_aabb()
				if bounds.size.y <= EPS:
					errors.append("%s[%d]: degenerate mesh height" % [key, index])
					continue
				var scale_factor: float = float(item["height"]) / bounds.size.y
				basis = basis.scaled(Vector3.ONE * scale_factor)
				bounds = Transform3D(basis, Vector3.ZERO) * mm.mesh.get_aabb()
				var center: Vector3 = bounds.get_center()
				var origin: Vector3 = Vector3(float(item["x"]) - center.x, 0.025 - bounds.position.y, float(item["z"]) - center.z)
				var placed: AABB = Transform3D(basis, origin) * mm.mesh.get_aabb()
				if placed.position.x < -11.55 - EPS or placed.end.x > 1.5 + EPS or placed.position.z < -8.35 - EPS or placed.end.z > 8.65 + EPS or absf(placed.position.y - 0.025) > EPS:
					errors.append("%s[%d] transformed mesh bounds exceed garden or ground tolerance" % [key, index])
				for row in 3:
					for col in 3:
						desired[j + row*4 + col] = basis[col][row]
					desired[j + row*4 + 3] = origin[row]
			rec["desired"] = desired
			records.append(rec)
		if total != int(spec["count"]):
			errors.append("%s batches contain %d instances, expected %d" % [key, total, spec["count"]])
	for variant in 3:
		var leaf: Node = _single(landscape, "ShrubLeaves%d" % variant, errors)
		if leaf is MultiMeshInstance3D:
			leaves.append(leaf)
		else:
			errors.append("ShrubLeaves%d is not a MultiMeshInstance3D" % variant)
	var branch: Node = _single(landscape, "WoodyBranches", errors)
	if branch != null:
		var rec: Dictionary = _snapshot(branch, errors)
		if not rec.is_empty():
			var mm: MultiMesh = rec["mm"]
			if mm.instance_count != 432:
				errors.append("WoodyBranches must contain 432 instances")
			else:
				var data: PackedFloat32Array = rec["buffer"]
				rec["desired"] = data.slice(54 * STRIDE)
				records.append(rec)
	if not errors.is_empty():
		return _fail(errors)
	# Build independent resources only after all scene/layout preflight checks pass.
	for rec in records:
		var old_mm: MultiMesh = rec["mm"]
		var desired: PackedFloat32Array = rec["desired"]
		var replacement := MultiMesh.new()
		replacement.transform_format = MultiMesh.TRANSFORM_3D
		replacement.use_colors = true
		replacement.mesh = old_mm.mesh
		replacement.instance_count = desired.size() / STRIDE
		replacement.buffer = desired
		var removed: int = old_mm.instance_count - replacement.instance_count
		replacement.visible_instance_count = -1 if old_mm.visible_instance_count == -1 else maxi(0, old_mm.visible_instance_count - removed)
		rec["replacement"] = replacement
	for rec in records:
		var node: MultiMeshInstance3D = rec["node"]
		node.multimesh = rec["replacement"]
		if DisplayServer.get_name() == "headless":
			node.set_meta("headless_instance_upload", rec["desired"])
	for leaf in leaves:
		leaf.visible = false
	return true
