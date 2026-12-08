extends RefCounted
## Catalog-only extraction of actual runtime procedural building meshes.
## Does not run gameplay tests or modify production scenes/models.

static func export_and_capture(tree: SceneTree, game: Node, output_dir: String) -> bool:
	var layout = game.campaign.layout
	var stream := load("res://codigo/sistema/streamed_environment.gd").new() as Node3D
	stream.layout = layout
	game.add_child(stream)
	var representatives: Dictionary = {}
	for plan: Dictionary in layout.buildings:
		if not representatives.has(plan.type): representatives[plan.type] = plan
	var points: Array[Vector3] = []
	for plan: Dictionary in representatives.values():
		points.append(plan.entrance + Vector3(0, 0, 10))
	stream.refresh_many(points, true)
	var manifest: Array[Dictionary] = []
	for kind: String in representatives:
		var plan: Dictionary = representatives[kind]
		var source: Node3D = stream.building_nodes[plan.id]
		var model := Node3D.new()
		model.name = "Campaign_" + kind
		var mesh_count: int = 0
		for node: Node in source.find_children("*", "MeshInstance3D", true, false):
			if not node.is_visible_in_tree() or node.mesh == null: continue
			var copy := MeshInstance3D.new()
			copy.name = node.name
			copy.mesh = node.mesh
			copy.transform = source.global_transform.affine_inverse() * node.global_transform
			for surface in range(copy.mesh.get_surface_count()):
				var material: Material = node.get_active_material(surface)
				if material is StandardMaterial3D:
					material = material.duplicate()
					# glTF has no Godot world-triplanar mapping. Keep the real
					# geometry/tint and label this browser PBR approximation.
					if material.uv1_triplanar: material.albedo_texture = null
				copy.set_surface_override_material(surface, material)
			model.add_child(copy)
			copy.owner = model
			mesh_count += 1
		if mesh_count == 0:
			push_error("Empty campaign model: " + kind)
			model.free()
			stream.free()
			return false
		var document := GLTFDocument.new()
		var state := GLTFState.new()
		var error: Error = document.append_from_scene(model, state)
		var slug: String = "campaign-" + kind
		if error == OK: error = document.write_to_filesystem(state, output_dir.path_join(slug + ".glb"))
		model.free()
		if error != OK:
			push_error("Campaign export failed: %s / %s" % [slug, error_string(error)])
			stream.free()
			return false
		manifest.append({"slug": slug, "label": plan.title, "file": slug + ".glb", "meshes": mesh_count, "description": "Modelo procedural real da campanha; materiais PBR aproximados (sem triplanar Godot)", "source": "streamed_environment.gd / world_layout.gd::CATALOG", "kind": kind})
	stream.free()
	var cartography: Dictionary = export_cartography(output_dir)
	if not cartography.ok:
		return false
	manifest.append_array(cartography.models)
	var shelter_props: Dictionary = export_shelter(output_dir)
	if not shelter_props.ok: return false
	manifest.append_array(shelter_props.models)
	var residence: Dictionary = export_residential_house(output_dir)
	if not residence.ok: return false
	manifest.append_array(residence.models)
	var file := FileAccess.open(output_dir.path_join("campaign-models.json"), FileAccess.WRITE)
	if file == null:
		push_error("Cannot write campaign model manifest")
		return false
	file.store_string(JSON.stringify(manifest))
	file.close()
	# Separate actual in-engine scene evidence, never replaced by browser GLBs.
	var hospital: Dictionary = layout.hospital
	game.player.position = hospital.entrance + Vector3(0, 0.1, 4)
	game.player.controlled_locally = false
	game.player.network_input = {}
	game.campaign.set_position(game.local_identity, game.player.position)
	game.refresh_stream(true)
	for enemy in game.enemies: enemy.set_physics_process(false)
	var inspection := Camera3D.new()
	inspection.far = 400.0
	inspection.projection = Camera3D.PROJECTION_ORTHOGONAL
	inspection.size = 85.0
	game.add_child(inspection)
	inspection.global_position = hospital.position + Vector3(62, 48, 85)
	inspection.look_at(hospital.position + Vector3(0, 3, 0), Vector3.UP)
	inspection.make_current()
	game.hud.visible = false
	await tree.process_frame
	RenderingServer.force_draw()
	var error: Error = tree.root.get_texture().get_image().save_png(output_dir.path_join("campaign-hospital-exterior.png"))
	game.player.position = hospital.position + Vector3(0, 0.05, 12)
	game.campaign.set_position(game.local_identity, game.player.position)
	game.refresh_stream()
	inspection.projection = Camera3D.PROJECTION_PERSPECTIVE
	inspection.fov = 65.0
	inspection.global_position = hospital.position + Vector3(0, 2.2, 19)
	inspection.look_at(hospital.position + Vector3(0, 1.1, -19), Vector3.UP)
	await tree.process_frame
	RenderingServer.force_draw()
	var corridor_error: Error = tree.root.get_texture().get_image().save_png(output_dir.path_join("campaign-hospital-corridor.png"))
	game.camera.make_current()
	game.hud.visible = true
	inspection.free()
	print("CAMPAIGN_CATALOG models=", manifest.size(), " actual exterior/corridor scene captures; staged inspection cameras")
	return error == OK and corridor_error == OK


