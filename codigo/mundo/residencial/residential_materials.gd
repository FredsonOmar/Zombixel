extends RefCounted
## CC0 scan-based residential palette. See assets/residential_quality/PROVENANCE.json.
## Usage: var palette: Dictionary = preload("res://codigo/mundo/residencial/residential_materials.gd").create()
##        mesh_instance.material_override = palette["siding"]
## World triplanar coordinates assume 1 Godot unit = 1 metre; do not rescale UVs per board.
## Board geometry, roof silhouette, terrain vegetation and lighting belong to the caller.
## Originals remain intact; paint/pale concrete albedos are documented colour-calibrated derivatives.

const MAPS: Dictionary = {
	"paint": [
		preload("res://assets/residential_quality/textures/white_plaster_02/white_plaster_02_paint_calibrated_1k.png"),
		preload("res://assets/residential_quality/textures/white_plaster_02/white_plaster_02_nor_gl_1k.jpg"),
		preload("res://assets/residential_quality/textures/white_plaster_02/white_plaster_02_rough_1k.jpg")],
	"roof": [
		preload("res://assets/residential_quality/textures/roof_slates_02/roof_slates_02_diff_1k.jpg"),
		preload("res://assets/residential_quality/textures/roof_slates_02/roof_slates_02_nor_gl_1k.jpg"),
		preload("res://assets/residential_quality/textures/roof_slates_02/roof_slates_02_rough_1k.jpg")],
	"wood": [
		preload("res://assets/residential_quality/textures/wood_planks/wood_planks_diff_1k.jpg"),
		preload("res://assets/residential_quality/textures/wood_planks/wood_planks_nor_gl_1k.jpg"),
		preload("res://assets/residential_quality/textures/wood_planks/wood_planks_rough_1k.jpg")],
	"foundation": [
		preload("res://assets/residential_quality/textures/concrete_floor_worn_001/concrete_floor_worn_001_diff_1k.jpg"),
		preload("res://assets/residential_quality/textures/concrete_floor_worn_001/concrete_floor_worn_001_nor_gl_1k.jpg"),
		preload("res://assets/residential_quality/textures/concrete_floor_worn_001/concrete_floor_worn_001_rough_1k.jpg")],
	"concrete": [
		preload("res://assets/residential_quality/textures/dirty_concrete/dirty_concrete_diff_1k.jpg"),
		preload("res://assets/residential_quality/textures/dirty_concrete/dirty_concrete_nor_gl_1k.jpg"),
		preload("res://assets/residential_quality/textures/dirty_concrete/dirty_concrete_rough_1k.jpg")],
	"asphalt": [
		preload("res://assets/residential_quality/textures/asphalt_03/asphalt_03_diff_1k.jpg"),
		preload("res://assets/residential_quality/textures/asphalt_03/asphalt_03_nor_gl_1k.jpg"),
		preload("res://assets/residential_quality/textures/asphalt_03/asphalt_03_rough_1k.jpg")],
	"soil": [
		preload("res://assets/residential_quality/textures/grass_path_2/grass_path_2_diff_1k.jpg"),
		preload("res://assets/residential_quality/textures/grass_path_2/grass_path_2_nor_gl_1k.jpg"),
		preload("res://assets/residential_quality/textures/grass_path_2/grass_path_2_rough_1k.jpg")],
	"brick": [
		preload("res://assets/residential_quality/textures/brick_wall_006/brick_wall_006_diff_1k.jpg"),
		preload("res://assets/residential_quality/textures/brick_wall_006/brick_wall_006_nor_gl_1k.jpg"),
		preload("res://assets/residential_quality/textures/brick_wall_006/brick_wall_006_rough_1k.jpg")],
	"rust": [
		preload("res://assets/residential_quality/textures/rust_coarse_01/rust_coarse_01_diff_1k.jpg"),
		preload("res://assets/residential_quality/textures/rust_coarse_01/rust_coarse_01_nor_gl_1k.jpg"),
		preload("res://assets/residential_quality/textures/rust_coarse_01/rust_coarse_01_rough_1k.jpg")],
	"gravel": [
		preload("res://assets/residential_quality/textures/gravel/gravel_diff_1k.jpg"),
		preload("res://assets/residential_quality/textures/gravel/gravel_nor_gl_1k.jpg"),
		preload("res://assets/residential_quality/textures/gravel/gravel_rough_1k.jpg")],
	"bark": [
		preload("res://assets/residential_quality/textures/bark_brown_02/bark_brown_02_diff_1k.jpg"),
		preload("res://assets/residential_quality/textures/bark_brown_02/bark_brown_02_nor_gl_1k.jpg"),
		preload("res://assets/residential_quality/textures/bark_brown_02/bark_brown_02_rough_1k.jpg")],
}


