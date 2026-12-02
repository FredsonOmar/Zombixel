extends RefCounted
## Genuine CC0 Poly Haven botany; display variants are extracted individually.
## The original imported scenes and their materials are never mutated.
const SPECIES := ["shrub_02", "fern_02", "periwinkle_plant", "grass_medium_02", "searsia_lucida"]
const COUNTS := [28, 72, 190, 300, 8]
const SCALES := [Vector2(0.45, 0.76), Vector2(0.80, 1.45), Vector2(0.80, 1.50), Vector2(0.80, 1.35), Vector2(0.75, 1.0)]

static func build(parent: Node3D, seed_value: int = 17321) -> Node3D:
	var root := Node3D.new()
	root.name = "ResidentialBotany"
	parent.add_child(root)
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var helper: GDScript = load("res://codigo/mundo/residencial/residential_landscape_detail.gd")
	var centers: Array[Vector3] = [Vector3(-10, 0.03, -5.7), Vector3(-6.9, 0.03, -6.3), Vector3(-2.7, 0.03, -4.8), Vector3(-9, 0.03, -0.7), Vector3(-5.1, 0.03, 0.3), Vector3(-1.2, 0.03, 0.1), Vector3(-8.7, 0.03, 6.4), Vector3(-5.3, 0.03, 7.8), Vector3(-1.6, 0.03, 6.6)]
	for species_index in SPECIES.size():
		var species: String = SPECIES[species_index]
		var base := "res://assets/residential_quality/plants/" + species + "/"
		var source: Node3D = load(base + species + "_1k.gltf").instantiate()
		var variants := source.find_children("*", "MeshInstance3D", true, false)
		# Use the provider's smaller authored plants, not its 100k-face trees.
		if species == "searsia_lucida": variants = variants.slice(3)
		var material := StandardMaterial3D.new()
		material.resource_name = species + "_cutout_PBR"
		material.albedo_texture = load(base + "textures/" + species + "_albedo_alpha_1k.png")
		material.normal_enabled = true
		material.normal_texture = load(base + "textures/" + species + "_nor_gl_1k.jpg")
		material.roughness = 0.88
		material.roughness_texture = load(base + "textures/" + species + "_arm_1k.jpg")
		material.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
		material.metallic_specular = 0.24
		material.cull_mode = BaseMaterial3D.CULL_DISABLED
		material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		material.alpha_scissor_threshold = 0.42
		if species == "grass_medium_02":
			material.alpha_scissor_threshold = 0.10
			material.alpha_antialiasing_mode = BaseMaterial3D.ALPHA_ANTIALIASING_ALPHA_TO_COVERAGE
			material.alpha_antialiasing_edge = 0.035
		material.backlight_enabled = true
		material.backlight = Color(0.12, 0.16, 0.07)
		material.vertex_color_use_as_albedo = true
		for variant in variants.size():
			var mesh: Mesh = variants[variant].mesh
			var transforms: Array[Transform3D] = []
			var colors: Array[Color] = []
			for index in range(variant, COUNTS[species_index], variants.size()):
				var scale_value: float = rng.randf_range(SCALES[species_index].x, SCALES[species_index].y)
				var basis: Basis = Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * scale_value) * variants[variant].basis
				var center: Vector3 = centers[index % centers.size()]
				var at: Vector3 = center + Vector3(rng.randf_range(-1.35, 1.35), 0, rng.randf_range(-1.05, 1.05))
				# Ignore showroom node offsets. The actual local mesh bounds are tested.
				var bounds := Transform3D(basis, Vector3.ZERO) * mesh.get_aabb()
				at.x = clampf(at.x, -11.55 - bounds.position.x, 1.5 - bounds.end.x)
				at.z = clampf(at.z, -8.35 - bounds.position.z, 8.65 - bounds.end.z)
				at.y = 0.025 - bounds.position.y
				transforms.append(Transform3D(basis, at))
				colors.append(Color.WHITE.lerp(Color(0.79, 0.86, 0.67), rng.randf() * 0.45))
			var batch: MultiMeshInstance3D = helper._batch(root, species + "_" + str(variant), mesh, material, transforms, colors)
			batch.set_meta("species", species)
		source.free()
	return root
