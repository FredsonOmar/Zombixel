extends SceneTree

var checks := 0
var failures := 0
var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func _check(ok: bool, label: String) -> void:
	checks += 1
	if ok:
		passed.append(label)
		print("PASS ", label)
	else:
		failed.append(label)
		failures += 1
		print("FAIL ", label)

func _run() -> void:
	var source = load("res://codigo/mundo/residencial/residential_landscape_detail.gd")
	_check(source != null and source.has_method("build"), "landscape exposes build API")
	if source == null or not source.has_method("build"):
		_finish()
		return
	var holder := Node3D.new()
	root.add_child(holder)
	var started := Time.get_ticks_usec()
	var landscape: Node3D = source.build(holder, {}, 17321)
	print("LANDSCAPE BUILD milliseconds=", float(Time.get_ticks_usec() - started) / 1000.0)
	if DisplayServer.get_name() != "headless":
		# Test-only camera forces the embedded foliage shader through a real draw.
		# The production module never creates cameras, lights or environments.
		var camera := Camera3D.new()
		root.add_child(camera)
		camera.position = Vector3(-22, 19, 24)
		camera.look_at(Vector3(-5, 0, 0))
		await process_frame
		await RenderingServer.frame_post_draw
		camera.queue_free()
	_check(landscape != null and landscape.name == "ResidentialLandscape" and landscape.get_parent() == holder, "build attaches named root")
	var batches := 0
	var leaf_count := 0
	var canopy_triangles := 0
	var canopy_area := 0.0
	var fine_leaf_scale := true
	var leaf_meshes := {}
	var dressing := {}
	var all_clear := true
	var plot_bounds := true
	var all_cpu_free := true
	var front_hedge := 0
	var rear_hedge := 0
	var tallest_leaf := 0.0
	var total_triangles := 0
	var total_instances := 0
	var buffer_bytes := 0
	for item in landscape.find_children("*", "", true, false):
		all_cpu_free = all_cpu_free and not item is Light3D and not item is Camera3D and not item is WorldEnvironment and not item is CollisionObject3D
		if item is MeshInstance3D:
			var relative: Transform3D = landscape.global_transform.affine_inverse() * item.global_transform
			var single_bounds: AABB = relative * item.mesh.get_aabb()
			all_clear = all_clear and not _blocked(single_bounds)
			plot_bounds = plot_bounds and single_bounds.position.x >= -13 and single_bounds.end.x <= 16 and single_bounds.position.z >= -10 and single_bounds.end.z <= 12
		if not item is MultiMeshInstance3D:
			continue
		batches += 1
		var mm: MultiMesh = item.multimesh
		var vertices: PackedVector3Array = mm.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		var indices = mm.mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX]
		total_triangles += (indices.size() if indices is PackedInt32Array and not indices.is_empty() else vertices.size()) / 3 * mm.instance_count
		total_instances += mm.instance_count
		var upload := _upload(item)
		_check(upload.size() == mm.instance_count * 16, "complete instance upload buffer " + str(item.name))
		if upload.size() != mm.instance_count * 16:
			continue
		buffer_bytes += upload.size() * 4
		dressing[str(item.name)] = mm.instance_count
		var is_leaf := str(item.name).begins_with("ShrubLeaves") or str(item.name).begins_with("HedgeLeaves")
		if is_leaf:
			leaf_count += mm.instance_count
			canopy_triangles += vertices.size() / 3 * mm.instance_count
			leaf_meshes[hash(vertices)] = true
			_check(vertices.size() >= 12 and mm.mesh is ArrayMesh, "pointed folded geometric leaves " + str(item.name))
		for i in mm.instance_count:
			var box: AABB = _transform(upload, i) * mm.mesh.get_aabb()
			all_clear = all_clear and not _blocked(box)
			plot_bounds = plot_bounds and box.position.x >= -13.0 and box.end.x <= 16 and box.position.z >= -10 and box.end.z <= 12
			if is_leaf:
				var leaf_size: float = _transform(upload, i).basis.get_scale().z
				var maximum: float = 0.12 if str(item.name).begins_with("ShrubLeaves") else 0.085
				fine_leaf_scale = fine_leaf_scale and leaf_size <= maximum + 0.00001
				canopy_area += leaf_size * leaf_size
				tallest_leaf = maxf(tallest_leaf, box.end.y)
				if box.position.z > 8.0:
					front_hedge += 1
				if box.position.z < -7.5:
					rear_hedge += 1
	_check(leaf_count >= 20000 and leaf_count <= 80000 and leaf_meshes.size() >= 3 and canopy_triangles < 300000, "bounded fine shrub/hedge foliage retains three silhouettes under 300k actual triangles")
	_check(fine_leaf_scale and canopy_area > 340, "12cm shrub and 8.5cm hedge leaves preserve volumetric coverage without coarse plates")
	_check(front_hedge > 4000 and rear_hedge > 4000, "front and rear leafy border occupancy")
	_check(tallest_leaf >= 1.0 and tallest_leaf <= 1.51, "shrub silhouette height remains natural 0.5..1.5m")
	_check(dressing.get("GroundcoverLeaves", 0) >= 6000 and dressing.get("LeafLitter", 0) >= 300 and dressing.get("DriedSeedheads", 0) >= 200 and dressing.get("WildflowerPetals", 0) >= 300, "groundcover litter dry seedheads and restrained flowers")
	_check(dressing.get("FencePlanks", 0) >= 65 and dressing.get("FencePosts", 0) >= 7 and dressing.get("FenceHardware", 0) >= 100 and dressing.get("FenceRails", 0) >= 12, "weathered board fence includes structural rails posts hardware")
	_check(landscape.has_node("Streetlamp") and landscape.get_node("Streetlamp").position.is_equal_approx(Vector3(-12.9, 0, 5.8)), "roadside streetlamp exact layout without a light")
	_check(all_clear and plot_bounds, "all actual transformed meshes preserve plot and all access routes")
	_check(all_cpu_free and batches <= 48, "GPU batches bounded without per-blade physics lights or cameras")
	print("LANDSCAPE METRICS instances=", total_instances, " triangles=", total_triangles, " multimesh_batches=", batches, " instance_buffer_bytes=", buffer_bytes)
	var grass_count := 0
	var grass_batches := 0
	var grass_meshes := {}
	var cells := {}
	var clear := true
	var bounded := true
	var heights := true
	var color_bins := {}
	var street_edge_blades := 0
	var front_edge_blades := 0
	var middle_blades := 0
	var low_count := 0
	var tall_count := 0
	var low_height_sum := 0.0
	var tall_height_sum := 0.0
	var height_noise := FastNoiseLite.new()
	height_noise.seed = 17321 + 7811
	height_noise.frequency = 0.18
	height_noise.fractal_octaves = 2
	for child in landscape.get_children():
		if not child is MultiMeshInstance3D or not str(child.name).begins_with("Grass"):
			continue
		grass_batches += 1
		var mm: MultiMesh = child.multimesh
		grass_count += mm.instance_count
		grass_meshes[hash(mm.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX])] = true
		var upload := _upload(child)
		if upload.size() != mm.instance_count * 16:
			continue
		for i in mm.instance_count:
			var tr := _transform(upload, i)
			var height_field := height_noise.get_noise_2d(tr.origin.x, tr.origin.z)
			if height_field >= 0.20:
				low_count += 1
				low_height_sum += tr.basis.y.length()
			if height_field <= -0.05:
				tall_count += 1
				tall_height_sum += tr.basis.y.length()
			if tr.origin.x < -11.85: street_edge_blades += 1
			if tr.origin.z > 8.6: front_edge_blades += 1
			if tr.origin.z > 2.8 and tr.origin.z < 3.9: middle_blades += 1
			var box: AABB = tr * mm.mesh.get_aabb()
			clear = clear and not _blocked(box)
			bounded = bounded and box.position.x >= -12.4 and box.end.x <= 2.0 and box.position.z >= -9.0 and box.end.z <= 10.8
			heights = heights and box.size.y >= 0.015 and box.size.y <= 0.551
			var cell := Vector2i(floori(tr.origin.x), floori(tr.origin.z))
			cells[cell] = int(cells.get(cell, 0)) + 1
			var j := i * 16
			var col := Color(upload[j + 12], upload[j + 13], upload[j + 14], upload[j + 15])
			color_bins[Vector3i(int(col.r * 50), int(col.g * 50), int(col.b * 50))] = true
	_check(grass_count >= 30000 and grass_count <= 100000, "bounded real blade count 30k..100k")
	_check(grass_batches >= 4 and grass_meshes.size() >= 4, "different bent tapered blade meshes")
	_check(clear and bounded, "every grass instance mesh bounds preserves routes and garden")
	_check(street_edge_blades > 100 and front_edge_blades > 300, "sparse grass reaches street and front edges without a straight bare-soil moat")
	_check(middle_blades > 2000, "garden foliage remains continuous across the former central path")
	_check(heights, "low and tall grass mesh heights within 0.015..0.55m")
	_check(grass_count == 90000, "all ninety-thousand original grass blades retained")
	_check(low_count > 500 and tall_count > 500 and low_height_sum / maxf(low_count, 1) <= 0.08 and tall_height_sum / maxf(tall_count, 1) >= 0.14, "coherent short-grass clearings preserve tall meadow zones")
	_check(color_bins.size() > 30, "grass muted color variation")
	var minimum := 100000
	var maximum := 0
	for count in cells.values():
		minimum = mini(minimum, count)
		maximum = maxi(maximum, count)
	_check(cells.size() > 160 and maximum > minimum * 2, "coherent nonuniform patch occupancy covers garden")
	var replay: Node3D = source.build(holder, {}, 17321)
	var changed: Node3D = source.build(holder, {}, 17322)
	_check(_fingerprint(landscape) == _fingerprint(replay), "exact same-seed transform and color replay")
	_check(_fingerprint(landscape) != _fingerprint(changed), "different seed changes actual mesh placement")
	holder.free()
	_finish()

