extends RefCounted
## Original, deterministic geometric residential planting. No runtime simulation.

const GRASS_BLADES := 90000
const GARDEN := Rect2(-12.4, -9.0, 14.4, 19.8)
const APPROACH := Rect2(-12.4, 9.0, 18.05, 1.3)

static func build(parent: Node3D, _materials: Dictionary, seed_value: int = 17321) -> Node3D:
	var root := Node3D.new()
	root.name = "ResidentialLandscape"
	parent.add_child(root)
	root.set_meta("seed", seed_value)
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var foliage := _foliage_material()
	_grass(root, rng, foliage)
	_shrubs_and_hedges(root, rng, foliage, _materials)
	_ground_details(root, rng, foliage)
	_flowering_patches(root, rng, foliage)
	_fence(root, rng, _materials)
	_streetlamp(root, _materials)
	return root

static func _foliage_material() -> ShaderMaterial:
	# Opaque, actual silhouettes: no alpha-cutout quads, noise or time dependence.
	var shader := Shader.new()
	shader.code = """shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
void fragment() {
	// Authored foliage palettes are sRGB, while ALBEDO expects linear light.
	// Without decoding, mid-tone greens become washed-out pale leaves.
	vec3 srgb = clamp(COLOR.rgb, vec3(0.0), vec3(1.0));
	vec3 linear_color = mix(srgb / 12.92, pow((srgb + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), srgb));
	ALBEDO = linear_color;
	ROUGHNESS = 0.91;
	SPECULAR = 0.18;
	BACKLIGHT = linear_color * 0.30;
	if (!FRONT_FACING) { NORMAL = -NORMAL; }
}
"""
	var material := ShaderMaterial.new()
	material.shader = shader
	return material

static func _grass(root: Node3D, rng: RandomNumberGenerator, material: Material) -> void:
	var noise := FastNoiseLite.new()
	noise.seed = rng.randi()
	noise.frequency = 0.43
	noise.fractal_octaves = 3
	# Independent authored height field; never consume placement/color RNG.
	var height_noise := FastNoiseLite.new()
	height_noise.seed = int(root.get_meta("seed", 17321)) + 7811
	height_noise.frequency = 0.18
	height_noise.fractal_octaves = 2
	for variant in 6:
		var mesh := _blade_mesh(variant)
		var transforms: Array[Transform3D] = []
		var colors: Array[Color] = []
		var attempts := 0
		while transforms.size() < GRASS_BLADES / 6 and attempts < GRASS_BLADES * 3:
			attempts += 1
			var x := rng.randf_range(-12.02, 1.70)
			var z := rng.randf_range(-8.42, 8.85)
			var density := clampf(0.52 + noise.get_noise_2d(x, z) * 0.83, 0.12, 0.94)
			var edge_width: float = 0.45 + noise.get_noise_2d(x * 1.7 + 31, z * 1.7) * 0.35
			density *= smoothstep(0.0, edge_width, minf(x + 12.02, 1.70 - x))
			if rng.randf() > density:
				continue
			var height := clampf(0.10 + density * 0.27 + rng.randf_range(-0.12, 0.13), 0.07, 0.55)
			var basis := Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(rng.randf_range(0.65, 1.4), height, rng.randf_range(0.65, 1.4)))
			# Match the inspected GPU candidate after native float32 basis storage.
			var sample_at := Vector2(x, z)
			basis.y.y *= 1.0 - 0.78 * smoothstep(-0.05, 0.20, height_noise.get_noise_2d(sample_at.x, sample_at.y))
			var transform := Transform3D(basis, Vector3(x, 0.026, z))
			var bounds := transform * mesh.get_aabb()
			var footprint := Rect2(bounds.position.x, bounds.position.z, bounds.size.x, bounds.size.z)
			if footprint.intersects(APPROACH) or not GARDEN.encloses(footprint):
				continue
			transforms.append(transform)
			var dry := clampf(0.30 - noise.get_noise_2d(x + 67, z) * 0.7 + rng.randf_range(-0.22, 0.22), 0.0, 0.9)
			var col := Color(0.30, 0.37, 0.15).lerp(Color(0.51, 0.46, 0.255), dry)
			colors.append(col * rng.randf_range(0.72, 1.19))
		_batch(root, "GrassBlades%d" % variant, mesh, material, transforms, colors)

