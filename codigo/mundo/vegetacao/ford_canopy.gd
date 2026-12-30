extends RefCounted
## Upper forks of the existing river trees. Only the trunk owns a collision.
var branches: Array[Transform3D] = []
var leaves: Array[Transform3D] = []

func add_tree(at: Vector3, center: Vector2, inland: float, rng: RandomNumberGenerator) -> void:
	# Taller stands behind the shoulders, with gaps between them. Stay on dry land.
	var side := signf(at.x - center.x)
	var reach := absf(at.z - center.y)
	var depth := smoothstep(17.0, 52.0, reach)
	var stand := maxf(1.0 - absf(reach - 46.0) / 14.0, 1.0 - absf(reach - 76.0) / 13.0)
	if reach > 28.0 and stand < 0.18 and rng.randf() < 0.65:
		return
	var high := depth * (0.38 + 0.62 * maxf(stand, 0.0))
	var fork := at + Vector3.UP * 2.55
	var sway := rng.randf_range(-1.0, 1.0)
	var count := 2 if stand > 0.36 else 1
	for i in count:
		var height := rng.randf_range(4.05, 5.1) + high * rng.randf_range(2.95, 5.8)
		var along := sway * (0.55 + depth * 1.5)
		if i == 1:
			height = maxf(height * 0.74, 4.2 + high * 1.2)
			along = -signf(sway) * rng.randf_range(1.7, 2.7)
		var setback := rng.randf_range(0.88, 1.4) * (1.0 + depth * 0.57)
		if count == 1 and reach > 28.0:
			setback *= 0.65
			along *= 0.6
		var tip := at + Vector3(side * setback, height, along)
		var axis := tip - fork
		var basis := Basis(Quaternion(Vector3.UP, axis.normalized())) * Basis.from_scale(Vector3(1.0, axis.length(), 1.0))
		branches.append(Transform3D(basis, (fork + tip) * 0.5))
		var width := minf(rng.randf_range(1.05, 1.5) + depth * 0.96, setback + inland * 0.5)
		var lift := minf(rng.randf_range(0.8, 1.2) + high * 0.86, (height - 2.35) / 1.35)
		var spread := Vector3(width, lift, width * rng.randf_range(1.03, 1.44))
		leaves.append(Transform3D(Basis.from_scale(spread), tip))
		var lean := Vector3(side * 0.19, rng.randf_range(0.58, 1.06), sway * 0.42) * spread
		leaves.append(Transform3D(Basis.from_scale(spread * Vector3(0.66, rng.randf_range(0.61, 1.52), 0.61)), tip + lean))
		var wing := Vector3(side * 0.08, -0.22, -signf(sway) * 0.88) * spread
		leaves.append(Transform3D(Basis.from_scale(spread * Vector3(0.68, 0.63, 0.66)), tip + wing))
		# Follow the branch down to the old crown to bridge the two layers.
		var shoulder := fork + axis * 0.59
		var radius := Vector3(width * 0.57, maxf(lift * 0.79, axis.y * 0.36), spread.z * 0.61)
		leaves.append(Transform3D(Basis.from_scale(radius), shoulder))

func build(chunk: Node3D, cache: Dictionary, materials: Dictionary) -> void:
	if branches.is_empty():
		return
	if not cache.has("ford_branch"):
		var limb := CylinderMesh.new()
		limb.height = 1.0
		limb.bottom_radius = 0.15
		limb.top_radius = 0.07
		limb.radial_segments = 6
		limb.rings = 1
		cache["ford_branch"] = limb
		var cloud := SphereMesh.new()
		cloud.height = 2.0
		cloud.radius = 1.0
		cloud.radial_segments = 9
		cloud.rings = 4
		cache["ford_cloud"] = cloud
	_batch(chunk, "FordBranches", cache.ford_branch, branches, materials.bark)
	_batch(chunk, "FordCanopy", cache.ford_cloud, leaves, materials.leaves)

func _batch(chunk: Node3D, label: String, mesh: Mesh, poses: Array[Transform3D], surface: Material) -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = poses.size()
	for i in poses.size():
		mm.set_instance_transform(i, poses[i])
	var batch := MultiMeshInstance3D.new()
	batch.name = label
	batch.multimesh = mm
	batch.material_override = surface
	batch.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	chunk.add_child(batch)
