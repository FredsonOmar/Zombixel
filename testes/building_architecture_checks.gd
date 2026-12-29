extends SceneTree
var passed: Array[String] = []
var failed: Array[String] = []
func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)
func run() -> void:
	RenderingServer.render_loop_enabled = false
	create_timer(60).timeout.connect(func(): push_error("BUILDING ARCHITECTURE TIMEOUT"); quit(1))
	var layout = load("res://codigo/mundo/world_layout.gd").new()
	layout.generate(17321)
	var before: String = var_to_str(layout.to_dict())
	var roof_factory: GDScript = load("res://codigo/mundo/building_architecture.gd")
	var hip: ArrayMesh = roof_factory._hip_mesh(Vector2(23.2, 21.2), 2.5)
	var arrays: Array = hip.surface_get_arrays(0)
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var outward: bool = true
	for i in range(0, vertices.size(), 3):
		var centre: Vector3 = (vertices[i] + vertices[i + 1] + vertices[i + 2]) / 3.0
		print("HIP FACE %d centre=%s normal=%s dot=%f" % [i / 3, centre, normals[i], normals[i].dot(centre - Vector3(0, 0.6, 0))])
		outward = outward and normals[i].dot(centre - Vector3(0, 0.6, 0)) > 0
	check(outward, "hip roof has outward visible faces and correctly lit normals rather than an inside-out shell")
	var stream = load("res://codigo/sistema/streamed_environment.gd").new()
	stream.layout = layout
	root.add_child(stream)
	# Initialize the stream without loading chunks into the building fixture.
	var positions: Array[Vector3] = []
	stream.refresh_many(positions)
	var holder := Node3D.new()
	stream.add_child(holder)
	var representatives: Dictionary = {}
	for plan: Dictionary in layout.buildings:
		if not representatives.has(plan.type): representatives[plan.type] = plan
	var profiles: Dictionary = {}
	for kind: String in representatives:
		var plan: Dictionary = representatives[kind]
		stream._build_building(holder, plan)
		var node: Node3D = stream.building_nodes[plan.id]
		var roof: Node3D = node.get_node("Roof")
		var rise: float = _roof_rise(roof)
		if kind == "house": check(rise > 1.5, "houses have a volumetric pitched roof rather than the shared flat slab")
		if kind == "workshop": check(rise > 1.0, "workshops have raised industrial roof geometry instead of house/shop silhouettes")
		if kind == "shop": check(not node.find_children("StoreAwning*", "MeshInstance3D", true, false).is_empty(), "shops have a physical storefront canopy not just a different title")
		if kind == "clinic": check(not node.find_children("ClinicCross*", "MeshInstance3D", true, false).is_empty(), "clinics have distinct medical facade geometry")
		profiles[kind] = _signature(roof)
		var sign: Label3D = node.get_node("BuildingSign")
		var readable_anchor: bool = true
		for decoration: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
			if not str(decoration.name).begins_with("StoreAwning") and not str(decoration.name).begins_with("MedicalFascia"):
				continue
			var local: Vector3 = decoration.to_local(sign.global_position)
			readable_anchor = readable_anchor and not decoration.mesh.get_aabb().grow(0.01).has_point(local)
		check(readable_anchor, "facade signage is not embedded in opaque canopy or fascia " + kind)
		var entry := roof.get_node_or_null("HospitalEntry") as Node3D
		check((entry != null) == (kind == "hospital"), "exclusive hospital wayfinding " + kind)
		if entry:
			check(not sign.visible, "only the canopy carries the hospital name")
			var offset: Vector3 = entry.global_position - plan.entrance
			check(is_zero_approx(offset.x) and offset.z > 0 and offset.y > 3, "canopy marks actual entrance above the door")
			check(entry.find_children("*", "CollisionObject3D", true, false).is_empty(), "hospital entrance remains unobstructed")
			check(entry.get_node("HospitalName").text == plan.title, "canopy preserves hospital name")
			var title: Label3D = entry.get_node("HospitalName")
			var panel: MeshInstance3D = entry.get_node("NamePanel")
			var face: Vector3 = panel.to_local(title.global_position)
			check(face.z > panel.mesh.get_aabb().end.z and title.basis.is_equal_approx(panel.basis), "title clears the inclined panel")
			check(title.font_size * title.pixel_size >= 0.8 and not title.shaded and not title.no_depth_test, "night lettering keeps scale, contrast and occlusion")
			var glyph: StandardMaterial3D = entry.get_node("HBar").material_override
			check(glyph.emission_enabled and glyph.emission_energy_multiplier > 0 and entry.get_node("HStem").material_override == glyph, "hospital H has a luminous finish")
			check(glyph != stream._materials.paint and not stream._materials.paint.emission_enabled, "shared paint remains unlit by the sign")
			check(entry.has_node("HBar") and entry.has_node("HStem"), "hospital letter visible from above")
		stream.focus = plan.position
		stream._update_cutaways()
		check(not roof.is_visible_in_tree() and (not entry or not entry.is_visible_in_tree()), "all roof geometry hides together for interior cutaway " + kind)
		stream.focus = plan.entrance + Vector3(0, 0, 12)
		stream._update_cutaways()
		check(roof.is_visible_in_tree() and (not entry or entry.is_visible_in_tree()), "exterior roof returns after leaving " + kind)
	var house_signatures: Dictionary = {}
	for plan: Dictionary in layout.buildings:
		if plan.type != "house": continue
		if not stream.building_nodes.has(plan.id): stream._build_building(holder, plan)
		# Different footprints alone must not count as different roof topologies.
		var roof: Node3D = stream.building_nodes[plan.id].get_node("Roof")
		house_signatures[roof.get_meta("architecture_shape")] = true
		if house_signatures.size() >= 3: break
	check(house_signatures.size() >= 3, "one residential district contains at least three actual roof shapes not recolours")
	check(before == var_to_str(layout.to_dict()), "architecture changes leave geography room plans loot and saved layout untouched")
	var id: String = str(representatives.house.id)
	var original: String = _signature(stream.building_nodes[id].get_node("Roof"))
	stream.building_nodes[id].free()
	stream.building_nodes.erase(id)
	stream._build_building(holder, representatives.house)
	check(_signature(stream.building_nodes[id].get_node("Roof")) == original, "unload and reconstruction preserve deterministic architecture for the same seed and building")
	stream.free()
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
func _roof_rise(node: Node3D) -> float:
	var low: float = INF
	var high: float = -INF
	var meshes: Array[Node] = node.find_children("*", "MeshInstance3D", true, false)
	if node is MeshInstance3D: meshes.append(node)
	for mesh: MeshInstance3D in meshes:
		var box: AABB = mesh.mesh.get_aabb()
		var transform: Transform3D = node.global_transform.affine_inverse() * mesh.global_transform
		var bounds: AABB = transform * box
		low = minf(low, bounds.position.y)
		high = maxf(high, bounds.end.y)
	return high - low
func _signature(node: Node3D) -> String:
	var parts: Array = []
	var meshes: Array[Node] = node.find_children("*", "MeshInstance3D", true, false)
	if node is MeshInstance3D: meshes.append(node)
	for mesh: MeshInstance3D in meshes:
		parts.append([mesh.mesh.get_aabb(), node.global_transform.affine_inverse() * mesh.global_transform])
	return var_to_str(parts)