static func _blade_mesh(variant: int) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var bend := 0.10 + float(variant) * 0.025
	var width := 0.010 + float(variant % 3) * 0.006
	for segment in 4:
		var t := float(segment) / 4.0
		var u := float(segment + 1) / 4.0
		var a := Vector3(bend * t * t - width * (1.0 - t), t, 0)
		var b := Vector3(bend * t * t + width * (1.0 - t), t, 0)
		var c := Vector3(bend * u * u - width * (1.0 - u), u, 0.015 * sin(u * PI))
		var d := Vector3(bend * u * u + width * (1.0 - u), u, 0.015 * sin(u * PI))
		_triangle(st, a, c, b, Color(0.52, 0.57, 0.36).lerp(Color(1.12, 1.08, 0.88), t))
		if segment < 3:
			_triangle(st, b, c, d, Color(0.62, 0.67, 0.43).lerp(Color(1.10, 1.07, 0.89), u))
	st.generate_normals()
	return st.commit()

static func _triangle(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, color: Color) -> void:
	st.set_color(color)
	st.set_uv(Vector2(0, 0))
	st.add_vertex(a)
	st.set_uv(Vector2(0.5, 1))
	st.add_vertex(b)
	st.set_uv(Vector2(1, 0))
	st.add_vertex(c)

static func _batch(root: Node3D, label: String, mesh: Mesh, material: Material, transforms: Array[Transform3D], colors: Array[Color]) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = mesh
	mm.instance_count = transforms.size()
	# Upload once per batch, rather than making ~220k rendering-server calls.
	var upload := PackedFloat32Array()
	upload.resize(transforms.size() * 16)
	for i in transforms.size():
		var t := transforms[i]
		var c := colors[i]
		var j := i * 16
		upload[j] = t.basis.x.x
		upload[j + 1] = t.basis.y.x
		upload[j + 2] = t.basis.z.x
		upload[j + 3] = t.origin.x
		upload[j + 4] = t.basis.x.y
		upload[j + 5] = t.basis.y.y
		upload[j + 6] = t.basis.z.y
		upload[j + 7] = t.origin.y
		upload[j + 8] = t.basis.x.z
		upload[j + 9] = t.basis.y.z
		upload[j + 10] = t.basis.z.z
		upload[j + 11] = t.origin.z
		upload[j + 12] = c.r
		upload[j + 13] = c.g
		upload[j + 14] = c.b
		upload[j + 15] = 1.0
	mm.buffer = upload
	var node := MultiMeshInstance3D.new()
	# Godot's dummy renderer intentionally discards MultiMesh buffers. Retain
	# the exact submitted payload only there for deterministic geometry audits.
	# The graphical runtime keeps no second CPU copy.
	if DisplayServer.get_name() == "headless":
		node.set_meta("headless_instance_upload", upload)
	node.name = label
	node.multimesh = mm
	node.material_override = material
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	root.add_child(node)
	return node

static func _leaf_mesh(variant: int) -> ArrayMesh:
	# Six triangular facets form a ridged, pointed leaf, not a transparent card.
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var w := 0.31 + float(variant) * 0.09
	var p: Array[Vector3] = [Vector3.ZERO, Vector3(-w, 0, 0.32), Vector3(-w * 0.65, -0.03, 0.72), Vector3(0, 0.015, 1), Vector3(w * 0.65, -0.03, 0.72), Vector3(w, 0, 0.32)]
	var ridge := Vector3(0, 0.14, 0.44)
	for i in 6:
		var col := Color(0.73, 0.77, 0.63) if i < 3 else Color(1.03, 1.04, 0.91)
		_triangle(st, p[i], ridge, p[(i + 1) % 6], col)
	st.generate_normals()
	return st.commit()

