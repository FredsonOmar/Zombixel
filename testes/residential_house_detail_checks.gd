extends SceneTree

var checks := 0
var failures := 0
var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func _check(condition: bool, message: String) -> void:
	checks += 1
	if condition:
		passed.append(message)
		print("PASS: ", message)
	else:
		failed.append(message)
		failures += 1
		print("FAIL: ", message)

func _run() -> void:
	var path := "res://codigo/mundo/residencial/residential_house_detail.gd"
	_check(ResourceLoader.exists(path), "residential builder exists")
	if not ResourceLoader.exists(path):
		_finish()
		return
	var builder = load(path)
	var parent := Node3D.new()
	parent.name = "CallerOwned"
	root.add_child(parent)
	var sentinel := Node3D.new()
	sentinel.name = "ExistingContent"
	parent.add_child(sentinel)
	var materials := {}
	for key in ["siding", "trim", "roof", "wood", "foundation", "concrete", "asphalt", "soil", "glass", "metal", "brick", "rust", "gravel", "bark"]:
		var material := StandardMaterial3D.new()
		var swatches := {"siding": Color("e6dfbf"), "trim": Color("e6e1d2"), "roof": Color("383a3b"), "wood": Color("4b4438"), "foundation": Color("827e72"), "concrete": Color("96958d"), "glass": Color("233846"), "metal": Color("656c69")}
		material.albedo_color = swatches.get(key, Color(0.4, 0.35, 0.3))
		material.roughness = 0.14 if key == "glass" else 0.85
		materials[key] = material
	# This suite retains its original shell-only collision and mesh contract.
	# The default furnished build is exercised by residential_interior_checks.gd.
	var house: Node3D = builder.build(parent, materials, false)
	_check(house != null and house.name == "DetailedResidence", "public API returns named residence")
	_check(house.get_parent() == parent and sentinel.get_parent() == parent, "caller ownership and existing content preserved")
	_check(parent.get_child_count() == 2, "builder appends only its root")
	await physics_frame
	await physics_frame
	var all_nodes := house.find_children("*", "", true, false)
	var forbidden := 0
	var mesh_count := 0
	var bounds := AABB()
	var first := true
	var triangles := 0
	var wrong_winding := 0
	var collider_mismatch := 0
	var missing_tangents := 0
	for node in all_nodes:
		if node is Camera3D or node is Light3D or node is WorldEnvironment:
			forbidden += 1
		if node is MeshInstance3D and node.mesh != null:
			mesh_count += 1
			var local_bounds: AABB = house.global_transform.affine_inverse() * node.global_transform * node.mesh.get_aabb()
			bounds = local_bounds if first else bounds.merge(local_bounds)
			first = false
			if node.mesh is ArrayMesh:
				for surface in range(node.mesh.get_surface_count()):
					var arrays: Array = node.mesh.surface_get_arrays(surface)
					var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
					var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
					var indices := PackedInt32Array()
					if arrays[Mesh.ARRAY_INDEX] != null:
						indices = arrays[Mesh.ARRAY_INDEX]
					if arrays[Mesh.ARRAY_TANGENT] == null or arrays[Mesh.ARRAY_TANGENT].size() != vertices.size() * 4:
						missing_tangents += 1
					else:
						var tangents: PackedFloat32Array = arrays[Mesh.ARRAY_TANGENT]
						for v in range(vertices.size()):
							var tangent := Vector3(tangents[v * 4], tangents[v * 4 + 1], tangents[v * 4 + 2])
							if absf(tangent.dot(normals[v])) > 0.025 or tangent.length() < 0.95:
								missing_tangents += 1
								break
					var count := indices.size() if not indices.is_empty() else vertices.size()
					for k in range(0, count, 3):
						var a := indices[k] if not indices.is_empty() else k
						var b := indices[k + 1] if not indices.is_empty() else k + 1
						var c := indices[k + 2] if not indices.is_empty() else k + 2
						var cross := (vertices[b] - vertices[a]).cross(vertices[c] - vertices[a])
						if cross.length_squared() > 0.0000000001:
							triangles += 1
							if cross.dot(normals[a]) > 0.000001:
								wrong_winding += 1
		if node is CollisionShape3D and node.shape is BoxShape3D:
			var visual := node.get_parent().get_parent() as MeshInstance3D
			if visual == null or not visual.mesh is BoxMesh or not node.shape.size.is_equal_approx(visual.mesh.size):
				collider_mismatch += 1
	_check(forbidden == 0, "geometry only: no light, camera or environment")
	_check(mesh_count > 40 and triangles > 10000, "substantial batched geometric detail, not bare primitives")
	_check(bounds.position.x >= 1.1 and bounds.end.x <= 15.9 and bounds.position.z >= -9.9 and bounds.end.z <= 9.9, "geometry respects fixed dwelling footprint plus construction overhangs")
	_check(bounds.position.y <= -0.2 and bounds.end.y >= 9.45 and bounds.end.y < 10.1, "foundation and nine-and-a-half metre ridge exist")
	_check(wrong_winding == 0 and triangles > 0, "custom geometry uses Godot clockwise winding against outward normals")
	_check(missing_tangents == 0, "custom surfaces provide tangent frames for caller PBR normal maps")
	_check(collider_mismatch == 0, "every box collider matches its rendered solid, no invisible sealing boxes")
	var low_sum := 0.0
	var high_sum := 0.0
	var low_count := 0
	var high_count := 0
	var localized_materials := true
	for batch: MeshInstance3D in house.get_node("Clapboard").find_children("*", "MeshInstance3D", true, false):
		for surface in batch.mesh.get_surface_count():
			var arrays: Array = batch.mesh.surface_get_arrays(surface)
			var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var colors = arrays[Mesh.ARRAY_COLOR]
			var material: Material = batch.mesh.surface_get_material(surface)
			localized_materials = localized_materials and material != materials.siding and material.vertex_color_use_as_albedo
			if not colors is PackedColorArray or colors.size() != vertices.size(): continue
			for index in vertices.size():
				var luminance: float = (colors[index].r + colors[index].g + colors[index].b) / 3.0
				if vertices[index].y < 0.9:
					low_sum += luminance
					low_count += 1
				if vertices[index].y > 2.0 and vertices[index].y < 2.8:
					high_sum += luminance
					high_count += 1
	_check(low_count > 100 and high_count > 100 and low_sum / maxf(low_count, 1) < high_sum / maxf(high_count, 1) - 0.025, "actual siding vertices carry localized rain splash wear near the foundation")
	_check(localized_materials and not materials.siding.vertex_color_use_as_albedo and materials.siding.next_pass == null, "weathering applies to house-local material copies without mutating caller palette")
	var floating_pipe_vertices := 0
	var drain := house.get_node_or_null("Drainage")
	if drain != null:
		for mesh_node in drain.find_children("*", "MeshInstance3D", true, false):
			for surface in range(mesh_node.mesh.get_surface_count()):
				var vertices: PackedVector3Array = mesh_node.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]
				for point in vertices:
					if point.y > 0.45 and point.y < 0.90:
						var on_main := (absf(point.x - 2) < 0.14 or absf(point.x - 13) < 0.14) and point.z >= -9 and point.z <= 2
						var on_garage := (absf(point.x - 8) < 0.14 or absf(point.x - 15) < 0.14) and point.z >= 2 and point.z <= 9
						if not on_main and not on_garage:
							floating_pipe_vertices += 1
	_check(drain != null and floating_pipe_vertices == 0, "downpipes are mounted against actual wall surfaces rather than floating under overhang corners")
	var roof := house.get_node_or_null("Roof")
	_check(roof != null, "roof geometry grouped under Roof")
	# Independently recorded source interiors, not bounds inferred from the builder.
	var scan_origins: Array[Vector2] = [Vector2(827, 134), Vector2(323, 540), Vector2(470, 428), Vector2(253, 890), Vector2(743, 883), Vector2(288, 57), Vector2(778, 428), Vector2(442, 883), Vector2(547, 57), Vector2(183, 351), Vector2(281, 967), Vector2(449, 134)]
	var roof_uvs := 0
	var roof_uvs_inside := true
	var interiors_used := {}
	for batch: MeshInstance3D in roof.find_children("*", "MeshInstance3D", true, false):
		if not str(batch.name).begins_with("Roof") or str(batch.name) == "RoofUnderlayDetailBatch" or not batch.mesh is ArrayMesh: continue
		for uv: Vector2 in batch.mesh.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV]:
			roof_uvs += 1
			var inside := false
			var pixel := uv * 1024.0
			for index: int in scan_origins.size():
				var origin: Vector2 = scan_origins[index]
				if pixel.x >= origin.x and pixel.x <= origin.x + 20 and pixel.y >= origin.y and pixel.y <= origin.y + 22:
					inside = true
					interiors_used[index] = true
			roof_uvs_inside = roof_uvs_inside and inside
	_check(roof_uvs > 1000 and roof_uvs_inside, "shingle tops edges and ridge caps all sample seam-free source interiors")
	_check(interiors_used.size() == 12, "both roofs distribute twelve independent photographic interiors instead of repeating one source lobe")
	var underlays := 0
	var underlay_clearance := true
	for batch: MeshInstance3D in roof.find_children("RoofUnderlayDetailBatch", "MeshInstance3D", true, false):
		underlays += 1
		var peak: float = 9.5 if batch.get_parent() != roof else 4.65
		var ridge: float = 7.5 if batch.get_parent() != roof else 11.5
		var pitch: float = 3.4 / 5.5 if batch.get_parent() != roof else 1.65 / 3.5
		for point: Vector3 in batch.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
			var gap: float = (point.y - peak + pitch * absf(point.x - ridge)) / sqrt(1.0 + pitch * pitch)
			underlay_clearance = underlay_clearance and gap > 0.0029 and gap < 0.0031
		var mat: StandardMaterial3D = batch.get_active_material(0)
		underlay_clearance = underlay_clearance and mat.transparency == BaseMaterial3D.TRANSPARENCY_DISABLED and mat.albedo_color.get_luminance() < 0.12 and mat.roughness > 0.9
	_check(underlays == 2 and underlay_clearance, "both roofs have opaque dark underlayment above timber and below all shingle courses")
	var rake_samples := 0
	var rake_above := -1000.0
	var rake_worst := Vector3.ZERO
	for batch: MeshInstance3D in roof.get_node("MainRoofAssembly/Roof").find_children("*", "MeshInstance3D", true, false):
		if not str(batch.name) in ["TrimDetailBatch", "MetalDetailBatch"]: continue
		var vertices: PackedVector3Array = batch.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		for point in vertices:
			# The eave fascia extends outside the covered x range; only a
			# point under actual shingles can penetrate their receiver plane.
			if point.x < 1.52 or point.x > 13.48: continue
			if minf(absf(point.z - 2.48), absf(point.z + 9.48)) > 0.10: continue
			var normal := Vector3((-1.0 if point.x < 7.5 else 1.0) * (3.4 / 5.5), 1, 0).normalized()
			var above: float = (point - Vector3(7.5, 9.5, point.z)).dot(normal)
			if above > rake_above:
				rake_above = above
				rake_worst = point
			rake_samples += 1
	print("RAKE CLEARANCE samples=", rake_samples, " max_above=", rake_above, " worst=", rake_worst)
	_check(rake_samples > 20 and rake_above <= 0.005, "rake trim and metal flashing stay below the shingle plane without white penetration flecks")
	var corner_samples := 0
	var corner_above := -1000.0
	var trim_batch := house.get_node("Joinery/TrimDetailBatch") as MeshInstance3D
	for point: Vector3 in trim_batch.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
		if point.y > 5.7:
			corner_above = maxf(corner_above, point.y - (9.5 - absf(point.z + 3.5) * 3.4 / 5.5))
			corner_samples += 1
		elif point.y > 2.6 and point.z > 8.8 and (point.x < 8.2 or point.x > 14.8):
			corner_above = maxf(corner_above, point.y - (4.65 - absf(point.x - 11.5) * 1.65 / 3.5))
			corner_samples += 1
	print("CORNER CLEARANCE samples=", corner_samples, " max_above=", corner_above)
	_check(corner_samples > 20 and corner_above <= 0.005, "wall corner boards terminate below both actual sloped roofs rather than piercing the shingles")
	if roof != null:
		var roof_render_count := 0
		var marked := true
		for node in roof.find_children("*", "MeshInstance3D", true, false):
			roof_render_count += 1
			marked = marked and node.is_in_group("roof_cutaway") and node.get_meta("cutaway", false)
		_check(roof_render_count >= 6 and marked, "every roof renderer marked for cutaway")
	for group in ["Clapboard", "Joinery", "Drainage", "Entry", "GarageDoor"]:
		var node := house.get_node_or_null(group)
		_check(node != null and node.get_child_count() > 0, "constructed architectural detail: " + group)
	var space := root.world_3d.direct_space_state
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.28
	capsule.height = 1.8
	var motion := PhysicsShapeQueryParameters3D.new()
	motion.shape = capsule
	motion.transform = Transform3D(Basis.IDENTITY, Vector3(5, 1.24, 3.4))
	motion.motion = Vector3(0, 0, -2.9)
	var travel := space.cast_motion(motion)
	_check(travel.size() == 2 and travel[0] > 0.99, "actual capsule traverses open main doorway without invisible wall")
	_check(not _ray(space, Vector3(5, 1.4, 3), Vector3(5, 1.4, 0.5)), "main door visually open clearance is physically unobstructed")
	_check(_ray(space, Vector3(2.8, 1.3, 3), Vector3(2.8, 1.3, 1)), "solid front wall blocks traversal beside doorway")
	_check(_ray(space, Vector3(7.5, 1.3, -10), Vector3(7.5, 1.3, -8)), "rear shell wall has physical thickness")
	_check(not _ray(space, Vector3(6, 1.4, 0.5), Vector3(6, 1.4, -7.5)), "interior is hollow rather than a filled house volume")
	_check(_ray(space, Vector3(6, 1, -2), Vector3(6, -1, -2)), "ground slab physically supports interior")
	_check(_ray(space, Vector3(6, 4, -2), Vector3(6, 2.8, -2)), "second-storey slab physically exists")
	_check(_ray(space, Vector3(11.5, 1.3, 10), Vector3(11.5, 1.3, 8)), "closed panelled garage door collider matches visible door")
	print("HOUSE GEOMETRY: ", mesh_count, " renderers, ", triangles, " custom triangles, bounds ", bounds)
	if "--house-preview" in OS.get_cmdline_user_args():
		await _diagnostic_preview(parent)
	parent.queue_free()
	await process_frame
	_finish()