static func export_cartography(output_dir: String) -> Dictionary:
	## Export the actual factory nodes, not substitutes or previously cached GLBs.
	var manifest: Array[Dictionary] = []
	var source_path := "res://codigo/mundo/cartography_props.gd"
	if not FileAccess.file_exists(source_path):
		return {"ok": true, "models": manifest}
	var factory = load(source_path)
	if factory == null or not factory.has_method("create_prop"):
		push_error("Cartography source must expose static create_prop(kind)")
		return {"ok": false, "models": manifest}
	var labels := {"map": "Mapa de papel", "paper": "Folha de papel", "pencil": "Lápis", "pen": "Caneta"}
	for kind: String in labels:
		var model: Node3D = factory.create_prop(kind) as Node3D
		if model == null:
			push_error("Cartography factory returned no Node3D: " + kind)
			return {"ok": false, "models": manifest}
		# Procedural nodes may have no scene owner. Assign only this temporary
		# factory instance so the complete hierarchy is included in the GLB.
		for child: Node in model.find_children("*", "", true, false):
			child.owner = model
		var mesh_count: int = model.find_children("*", "MeshInstance3D", true, false).size()
		if model is MeshInstance3D:
			mesh_count += 1
		if mesh_count == 0:
			push_error("Empty cartography model: " + kind)
			model.free()
			return {"ok": false, "models": manifest}
		var document := GLTFDocument.new()
		var state := GLTFState.new()
		var error: Error = document.append_from_scene(model, state)
		var slug: String = "cartography-" + kind
		if error == OK:
			error = document.write_to_filesystem(state, output_dir.path_join(slug + ".glb"))
		model.free()
		if error != OK:
			push_error("Cartography export failed: %s / %s" % [slug, error_string(error)])
			return {"ok": false, "models": manifest}
		manifest.append({"slug": slug, "label": labels[kind], "file": slug + ".glb", "meshes": mesh_count, "description": "Prop procedural real de cartografia; exportado da fábrica do jogo", "source": "codigo/mundo/cartography_props.gd::create_prop(\"%s\")" % kind, "kind": kind})
	return {"ok": true, "models": manifest}

static func export_shelter(output_dir: String) -> Dictionary:
	var source := "res://codigo/sistema/expedition_campaign.gd"
	if not FileAccess.file_exists(source): return {"ok": true, "models": []}
	var root = load(source).new()
	if not root.has_method("_build_shelter_bed_visual"):
		root.free()
		return {"ok": true, "models": []}
	var model := Node3D.new()
	model.name = "ShelterBed"
	root._build_shelter_bed_visual(model)
	root.free() # Detached factory only: no _ready, campaign, credentials or saves.
	for child: Node in model.find_children("*", "", true, false): child.owner = model
	var count: int = model.find_children("*", "MeshInstance3D", true, false).size()
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	var error: Error = document.append_from_scene(model, state)
	if error == OK: error = document.write_to_filesystem(state, output_dir.path_join("shelter-bed.glb"))
	model.free()
	if count == 0 or error != OK:
		push_error("Shelter bed export failed: " + error_string(error))
		return {"ok": false, "models": []}
	return {"ok": true, "models": [{"slug": "shelter-bed", "label": "Cama de abrigo", "file": "shelter-bed.glb", "meshes": count, "description": "Cama procedural real colocada no abrigo; dimensões de protótipo, receita pendente", "source": "codigo/sistema/expedition_campaign.gd::_build_shelter_bed_visual", "kind": "bed"}]}


