extends RefCounted

# Locally authored analytic furniture. Plan coordinates: (x + 2, floor + y, depth - 9).
# The house root and all three floor groups are expected to have identity transforms.
# Decorative geometry has no collision. Box solids collide exactly with their box mesh.

static func build(house: Node3D) -> Node3D:
	var existing: Node = house.get_node_or_null("Furniture")
	if existing != null:
		return existing as Node3D
	var root: Node3D = Node3D.new()
	root.name = "Furniture"
	house.add_child(root)
	var ground: Node3D = _group(root, "GroundFloor")
	var upper: Node3D = _group(root, "UpperFloor")
	var garage: Node3D = _group(root, "Garage")
	var m: Dictionary = _palette()
	_kitchen(_group(ground, "Kitchen"), 0.30, m)
	_dining(_group(ground, "DiningRoom"), 0.30, m)
	_living(_group(ground, "LivingRoom"), 0.30, m)
	_bathroom(_group(ground, "Bathroom"), 0.30, m)
	_laundry(_group(ground, "Laundry"), 0.30, m)
	_bedroom(_group(upper, "Bedroom2"), 3.22, m, 0.70, 0.90, 1.05, 2.0, 3.50, 0.30, 0.65, 1.70)
	_bedroom(_group(upper, "Bedroom3"), 3.22, m, 8.40, 0.90, 1.05, 2.0, 6.40, 0.25, 1.30, 0.60)
	_bedroom(_group(upper, "BedroomMain"), 3.22, m, 0.80, 6.20, 1.80, 2.0, 3.50, 5.50, 0.65, 3.0)
	_bathroom(_group(upper, "Bathroom"), 3.22, m)
	_wardrobe(_group(upper, "LinenRoom"), 3.22, m, 8.20, 7.70, 2.50, 0.65)
	_workshop(_group(garage, "Workbench"), 0.25, m)
	return root

static func _group(parent: Node3D, label: String) -> Node3D:
	var node: Node3D = Node3D.new()
	node.name = label
	parent.add_child(node)
	return node

static func _material(color: Color, roughness: float, metallic: float = 0.0) -> StandardMaterial3D:
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = roughness
	mat.metallic = metallic
	return mat

static func _palette() -> Dictionary:
	return {
		"wood": _material(Color("806044"), 0.78),
		"wood_light": _material(Color("b99a72"), 0.75),
		"cabinet": _material(Color("d9cfbc"), 0.84),
		"stone": _material(Color("b9b1a1"), 0.68),
		"dark": _material(Color("292c2b"), 0.54),
		"metal": _material(Color("92958f"), 0.32, 0.70),
		"white": _material(Color("e9e6de"), 0.50),
		"fabric": _material(Color("9b8875"), 0.95),
		"linen": _material(Color("dfd7c6"), 0.98),
		"accent": _material(Color("777e6f"), 0.94),
		"rug": _material(Color("bdad96"), 1.0),
		"glass": _material(Color("a8c3bf"), 0.24)
	}

# Positions and sizes are expressed in plan space; y is relative to floor.
static func _box(parent: Node3D, label: String, floor: float, pos: Vector3, size: Vector3, mat: Material, solid: bool = false) -> void:
	var mesh: BoxMesh = BoxMesh.new()
	mesh.size = size
	var visual: MeshInstance3D = MeshInstance3D.new()
	visual.name = label
	visual.mesh = mesh
	visual.material_override = mat
	visual.position = Vector3(pos.x + 2.0, floor + pos.y, pos.z - 9.0)
	parent.add_child(visual)
	if solid:
		var body: StaticBody3D = StaticBody3D.new()
		body.name = "FurnitureSolid"
		body.position = visual.position
		var shape: BoxShape3D = BoxShape3D.new()
		shape.size = size
		var collider: CollisionShape3D = CollisionShape3D.new()
		collider.shape = shape
		body.add_child(collider)
		parent.add_child(body)

static func _cylinder(parent: Node3D, label: String, floor: float, pos: Vector3, radius: float, height: float, mat: Material, horizontal: bool = false) -> void:
	var mesh: CylinderMesh = CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = height
	mesh.radial_segments = 20
	var visual: MeshInstance3D = MeshInstance3D.new()
	visual.name = label
	visual.mesh = mesh
	visual.material_override = mat
	visual.position = Vector3(pos.x + 2.0, floor + pos.y, pos.z - 9.0)
	if horizontal:
		visual.rotation.x = PI * 0.5
	parent.add_child(visual)

