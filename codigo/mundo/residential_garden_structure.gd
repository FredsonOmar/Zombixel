extends RefCounted
const LAYOUT := "res://assets/residential_quality/garden_structure.json"
const ROOT_NAME := "ResidentialGardenStructure"

# BEGIN SHARED BUILDER
const ALPHA := "res://assets/residential_quality/plants/searsia_lucida/textures/searsia_lucida_albedo_alpha_1k.png"
const NORMAL := "res://assets/residential_quality/plants/searsia_lucida/textures/searsia_lucida_nor_gl_1k.jpg"
const ARM := "res://assets/residential_quality/plants/searsia_lucida/textures/searsia_lucida_arm_1k.jpg"
const EPS := 0.001

static func _legacy(label: String) -> bool:
	return label in ["GroundcoverLeaves", "LeafLitter", "WeedStems", "DriedSeedheads", "WildflowerPetals"] or label.begins_with("GardenFlower") or label.begins_with("ShrubLeaves")

static func _one(scene: Node, label: String, errors: Array) -> Node:
	var found: Array[Node] = scene.find_children(label, "", true, false)
	if found.size() != 1:
		errors.append("Expected exactly one " + label)
		return null
	return found[0]

# Each row is a measured source-atlas outline. The midrib and edges retain
# source centerline offsets rather than remapping the atlas to a rectangle.
static func _leaf_mesh(profile: Dictionary, material: Material) -> ArrayMesh:
	var stations: Array = profile.stations
	var bbox: Array = profile.bbox_pixels
	var length_px: float = float(bbox[3]) - float(bbox[1])
	var origin_x: float = (float(bbox[0]) + float(bbox[2])) * 0.5 / 1024.0
	var vertices: Array[Vector3] = []
	var uvs: Array[Vector2] = []
	for row in stations.size():
		var station: Dictionary = stations[row]
		var l: Array = station.left_uv
		var r: Array = station.right_uv
		var left: Vector2 = Vector2(float(l[0]), float(l[1]))
		var right: Vector2 = Vector2(float(r[0]), float(r[1]))
		# The second profile's top row crosses a separate component across a
		# transparent gap. Its true connected run ends at x=238 on row 244.
		if int(bbox[0]) == 186 and row == 0:
			right.x = 238.0 / 1024.0
		var mid: Vector2 = (left + right) * 0.5
		# Slight inset limits edge bleed while retaining the traced silhouette.
		left = left.lerp(mid, 0.035)
		right = right.lerp(mid, 0.035)
		var t: float = float(station.t)
		for col in 3:
			var uv: Vector2 = left if col == 0 else (mid if col == 1 else right)
			var x: float = (uv.x - origin_x) * 1024.0 / length_px
			var crease: float = (0.027 if col == 1 else 0.0) * sin(PI * t)
			var curl: float = 0.055 * t * t
			vertices.append(Vector3(x, crease + curl, t))
			uvs.append(uv)
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for row in stations.size() - 1:
		for col in 2:
			var a: int = row * 3 + col
			var b: int = a + 1
			var c: int = a + 3
			var d: int = c + 1
			for idx: int in [a, c, b, b, c, d]:
				st.set_uv(uvs[idx])
				st.add_vertex(vertices[idx])
	st.generate_normals()
	st.generate_tangents()
	var mesh: ArrayMesh = st.commit()
	mesh.surface_set_material(0, material)
	return mesh

static func _segment(a: Vector3, b: Vector3, radius: float) -> Transform3D:
	var delta: Vector3 = b - a
	var direction: Vector3 = delta.normalized()
	var side: Vector3 = direction.cross(Vector3.FORWARD)
	if side.length_squared() < 0.01:
		side = direction.cross(Vector3.RIGHT)
	side = side.normalized()
	var other: Vector3 = side.cross(direction).normalized()
	return Transform3D(Basis(side * radius, direction * delta.length(), other * radius), (a + b) * 0.5)