static func export_residential_house(output_dir: String) -> Dictionary:
	# Build only the actual assembled house; never instantiate/export landscape
	# MultiMeshes (hundreds of thousands of GPU instances in the full scene).
	var source := "res://codigo/mundo/residencial/residential_house_detail.gd"
	if not FileAccess.file_exists(source): return {"ok": true, "models": []}
	var factory = load(source)
	var materials = load("res://codigo/mundo/residencial/residential_materials.gd")
	if factory == null or not factory.has_method("build") or materials == null or not materials.has_method("create"):
		push_error("Residential export requires actual house and material factories")
		return {"ok": false, "models": []}
	var temporary := Node3D.new()
	var palette: Dictionary = materials.create()
	var house: Node3D = factory.build(temporary, palette)
	if house == null:
		temporary.free()
		push_error("Residential factory returned no house")
		return {"ok": false, "models": []}
	var model := _residential_export_copy(house)
	temporary.free()
	var count: int = model.find_children("*", "MeshInstance3D", true, false).size()
	if count == 0:
		model.free()
		push_error("Empty residential house export")
		return {"ok": false, "models": []}
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	var error: Error = document.append_from_scene(model, state)
	if error == OK:
		var raw_payload := document.generate_buffer(state)
		var payload := _compact_residential_glb(raw_payload, state.json, palette.roof.albedo_texture)
		if payload.is_empty():
			error = ERR_INVALID_DATA
		else:
			var file := FileAccess.open(output_dir.path_join("residential-house.glb"), FileAccess.WRITE)
			if file == null:
				error = FileAccess.get_open_error()
			else:
				file.store_buffer(payload)
				error = file.get_error()
	model.free()
	if error != OK:
		push_error("Residential house export failed: " + error_string(error))
		return {"ok": false, "models": []}
	return {"ok": true, "models": [{"slug": "residential-house", "label": "Casa residencial detalhada", "file": "residential-house.glb", "meshes": count, "description": "Casa montada da fábrica real; materiais PBR aproximados sem mapas triplanar Godot. O navegador não reproduz a iluminação do jogo; consulte a captura real na aba Cena.", "source": "codigo/mundo/residencial/residential_house_detail.gd::build / codigo/mundo/residencial/residential_materials.gd::create", "provenance": "assets/residential_quality/PROVENANCE.json", "kind": "residential-house"}]}