static func _canopy_leaf_mesh(variant: int) -> ArrayMesh:
	# Smaller folded leaves retain real depth with four faces. Keep the broad
	# six-facet mesh unchanged for unrelated groundcover and flowers.
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var width: float = 0.31 + variant * 0.09
	var outline: Array[Vector3] = [Vector3.ZERO, Vector3(-width, 0, 0.38), Vector3(0, 0.015, 1), Vector3(width, 0, 0.38)]
	var ridge := Vector3(0, 0.10, 0.44)
	for index in 4:
		var color := Color(0.84, 0.87, 0.75) if index < 2 else Color(1.02, 1.03, 0.92)
		_triangle(surface, outline[index], ridge, outline[(index + 1) % 4], color)
	surface.generate_normals()
	return surface.commit()

static func _shrubs_and_hedges(root: Node3D, rng: RandomNumberGenerator, material: Material, materials: Dictionary) -> void:
	var centers: Array[Vector3] = [Vector3(-10.1, 0, -5.5), Vector3(-4.0, 0, -6.4), Vector3(-8.6, 0, -0.4), Vector3(-1.4, 0, 0.5), Vector3(-6.8, 0, 7.5), Vector3(-1.5, 0, 6.7)]
	var branch_transforms: Array[Transform3D] = []
	var branch_colors: Array[Color] = []
	for group in 2:
		for variant in 3:
			var transforms: Array[Transform3D] = []
			var colors: Array[Color] = []
			var plants := centers.duplicate()
			if group == 1:
				plants.clear()
				for side in 2:
					var count := 16 if side == 0 else 26
					for n in count:
						var x: float = -11.0 + float(n) * (12.2 / (count - 1))
						var z: float = 8.35 + sin(float(n) * 1.74) * 0.16 if side == 0 else -8.2
						plants.append(Vector3(x, 0, z))
			for center in plants:
				var height := rng.randf_range(0.75, 1.14) if group == 0 else rng.randf_range(0.65, 0.95)
				var radius := rng.randf_range(0.85, 1.25) if group == 0 else 0.34
				var lobes: Array[Vector3] = []
				for twig in 9:
					var angle := float(twig) * TAU / 9.0 + rng.randf_range(-0.3, 0.3)
					var lobe := Vector3(cos(angle) * radius * 0.59, height * rng.randf_range(0.48, 0.82), sin(angle) * radius * 0.59)
					lobes.append(lobe)
					if variant == 0:
						branch_transforms.append(_between(center + Vector3(0, 0.04, 0), center + lobe, 0.015 if group == 0 else 0.009))
						branch_colors.append(Color(0.40, 0.36, 0.27))
				for leaf in (1600 if group == 0 else 300):
					var lobe := lobes[rng.randi_range(0, lobes.size() - 1)]
					var angle := rng.randf() * TAU
					var distance := sqrt(rng.randf()) * radius * 0.39
					var pos: Vector3 = center + lobe + Vector3(cos(angle) * distance, rng.randf_range(-0.16, 0.18), sin(angle) * distance)
					var length := rng.randf_range(0.06, 0.12) if group == 0 else rng.randf_range(0.045, 0.085)
					var basis := Basis.from_euler(Vector3(rng.randf_range(-0.95, 0.95), rng.randf() * TAU, rng.randf_range(-0.7, 0.7))).scaled(Vector3(length, length, length))
					transforms.append(Transform3D(basis, pos))
					var base := Color(0.23, 0.31, 0.12).lerp(Color(0.42, 0.46, 0.22), rng.randf())
					if variant == 2:
						base = base.lerp(Color(0.39, 0.39, 0.25), 0.35)
					colors.append(base * rng.randf_range(0.72, 1.12))
			_batch(root, ("ShrubLeaves" if group == 0 else "HedgeLeaves") + str(variant), _canopy_leaf_mesh(variant), material, transforms, colors)
	var branch_mesh := CylinderMesh.new()
	branch_mesh.height = 1.0
	branch_mesh.top_radius = 0.24
	branch_mesh.bottom_radius = 0.5
	branch_mesh.radial_segments = 5
	branch_mesh.rings = 1
	_batch(root, "WoodyBranches", branch_mesh, _solid_material(materials, "bark", Color(0.40, 0.35, 0.25)), branch_transforms, branch_colors)