static func _batch(parent: Node3D, label: String, mesh: Mesh, poses: Array[Transform3D], material: Material) -> MultiMeshInstance3D:
	var data: PackedFloat32Array = PackedFloat32Array()
	data.resize(poses.size() * 12)
	for i in poses.size():
		var pose: Transform3D = poses[i]
		for row in 3:
			for col in 3:
				data[i * 12 + row * 4 + col] = pose.basis[col][row]
			data[i * 12 + row * 4 + 3] = pose.origin[row]
	var mm: MultiMesh = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = poses.size()
	mm.buffer = data
	var node: MultiMeshInstance3D = MultiMeshInstance3D.new()
	node.name = label
	node.set_meta("role", label)
	node.multimesh = mm
	node.material_override = material
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	if DisplayServer.get_name() == "headless":
		node.set_meta("headless_instance_upload", data)
	parent.add_child(node)
	return node

static func _build(scene: Node3D, layout_path: String, root_name: String) -> Dictionary:
	var errors: Array = []
	if scene == null or not is_instance_valid(scene) or not scene.is_inside_tree():
		return {"ok":false, "errors":["Live scene required"]}
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(layout_path)) if FileAccess.file_exists(layout_path) else null
	if not parsed is Dictionary or not parsed.get("plants") is Array or not parsed.get("leaf_profiles") is Dictionary or parsed.leaf_profiles.get("profiles", []).size() != 4:
		return {"ok":false, "errors":["Invalid authored composition or leaf profiles"]}
	var landscape: Node = _one(scene, "ResidentialLandscape", errors)
	var botany: Node = _one(scene, "ResidentialBotany", errors)
	if not landscape is Node3D or not botany is Node3D or scene.find_child(root_name, true, false) != null:
		errors.append("Invalid landscape, botany, or conflicting root")
	if not errors.is_empty():
		return {"ok":false, "errors":errors}
	var albedo: Texture2D = load(ALPHA) as Texture2D
	var normal: Texture2D = load(NORMAL) as Texture2D
	var arm: Texture2D = load(ARM) as Texture2D
	if albedo == null or normal == null or arm == null:
		return {"ok":false, "errors":["Existing leaf textures unavailable"]}
	var leaf_mat: StandardMaterial3D = StandardMaterial3D.new()
	leaf_mat.resource_name = "Authored_opaque_leaf_PBR"
	leaf_mat.albedo_texture = albedo
	leaf_mat.transparency = BaseMaterial3D.TRANSPARENCY_DISABLED
	leaf_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	leaf_mat.normal_enabled = true
	leaf_mat.normal_texture = normal
	leaf_mat.roughness_texture = arm
	leaf_mat.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
	leaf_mat.roughness = 1.0
	var source: PackedScene = load("res://assets/residential_quality/plants/searsia_lucida/searsia_lucida_1k.gltf") as PackedScene
	if source == null:
		return {"ok":false, "errors":["Existing bark source unavailable"]}
	var provider: Node = source.instantiate()
	var bark_source: Node = provider.find_child("searsia_lucida_a_LOD0", true, false)
	if not bark_source is MeshInstance3D or (bark_source as MeshInstance3D).mesh == null:
		provider.free()
		return {"ok":false, "errors":["Existing bark surface unavailable"]}
	var bark: Material = (bark_source as MeshInstance3D).get_active_material(0)
	provider.free()
	if bark == null:
		return {"ok":false, "errors":["Existing bark material unavailable"]}
	var leaf_meshes: Array[ArrayMesh] = []
	for profile: Dictionary in parsed.leaf_profiles.profiles:
		if not profile.get("stations") is Array or profile.stations.size() != 13:
			return {"ok":false, "errors":["Leaf station count invalid"]}
		leaf_meshes.append(_leaf_mesh(profile, leaf_mat))
	var branch_mesh: CylinderMesh = CylinderMesh.new()
	branch_mesh.top_radius = 0.72
	branch_mesh.bottom_radius = 1.0
	branch_mesh.height = 1.0
	branch_mesh.radial_segments = 6
	branch_mesh.rings = 1
	branch_mesh.material = bark
	var landscape_pose: Transform3D = scene.global_transform.affine_inverse() * (landscape as Node3D).global_transform
	if absf(landscape_pose.basis.determinant()) < EPS:
		return {"ok":false, "errors":["Singular landscape basis"]}
	var root: Node3D = Node3D.new()
	root.name = root_name
	root.visible = false
	landscape.add_child(root)
	var records: Array = []
	for entry: Dictionary in parsed.plants:
		if not entry.get("bed") in ["back", "island", "front"]:
			errors.append("Invalid bed")
			break
		var index: int = records.size()
		var rng: RandomNumberGenerator = RandomNumberGenerator.new()
		rng.seed = int(parsed.get("seed", 462119)) + index * 7919
		var height: float = float(entry.height)
		var crown_r: float = 0.88 if entry.bed == "back" else (0.73 if entry.bed == "island" else 0.54)
		var cx: float = float(entry.x)
		var cz: float = float(entry.z)
		if height <= 0.0 or cx - crown_r - 0.2 < -12.4 or cx + crown_r + 0.2 > 2.0 or cz - crown_r - 0.2 < -9.0 or cz + crown_r + 0.2 > 9.0:
			errors.append("Invalid plant envelope")
			break
		var plant: Node3D = Node3D.new()
		plant.name = "%s_%s_%02d" % [entry.bed, entry.variant, index]
		plant.transform = landscape_pose.affine_inverse() * Transform3D(Basis.IDENTITY, Vector3(cx, 0.025, cz))
		plant.set_meta("authored_canopy", true)
		plant.set_meta("canopy_index", index)
		plant.set_meta("bed", entry.bed)
		plant.set_meta("variant", entry.variant)
		plant.set_meta("species", "searsia_lucida")
		plant.set_meta("role", "mature_canopy")
		root.add_child(plant)
		var leaves: Array = [[], [], [], []]
		var branches: Array[Transform3D] = []
		var trunk_top: Vector3 = Vector3(0, height * 0.39, 0)
		branches.append(_segment(Vector3.ZERO, trunk_top, 0.042 if entry.bed == "back" else 0.027))
		var clumps: int = 24 if entry.bed == "back" else (17 if entry.bed == "island" else 12)
		var per_clump: int = 84 if entry.bed == "back" else (64 if entry.bed == "island" else 46)
		# Seven unequal interlocking crown lobes, not foliage strung along thin axes.
		# Leaf mesh/UVs/counts/materials remain exact; author only growth poses.
		var span: float = 1.18 if entry.bed == "back" else (1.06 if entry.bed == "island" else 0.75)
		var crown_y: float = height * 0.64
		for c in clumps:
			var lobe: int = c % 7
			var lobe_angle: float = float(lobe) * 2.399963 + float(entry.yaw)
			var lobe_factor: float = [0.78,0.62,0.94,0.69,0.84,0.56,0.74][lobe]
			var radial: float = span * (0.55 if lobe > 0 else 0.12)
			var center: Vector3 = Vector3(cos(lobe_angle)*radial, crown_y+height*[-0.06,0.10,-0.02,0.05,-0.12,0.01,-0.08][lobe],sin(lobe_angle)*radial)
			var tip: Vector3 = center + Vector3(rng.randf_range(-0.07,0.07),rng.randf_range(-0.04,0.04),rng.randf_range(-0.07,0.07))
			var fork: Vector3 = Vector3(tip.x*0.44,height*(0.31+0.04*float(lobe%3)),tip.z*0.44)
			branches.append(_segment(trunk_top*rng.randf_range(0.72,1.0),fork,0.015))
			branches.append(_segment(fork,tip,0.008))
			var radii: Vector3 = Vector3(span*0.69*lobe_factor,height*(0.19+float(lobe%3)*0.025),span*0.62*lobe_factor)
			for j in per_clump:
				var az: float = float(j)*2.399963+rng.randf_range(-0.20,0.20)+float(c)*0.71
				var vertical: float = rng.randf_range(-0.92,0.99)
				var horizontal: float = sqrt(maxf(0.0,1.0-vertical*vertical))
				var shell: Vector3 = Vector3(cos(az)*horizontal,vertical,sin(az)*horizontal)
				var position: Vector3 = center + shell*radii*rng.randf_range(0.88,1.04)
				var normal_axis: Vector3 = Vector3(shell.x/radii.x,shell.y/radii.y,shell.z/radii.z).normalized()
				var side: Vector3 = Vector3.UP.cross(normal_axis).normalized()
				if side.length_squared() < 0.01:side=Vector3.RIGHT
				var outward: Vector3 = side.cross(normal_axis).normalized()
				var basis: Basis = Basis(side,normal_axis,outward).rotated(normal_axis,rng.randf_range(-PI,PI))
				var scale: float = rng.randf_range(0.07,0.12)
				basis=basis.scaled(Vector3.ONE*scale)
				leaves[rng.randi_range(0,3)].append(Transform3D(basis,position))
		# Local litter/low foliage remains under each canopy, never a plot scatter.
		for j in 90:
			var a: float = rng.randf_range(0, TAU)
			var r: float = crown_r * sqrt(rng.randf()) * 0.92
			var ground_basis: Basis = Basis(Vector3.UP, a) * Basis(Vector3.RIGHT, -PI * 0.48)
			ground_basis = ground_basis.scaled(Vector3.ONE * rng.randf_range(0.07, 0.11))
			leaves[rng.randi_range(0, 3)].append(Transform3D(ground_basis, Vector3(cos(a) * r, 0.035 + rng.randf_range(0, 0.025), sin(a) * r)))
		var batches: Array[Node] = []
		var leaf_count: int = 0
		for group in 4:
			var typed_poses: Array[Transform3D] = []
			typed_poses.assign(leaves[group])
			leaf_count += typed_poses.size()
			batches.append(_batch(plant, "Leaves_%d" % group, leaf_meshes[group], typed_poses, leaf_mat))
		batches.append(_batch(plant, "Branches", branch_mesh, branches, bark))
		records.append({"node":plant, "bed":entry.bed, "batches":batches, "leaf_count":leaf_count, "branch_count":branches.size()})
	if not errors.is_empty():
		root.free()
		return {"ok":false, "errors":errors}
	var controlled: Array = [botany]
	for child: Node in landscape.get_children():
		if child is Node3D and _legacy(String(child.name)):
			controlled.append(child)
	return {"ok":true, "errors":[], "root":root, "controlled":controlled, "records":records}
# END SHARED BUILDER

static func apply(scene: Node3D) -> bool:
	if scene == null or not is_instance_valid(scene):
		push_error("Garden structure requires a live scene")
		return false
	var existing: Array[Node] = scene.find_children(ROOT_NAME, "", true, false)
	if not existing.is_empty():
		if existing.size() == 1 and existing[0].get_parent() != null and existing[0].get_parent().name == "ResidentialLandscape" and existing[0].get_meta("garden_structure_complete", false):
			return true
		push_error("Garden structure conflicting root")
		return false
	var result: Dictionary = _build(scene, LAYOUT, ROOT_NAME)
	if not result.ok:
		for error: Variant in result.errors:
			push_error("Garden structure: " + str(error))
		return false
	for node: Node in result.controlled:
		(node as Node3D).visible = false
	var holder: Node3D = result.root
	holder.set_meta("garden_structure_complete", true)
	holder.visible = true
	return true