static func _front(parent: Node3D, floor: float, x: float, y: float, d: float, w: float, h: float, m: Dictionary) -> void:
	_box(parent, "CabinetFront", floor, Vector3(x, y, d), Vector3(w, h, 0.025), m["cabinet"])
	_box(parent, "Handle", floor, Vector3(x, y + h * 0.28, d + 0.025), Vector3(minf(w * 0.45, 0.24), 0.025, 0.025), m["metal"])

static func _kitchen(p: Node3D, f: float, m: Dictionary) -> void:
	_box(p, "KitchenBase", f, Vector3(2.34, 0.43, 0.54), Vector3(4.20, 0.86, 0.63), m["wood"], true)
	_box(p, "Countertop", f, Vector3(2.34, 0.88, 0.54), Vector3(4.20, 0.05, 0.63), m["stone"])
	for x: float in [0.65, 1.50, 2.35, 3.20, 4.05]:
		_front(p, f, x, 0.45, 0.86, 0.78, 0.69, m)
	_box(p, "ReturnCabinet", f, Vector3(0.55, 0.43, 2.33), Vector3(0.65, 0.86, 2.94), m["cabinet"], true)
	_box(p, "ReturnTop", f, Vector3(0.55, 0.88, 2.33), Vector3(0.65, 0.05, 2.94), m["stone"])
	_box(p, "Refrigerator", f, Vector3(4.88, 1.03, 0.53), Vector3(0.72, 2.06, 0.60), m["white"], true)
	_box(p, "FridgeDoorSeam", f, Vector3(4.88, 1.27, 0.85), Vector3(0.69, 0.018, 0.02), m["dark"])
	_box(p, "FridgeHandle", f, Vector3(4.60, 1.48, 0.87), Vector3(0.035, 0.45, 0.035), m["metal"])
	_box(p, "OvenFace", f, Vector3(2.37, 0.46, 0.88), Vector3(0.70, 0.65, 0.035), m["dark"])
	_box(p, "OvenWindow", f, Vector3(2.37, 0.46, 0.902), Vector3(0.51, 0.38, 0.02), m["metal"])
	_box(p, "OvenHandle", f, Vector3(2.37, 0.76, 0.92), Vector3(0.52, 0.035, 0.035), m["metal"])
	_box(p, "Cooktop", f, Vector3(2.37,0.913,0.54),Vector3(0.70,0.018,0.50),m["dark"])
	for x: float in [2.20,2.54]:
		for depth: float in [0.39,0.68]:
			_cylinder(p,"CooktopBurner",f,Vector3(x,0.928,depth),0.10,0.015,m["metal"])
	_box(p, "SinkInset", f, Vector3(3.60, 0.913, 0.53), Vector3(0.65, 0.015, 0.38), m["metal"])
	_box(p, "FaucetStem", f, Vector3(3.60, 1.03, 0.30), Vector3(0.045, 0.25, 0.045), m["metal"])
	_box(p, "FaucetSpout", f, Vector3(3.60, 1.15, 0.41), Vector3(0.045, 0.045, 0.25), m["metal"])
	_box(p, "Island", f, Vector3(2.975, 0.43, 2.475), Vector3(2.55, 0.86, 0.95), m["wood"], true)
	_box(p, "IslandTop", f, Vector3(2.975, 0.88, 2.475), Vector3(2.55, 0.06, 0.95), m["stone"])
	for x: float in [2.0, 2.65, 3.30, 3.95]:
		_front(p, f, x, 0.44, 2.96, 0.58, 0.67, m)

static func _dining(p: Node3D, f: float, m: Dictionary) -> void:
	_box(p, "DiningTable", f, Vector3(8.25, 0.76, 1.90), Vector3(2.50, 0.12, 1.80), m["wood_light"], true)
	for x: float in [7.20, 9.30]:
		for d: float in [1.18, 2.62]:
			_box(p, "TableLeg", f, Vector3(x, 0.36, d), Vector3(0.12, 0.72, 0.12), m["wood"])
	for x: float in [7.40, 8.25, 9.10]:
		for d: float in [0.57, 3.23]:
			_box(p, "DiningChairSeat", f, Vector3(x, 0.46, d), Vector3(0.55, 0.12, 0.55), m["wood"], true)
			var back_d: float = d - 0.25 if d < 1.0 else d + 0.25
			_box(p, "DiningChairBack", f, Vector3(x, 0.82, back_d), Vector3(0.55, 0.68, 0.08), m["wood"])
			for dx: float in [-0.21, 0.21]:
				for dz: float in [-0.21, 0.21]:
					_box(p, "ChairLeg", f, Vector3(x + dx, 0.22, d + dz), Vector3(0.06, 0.44, 0.06), m["wood"])

