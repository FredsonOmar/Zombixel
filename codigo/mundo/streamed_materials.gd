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
		"asphalt": _asphalt(Color("898a83"), "res://assets/3d/mapas/environment_3d/asphalt_weathered.png"),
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

const ASPHALT_SHADER := preload("res://codigo/apresentacao/iluminacao/asfalto_campanha.gdshader")

# Darkening and smoothing at full rain. Exclude shared indoor concrete and walls.
const RAIN_RESPONSE := {
	"biome": Vector2(0.14, 0.30),
	"forest": Vector2(0.12, 0.22),
	"field": Vector2(0.14, 0.25),
	"roof": Vector2(0.17, 0.42),
	"tile_roof": Vector2(0.20, 0.48),
	"industrial_roof": Vector2(0.10, 0.60),
	"store_awning": Vector2(0.12, 0.36),
}

static func set_wetness(materials: Dictionary, amount: float) -> void:
	var wet := clampf(amount, 0.0, 1.0)
	var road := materials.get("asphalt") as ShaderMaterial
	if road != null and road.shader == ASPHALT_SHADER:
		road.set_shader_parameter("umidade", wet)
	for key: String in RAIN_RESPONSE:
		var surface := materials.get(key) as StandardMaterial3D
		if surface == null:
			continue
		# Each instance keeps its own dry finish, including replacement materials.
		if not surface.has_meta(&"rain_dry_tint"):
			if wet == 0.0:
				continue
			surface.set_meta(&"rain_dry_tint", surface.albedo_color)
			surface.set_meta(&"rain_dry_roughness", surface.roughness)
		var tint: Color = surface.get_meta(&"rain_dry_tint")
		var roughness: float = surface.get_meta(&"rain_dry_roughness")
		var response: Vector2 = RAIN_RESPONSE[key]
		surface.albedo_color = tint.darkened(response.x * wet)
		surface.roughness = roughness * (1.0 - response.y * wet)
		if wet == 0.0:
			surface.remove_meta(&"rain_dry_tint")
			surface.remove_meta(&"rain_dry_roughness")

static func _asphalt(tint: Color, texture: String) -> ShaderMaterial:
	var surface := ShaderMaterial.new()
	surface.shader = ASPHALT_SHADER
	surface.set_shader_parameter("pavimento", load(texture))
	surface.set_shader_parameter("cor", tint)
	return surface