static func _between(a: Vector3, b: Vector3, width: float) -> Transform3D:
	var delta := b - a
	var basis := Basis(Quaternion(Vector3.UP, delta.normalized())).scaled(Vector3(width, delta.length(), width))
	return Transform3D(basis, (a + b) * 0.5)

static func _safe_point(rng: RandomNumberGenerator) -> Vector3:
	var p := Vector3(rng.randf_range(-11.45, 1.2), 0.035, rng.randf_range(-8.30, 8.30))
	return p

static func _ground_details(root: Node3D, rng: RandomNumberGenerator, material: Material) -> void:
	var transforms: Array[Transform3D] = []
	var colors: Array[Color] = []
	# Rosettes sharing a center create botanical patches rather than a uniform scatter.
	for plant in 1100:
		var center := _safe_point(rng)
		for leaf in 7:
			var length := rng.randf_range(0.15, 0.32)
			var basis := Basis.from_euler(Vector3(-rng.randf_range(0.08, 0.8), float(leaf) * TAU / 7.0 + rng.randf_range(-0.3, 0.3), 0)).scaled(Vector3(length, length, length))
			transforms.append(Transform3D(basis, center))
			colors.append(Color(0.20, 0.27, 0.12).lerp(Color(0.37, 0.37, 0.19), rng.randf()))
	_batch(root, "GroundcoverLeaves", _leaf_mesh(2), material, transforms, colors)
	transforms.clear()
	colors.clear()
	for leaf in 720:
		var center := _safe_point(rng)
		var length := rng.randf_range(0.055, 0.13)
		transforms.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(length, length * 0.18, length)), center))
		colors.append(Color(0.25, 0.18, 0.085).lerp(Color(0.50, 0.38, 0.17), rng.randf()))
	_batch(root, "LeafLitter", _leaf_mesh(1), material, transforms, colors)
	var stems: Array[Transform3D] = []
	var stem_colors: Array[Color] = []
	var seeds: Array[Transform3D] = []
	var seed_colors: Array[Color] = []
	var petals: Array[Transform3D] = []
	var petal_colors: Array[Color] = []
	for plant in 390:
		var start := _safe_point(rng)
		var height := rng.randf_range(0.22, 0.55)
		var tip := start + Vector3(rng.randf_range(-0.08, 0.08), height, rng.randf_range(-0.08, 0.08))
		stems.append(_between(start, tip, 0.006))
		stem_colors.append(Color(0.42, 0.36, 0.19))
		for spike in 3:
			var basis := Basis.from_euler(Vector3(0.45, rng.randf() * TAU, 0)).scaled(Vector3(0.025, 0.045, 0.07))
			seeds.append(Transform3D(basis, tip - Vector3(0, float(spike) * 0.035, 0)))
			seed_colors.append(Color(0.49, 0.42, 0.25).lerp(Color(0.66, 0.58, 0.37), rng.randf()))
		if plant % 3 == 0:
			for petal in 5:
				var basis := Basis(Vector3.UP, float(petal) * TAU / 5.0).scaled(Vector3(0.021, 0.02, 0.028))
				petals.append(Transform3D(basis, tip + Vector3(0, 0.004, 0)))
				petal_colors.append(Color(0.75, 0.70, 0.47) if plant % 2 == 0 else Color(0.51, 0.39, 0.46))
	var stem_mesh := CylinderMesh.new()
	stem_mesh.height = 1
	stem_mesh.top_radius = 0.35
	stem_mesh.bottom_radius = 0.5
	stem_mesh.radial_segments = 4
	stem_mesh.rings = 1
	_batch(root, "WeedStems", stem_mesh, material, stems, stem_colors)
	_batch(root, "DriedSeedheads", _leaf_mesh(0), material, seeds, seed_colors)
	_batch(root, "WildflowerPetals", _leaf_mesh(2), material, petals, petal_colors)

