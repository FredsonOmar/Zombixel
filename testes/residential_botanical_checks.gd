extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print("PASS " if ok else "FAIL ", label)

func _run() -> void:
	var path := "res://codigo/mundo/residencial/residential_botanical_detail.gd"
	check(ResourceLoader.exists(path), "scanned botanical planting module exists")
	if not ResourceLoader.exists(path):
		finish()
		return
	var holder := Node3D.new()
	root.add_child(holder)
	var planting: Node3D = load(path).build(holder, 17321)
	var types := {}
	var material_maps := true
	var mipmapped := true
	var grass_cutoff := true
	var grass_coverage := true
	var other_cutouts := true
	var grass_count := 0
	var clear := true
	var oriented := true
	var shrub_source: Node3D = load("res://assets/residential_quality/plants/shrub_02/shrub_02_1k.gltf").instantiate()
	var shrub_variants := shrub_source.find_children("*", "MeshInstance3D", true, false)
	var count := 0
	var triangles := 0
	for batch: MultiMeshInstance3D in planting.find_children("*", "MultiMeshInstance3D", true, false):
		var species: String = batch.get_meta("species")
		types[species] = true
		var mat: StandardMaterial3D = batch.material_override
		if species == "grass_medium_02":
			grass_count += batch.multimesh.instance_count
			grass_cutoff = grass_cutoff and is_equal_approx(mat.alpha_scissor_threshold, 0.10)
			grass_coverage = grass_coverage and mat.alpha_antialiasing_mode == BaseMaterial3D.ALPHA_ANTIALIASING_ALPHA_TO_COVERAGE and is_equal_approx(mat.alpha_antialiasing_edge, 0.035) and mat.alpha_antialiasing_edge < mat.alpha_scissor_threshold
		else:
			other_cutouts = other_cutouts and is_equal_approx(mat.alpha_scissor_threshold, 0.42) and mat.alpha_antialiasing_mode == BaseMaterial3D.ALPHA_ANTIALIASING_OFF
		material_maps = material_maps and mat != null and mat.albedo_texture != null and mat.normal_enabled and mat.normal_texture != null and mat.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		for map: Texture2D in [mat.albedo_texture, mat.normal_texture, mat.roughness_texture]:
			mipmapped = mipmapped and map.get_image().has_mipmaps()
		var data: PackedFloat32Array = batch.get_meta("headless_instance_upload", batch.multimesh.buffer)
		for i in batch.multimesh.instance_count:
			var j := i * 16
			var transform := Transform3D(Basis(Vector3(data[j], data[j + 4], data[j + 8]), Vector3(data[j + 1], data[j + 5], data[j + 9]), Vector3(data[j + 2], data[j + 6], data[j + 10])), Vector3(data[j + 3], data[j + 7], data[j + 11]))
			var box: AABB = transform * batch.multimesh.mesh.get_aabb()
			if species == "shrub_02":
				var variant := str(batch.name).get_slice("_", str(batch.name).count("_")).to_int()
				var remaining: Basis = transform.basis * shrub_variants[variant].basis.inverse()
				oriented = oriented and remaining.y.normalized().dot(Vector3.UP) > 0.999
			var rect := Rect2(box.position.x, box.position.z, box.size.x, box.size.z)
			clear = clear and not rect.intersects(Rect2(-12.4, 9.0, 18.05, 1.3)) and box.position.x >= -12.4 and box.end.x <= 2.0 and box.position.z >= -9 and box.end.z <= 10.8
		count += batch.multimesh.instance_count
		var arrays: Array = batch.multimesh.mesh.surface_get_arrays(0)
		triangles += (arrays[Mesh.ARRAY_INDEX].size() / 3) * batch.multimesh.instance_count
	check(types.has("shrub_02") and types.has("fern_02") and types.has("periwinkle_plant") and types.has("grass_medium_02"), "four genuinely different scanned species retain separate silhouettes")
	check(types.has("searsia_lucida"), "broad woody crowns add a distinct taller botanical layer rather than more repeated grass")
	check(material_maps, "real source colour and normal maps use depth-writing cutout foliage")
	check(mipmapped, "all actual botanical colour normal and packed roughness maps retain mipmaps")
	check(grass_count == 300 and grass_cutoff, "all 300 original grass plants use the visibility-restoring alpha cutoff")
	check(grass_count == 300 and grass_coverage, "grass uses alpha to coverage with its edge strictly below the cutoff")
	check(other_cutouts and mipmapped, "non-grass cutoff and disabled alpha antialiasing stay unchanged with every botanical mipmap preserved")
	check(oriented, "variant local rotation is preserved while showroom translations are discarded")
	check(clear, "all complete transformed plants preserve garden bounds and clear approach")
	check(count >= 300 and count <= 900 and triangles < 2200000, "scanned plant density and actual triangle cost are bounded")
	check(planting.find_children("*", "CollisionObject3D", true, false).is_empty(), "decorative botany adds no per-plant physics")
	print("BOTANICAL METRICS instances=", count, " triangles=", triangles, " species=", types.size())
	holder.free()
	shrub_source.free()
	finish()

func finish() -> void:
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed, "kind": "resource"}))
	quit(0 if failed.is_empty() else 1)