static func _living(p: Node3D, f: float, m: Dictionary) -> void:
	_box(p, "LivingRug", f, Vector3(2.02, 0.015, 7.20), Vector3(2.70, 0.025, 3.60), m["rug"])
	_box(p, "SofaBase", f, Vector3(0.72, 0.30, 7.15), Vector3(0.95, 0.60, 3.30), m["fabric"], true)
	_box(p, "SofaReturn", f, Vector3(1.47, 0.30, 8.45), Vector3(2.45, 0.60, 0.90), m["fabric"], true)
	_box(p, "SofaBack", f, Vector3(0.34, 0.74, 7.15), Vector3(0.18, 0.80, 3.30), m["fabric"])
	for d: float in [5.90, 6.70, 7.50]:
		_box(p, "SofaCushion", f, Vector3(0.78, 0.64, d), Vector3(0.65, 0.16, 0.70), m["linen"])
	_box(p, "SofaReturnCushion", f, Vector3(1.75, 0.64, 8.45), Vector3(1.65, 0.16, 0.68), m["linen"])
	_box(p, "CoffeeTable", f, Vector3(2.225, 0.42, 7.175), Vector3(0.95, 0.10, 1.35), m["wood_light"], true)
	for x: float in [1.88, 2.57]:
		for d: float in [6.68, 7.67]:
			_box(p, "CoffeeLeg", f, Vector3(x, 0.20, d), Vector3(0.08, 0.40, 0.08), m["wood"])
	_box(p, "TVStand", f, Vector3(3.985, 0.28, 7.125), Vector3(0.27, 0.56, 2.35), m["wood"], true)
	_box(p, "TVScreen", f, Vector3(3.95, 1.16, 7.125), Vector3(0.09, 0.92, 1.66), m["dark"])

static func _wardrobe(p: Node3D, f: float, m: Dictionary, x: float, d: float, w: float, dep: float) -> void:
	_box(p, "Wardrobe", f, Vector3(x + w * 0.5, 1.10, d + dep * 0.5), Vector3(w, 2.20, dep), m["wood_light"], true)
	# Shallow wardrobes against a rear wall face into their room, not a narrow
	# gap beside the partition. Long wardrobes retain their accessible -X face.
	if w > dep:
		for section: int in range(maxi(2,int(ceil(w/0.65)))):
			var count: int = maxi(2,int(ceil(w/0.65)))
			_front(p,f,x+w*(float(section)+0.5)/float(count),1.10,d+dep+0.014,w/float(count)-0.018,2.05,m)
	else:
		_box(p, "WardrobeFront", f, Vector3(x - 0.012, 1.10, d + dep * 0.5), Vector3(0.025, 2.05, dep * 0.94), m["cabinet"])
		_box(p, "WardrobeHandle", f, Vector3(x - 0.035, 1.10, d + dep * 0.30), Vector3(0.025, 0.30, 0.025), m["metal"])

static func _bedroom(p: Node3D, f: float, m: Dictionary, x: float, d: float, w: float, dep: float, wx: float, wd: float, ww: float, wdep: float) -> void:
	_box(p, "BedFrame", f, Vector3(x + w * 0.5, 0.22, d + dep * 0.5), Vector3(w, 0.44, dep), m["wood"], true)
	_box(p, "Mattress", f, Vector3(x + w * 0.5, 0.49, d + dep * 0.5), Vector3(w * 0.96, 0.20, dep * 0.96), m["linen"])
	_box(p, "Duvet", f, Vector3(x + w * 0.5, 0.62, d + dep * 0.62), Vector3(w * 0.96, 0.08, dep * 0.68), m["accent"])
	_box(p, "Headboard", f, Vector3(x + w * 0.5, 0.67, d + 0.05), Vector3(w, 1.05, 0.10), m["wood"])
	if w > 1.4:
		for offset: float in [0.27, 0.73]:
			_box(p, "Pillow", f, Vector3(x + w * offset, 0.65, d + 0.32), Vector3(w * 0.40, 0.13, 0.42), m["white"])
	else:
		_box(p, "Pillow", f, Vector3(x + w * 0.5, 0.65, d + 0.32), Vector3(w * 0.72, 0.13, 0.42), m["white"])
	_wardrobe(p, f, m, wx, wd, ww, wdep)

