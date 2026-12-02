extends SceneTree
## CPU/resource checks only; these are not renderer or visual acceptance tests.
## Contract: each direct plant root carries bed, variant and species metadata.
const CONFIG := "res://dados/mundo/garden_structure.json"
const HELPER := "res://codigo/mundo/residencial/residential_garden_structure.gd"
const SCENE := "res://cenas/prototipos/residential_quality.tscn"
const ROOT_NAME := "ResidentialGardenStructure"
const EPS := 0.002
var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)

func finish() -> void:
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed, "kind": "resource"}))
	quit(0 if failed.is_empty() else 1)

# Compare the entire live scene, including identities and material bindings.
func snapshot(node: Node) -> Array:
	var row: Array = [node.get_instance_id(), node.name, node.get_parent().get_instance_id() if node.get_parent() else 0]
	if node is Node3D:
		row.append_array([(node as Node3D).transform, (node as Node3D).visible])
	if node is MeshInstance3D:
		var m := node as MeshInstance3D
		row.append_array([m.mesh, m.material_override])
		if m.mesh != null:
			for i in m.mesh.get_surface_count():
				row.append(m.get_active_material(i))
	if node is MultiMeshInstance3D:
		var m := node as MultiMeshInstance3D
		row.append_array([m.multimesh, m.material_override])
		if m.multimesh != null:
			row.append_array([m.multimesh.mesh, m.multimesh.instance_count, m.multimesh.visible_instance_count])
			if DisplayServer.get_name() == "headless":
				row.append(m.get_meta("headless_instance_upload", null))
			else:
				row.append(RenderingServer.multimesh_get_buffer(m.multimesh.get_rid()))
	var rows: Array = [row]
	for child: Node in node.get_children():
		rows.append_array(snapshot(child))
	return rows

func instance_pose(data: PackedFloat32Array, index: int) -> Transform3D:
	var j: int = index * 12
	return Transform3D(Basis(Vector3(data[j],data[j+4],data[j+8]), Vector3(data[j+1],data[j+5],data[j+9]), Vector3(data[j+2],data[j+6],data[j+10])), Vector3(data[j+3],data[j+7],data[j+11]))

