class_name CartographyProps
extends RefCounted
## Locally authored visual props, metres, Y up; no gameplay/collision ownership.
## Map/paper rest in XZ. Writing instruments lie along X, points toward -X.
## The blank 3D sheets carry NO world/cartographic data. Only icon strokes decorate.

const ICONS := {
	"map": "res://assets/cartography/map.svg",
	"paper": "res://assets/cartography/paper.svg",
	"pencil": "res://assets/cartography/pencil.svg",
	"pen": "res://assets/cartography/pen.svg",
}
const PAPER_BACKGROUND := "res://assets/cartography/paper_background.svg"
const RECIPE_THUMBNAIL := "res://assets/cartography/recipe.svg"

static func create_prop(kind: String) -> Node3D:
	if not ICONS.has(kind):
		push_error("Unknown cartography visual kind: %s" % kind)
		return null
	var prop := Node3D.new()
	prop.name = "Cartography_" + kind
	if kind == "map" or kind == "paper":
		_build_paper(prop, kind == "map")
	elif kind == "pencil":
		_build_pencil(prop)
	else:
		_build_pen(prop)
	return prop

static func _material(color: Color, metallic: float = 0.0) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.84 if metallic == 0.0 else 0.38
	material.metallic = metallic
	return material

static func _mesh(parent: Node3D, label: String, mesh: Mesh, material: Material, at := Vector3.ZERO) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.name = label
	node.mesh = mesh
	node.material_override = material
	node.position = at
	parent.add_child(node)
	return node

static func _build_paper(parent: Node3D, folded: bool) -> void:
	var material := _material(Color("#eee3c8"))
	material.albedo_texture = load(PAPER_BACKGROUND)
	material.vertex_color_use_as_albedo = folded
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	var xs := PackedFloat32Array([-0.18, -0.09, 0.0, 0.09, 0.18]) if folded else PackedFloat32Array([-0.14, -0.05, 0.045, 0.14])
	var ys := PackedFloat32Array([0.014, 0.060, 0.017, 0.057, 0.012]) if folded else PackedFloat32Array([0.007, 0.009, 0.005, 0.011])
	var depth: float = 0.25 if folded else 0.37
	_mesh(parent, "Sheet", _paper_mesh(xs, ys, depth, 0.0015, folded), material)
	if folded:
		var layers := Node3D.new()
		layers.name = "LayerEdges"
		parent.add_child(layers)
		for index in range(2):
			_mesh(layers, "PaperLeaf%d" % index, _paper_mesh(xs, ys, depth - 0.0015 * (index + 1), 0.0012, true), material, Vector3(0.0, -0.0026 * (index + 1), -0.001 * (index + 1)))

static func _paper_mesh(xs: PackedFloat32Array, ys: PackedFloat32Array, depth: float, thickness: float, folded: bool) -> ArrayMesh:
	# Connected faceted sheet shell. Every accordion ridge is a true 3D edge;
	# the sparse depth subdivisions add shallow crumple/curl without busy center art.
	var top: Array[Vector3] = []
	var uv: Array[Vector2] = []
	var rows: int = 4
	for x_index in range(xs.size()):
		for z_index in range(rows):
			var v: float = float(z_index) / float(rows - 1)
			var curl: float = 0.0035 * sin(float(x_index) * 1.7 + float(z_index) * 2.1)
			if z_index == 1 or z_index == 2:
				curl *= 0.35
			top.append(Vector3(xs[x_index], ys[x_index] + curl, (v - 0.5) * depth))
			uv.append(Vector2(float(x_index) / float(xs.size() - 1), v))
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	for x_index in range(xs.size() - 1):
		for z_index in range(rows - 1):
			var a: int = x_index * rows + z_index
			var b: int = a + 1
			var c: int = (x_index + 1) * rows + z_index + 1
			var d: int = c - 1
			_quad(vertices, normals, uvs, top[a], top[b], top[c], top[d], uv[a], uv[b], uv[c], uv[d])
			var down := Vector3(0.0, -thickness, 0.0)
			_quad(vertices, normals, uvs, top[d] + down, top[c] + down, top[b] + down, top[a] + down, uv[d], uv[c], uv[b], uv[a])
	# Counterclockwise perimeter when viewed from above, then real thin edge walls.
	var edge: Array[int] = []
	for x_index in range(xs.size()):
		edge.append(x_index * rows)
	for z_index in range(1, rows):
		edge.append((xs.size() - 1) * rows + z_index)
	for x_index in range(xs.size() - 2, -1, -1):
		edge.append(x_index * rows + rows - 1)
	for z_index in range(rows - 2, 0, -1):
		edge.append(z_index)
	for index in range(edge.size()):
		var a: int = edge[index]
		var b: int = edge[(index + 1) % edge.size()]
		var down := Vector3(0.0, -thickness, 0.0)
		_quad(vertices, normals, uvs, top[b], top[b] + down, top[a] + down, top[a], uv[b], uv[b], uv[a], uv[a])
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	if folded:
		# Tint the central valley only. The two raised folds keep the paper tone.
		var crease := Color("#81a39c").srgb_to_linear()
		var colors := PackedColorArray()
		for uv_point in uvs:
			colors.append(crease if is_equal_approx(uv_point.x, 0.5) else Color.WHITE)
		arrays[Mesh.ARRAY_COLOR] = colors
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh

