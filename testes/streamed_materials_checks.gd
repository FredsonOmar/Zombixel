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
	print("RESULT ", JSON.stringify({"failed": failed, "passed": passed}))
	quit(1 if not failed.is_empty() else 0)