static func _solid_material(materials: Dictionary, key: String, fallback: Color) -> Material:
	if materials.get(key) is StandardMaterial3D:
		var existing: StandardMaterial3D = materials[key].duplicate()
		existing.vertex_color_use_as_albedo = true
		return existing
	var material := StandardMaterial3D.new()
	material.albedo_color = fallback
	material.roughness = 0.92
	material.vertex_color_use_as_albedo = true
	return material

static func _flowering_patches(root: Node3D, rng: RandomNumberGenerator, material: Material) -> void:
	var stems: Array[Transform3D] = []
	var leaves: Array[Transform3D] = []
	var flowers: Array[Transform3D] = []
	var stem_colors: Array[Color] = []
	var leaf_colors: Array[Color] = []
	var flower_colors: Array[Color] = []
	for patch in range(18):
		var center := _safe_point(rng)
		center.x = clampf(center.x, -10.8, 0.6)
		center.z = clampf(center.z, -7.7, 7.9)
		for plant in range(34):
			var angle: float = rng.randf() * TAU
			var radius: float = sqrt(rng.randf()) * 0.42
			var at: Vector3 = center + Vector3(cos(angle), 0, sin(angle)) * radius
			var height: float = rng.randf_range(0.29, 0.65)
			var tip: Vector3 = at + Vector3(rng.randf_range(-0.08, 0.08), height, rng.randf_range(-0.08, 0.08))
			stems.append(_between(at, tip, 0.006))
			stem_colors.append(Color("5b612c"))
			for level in range(3):
				var scale_value: float = rng.randf_range(0.06, 0.12)
				var basis := Basis.from_euler(Vector3(-0.4, rng.randf() * TAU, 0)).scaled(Vector3.ONE * scale_value)
				leaves.append(Transform3D(basis, at.lerp(tip, 0.2 + level * 0.2)))
				leaf_colors.append(Color("657434").lerp(Color("839043"), rng.randf()))
			for petal in range(5):
				var size: float = rng.randf_range(0.025, 0.043)
				var basis := Basis(Vector3.UP, petal * TAU / 5.0).scaled(Vector3(size * 0.7, size, size))
				flowers.append(Transform3D(basis, tip))
				flower_colors.append(Color("d7d6ba") if patch % 3 != 0 else Color("9b86a0"))
	var stem_mesh := CylinderMesh.new()
	stem_mesh.height = 1.0
	stem_mesh.top_radius = 0.35
	stem_mesh.bottom_radius = 0.5
	stem_mesh.radial_segments = 4
	_batch(root, "GardenFlowerStems", stem_mesh, material, stems, stem_colors)
	_batch(root, "GardenFlowerLeaves", _leaf_mesh(0), material, leaves, leaf_colors)
	_batch(root, "GardenFlowerPetals", _leaf_mesh(2), material, flowers, flower_colors)