# The bounds are the union of actual visible mesh resources, in scene space.
func inspect(scene: Node3D, holder: Node3D, plants: Array) -> Dictionary:
	var errors: Array[String] = []
	var actual: Array[Node] = []
	var counts := {"back": 0, "island": 0, "front": 0}
	var species := {}
	for child: Node in holder.get_children():
		if child.has_meta("bed"):
			actual.append(child)
	if actual.size() != plants.size():
		errors.append("Actual direct plant-root count differs from configuration")
	for i in plants.size():
		var item: Variant = plants[i]
		if not item is Dictionary or not item.has_all(["bed", "variant", "x", "z", "height", "yaw"]):
			errors.append("Invalid configuration entry %d" % i)
			continue
		var valid: bool = counts.has(item.bed) and item.variant is String
		for key: String in ["x", "z", "height", "yaw"]:
			valid = valid and typeof(item[key]) in [TYPE_INT, TYPE_FLOAT] and is_finite(float(item[key]))
		if not valid or float(item.height) <= 0.0:
			errors.append("Invalid configuration values %d" % i)
			continue
		var name_string: String = "%s_%s_%02d" % [item.bed, item.variant, i]
		var plant: Node3D = holder.get_node_or_null(name_string) as Node3D
		if plant == null or not plant.has_meta("bed"):
			errors.append("Missing plant root " + name_string)
			continue
		var sp: String = str(plant.get_meta("species", ""))
		if plant.get_meta("bed", "") != item.bed or plant.get_meta("variant", "") != item.variant or sp != str(item.get("species", "searsia_lucida")):
			errors.append("Metadata mismatch " + name_string)
		counts[item.bed] += 1
		species[sp] = int(species.get(sp, 0)) + 1
		if plant.get_meta("authored_canopy", false) != true or int(plant.get_meta("canopy_index", -1)) != i:
			errors.append("Authored canopy metadata mismatch " + name_string)
		var nodes: Array[Node] = plant.find_children("*", "MultiMeshInstance3D", true, false)
		var leaf_count: int = 0
		var branch_count: int = 0
		var has_bounds: bool = false
		var full_bounds: AABB = AABB()
		for node: Node in nodes:
			var batch: MultiMeshInstance3D = node as MultiMeshInstance3D
			var mm: MultiMesh = batch.multimesh
			if mm == null or mm.mesh == null or batch.material_override == null or batch.gi_mode != GeometryInstance3D.GI_MODE_DISABLED:
				errors.append("Missing batch mesh/material or mismatched GI " + name_string)
				continue
			var data: PackedFloat32Array = PackedFloat32Array()
			if DisplayServer.get_name() == "headless":
				var upload: Variant = batch.get_meta("headless_instance_upload", null)
				if upload is PackedFloat32Array:
					data = upload
			else:
				data = RenderingServer.multimesh_get_buffer(mm.get_rid())
			if mm.transform_format != MultiMesh.TRANSFORM_3D or mm.use_colors or mm.use_custom_data or data.size() != mm.instance_count * 12 or not batch.is_visible_in_tree():
				errors.append("Incomplete or invisible exact instance payload " + name_string)
				continue
			var relative: Transform3D = scene.global_transform.affine_inverse() * batch.global_transform
			for instance: int in mm.instance_count:
				var world: Transform3D = relative * instance_pose(data, instance)
				var box: AABB = world * mm.mesh.get_aabb()
				if not world.is_finite() or not box.position.is_finite() or not box.size.is_finite():
					errors.append("Nonfinite instance geometry " + name_string)
					continue
				full_bounds = full_bounds.merge(box) if has_bounds else box
				has_bounds = true
			if String(batch.name).begins_with("Leaves_"):
				leaf_count += mm.instance_count
				var material: StandardMaterial3D = batch.material_override as StandardMaterial3D
				if material == null or material.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED or material.cull_mode != BaseMaterial3D.CULL_DISABLED or material.albedo_texture == null:
					errors.append("Leaf PBR or opacity incorrect " + name_string)
				var arrays: Array = mm.mesh.surface_get_arrays(0)
				var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
				if uv.size() < 100:
					errors.append("Leaf mesh is not traced row geometry " + name_string)
			else:
				branch_count += mm.instance_count
		if nodes.size() != 5 or leaf_count <= 0 or branch_count <= 0:
			errors.append("Incomplete authored leaf/branch batches " + name_string)
		var expected_leaves: int = 2106 if item.bed == "back" else (1178 if item.bed == "island" else 642)
		var expected_branches: int = 49 if item.bed == "back" else (35 if item.bed == "island" else 25)
		if leaf_count != expected_leaves or branch_count != expected_branches:
			errors.append("Exact authored leaf/branch inventory differs " + name_string)
		if not has_bounds or absf(full_bounds.position.y - 0.025) > EPS or full_bounds.position.x < -12.4 - EPS or full_bounds.end.x > 2.0 + EPS or full_bounds.position.z < -9.0 - EPS or full_bounds.end.z > 9.0 + EPS:
			errors.append("Actual complete geometry is not grounded or exceeds garden bounds " + name_string)
		var scene_origin: Vector3 = (scene.global_transform.affine_inverse() * plant.global_transform).origin
		if absf(scene_origin.y - 0.025) > EPS or absf(scene_origin.x - float(item.x)) > EPS or absf(scene_origin.z - float(item.z)) > EPS:
			errors.append("Plant origin and ground mismatch " + name_string)
	return {"errors": errors, "counts": counts, "species": species, "actual": actual.size()}