func _blocked(box: AABB) -> bool:
	var rect := Rect2(box.position.x, box.position.z, box.size.x, box.size.z)
	return rect.intersects(Rect2(-12.4, 9.0, 18.05, 1.3)) or rect.intersects(Rect2(4.35, 2.0, 1.3, 7.65)) or rect.intersects(Rect2(8, 9, 7, 5)) or rect.intersects(Rect2(2, -9, 11, 11)) or rect.intersects(Rect2(8, 2, 7, 7))

func _upload(node: MultiMeshInstance3D) -> PackedFloat32Array:
	# Dummy rendering discards MultiMesh data. Inspect the actual upload payload in
	# that mode; GPU execution below independently exercises the real buffer.
	var data := node.multimesh.buffer
	if data.is_empty():
		data = node.get_meta("headless_instance_upload", PackedFloat32Array())
	return data

func _transform(data: PackedFloat32Array, instance: int) -> Transform3D:
	var j := instance * 16
	return Transform3D(Basis(Vector3(data[j], data[j + 4], data[j + 8]), Vector3(data[j + 1], data[j + 5], data[j + 9]), Vector3(data[j + 2], data[j + 6], data[j + 10])), Vector3(data[j + 3], data[j + 7], data[j + 11]))

func _fingerprint(node: Node3D) -> Array:
	var data := []
	for child in node.get_children():
		if child is MultiMeshInstance3D:
			data.append(_upload(child).to_byte_array())
			data.append(child.multimesh.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX].to_byte_array())
	return data

func _finish() -> void:
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed, "kind": "resource", "checks": checks}))
	quit(1 if failures > 0 else 0)