static func _residential_color_views(data: Dictionary) -> Dictionary:
	# Only standalone COLOR_0 accessors: never reinterpret a shared position,
	# normal, tangent, UV, index, animation, skin or morph-target buffer.
	if not data.get("animations", []).is_empty() or not data.get("skins", []).is_empty():
		return {}
	var colors := {}
	var other := {}
	for mesh: Dictionary in data.get("meshes", []):
		for primitive: Dictionary in mesh.get("primitives", []):
			if not primitive.get("extensions", {}).is_empty():
				return {}
			for attribute: String in primitive.get("attributes", {}):
				var index: int = int(primitive.attributes[attribute])
				if attribute == "COLOR_0": colors[index] = true
				else: other[index] = true
			if primitive.has("indices"): other[int(primitive.indices)] = true
			for target: Dictionary in primitive.get("targets", []):
				for index in target.values(): other[int(index)] = true
	var accessors: Array = data.get("accessors", [])
	var views: Array = data.get("bufferViews", [])
	var users := {}
	for accessor: Dictionary in accessors:
		if accessor.has("sparse"): return {}
		var view_index: int = int(accessor.get("bufferView", -1))
		users[view_index] = int(users.get(view_index, 0)) + 1
	var image_views := {}
	for image: Dictionary in data.get("images", []):
		image_views[int(image.get("bufferView", -1))] = true
	var result := {}
	for index: int in colors:
		if other.has(index) or index < 0 or index >= accessors.size(): continue
		var accessor: Dictionary = accessors[index]
		var view_index: int = int(accessor.get("bufferView", -1))
		if view_index < 0 or view_index >= views.size() or users[view_index] != 1 or image_views.has(view_index): continue
		var view: Dictionary = views[view_index]
		if accessor.get("componentType") != 5126 or accessor.get("type") != "VEC4" or accessor.get("normalized", false): continue
		if int(accessor.get("byteOffset", 0)) != 0 or int(view.get("byteStride", 16)) != 16: continue
		if int(accessor.get("count", 0)) <= 0 or int(view.get("byteLength", 0)) != int(accessor.count) * 16: continue
		if not view.get("extensions", {}).is_empty(): continue
		result[view_index] = index
	return result


static func _pack_exact_vertex_colors(bytes: PackedByteArray, accessor: Dictionary, view: Dictionary) -> PackedByteArray:
	# glTF permits normalized UNSIGNED_BYTE VEC4 colors. Round-trip to float32
	# before accepting each channel; not even a one-bit color change is allowed.
	var packed := PackedByteArray()
	packed.resize(int(accessor.count) * 4)
	var roundtrip := PackedByteArray()
	roundtrip.resize(4)
	var low: Array[int] = [255, 255, 255, 255]
	var high: Array[int] = [0, 0, 0, 0]
	for i in packed.size():
		var value: float = bytes.decode_float(i * 4)
		if not is_finite(value) or value < 0.0 or value > 1.0: return PackedByteArray()
		var channel := roundi(value * 255.0)
		roundtrip.encode_float(0, float(channel) / 255.0)
		if roundtrip.decode_u32(0) != bytes.decode_u32(i * 4): return PackedByteArray()
		packed[i] = channel
		low[i % 4] = mini(low[i % 4], channel)
		high[i % 4] = maxi(high[i % 4], channel)
	# glTF min/max describe the stored integer values, before normalization.
	accessor.componentType = 5121
	accessor.normalized = true
	if accessor.has("min"): accessor.min = low
	if accessor.has("max"): accessor.max = high
	view.byteStride = 4
	return packed