static func _quad(vertices: PackedVector3Array, normals: PackedVector3Array, uvs: PackedVector2Array, a: Vector3, b: Vector3, c: Vector3, d: Vector3, ua: Vector2, ub: Vector2, uc: Vector2, ud: Vector2) -> void:
	for triangle in [[a, b, c, ua, ub, uc], [a, c, d, ua, uc, ud]]:
		var normal: Vector3 = (triangle[1] - triangle[0]).cross(triangle[2] - triangle[0]).normalized()
		# Godot's front faces use clockwise winding. Keep outward lighting normals.
		for index in [0, 2, 1]:
			vertices.append(triangle[index])
			normals.append(normal)
			uvs.append(triangle[index + 3])

static func _rod(parent: Node3D, label: String, center: Vector3, length: float, left_radius: float, right_radius: float, material: Material, sides: int = 12) -> MeshInstance3D:
	var cylinder := CylinderMesh.new()
	cylinder.height = length
	cylinder.bottom_radius = left_radius
	cylinder.top_radius = right_radius
	cylinder.radial_segments = sides
	cylinder.rings = 1
	var node := _mesh(parent, label, cylinder, material, center)
	node.rotation.z = -PI / 2.0
	return node

static func _build_pencil(parent: Node3D) -> void:
	var lacquer := _material(Color("#e7a126"))
	var wood := _material(Color("#f6dfb4"))
	var graphite := _material(Color("#24232a"))
	var metal := _material(Color("#59616a"), 0.7)
	var eraser := _material(Color("#da7365"))
	var y: float = 0.007
	_rod(parent, "HexagonalLacquer", Vector3(0.005, y, 0.0), 0.145, 0.0055, 0.0055, lacquer, 6)
	_rod(parent, "ExposedSharpenedWood", Vector3(-0.079, y, 0.0), 0.023, 0.0013, 0.0055, wood, 6)
	_rod(parent, "GraphitePoint", Vector3(-0.094, y, 0.0), 0.008, 0.0, 0.0013, graphite, 6)
	_rod(parent, "Ferrule", Vector3(0.083, y, 0.0), 0.014, 0.0061, 0.0061, metal, 12)
	_rod(parent, "Eraser", Vector3(0.096, y, 0.0), 0.013, 0.0056, 0.0056, eraser, 10)
	for index in range(3):
		_rod(parent, "FerruleRidge%d" % index, Vector3(0.079 + index * 0.004, y, 0.0), 0.0008, 0.0064, 0.0064, metal)

static func _build_pen(parent: Node3D) -> void:
	var body := _material(Color("#287ba4"))
	var grip := _material(Color("#122237"))
	var metal := _material(Color("#d7e7ed"), 0.75)
	var y: float = 0.009
	_rod(parent, "InkBarrel", Vector3(-0.001, y, 0.0), 0.132, 0.0055, 0.006, body)
	_rod(parent, "Grip", Vector3(-0.050, y, 0.0), 0.035, 0.0058, 0.0058, grip)
	_rod(parent, "MetalNib", Vector3(-0.078, y, 0.0), 0.020, 0.0007, 0.0058, metal)
	_rod(parent, "InkPoint", Vector3(-0.089, y, 0.0), 0.003, 0.0002, 0.0007, grip)
	_rod(parent, "Cap", Vector3(0.061, y, 0.0), 0.052, 0.007, 0.007, grip)
	_rod(parent, "CapBand", Vector3(0.036, y, 0.0), 0.003, 0.0072, 0.0072, metal)
	# Raised clip has a connected bridge and a long visible strip, not a painted line.
	var clip := BoxMesh.new()
	clip.size = Vector3(0.038, 0.0015, 0.003)
	_mesh(parent, "PocketClip", clip, metal, Vector3(0.060, y + 0.010, 0.0))
	var bridge := BoxMesh.new()
	bridge.size = Vector3(0.003, 0.005, 0.003)
	_mesh(parent, "ClipBridge", bridge, metal, Vector3(0.078, y + 0.008, 0.0))
	for index in range(5):
		_rod(parent, "GripRib%d" % index, Vector3(-0.065 + index * 0.006, y, 0.0), 0.0012, 0.0062, 0.0062, grip)
