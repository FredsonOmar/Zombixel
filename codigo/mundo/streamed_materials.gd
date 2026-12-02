extends RefCounted

static func material(tint: Color, texture: String = "") -> StandardMaterial3D:
	var material: StandardMaterial3D = StandardMaterial3D.new()
	material.albedo_color = tint
	material.roughness = 0.96
	if not texture.is_empty():
		material.albedo_texture = load(texture)
		material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		material.uv1_triplanar = true
		material.uv1_world_triplanar = true
		material.uv1_scale = Vector3(0.2, 0.2, 0.2)
	return material

static func create() -> Dictionary:
	var concrete: String = "res://assets/3d/mapas/environment_3d/concrete_weathered.png"
	var materials: Dictionary = {
		"concrete": material(Color("b6b0a0"), concrete),
		"biome": material(Color.WHITE, concrete),
		"brick": material(Color("b3a38b"), "res://assets/3d/mapas/environment_3d/brick_weathered.png"),
		"asphalt": material(Color("898a83"), "res://assets/3d/mapas/environment_3d/asphalt_weathered.png"),
		"field": material(Color("73774d"), concrete),
		"forest": material(Color("4c5f42"), concrete),
		"water": material(Color("3e6971")),
		"shallow": material(Color("817e5d"), concrete),
		"roof": material(Color("504b42"), concrete),
		"tile_roof": material(Color("94644a"), "res://assets/3d/mapas/environment_3d/brick_weathered.png"),
		"industrial_roof": material(Color("8b9692"), concrete),
		"store_awning": material(Color("60786c"), concrete),
		"clinic_trim": material(Color("4c777b")),
		"wood_trim": material(Color("66765a")),
		"metal": material(Color("5e6965")),
		"glass": material(Color("30474b")),
		"paint": material(Color("d3c9a8")),
		"bark": material(Color("574739")),
		"leaves": material(Color("394a39"))
	}
	materials.biome.vertex_color_use_as_albedo = true
	materials.biome.vertex_color_is_srgb = true
	for base: String in ["brick", "concrete"]:
		for condition: String in ["weathered", "abandoned", "overgrown"]:
			var material: StandardMaterial3D = materials[base].duplicate()
			if condition == "abandoned":
				material.albedo_color *= Color(0.72, 0.68, 0.62)
			elif condition == "overgrown":
				material.albedo_color *= Color(0.65, 0.81, 0.63)
			materials[base + "_" + condition] = material
	return materials
