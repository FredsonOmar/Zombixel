extends RefCounted
## Presentation-only architecture. Authored walls, entrances, slabs and saves stay unchanged.

static func build_roof(stream: Node3D, building: Node3D, plan: Dictionary, seed_value: int) -> Node3D:
	var roof := Node3D.new()
	roof.name = "Roof"
	building.add_child(roof)
	var height: float = int(plan.floors) * stream.layout.FLOOR_HEIGHT
	var variant: int = posmod(("%d:%s:architecture" % [seed_value, plan.id]).hash(), 3)
	var size: Vector2 = plan.size + Vector2(1.2, 1.2)
	if plan.type == "house":
		var material: Material = stream._materials.tile_roof
		if variant == 0:
			_prism(stream, roof, "GableRoof", Vector3(0, height + 1.4, 0), Vector3(size.x, 2.8, size.y), material)
		elif variant == 1:
			var mesh: ArrayMesh = _hip_mesh(size, 2.5)
			stream._mesh(roof, "HipRoof", mesh, Vector3(0, height, 0), material)
		else:
			_prism(stream, roof, "CrossGableMain", Vector3(0, height + 1.4, 0), Vector3(size.x, 2.8, size.y), material)
			var cross: MeshInstance3D = _prism(stream, roof, "CrossGableWing", Vector3(0, height + 1.1, size.y * 0.16), Vector3(size.y * 0.5, 2.2, size.x), material)
			cross.rotation.y = PI * 0.5
		roof.set_meta("architecture_shape", ["gable", "hip", "cross_gable"][variant])
		stream._box(roof, "Chimney", Vector3(size.x * 0.24, height + 2.1, -size.y * 0.22), Vector3(0.9, 2.3, 0.9), stream._materials.brick, false)
	elif plan.type == "workshop":
		for i in range(3):
			var part: MeshInstance3D = _prism(stream, roof, "SawtoothRoof%d" % i, Vector3((i - 1) * size.x / 3.0, height + 1.0, 0), Vector3(size.x / 3.0, 2.0, size.y), stream._materials.industrial_roof)
			part.mesh.left_to_right = 0.12
		roof.set_meta("architecture_shape", "sawtooth")
	else:
		stream._box(roof, "FlatDeck", Vector3(0, height + 0.08, 0), Vector3(size.x, 0.16, size.y), stream._materials.roof, false)
		roof.set_meta("architecture_shape", "flat")
		if plan.type in ["shop", "clinic"]:
			for x: float in [-size.x * 0.5, size.x * 0.5]:
				stream._box(roof, "ParapetSide", Vector3(x, height + 0.45, 0), Vector3(0.28, 0.8, size.y), stream._materials.concrete, false)
			for z: float in [-size.y * 0.5, size.y * 0.5]:
				stream._box(roof, "ParapetEnd", Vector3(0, height + 0.45, z), Vector3(size.x, 0.8, 0.28), stream._materials.concrete, false)
			stream._box(roof, "RoofVent", Vector3(-size.x * 0.2, height + 0.5, -size.y * 0.2), Vector3(2.6, 0.8, 1.8), stream._materials.metal, false)
	return roof

static func decorate_facade(stream: Node3D, building: Node3D, plan: Dictionary) -> void:
	var front: float = plan.size.y * 0.5 + 0.05
	if plan.type == "house":
		var canopy: MeshInstance3D = stream._box(building, "PorchCanopy", Vector3(0, 2.85, front + 1.0), Vector3(7.0, 0.18, 2.2), stream._materials.tile_roof, false)
		canopy.set_meta("floor", 0)
		for x: float in [-3.1, 3.1]:
			stream._box(building, "PorchPost", Vector3(x, 1.35, front + 1.8), Vector3(0.16, 2.7, 0.16), stream._materials.paint, false)
		for x: float in [-0.34 * plan.size.x, 0.34 * plan.size.x]:
			for side: float in [-1.0, 1.0]:
				stream._box(building, "WindowShutter", Vector3(x + side * 1.5, 1.8, front + 0.02), Vector3(0.45, 1.3, 0.12), stream._materials.wood_trim, false)
	elif plan.type == "shop":
		var canopy: MeshInstance3D = stream._box(building, "StoreAwning", Vector3(0, 2.65, front + 1.1), Vector3(plan.size.x - 1.8, 0.18, 2.5), stream._materials.store_awning, false)
		canopy.set_meta("floor", 0)
		stream._box(building, "AwningValance", Vector3(0, 2.4, front + 2.3), Vector3(plan.size.x - 1.8, 0.45, 0.12), stream._materials.store_awning, false)
		for side: float in [-1.0, 1.0]:
			stream._box(building, "ShopfrontGlass", Vector3(side * plan.size.x * 0.28, 1.35, front + 0.03), Vector3(plan.size.x * 0.32, 2.1, 0.08), stream._materials.glass, false)
	elif plan.type == "workshop":
		for side: float in [-1.0, 1.0]:
			var x: float = side * plan.size.x * 0.3
			stream._box(building, "ShutterBay", Vector3(x, 1.3, front), Vector3(6.0, 2.6, 0.1), stream._materials.metal, false)
			for row in range(5):
				stream._box(building, "ShutterRib", Vector3(x, 0.3 + row * 0.5, front + 0.1), Vector3(6.0, 0.05, 0.06), stream._materials.industrial_roof, false)
	elif plan.type == "clinic":
		stream._box(building, "MedicalFascia", Vector3(0, 2.75, front + 0.08), Vector3(plan.size.x, 0.6, 0.2), stream._materials.clinic_trim, false)
		stream._box(building, "ClinicCrossVertical", Vector3(-4.5, 2.8, front + 0.22), Vector3(0.25, 0.9, 0.12), stream._materials.paint, false)
		stream._box(building, "ClinicCrossHorizontal", Vector3(-4.5, 2.8, front + 0.22), Vector3(0.9, 0.25, 0.12), stream._materials.paint, false)

static func _prism(stream: Node3D, parent: Node3D, label: String, at: Vector3, size: Vector3, material: Material) -> MeshInstance3D:
	var prism := PrismMesh.new()
	prism.size = size
	return stream._mesh(parent, label, prism, at, material)

static func _hip_mesh(size: Vector2, rise: float) -> ArrayMesh:
	var x: float = size.x * 0.5
	var z: float = size.y * 0.5
	var a := Vector3(-x, 0, -z)
	var b := Vector3(x, 0, -z)
	var c := Vector3(x, 0, z)
	var d := Vector3(-x, 0, z)
	var north := Vector3(0, rise, -z * 0.45)
	var south := Vector3(0, rise, z * 0.45)
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	surface.set_smooth_group(-1)
	# Clockwise outer faces. Flat underside closes the visual roof volume.
	for p: Vector3 in [a, b, north, d, south, c, a, south, d, a, north, south, b, south, north, b, c, south, a, c, b, a, d, c]:
		surface.set_uv(Vector2(p.x, p.z) * 0.2)
		surface.add_vertex(p)
	surface.generate_normals()
	return surface.commit()
