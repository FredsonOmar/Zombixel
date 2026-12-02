extends RefCounted
## Physical site geometry only; quality-scene presentation is owned by its root.
static func build(parent: Node3D, materials: Dictionary) -> Node3D:
	var site := Node3D.new()
	site.name = "ResidentialSite"
	parent.add_child(site)
	_box(site, "GardenSoil", Vector3(0, -0.1, 0), Vector3(90, 0.2, 90), materials.soil, true)
	_box(site, "Road", Vector3(-18.1, 0.012, 0), Vector3(8.0, 0.024, 80), materials.asphalt, true)
	# Individually articulated slabs and softened curb edges read at game distance.
	for index in range(-24, 25):
		var z: float = index * 1.62
		_slab(site, "SidewalkPanel_%02d" % (index + 24), Vector3(-13.2, 0.072, z), Vector3(1.58, 0.144, 1.6), materials.concrete, true)
		_slab(site, "Curb_%02d" % (index + 24), Vector3(-14.04, 0.065, z), Vector3(0.18, 0.18, 1.6), materials.foundation, false)
		_slab(site, "FarSidewalk_%02d" % (index + 24), Vector3(-23.05, 0.072, z), Vector3(1.55, 0.144, 1.6), materials.concrete, true)
	# A continuous body supports small expansion joints without invisible obstacles.
	_box(site, "SidewalkSupport", Vector3(-13.2, 0.035, 0), Vector3(1.6, 0.07, 80), materials.foundation, true).visible = false
	for index in range(11):
		_slab(site, "Approach_%02d" % index, Vector3(-11.65 + index * 1.6, 0.018, 9.65), Vector3(1.58, 0.036, 1.3), materials.concrete, true)
	for index in range(5):
		_slab(site, "Approach_Turn_%02d" % index, Vector3(5.0, 0.018, 3.35 + index * 1.5), Vector3(1.3, 0.036, 1.48), materials.concrete, true)
	_slab(site, "EntranceLanding", Vector3(5.0, 0.018, 2.38), Vector3(1.3, 0.036, 0.74), materials.concrete, true)
	for x in range(5):
		for z in range(4):
			_slab(site, "Driveway_%d_%d" % [x, z], Vector3(8.7 + x * 1.4, 0.018, 9.7 + z * 1.4), Vector3(1.38, 0.036, 1.38), materials.concrete, true)
	for x in range(5):
		for z in range(5):
			_slab(site, "NeighbourDriveway_%d_%d" % [x, z], Vector3(-7.4 + x * 1.4, 0.018, -17.5 + z * 1.4), Vector3(1.38, 0.036, 1.38), materials.concrete, true)
	# Narrow dark gutter, not a black strip painted across the garden.
	_box(site, "Gutter", Vector3(-14.19, 0.027, 0), Vector3(0.16, 0.012, 80), materials.asphalt, false)
	_road_wear(site)
	var rng := RandomNumberGenerator.new()
	rng.seed = 91731
	for index in range(90):
		var at := Vector3(rng.randf_range(-14.0, -12.45), 0.15, rng.randf_range(-20, 20))
		if at.z > 2.6 and at.z < 4.1: continue
		var pebble := SphereMesh.new()
		pebble.radial_segments = 6
		pebble.rings = 3
		pebble.radius = rng.randf_range(0.008, 0.022)
		pebble.height = pebble.radius
		_mesh(site, "PavementGrit_%03d" % index, pebble, at, materials.gravel)
	_scaffold(site, materials)
	return site

static func _road_wear(parent: Node3D) -> void:
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rng := RandomNumberGenerator.new()
	rng.seed = 40173
	for fracture in range(18):
		var point := Vector2(rng.randf_range(-21.7, -14.4), rng.randf_range(-18, 22))
		var direction := Vector2(rng.randf_range(-0.6, 0.6), rng.randf_range(0.6, 1.0)).normalized()
		for section in range(rng.randi_range(3, 9)):
			var next: Vector2 = point + direction.rotated(rng.randf_range(-0.5, 0.5)) * rng.randf_range(0.2, 0.55)
			next.x = clampf(next.x, -21.8, -14.35)
			var normal: Vector2 = (next - point).orthogonal().normalized() * rng.randf_range(0.003, 0.012)
			var a := Vector3(point.x - normal.x, 0.026, point.y - normal.y)
			var b := Vector3(point.x + normal.x, 0.026, point.y + normal.y)
			var c := Vector3(next.x + normal.x, 0.026, next.y + normal.y)
			var d := Vector3(next.x - normal.x, 0.026, next.y - normal.y)
			for vertex: Vector3 in [a, c, b, a, d, c]:
				surface.add_vertex(vertex)
			point = next
	surface.generate_normals()
	var material := StandardMaterial3D.new()
	material.albedo_color = Color("252824")
	material.roughness = 1.0
	var visual: MeshInstance3D = _mesh(parent, "AsphaltFissures", surface.commit(), Vector3.ZERO, material)
	visual.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

