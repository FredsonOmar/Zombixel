extends SceneTree
var passed: Array[String] = []
var failed: Array[String] = []
func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)
func run() -> void:
	var layout = load("res://codigo/mundo/world_layout.gd").new()
	layout.generate(17321)
	check(layout.has_method("biome_weights") and layout.has_method("terrain_color") and layout.has_method("tree_density"), "continuous seeded biome ground and vegetation queries exist")
	if layout.has_method("biome_weights"):
		var normalized: bool = true
		var smooth: bool = true
		var variation: bool = false
		var previous: Vector3 = layout.biome_weights(Vector2(-4000, -1800))
		for x in range(-4000, 4000, 16):
			var p: Vector2 = Vector2(x, -1800)
			var weights: Vector3 = layout.biome_weights(p)
			normalized = normalized and weights.is_finite() and weights.x >= 0 and weights.y >= 0 and weights.z >= 0 and absf(weights.x + weights.y + weights.z - 1.0) < 0.00001
			smooth = smooth and weights.distance_to(layout.biome_weights(p + Vector2(0.01, 0))) < 0.001
			variation = variation or weights.distance_to(previous) > 0.1
			previous = weights
		check(normalized and variation, "forest field and urban weights form coherent normalized areas rather than chunk colours")
		check(smooth, "biome weights are continuous across exact chunk edges")
		var twin = load("res://codigo/mundo/world_layout.gd").new()
		twin.generate(17321)
		var replay: bool = true
		for p: Vector2 in [Vector2(-2800, -1800), Vector2(250, 2700), Vector2(-1280, 0), Vector2(3200, 3000)]:
			replay = replay and layout.biome_weights(p) == twin.biome_weights(p) and layout.terrain_color(p) == twin.terrain_color(p) and layout.tree_density(p) == twin.tree_density(p)
		check(replay, "same seed reproduces biome boundaries ground colours and vegetation density")
		var forest_count: int = 0
		var field_count: int = 0
		var bounded: bool = true
		for x in range(4):
			for z in range(4):
				var forest: Array = layout.vegetation_data(Vector2i(-24 + x, -16 + z))
				var field: Array = layout.vegetation_data(Vector2i(2 + x, 22 + z))
				forest_count += forest.size()
				field_count += field.size()
				bounded = bounded and forest.size() <= 24 and field.size() <= 24
		check(bounded and forest_count > field_count * 3 and forest_count > 20, "forest forms denser bounded tree groups while rural fields stay mostly open")
		var changed: bool = false
		twin.generate(17322)
		for x in range(-3000, 3000, 128):
			var p: Vector2 = Vector2(x, 1700)
			changed = changed or layout.biome_weights(p).distance_to(twin.biome_weights(p)) > 0.01
		check(changed, "new seeds change natural biome boundaries without removing guaranteed forest and field")
		var query: Dictionary = {}
		for key: Vector2i in [Vector2i(-24, -16), Vector2i(-23, -15), Vector2i(3, 22)]:
			query[key] = layout.vegetation_data(key).duplicate()
		layout.generate(17321)
		var reset: bool = true
		for key: Vector2i in query:
			reset = reset and query[key] == layout.vegetation_data(key)
		check(reset, "regeneration restores biome vegetation exactly without stale cached chunks")
		await render_checks(layout)
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
func render_checks(layout) -> void:
	var stream = load("res://codigo/sistema/streamed_environment.gd").new()
	stream.layout = layout
	root.add_child(stream)
	stream.refresh(Vector3(-1408, 0, -1408), true)
	await physics_frame
	var colours: Dictionary = {}
	var matches: bool = true
	var max_error: float = 0.0
	for node: Node in stream.find_children("Terrain", "MeshInstance3D", true, false):
		var arrays: Array = node.mesh.surface_get_arrays(0)
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var values: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
		matches = matches and values.size() == vertices.size() and node.material_override.vertex_color_use_as_albedo
		for i in range(values.size()):
			var p: Vector2 = Vector2(vertices[i].x, vertices[i].z)
			var expected: Color = layout.terrain_color(p)
			max_error = maxf(max_error, maxf(absf(values[i].r - expected.r), maxf(absf(values[i].g - expected.g), absf(values[i].b - expected.b))))
			matches = matches and absf(values[i].r - expected.r) <= 1.0 / 255.0 and absf(values[i].g - expected.g) <= 1.0 / 255.0 and absf(values[i].b - expected.b) <= 1.0 / 255.0
			colours[values[i]] = true
	print("BIOME VERTEX colours=%d max_quantization_error=%f" % [colours.size(), max_error])
	check(matches and colours.size() > 12, "real streamed terrain uses matching per-vertex biome colours instead of one flat chunk tint")
	stream.free()