static func create() -> Dictionary:
	# Warm offwhite, NOT yellow stucco; geometry supplies overlapping siding boards.
	var siding := _surface("siding", "paint", Color(0.89, 0.855, 0.72), 1.0, 0.10)
	var trim := _surface("trim", "paint", Color(0.93, 0.92, 0.85), 1.0, 0.055)
	# Sample only clean interiors of individual scan pieces. The geometry owns
	# joints and overlaps; mapping the whole tiled scan would duplicate them.
	var roof := _surface("roof", "roof", Color(0.30, 0.285, 0.27), 1.0, 0.20)
	roof.uv1_triplanar = false
	roof.uv1_world_triplanar = false
	roof.uv1_scale = Vector3.ONE
	var wood := _surface("wood", "wood", Color(0.76, 0.78, 0.77), 1.5, 0.58)
	var foundation := _surface("foundation", "foundation", Color(0.92, 0.91, 0.88), 3.0, 0.40)
	var concrete := _surface("concrete", "concrete", Color(0.92, 0.90, 0.83), 3.4, 0.5)
	concrete.metallic_specular = 0.28
	foundation.metallic_specular = 0.28
	# Neutralise the source's brown cast through restrained, subtractive tinting.
	var asphalt := _surface("asphalt", "asphalt", Color(0.68, 0.78, 0.88), 2.05, 0.60)
	var soil := _surface("soil", "soil", Color(0.76, 0.80, 0.70), 1.0, 0.68)
	var brick := _surface("brick", "brick", Color(0.79, 0.81, 0.79), 3.0, 0.62)
	var rust := _surface("rust", "rust", Color(0.81, 0.80, 0.77), 2.2, 0.60)
	# Rust oxide is dielectric; do not make orange corrosion fully metallic.
	rust.metallic = 0.0
	var gravel := _surface("gravel", "gravel", Color(0.84, 0.86, 0.82), 2.0, 0.76)
	var bark := _surface("bark", "bark", Color(0.83, 0.83, 0.79), 1.0, 0.80)

	# Neutral, dark tinted glazing. Actual reflections require a sky/probe supplied by scene.
	var glass := StandardMaterial3D.new()
	glass.resource_name = "Residential/glass"
	glass.albedo_color = Color(0.10, 0.12, 0.115, 0.46)
	glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS
	glass.roughness = 0.09
	glass.metallic = 0.0
	glass.metallic_specular = 0.5
	glass.emission_enabled = false
	glass.refraction_enabled = false
	glass.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC

	# Clean galvanised/paint-worn neutral hardware; no fabricated "metal scan".
	var metal := StandardMaterial3D.new()
	metal.resource_name = "Residential/metal"
	metal.albedo_color = Color(0.38, 0.40, 0.39)
	metal.metallic = 0.85
	metal.roughness = 0.43
	metal.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC

	return {
		"siding": siding, "trim": trim, "roof": roof, "wood": wood,
		"foundation": foundation, "concrete": concrete, "asphalt": asphalt, "soil": soil,
		"glass": glass, "metal": metal, "brick": brick, "rust": rust,
		"gravel": gravel, "bark": bark,
	}


static func _surface(label: String, map_key: String, tint: Color, tile_metres: float, normal_strength: float) -> StandardMaterial3D:
	var maps: Array = MAPS[map_key]
	var material := StandardMaterial3D.new()
	material.resource_name = "Residential/" + label
	material.albedo_color = tint
	material.albedo_texture = maps[0]
	material.normal_enabled = true
	material.normal_texture = maps[1] # Explicit nor_gl (+Y); never invert green.
	material.normal_scale = normal_strength
	material.roughness_texture = maps[2]
	material.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
	material.roughness = 1.0
	material.metallic = 0.0
	material.metallic_specular = 0.4
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	material.texture_repeat = true
	material.uv1_triplanar = true
	material.uv1_world_triplanar = true
	material.uv1_triplanar_sharpness = 4.0
	material.uv1_scale = Vector3.ONE / tile_metres
	return material


static func create_ground_material(base: StandardMaterial3D, macro_strength: float = 0.16, fine_contrast: float = 1.0) -> ShaderMaterial:
	# Keep the scanned PBR channels; remove the unmistakable one-metre stamp grid.
	var material := ShaderMaterial.new()
	material.shader = load("res://assets/shaders/residential_ground.gdshader")
	material.set_shader_parameter("color_map", base.albedo_texture)
	material.set_shader_parameter("normal_map", base.normal_texture)
	material.set_shader_parameter("rough_map", base.roughness_texture)
	material.set_shader_parameter("albedo_tint", base.albedo_color)
	material.set_shader_parameter("metres_per_tile", 1.0 / base.uv1_scale.x)
	material.set_shader_parameter("normal_strength", base.normal_scale)
	material.set_shader_parameter("macro_strength", macro_strength)
	material.set_shader_parameter("fine_contrast", fine_contrast)
	return material
