extends SceneTree
## Resource/geometry checks ONLY. These assertions are not gameplay or visual approval.
var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func check(value: bool, label: String) -> void:
	if value:
		passed.append(label)
		print("PASS ", label)
	else:
		failed.append(label)
		print("FAIL ", label)

func _finish() -> void:
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed, "kind": "recursos"}))
	quit(0 if failed.is_empty() else 1)

func _run() -> void:
	create_timer(20.0).timeout.connect(func() -> void: quit(1))
	if not FileAccess.file_exists("res://codigo/mundo/cartography_props.gd"):
		check(false, "local cartography factory exists")
		_finish()
		return
	var factory: GDScript = load("res://codigo/mundo/cartography_props.gd")
	check(factory != null and factory.can_instantiate(), "cartography factory compiles")
	if factory == null or not factory.can_instantiate():
		_finish()
		return
	var constants: Dictionary = factory.get_script_constant_map()
	var icons: Dictionary = constants.get("ICONS", {})
	check(icons.size() == 4, "exact four item icons, no speculative inventory kinds")
	for kind in ["map", "paper", "pencil", "pen"]:
		var path: String = icons.get(kind, "")
		var image: Texture2D = load(path) if not path.is_empty() else null
		check(image != null and image.get_width() == 128 and image.get_height() == 128, "%s 128px icon imports" % kind)
		if image != null:
			check(image.get_image().get_pixel(0, 0).a < 0.01, "%s icon transparent corners" % kind)
		var prop: Node3D = factory.create_prop(kind)
		check(prop != null and not prop.is_inside_tree(), "%s factory returns detached visual Node3D" % kind)
		if prop == null:
			continue
		check(prop.find_children("*", "CollisionObject3D", true, false).is_empty(), "%s visual factory does not own gameplay physics" % kind)
		var meshes: Array[Node] = prop.find_children("*", "MeshInstance3D", true, false)
		check(meshes.size() >= (4 if kind in ["pen", "pencil"] else 1), "%s recognizable component geometry exists" % kind)
		var valid: bool = not meshes.is_empty()
		for node in meshes:
			var instance := node as MeshInstance3D
			valid = valid and instance.mesh != null and instance.mesh.get_surface_count() > 0 and instance.material_override != null
			if instance.mesh != null:
				valid = valid and instance.mesh.get_aabb().size.length() > 0.001
		check(valid, "%s real meshes have materials and nonzero bounds" % kind)
		if kind in ["map", "paper"]:
			_test_paper_geometry(prop, kind, constants.get("PAPER_BACKGROUND", ""))
		prop.free()
	var backdrop: Texture2D = load(constants.get("PAPER_BACKGROUND", ""))
	check(backdrop != null and backdrop.get_width() >= 1024 and backdrop.get_height() >= 640, "large paper backdrop imports")
	if backdrop != null:
		var pixels: Image = backdrop.get_image()
		var center: Color = pixels.get_pixel(pixels.get_width() / 2, pixels.get_height() / 2)
		check(center.a > 0.99 and center.r > center.g and center.g > center.b, "paper center is opaque warm beige")
		check(_center_range(pixels) < 0.06, "central half of paper remains clean for unexplored cartography")
	var recipe_path: String = constants.get("RECIPE_THUMBNAIL", "")
	var recipe: Texture2D = load(recipe_path) if not recipe_path.is_empty() else null
	check(recipe != null and recipe.get_width() == 384 and recipe.get_height() == 144, "composed recipe thumbnail imports")
	if not recipe_path.is_empty():
		var source: String = FileAccess.get_file_as_string(recipe_path)
		check(not source.contains("<text") and not source.contains("quantity"), "recipe artwork has no quantities or embedded labels")
	var again: Node3D = factory.create_prop("map")
	var independent: Node3D = factory.create_prop("map")
	again.position.x = 4.0
	check(independent.position == Vector3.ZERO, "factory instances have independent transforms")
	again.free()
	independent.free()
	_test_handwriting()
	_finish()

