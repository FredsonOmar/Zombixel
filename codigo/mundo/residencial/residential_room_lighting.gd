extends Node
## Inspection-only electrical system. The architectural builder remains light-free.
## Circuit requests survive an outage; visibility of the cutaway never changes them.
const CIRCUITS: Array[String] = ["living_kitchen","dining_hall","bath_ground","laundry","bedroom_two","bedroom_three","bedroom_main_hall","bath_upper","linen","garage"]
var powered: bool = true
var requested: Dictionary = {}
var switches: Dictionary = {}
var fixtures: Dictionary = {}

static func install(house: Node3D) -> Node:
	var existing: Node = house.get_node_or_null("RoomLighting")
	if existing != null:
		return existing
	var controller = load("res://codigo/mundo/residencial/residential_room_lighting.gd").new()
	controller.name = "RoomLighting"
	house.add_child(controller)
	controller.build(house.get_node("Interior"))
	return controller

func build(interior: Node3D) -> void:
	var ground: Node3D = interior.get_node("GroundFloor")
	var upper: Node3D = interior.get_node("UpperFloor")
	var garage: Node3D = interior.get_node("Garage")
	for row: Array in [[ground,0,4],[upper,4,5],[garage,9,1]]:
		var fittings: Node3D = row[0].get_node("ElectricalFittings")
		var nodes: Array[Node] = fittings.find_children("LightSwitch*", "Node3D", false, false)
		for index: int in range(row[2]):
			var key: String = CIRCUITS[row[1]+index]
			var switch_node: Node3D = nodes[index]
			switches[key] = switch_node
			switch_node.set_meta("lighting_circuit", key)
			requested[key] = false
			fixtures[key] = []
	# Coordinates are in the accepted plan, with ceiling clearance in metres.
	for row: Array in [
		[ground,"living_kitchen",Vector3(2.3,2.94,6.9),3.7,1.45,Color("ffe0b5")],
		[ground,"living_kitchen",Vector3(2.9,2.94,2.0),3.5,1.65,Color("fff2d8")],
		[ground,"dining_hall",Vector3(8.2,2.94,2.0),3.6,1.45,Color("ffe5bf")],
		[ground,"dining_hall",Vector3(6.8,2.94,4.8),2.7,0.95,Color("ffe5bf")],
		[ground,"bath_ground",Vector3(9.4,2.94,6.0),2.6,1.2,Color("edf5ff")],
		[ground,"laundry",Vector3(9.4,2.94,8.9),2.7,1.2,Color("f2f4ed")],
		[upper,"bedroom_two",Vector3(2.2,5.86,2.1),3.4,1.3,Color("ffe1bb")],
		[upper,"bedroom_three",Vector3(8.4,5.86,2.1),3.4,1.3,Color("ffe1bb")],
		[upper,"bedroom_main_hall",Vector3(2.2,5.86,7.4),3.8,1.45,Color("ffe1bb")],
		[upper,"bedroom_main_hall",Vector3(5.4,5.86,4.6),2.5,0.85,Color("ffe5bf")],
		[upper,"bath_upper",Vector3(9.4,5.86,6.0),2.6,1.2,Color("edf5ff")],
		[upper,"linen",Vector3(9.4,5.86,9.4),2.6,0.95,Color("f2f4ed")],
		[garage,"garage",Vector3(9.5,2.89,14.4),4.3,1.8,Color("e4efff")],
	]:
		add_fixture(row[0],row[1],row[2]+Vector3(2,0,-9),row[3],row[4],row[5])
	refresh_all()

func add_fixture(parent: Node3D, key: String, location: Vector3, radius: float, energy: float, tint: Color) -> void:
	var holder := Node3D.new()
	holder.name = "CeilingLuminaire"
	holder.position = location
	parent.add_child(holder,true)
	holder.set_meta("lighting_circuit",key)
	var base := MeshInstance3D.new()
	var base_mesh := CylinderMesh.new()
	base_mesh.top_radius = 0.16
	base_mesh.bottom_radius = 0.16
	base_mesh.height = 0.035
	base.mesh = base_mesh
	base.position.y = 0.035
	var body_material := StandardMaterial3D.new()
	body_material.albedo_color = Color("bcb9ad")
	base.material_override = body_material
	holder.add_child(base)
	var diffuser := MeshInstance3D.new()
	var diffuser_mesh := CylinderMesh.new()
	diffuser_mesh.top_radius = 0.145
	diffuser_mesh.bottom_radius = 0.13
	diffuser_mesh.height = 0.04
	diffuser.mesh = diffuser_mesh
	var surface := StandardMaterial3D.new()
	surface.albedo_color = Color("e1ddd1")
	surface.roughness = 0.48
	surface.emission = tint
	surface.emission_energy_multiplier = 1.1
	diffuser.material_override = surface
	# The diffuser represents the luminous source, not an opaque shadow blocker.
	diffuser.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	holder.add_child(diffuser)
	var light := OmniLight3D.new()
	light.name = "RoomLight"
	light.position.y = -0.09
	light.light_color = tint
	light.light_energy = energy
	light.omni_range = radius
	light.omni_attenuation = 1.6
	light.shadow_enabled = true
	holder.add_child(light)
	fixtures[key].append({"light":light,"surface":surface,"holder":holder})

func toggle_circuit(key: String) -> bool:
	if not requested.has(key):
		return false
	requested[key] = not requested[key]
	refresh(key)
	return true

func set_power(value: bool) -> void:
	powered = value
	refresh_all()

func is_energized(key: String) -> bool:
	return powered and requested.get(key,false)

func refresh_all() -> void:
	for key: String in CIRCUITS:
		refresh(key)

func refresh(key: String) -> void:
	var active: bool = is_energized(key)
	for fixture: Dictionary in fixtures[key]:
		fixture.light.visible = active
		fixture.surface.emission_enabled = active
	var rocker: Node3D = switches[key].get_node("Rocker")
	rocker.rotation.x = 0.15 if requested[key] else -0.15