static func _bathroom(p: Node3D, f: float, m: Dictionary) -> void:
	_box(p, "ShowerTray", f, Vector3(8.62, 0.04, 4.975), Vector3(1.0, 0.08, 1.05), m["white"])
	_box(p, "ShowerScreen", f, Vector3(9.10, 0.98, 4.975), Vector3(0.035, 1.90, 1.05), m["glass"])
	_box(p, "ShowerRail", f, Vector3(8.62, 1.60, 4.47), Vector3(0.035, 0.80, 0.035), m["metal"])
	_box(p, "Vanity", f, Vector3(10.025, 0.42, 4.745), Vector3(1.05, 0.84, 0.57), m["wood_light"], true)
	_box(p, "VanityTop", f, Vector3(10.025, 0.85, 4.745), Vector3(1.05, 0.06, 0.57), m["white"])
	_box(p, "Basin", f, Vector3(10.025, 0.89, 4.76), Vector3(0.55, 0.045, 0.34), m["stone"])
	_front(p, f, 10.025, 0.42, 5.04, 0.90, 0.65, m)
	_box(p, "ToiletBase", f, Vector3(10.10, 0.24, 6.12), Vector3(0.60, 0.48, 0.66), m["white"], true)
	_box(p, "ToiletSeat", f, Vector3(10.10, 0.50, 6.16), Vector3(0.51, 0.06, 0.47), m["cabinet"])
	_box(p, "ToiletCistern", f, Vector3(10.10, 0.69, 5.77), Vector3(0.60, 0.55, 0.14), m["white"])

static func _laundry(p: Node3D, f: float, m: Dictionary) -> void:
	_box(p, "LaundryCounter", f, Vector3(9.475, 0.94, 9.525), Vector3(2.65, 0.08, 0.65), m["stone"], true)
	for x: float in [8.60, 9.50]:
		_box(p, "WashingMachine", f, Vector3(x, 0.43, 9.525), Vector3(0.70, 0.86, 0.65), m["white"], true)
		_cylinder(p, "WasherDoorRim", f, Vector3(x, 0.43, 9.86), 0.25, 0.035, m["metal"], true)
		_cylinder(p, "WasherDoorGlass", f, Vector3(x, 0.43, 9.885), 0.19, 0.02, m["dark"], true)
	_box(p, "LaundryCabinet", f, Vector3(10.35, 0.43, 9.525), Vector3(0.70, 0.86, 0.65), m["wood_light"], true)
	_front(p, f, 10.35, 0.43, 9.86, 0.62, 0.68, m)

static func _workshop(p: Node3D, f: float, m: Dictionary) -> void:
	_box(p, "WorkbenchTop", f, Vector3(11.35, 0.88, 11.65), Vector3(2.70, 0.12, 0.70), m["wood_light"], true)
	for x: float in [10.15, 12.55]:
		for d: float in [11.40, 11.90]:
			_box(p, "BenchLeg", f, Vector3(x, 0.41, d), Vector3(0.12, 0.82, 0.12), m["wood"])
	_box(p, "BenchShelf", f, Vector3(11.35, 0.23, 11.65), Vector3(2.55, 0.07, 0.57), m["wood"])
	_box(p, "Pegboard", f, Vector3(11.35, 1.55, 11.31), Vector3(2.40, 0.95, 0.04), m["wood"])
	for x: float in [10.50, 11.10, 11.70, 12.30]:
		_box(p, "PegboardRail", f, Vector3(x, 1.52, 11.35), Vector3(0.035, 0.46, 0.035), m["metal"])
	# Shelving at the far right wall leaves the workshop centre clear.
	_box(p, "WorkshopShelfBody", f, Vector3(12.55, 1.00, 15.20), Vector3(0.65, 2.0, 2.40), m["wood"], true)
	for y: float in [0.35, 0.85, 1.35, 1.85]:
		_box(p, "WorkshopShelfFront", f, Vector3(12.20, y, 15.20), Vector3(0.05, 0.06, 2.30), m["wood_light"])