func _test_handwriting() -> void:
	var path: String = "res://assets/cartography/handwritten_labels.gd"
	if not FileAccess.file_exists(path):
		check(false, "portable locally authored handwritten glyph helper exists")
		return
	var lettering: GDScript = load(path)
	check(lettering != null and lettering.can_instantiate(), "handwritten glyph helper compiles")
	if lettering == null or not lettering.can_instantiate():
		return
	check(lettering.supports("Hospital São José / Clínica 2"), "authored glyphs cover Portuguese building names and digits")
	check(not lettering.supports("醫院"), "unsupported handwriting is exposed, not silently claimed")
	var measured: Vector2 = lettering.measure_label("Hospital", 14.0)
	check(measured.x > 30.0 and measured.y >= 14.0 and lettering.measure_label("", 14.0).x == 0.0, "portable handwriting provides deterministic label bounds")

func _center_range(image: Image) -> float:
	var low: float = 1.0
	var high: float = 0.0
	for x in range(image.get_width() / 4, image.get_width() * 3 / 4, 19):
		for y in range(image.get_height() / 4, image.get_height() * 3 / 4, 17):
			var red: float = image.get_pixel(x, y).r
			low = minf(low, red)
			high = maxf(high, red)
	return high - low

func _closed_oriented_shell(vertices: PackedVector3Array) -> bool:
	var edges: Dictionary = {}
	for triangle in range(0, vertices.size(), 3):
		if (vertices[triangle + 1] - vertices[triangle]).cross(vertices[triangle + 2] - vertices[triangle]).length() < 0.00000001:
			return false
		for side in range(3):
			var a: String = str(vertices[triangle + side].snapped(Vector3.ONE * 0.000001))
			var b: String = str(vertices[triangle + (side + 1) % 3].snapped(Vector3.ONE * 0.000001))
			var key: String = a + ">" + b
			edges[key] = int(edges.get(key, 0)) + 1
	for key: String in edges:
		var pair: PackedStringArray = key.split(">")
		if edges[key] != 1 or edges.get(pair[1] + ">" + pair[0], 0) != 1:
			return false
	return not edges.is_empty()

func _test_paper_geometry(prop: Node3D, kind: String, texture: String) -> void:
	var sheet := prop.get_node_or_null("Sheet") as MeshInstance3D
	check(sheet != null and sheet.mesh is ArrayMesh, "%s is authored folded geometry, not a box" % kind)
	if sheet == null or not sheet.mesh is ArrayMesh:
		return
	var mesh := sheet.mesh as ArrayMesh
	var arrays: Array = mesh.surface_get_arrays(0)
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var uvs: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	check(vertices.size() >= 72 and normals.size() == vertices.size() and uvs.size() == vertices.size(), "%s has actual shell, normals and UVs" % kind)
	var top_normals: Array[Vector3] = []
	var lower: bool = false
	for normal in normals:
		if normal.y > 0.2 and not top_normals.has(normal):
			top_normals.append(normal)
		if normal.y < -0.2:
			lower = true
	check(top_normals.size() >= 3 and lower, "%s has noncoplanar creases and underside thickness" % kind)
	check(_closed_oriented_shell(vertices), "%s shell is watertight with consistent outward winding" % kind)
	var clockwise: bool = true
	for triangle in range(0, vertices.size(), 3):
		var cross_normal: Vector3 = (vertices[triangle + 1] - vertices[triangle]).cross(vertices[triangle + 2] - vertices[triangle]).normalized()
		clockwise = clockwise and cross_normal.dot(normals[triangle]) < -0.99
	check(clockwise, "%s clockwise Godot front faces match outward normals" % kind)
	var material := sheet.material_override as StandardMaterial3D
	check(material != null and material.albedo_texture != null and material.albedo_texture.resource_path == texture, "%s reuses clean nongeographic paper texture" % kind)
	if kind == "map":
		check(mesh.get_aabb().size.y > 0.035, "map accordion folds have real depth")
		check(prop.get_node_or_null("LayerEdges") != null, "map includes layered folded paper edges")