static func _scaffold(parent: Node3D, materials: Dictionary) -> void:
	var frame := Node3D.new()
	frame.name = "FacadeScaffolding"
	parent.add_child(frame)
	var bays: Array[float] = [-2.9, -0.4]
	for index in range(bays.size()):
		var z: float = bays[index]
		for x: float in [0.55, 1.85]:
			_tube(frame, "Upright", Vector3(x, 0.05, z), Vector3(x, 3.35, z), 0.026, materials.metal)
			_box(frame, "FootPlate", Vector3(x, 0.035, z), Vector3(0.18, 0.07, 0.18), materials.metal, true)
			for y: float in [0.3, 2.2, 3.25]:
				_tube(frame, "CrossLedger", Vector3(0.55, y, z), Vector3(1.85, y, z), 0.023, materials.metal)
		if index == bays.size() - 1: continue
		var next: float = bays[index + 1]
		for y: float in [0.3, 2.2, 3.25]:
			for x: float in [0.55, 1.85]:
				_tube(frame, "LongitudinalLedger", Vector3(x, y, z), Vector3(x, y, next), 0.023, materials.metal)
		_tube(frame, "DiagonalBrace", Vector3(0.55, 0.35, z), Vector3(0.55, 2.2, next), 0.018, materials.metal)
		for y: float in [2.24]:
			for plank in range(5):
				_box(frame, "ScaffoldBoard", Vector3(0.68 + plank * 0.235, y, (z + next) * 0.5), Vector3(0.22, 0.05, next - z + 0.06), materials.wood, false)
	# Access ladder stays in its own bay, not across the house approach.
	for z: float in [-2.6, -2.05]:
		_tube(frame, "LadderRail", Vector3(0.4, 0.1, z), Vector3(0.8, 2.2, z), 0.025, materials.metal)
	for rung in range(7):
		var y: float = 0.25 + rung * 0.29
		var x: float = 0.4 + (y - 0.1) * 0.4 / 2.1
		_tube(frame, "LadderRung", Vector3(x, y, -2.6), Vector3(x, y, -2.05), 0.015, materials.metal)

static func _tube(parent: Node3D, label: String, start: Vector3, end: Vector3, radius: float, material: Material) -> void:
	var direction: Vector3 = end - start
	var cylinder := CylinderMesh.new()
	cylinder.top_radius = radius
	cylinder.bottom_radius = radius
	cylinder.height = direction.length()
	cylinder.radial_segments = 8
	var visual: MeshInstance3D = _mesh(parent, label, cylinder, (start + end) * 0.5, material)
	visual.quaternion = Quaternion(Vector3.UP, direction.normalized())

static func _mesh(parent: Node3D, label: String, mesh: Mesh, at: Vector3, material: Material) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	instance.name = label
	instance.mesh = mesh
	instance.position = at
	instance.material_override = material
	parent.add_child(instance)
	return instance

static func _box(parent: Node3D, label: String, at: Vector3, size: Vector3, material: Material, collision: bool) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	var visual: MeshInstance3D = _mesh(parent, label, mesh, at, material)
	if collision: _collider(parent, label, at, size)
	return visual

static func _slab(parent: Node3D, label: String, at: Vector3, size: Vector3, material: Material, collision: bool) -> void:
	var half: Vector3 = size * 0.5
	var bevel: float = minf(0.025, half.y * 0.35)
	var corners: Array[Vector2] = [Vector2(-half.x + bevel, -half.z), Vector2(half.x - bevel, -half.z), Vector2(half.x, -half.z + bevel), Vector2(half.x, half.z - bevel), Vector2(half.x - bevel, half.z), Vector2(-half.x + bevel, half.z), Vector2(-half.x, half.z - bevel), Vector2(-half.x, -half.z + bevel)]
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	surface.set_smooth_group(-1)
	for index in range(corners.size()):
		var next: int = (index + 1) % corners.size()
		var p: Vector2 = corners[index]
		var q: Vector2 = corners[next]
		var a := Vector3(p.x, half.y - bevel, p.y)
		var b := Vector3(q.x, half.y - bevel, q.y)
		var c := Vector3(q.x * (1.0 - bevel / half.x), half.y, q.y * (1.0 - bevel / half.z))
		var d := Vector3(p.x * (1.0 - bevel / half.x), half.y, p.y * (1.0 - bevel / half.z))
		for vertex: Vector3 in [Vector3(0, half.y, 0), d, c, a, b, c, a, c, d, Vector3(p.x, -half.y, p.y), Vector3(q.x, -half.y, q.y), b, Vector3(p.x, -half.y, p.y), b, a]:
			surface.set_uv(Vector2(vertex.x, vertex.z))
			surface.add_vertex(vertex)
	surface.generate_normals()
	_mesh(parent, label, surface.commit(), at, material)
	if collision: _collider(parent, label, at, size)

static func _collider(parent: Node3D, label: String, at: Vector3, size: Vector3) -> void:
	var body := StaticBody3D.new()
	body.name = label + "Collision"
	body.position = at
	var collider := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	collider.shape = shape
	body.add_child(collider)
	parent.add_child(body)
