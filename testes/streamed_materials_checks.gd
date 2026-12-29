extends SceneTree

const Materials = preload("res://codigo/mundo/streamed_materials.gd")

var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func check(condition: bool, label: String) -> void:
	(passed if condition else failed).append(label)
	print(("PASS " if condition else "FAIL ") + label)

func _run() -> void:
	var materials: Dictionary = Materials.create()
	check(materials.size() == 25, "fabrica preserva os 25 materiais derivados")
	check(materials.biome.vertex_color_use_as_albedo and materials.biome.vertex_color_is_srgb, "biome usa cor de vertice")
	check(materials.water.albedo_color.is_equal_approx(Color("3e6971")), "agua preserva cor")
	check(materials.concrete.albedo_texture != null and materials.concrete.uv1_triplanar and materials.concrete.uv1_world_triplanar, "concreto preserva textura triplanar")
	check(is_equal_approx(materials.concrete.uv1_scale.x, 0.2) and is_equal_approx(materials.concrete.roughness, 0.96), "concreto preserva escala e rugosidade")
	check(materials.brick_abandoned.albedo_color.is_equal_approx(Color("b3a38b") * Color(0.72, 0.68, 0.62)), "variante abandonada preserva tinta")
	check(materials.concrete_overgrown.albedo_color.is_equal_approx(Color("b6b0a0") * Color(0.65, 0.81, 0.63)), "variante coberta preserva tinta")
	check(materials.brick_weathered != materials.brick, "variantes nao reutilizam material base")
	var second: Dictionary = Materials.create()
	check(second.concrete != materials.concrete and second.concrete.albedo_texture == materials.concrete.albedo_texture, "nova chamada cria materiais independentes e reutiliza textura")
	var dry: Color = materials.tile_roof.albedo_color
	var concrete: Color = materials.concrete.albedo_color
	Materials.set_wetness(materials, 0.5)
	check(is_equal_approx(materials.asphalt.get_shader_parameter("umidade"), 0.5), "asphalt receives partial rain")
	var half_wet: Color = materials.tile_roof.albedo_color
	check(half_wet.r < dry.r and materials.biome.roughness < second.biome.roughness, "rain affects exposed roof and terrain")
	Materials.set_wetness(materials, 1.0)
	check(materials.tile_roof.albedo_color.r < half_wet.r and materials.industrial_roof.roughness < materials.tile_roof.roughness, "wet response depends on material and rain")
	check(materials.concrete.albedo_color == concrete and is_equal_approx(materials.concrete.roughness, 0.96) and materials.brick_weathered.albedo_color == second.brick_weathered.albedo_color, "indoor floors and shared walls stay dry")
	check(second.tile_roof.albedo_color == dry and second.tile_roof.roughness > materials.tile_roof.roughness, "separate stream stays dry")
	Materials.set_wetness(materials, 0.5)
	check(materials.tile_roof.albedo_color == half_wet, "rain recedes without cumulative darkening")
	for step in range(60):
		Materials.set_wetness(materials, 0.5)
	check(materials.tile_roof.albedo_color == half_wet, "steady rain preserves finish")
	Materials.set_wetness(materials, -0.2)
	check(materials.tile_roof.albedo_color == dry and materials.biome.roughness == second.biome.roughness, "clear restores dry finish")
	check(is_zero_approx(materials.asphalt.get_shader_parameter("umidade")), "asphalt dries with the roof")
	var replacement := StandardMaterial3D.new()
	replacement.albedo_color = Color(0.61, 0.57, 0.36, 0.83)
	replacement.roughness = 0.55
	var original := replacement.albedo_color
	var partial := {"roof": replacement, "tile_roof": ShaderMaterial.new()}
	Materials.set_wetness(partial, 2.0)
	check(is_equal_approx(replacement.roughness, 0.55 * 0.58) and replacement.albedo_color.a == original.a, "replacement respects alpha and clamps rain")
	Materials.set_wetness(partial, 0.0)
	check(replacement.albedo_color == original and is_equal_approx(replacement.roughness, 0.55), "replacement restores custom dry finish")
	print("RESULT ", JSON.stringify({"failed": failed, "passed": passed}))
	quit(1 if not failed.is_empty() else 0)