func _ray(space: PhysicsDirectSpaceState3D, from: Vector3, to: Vector3) -> bool:
	return not space.intersect_ray(PhysicsRayQueryParameters3D.create(from, to)).is_empty()

## Optional isolated diagnostic, NOT visual acceptance of the integrated project.
## Run only from the worker project; never writes assets or scenes into the game.
func _diagnostic_preview(parent: Node3D) -> void:
	if not "/.regression/state/residential-house-worker/" in ProjectSettings.globalize_path("res://").replace("\\", "/"):
		print("HOUSE DIAGNOSTIC BLOCKED: preview writes are restricted to the owned worker project")
		return
	root.size = Vector2i(1280, 960)
	var world := WorldEnvironment.new()
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color("a9b5b9")
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("c0cedd")
	environment.ambient_light_energy = 0.65
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	environment.ssao_enabled = true
	world.environment = environment
	parent.add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-44, -37, 0)
	sun.light_color = Color("fff1d9")
	sun.light_energy = 1.6
	sun.shadow_enabled = true
	parent.add_child(sun)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 25.0
	parent.add_child(camera)
	camera.position = Vector3(-18, 19, 28)
	camera.look_at(Vector3(7.5, 3.3, -0.5))
	camera.current = true
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(48, 48)
	ground.mesh = plane
	ground.position = Vector3(5, -0.38, 0)
	var ground_material := StandardMaterial3D.new()
	ground_material.albedo_color = Color("878e76")
	ground.material_override = ground_material
	parent.add_child(ground)
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	var result := image.save_png("res://diagnostic-house.png")
	print("HOUSE DIAGNOSTIC FRAME: ", result, " — not integrated visual acceptance")

func _finish() -> void:
	print("RESIDENTIAL HOUSE RESULT: ", checks, " checks, ", failures, " failures")
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(1 if failures > 0 else 0)