func _run() -> void:
	var packed := load(SCENE) as PackedScene
	if packed == null:
		check(false, "reference scene applies authored garden structure")
		finish()
		return
	var scene := packed.instantiate() as Node3D
	if scene == null:
		check(false, "reference scene applies authored garden structure")
		finish()
		return
	scene.set("garden_variant", "Original")
	root.add_child(scene)
	current_scene = scene
	await process_frame
	await process_frame
	var landscape := scene.get_node_or_null("ResidentialLandscape") as Node3D
	var roots := scene.find_children(ROOT_NAME, "", true, false)
	var present := landscape != null and roots.size() == 1 and roots[0] is Node3D and roots[0].get_parent() == landscape
	check(present, "reference scene applies authored garden structure")
	if not present:
		current_scene = null
		scene.free()
		finish()
		return
	var holder := roots[0] as Node3D
	var original_grass_ok: bool = true
	var original_grass_count: int = 0
	for index: int in 6:
		var grass: MultiMeshInstance3D = landscape.get_node_or_null("GrassBlades%d" % index) as MultiMeshInstance3D
		if grass == null or grass.multimesh == null:
			original_grass_ok = false
			continue
		original_grass_ok = original_grass_ok and grass.visible and grass.is_visible_in_tree()
		original_grass_count += grass.multimesh.instance_count
		if DisplayServer.get_name() != "headless":
			original_grass_ok = original_grass_ok and not RenderingServer.multimesh_get_buffer(grass.multimesh.get_rid()).is_empty()
	check(original_grass_ok and original_grass_count == 90000, "canonical composition retains all six original visible grass batches and actual instance payload")
	check(holder.get_meta("garden_structure_complete", false) == true, "canonical root reports completed construction")
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(CONFIG)) if FileAccess.file_exists(CONFIG) else null
	var config_ok: bool = parsed is Dictionary and parsed.get("plants") is Array and not parsed.plants.is_empty()
	check(config_ok, "configuration contains authored plants")
	var helper := load(HELPER) as Script
	var helper_ok := helper != null and helper.has_method("apply")
	check(helper_ok, "production static apply helper is available")
	check(scene.get_node_or_null("ResidentialSite") != null and scene.get_node_or_null("DetailedResidence") != null and scene.get_node_or_null("ResidentialInspectionCamera") is Camera3D and landscape.get_node_or_null("FencePlanks") != null and landscape.get_node_or_null("FencePosts") != null and landscape.get_node_or_null("FenceRails") != null, "site, house, fence and camera remain present")
	var first_result: Dictionary = {}
	if config_ok:
		first_result = inspect(scene, holder, parsed.plants)
		for error: String in first_result.errors:
			print("AUTHORED CANOPY DETAIL ", error)
		check(first_result.errors.is_empty() and first_result.actual == parsed.plants.size(), "actual plant inventory, species, visible geometry, bounds and material bindings match composition")
		check(first_result.counts.back > 0 and first_result.counts.island > 0 and first_result.counts.front > 0, "actual plants cover all three beds")
		print("RESOURCE METRICS ", JSON.stringify({"plants": first_result.actual, "beds": first_result.counts, "species": first_result.species}))
	if helper_ok:
		var before := snapshot(scene)
		var first: Variant = helper.apply(scene)
		var second: Variant = helper.apply(scene)
		var again := scene.find_children(ROOT_NAME, "", true, false)
		check(first == true and second == true and again.size() == 1 and again[0] == holder and snapshot(scene) == before, "repeat applications preserve entire scene and resource identities")
	current_scene = null
	scene.free()
	var rebuilt := packed.instantiate() as Node3D
	if rebuilt == null:
		check(false, "independent canonical rebuild preserves composition")
		finish()
		return
	rebuilt.set("garden_variant", "Original")
	root.add_child(rebuilt)
	current_scene = rebuilt
	await process_frame
	await process_frame
	var rebuilt_roots := rebuilt.find_children(ROOT_NAME, "", true, false)
	var rebuilt_holder := rebuilt.get_node_or_null("ResidentialLandscape/" + ROOT_NAME) as Node3D
	var rebuilt_ok: bool = rebuilt_holder != null and rebuilt_roots.size() == 1 and config_ok
	if rebuilt_ok:
		var result := inspect(rebuilt, rebuilt_holder, parsed.plants)
		rebuilt_ok = result.errors.is_empty() and result.actual == parsed.plants.size() and result.counts == first_result.get("counts") and result.species == first_result.get("species") and rebuilt_holder.get_meta("garden_structure_complete", false) == true
	check(rebuilt_ok, "independent canonical rebuild preserves actual composition and geometry")
	current_scene = null
	rebuilt.free()
	finish()