static func _compact_residential_glb(payload: PackedByteArray, source_json: Dictionary, albedo: Texture2D) -> PackedByteArray:
	# Keep every geometry/accessor/material index and exact vertex colors. Godot emits identical normal
	# and roughness PNGs per roof tint: alias those exact bytes rather than
	# recompressing maps or simplifying the canonical model to meet its budget.
	if payload.size() < 28 or payload.decode_u32(0) != 0x46546c67 or payload.decode_u32(4) != 2 or payload.decode_u32(8) != payload.size() or payload.decode_u32(16) != 0x4e4f534a:
		push_error("Residential GLB compaction: invalid container")
		return PackedByteArray()
	var json_length: int = payload.decode_u32(12)
	var binary_start: int = 28 + json_length
	if binary_start > payload.size() or payload.decode_u32(binary_start - 4) != 0x004e4942 or binary_start + payload.decode_u32(binary_start - 8) != payload.size():
		push_error("Residential GLB compaction: invalid binary chunk")
		return PackedByteArray()
	# Keep the exporter's typed JSON dictionary: parsing its text back through
	# Godot would turn indices into floats and round some accessor bounds.
	var data: Dictionary = source_json.duplicate(true)
	if data.get("buffers", []).size() != 1 or data.buffers[0].has("uri"):
		push_error("Residential GLB compaction: expected one internal buffer")
		return PackedByteArray()
	var images_by_view := {}
	for image: Dictionary in data.get("images", []):
		if not image.has("bufferView"):
			push_error("Residential GLB compaction: external image")
			return PackedByteArray()
		images_by_view[int(image.bufferView)] = image
	var original := PackedByteArray()
	var original_name := ""
	if albedo != null and albedo.resource_path.get_extension().to_lower() in ["jpg", "jpeg"]:
		original = FileAccess.get_file_as_bytes(albedo.resource_path)
		original_name = albedo.resource_path.get_file().get_basename()
		if original.is_empty():
			push_error("Residential GLB compaction: missing original albedo")
			return PackedByteArray()
	var binary := PackedByteArray()
	var shared_images := {}
	var color_views := _residential_color_views(data)
	for index in data.get("bufferViews", []).size():
		var view: Dictionary = data.bufferViews[index]
		var start: int = binary_start + int(view.get("byteOffset", 0))
		var length: int = int(view.byteLength)
		if int(view.get("buffer", 0)) != 0 or start < binary_start or length <= 0 or start + length > payload.size():
			push_error("Residential GLB compaction: invalid buffer view")
			return PackedByteArray()
		var bytes := payload.slice(start, start + length)
		if color_views.has(index):
			var packed_colors := _pack_exact_vertex_colors(bytes, data.accessors[color_views[index]], view)
			if not packed_colors.is_empty(): bytes = packed_colors
		var image: Dictionary = images_by_view.get(index, {})
		if not original.is_empty() and image.get("name", "") == original_name:
			# Reuse the exact original JPEG, not a new lossy encoding. Other
			# maps retain the exporter's original encoded bytes without change.
			bytes = original
			image.mimeType = "image/jpeg"
		var digest := ""
		if not image.is_empty():
			var context := HashingContext.new()
			context.start(HashingContext.HASH_SHA256)
			context.update(bytes)
			digest = context.finish().hex_encode()
		if not digest.is_empty() and shared_images.has(digest):
			view.byteOffset = shared_images[digest].x
			view.byteLength = shared_images[digest].y
			continue
		while binary.size() % 4: binary.append(0)
		view.byteOffset = binary.size()
		view.byteLength = bytes.size()
		if not digest.is_empty(): shared_images[digest] = Vector2i(binary.size(), bytes.size())
		binary.append_array(bytes)
	while binary.size() % 4: binary.append(0)
	data.buffers[0].byteLength = binary.size()
	var json_bytes: PackedByteArray = JSON.stringify(data, "", true, true).to_utf8_buffer()
	while json_bytes.size() % 4: json_bytes.append(32)
	var result := PackedByteArray()
	result.resize(20)
	result.encode_u32(0, 0x46546c67)
	result.encode_u32(4, 2)
	result.encode_u32(8, 28 + json_bytes.size() + binary.size())
	result.encode_u32(12, json_bytes.size())
	result.encode_u32(16, 0x4e4f534a)
	result.append_array(json_bytes)
	var binary_header := PackedByteArray()
	binary_header.resize(8)
	binary_header.encode_u32(0, binary.size())
	binary_header.encode_u32(4, 0x004e4942)
	result.append_array(binary_header)
	result.append_array(binary)
	return result


static func _residential_export_copy(source: Node3D) -> Node3D:
	# Duplicate hierarchy, NOT geometry; retain all canonical local transforms.
	# Colliders/material approximation belong exclusively to this export copy.
	var model := source.duplicate() as Node3D
	for node: Node in model.find_children("*", "", true, false):
		if is_instance_valid(node) and (node is CollisionObject3D or node is CollisionShape3D or node is CollisionPolygon3D):
			node.free()
	for node: Node in model.find_children("*", "", true, false):
		node.owner = model
		if node is MeshInstance3D and node.mesh != null:
			for surface in range(node.mesh.get_surface_count()):
				var material: Material = node.get_active_material(surface)
				if material is StandardMaterial3D and material.uv1_triplanar:
					material = material.duplicate()
					material.uv1_triplanar = false
					material.uv1_world_triplanar = false
					material.albedo_texture = null
					material.normal_texture = null
					material.normal_enabled = false
					material.roughness_texture = null
					node.set_surface_override_material(surface, material)
	return model