static func _fence(root: Node3D, rng: RandomNumberGenerator, materials: Dictionary) -> void:
	var wood := _solid_material(materials, "wood", Color(0.56, 0.49, 0.38))
	var metal := _solid_material(materials, "rust", Color(0.24, 0.19, 0.13))
	var boards: Array[Transform3D] = []
	var board_colors: Array[Color] = []
	var posts: Array[Transform3D] = []
	var post_colors: Array[Color] = []
	var rails: Array[Transform3D] = []
	var rail_colors: Array[Color] = []
	var hardware: Array[Transform3D] = []
	var hardware_colors: Array[Color] = []
	var splits: Array[Transform3D] = []
	var split_colors: Array[Color] = []
	for n in 84:
		var x := -11.7 + float(n) * 0.156
		var height := rng.randf_range(1.38, 1.55)
		boards.append(Transform3D(Basis(Vector3.FORWARD, rng.randf_range(-0.013, 0.013)).scaled(Vector3(0.147, height, 0.034)), Vector3(x, height * 0.5 + 0.055, -9.0)))
		board_colors.append(Color(0.62, 0.61, 0.54).lerp(Color(0.98, 0.91, 0.78), rng.randf()))
		for y in [0.39, 1.16]:
			hardware.append(Transform3D(Basis.IDENTITY.scaled(Vector3(0.014, 0.014, 0.010)), Vector3(x + 0.035, y, -8.976)))
			hardware_colors.append(Color(0.68, 0.55, 0.38))
		if n % 2 == 0:
			splits.append(Transform3D(Basis.IDENTITY.scaled(Vector3(0.003, rng.randf_range(0.08, 0.32), 0.002)), Vector3(x + rng.randf_range(-0.04, 0.04), height * 0.81, -8.981)))
			split_colors.append(Color(0.25, 0.23, 0.19))
	for n in 8:
		var x := -11.78 + float(n) * 1.88
		posts.append(Transform3D(Basis.IDENTITY.scaled(Vector3(0.12, 1.72, 0.13)), Vector3(x, 0.86, -9.025)))
		post_colors.append(Color(0.77, 0.76, 0.68))
		if n < 7:
			for y in [0.39, 1.16]:
				rails.append(Transform3D(Basis.IDENTITY.scaled(Vector3(1.88, 0.105, 0.065)), Vector3(x + 0.94, y, -9.055)))
				rail_colors.append(Color(0.78, 0.73, 0.61))
	var box := BoxMesh.new()
	_batch(root, "FencePlanks", box, wood, boards, board_colors)
	_batch(root, "FencePosts", box, wood, posts, post_colors)
	_batch(root, "FenceRails", box, wood, rails, rail_colors)
	_batch(root, "FenceHardware", box, metal, hardware, hardware_colors)
	_batch(root, "FenceWeatherSplits", box, _solid_material({}, "", Color(0.28, 0.24, 0.18)), splits, split_colors)

static func _streetlamp(root: Node3D, materials: Dictionary) -> void:
	var lamp := Node3D.new()
	lamp.name = "Streetlamp"
	lamp.position = Vector3(-12.9, 0, 5.8)
	root.add_child(lamp)
	var metal := _solid_material(materials, "metal", Color(0.21, 0.23, 0.22))
	var base := CylinderMesh.new()
	base.height = 0.20
	base.bottom_radius = 0.095
	base.top_radius = 0.075
	base.radial_segments = 12
	_part(lamp, "CastBase", base, metal, Vector3(0, 0.1, 0))
	var shaft := CylinderMesh.new()
	shaft.height = 4.25
	shaft.bottom_radius = 0.046
	shaft.top_radius = 0.03
	shaft.radial_segments = 10
	_part(lamp, "TaperedPole", shaft, metal, Vector3(0, 2.25, 0))
	var arm := CylinderMesh.new()
	arm.height = 0.31
	arm.top_radius = 0.022
	arm.bottom_radius = 0.022
	arm.radial_segments = 8
	var arm_node := _part(lamp, "Arm", arm, metal, Vector3(0.10, 4.34, 0))
	arm_node.rotation.z = -PI * 0.25
	var hood := BoxMesh.new()
	hood.size = Vector3(0.28, 0.09, 0.18)
	_part(lamp, "Hood", hood, metal, Vector3(0.22, 4.43, 0))
	var lens := BoxMesh.new()
	lens.size = Vector3(0.22, 0.018, 0.135)
	_part(lamp, "UnlitDiffuser", lens, _solid_material({}, "", Color(0.72, 0.72, 0.61)), Vector3(0.22, 4.38, 0))

static func _part(parent: Node3D, label: String, mesh: Mesh, material: Material, position: Vector3) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.name = label
	node.mesh = mesh
	node.material_override = material
	node.position = position
	parent.add_child(node)
	return node
