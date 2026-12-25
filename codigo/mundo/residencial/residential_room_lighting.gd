extends Node
## Inspection-only electrical system. The architectural builder remains light-free.
## Circuit requests survive an outage; visibility of the cutaway never changes them.
const CIRCUITS: Array[String] = ["living_kitchen","dining_hall","bath_ground","laundry","bedroom_two","bedroom_three","bedroom_main_hall","bath_upper","linen","garage"]
var powered: bool = true
var requested: Dictionary = {}
var switches: Dictionary = {}
var fixtures: Dictionary = {}
var breaker_closed: Dictionary = {}
var faults: Dictionary = {}
var unstable: Dictionary = {}
var breaker_handles: Dictionary = {}
var breaker_indicators: Dictionary = {}
var emergency: Array[Dictionary] = []
var elapsed: float = 0.0
const EMERGENCY_SECONDS := 120.0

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
			breaker_closed[key] = true
			faults[key] = false
			unstable[key] = false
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
		var technology: String = "incandescent" if row[1] in ["living_kitchen","dining_hall","bedroom_two","bedroom_three","bedroom_main_hall"] else "fluorescent" if row[1] in ["garage","laundry"] else "led"
		add_fixture(row[0],row[1],row[2]+Vector3(2,0,-9),row[3],row[4],row[5],technology)
	build_panel(garage)
	add_emergency(ground, "dining_hall", Vector3(8.8,2.9625,-4.1))
	add_emergency(upper, "bedroom_main_hall", Vector3(9.0,5.8825,-4.1))
	add_emergency(garage, "garage", Vector3(8.28,2.9125,3.65))
	refresh_all()
	advance_power(0.0)

func add_fixture(parent: Node3D, key: String, location: Vector3, radius: float, energy: float, tint: Color, technology: String) -> void:
	var holder := Node3D.new()
	holder.name = "CeilingLuminaire"
	holder.position = location
	parent.add_child(holder,true)
	holder.set_meta("lighting_circuit",key)
	holder.set_meta("lamp_technology",technology)
	var base := MeshInstance3D.new()
	var base_mesh := CylinderMesh.new()
	base_mesh.top_radius = 0.16
	base_mesh.bottom_radius = 0.16
	base_mesh.height = 0.035
	if technology == "fluorescent":
		var housing := BoxMesh.new()
		housing.size = Vector3(0.95,0.035,0.14)
		base.mesh = housing
	else:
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
	if technology == "fluorescent":
		var tube := BoxMesh.new()
		tube.size = Vector3(0.88,0.04,0.10)
		diffuser.mesh = tube
	elif technology == "incandescent":
		var bulb := SphereMesh.new()
		bulb.radius = 0.085
		bulb.height = 0.12
		diffuser.mesh = bulb
	else:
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
	fixtures[key].append({"light":light,"surface":surface,"holder":holder,"energy":energy,"technology":technology})

func toggle_circuit(key: String) -> bool:
	if not requested.has(key):
		return false
	requested[key] = not requested[key]
	refresh(key)
	return true

func set_power(value: bool) -> void:
	powered = value
	refresh_all()
	advance_power(0.0)

func supply_available(key: String) -> bool:
	return powered and breaker_closed.get(key,false) and not faults.get(key,false)

func is_energized(key: String) -> bool:
	return supply_available(key) and requested.get(key,false)

func toggle_breaker(key: String) -> bool:
	if not breaker_closed.has(key) or faults[key]:
		return false
	breaker_closed[key] = not breaker_closed[key]
	refresh(key)
	advance_power(0.0)
	return true

func set_fault(key: String, value: bool) -> bool:
	if not faults.has(key):
		return false
	faults[key] = value
	if value:
		breaker_closed[key] = false
	# Repair does not auto-reset a tripped breaker.
	refresh(key)
	advance_power(0.0)
	return true

func set_unstable(key: String, value: bool) -> bool:
	if not unstable.has(key):
		return false
	unstable[key] = value
	refresh(key)
	return true

func refresh_all() -> void:
	for key: String in CIRCUITS:
		refresh(key)

func refresh(key: String) -> void:
	var active: bool = is_energized(key)
	for fixture: Dictionary in fixtures[key]:
		fixture.light.visible = active
		fixture.surface.emission_enabled = active
	apply_intensity(key)
	var rocker: Node3D = switches[key].get_node("Rocker")
	rocker.rotation.x = 0.15 if requested[key] else -0.15
	if breaker_handles.has(key):
		breaker_handles[key].rotation.x = 0.23 if breaker_closed[key] else -0.23
		breaker_indicators[key].albedo_color = Color("a04d39") if faults[key] else Color("809b77") if breaker_closed[key] else Color("626967")

func apply_intensity(key: String) -> void:
	for fixture: Dictionary in fixtures[key]:
		# Slow, bounded fluctuations rather than rapid high-contrast flashing.
		var factor: float = 1.0
		if unstable[key]:
			var frequency: float = 0.65 if fixture.technology == "fluorescent" else 0.32
			factor = 0.78 + 0.18 * sin(elapsed * TAU * frequency + float(CIRCUITS.find(key)))
		fixture.light.light_energy = fixture.energy * factor
		fixture.surface.emission_energy_multiplier = 1.1 * factor

func _process(delta: float) -> void:
	advance_power(delta)

func advance_power(delta: float) -> void:
	if not is_finite(delta) or delta < 0.0:
		return
	elapsed += delta
	for key: String in CIRCUITS:
		if unstable[key] and is_energized(key):
			apply_intensity(key)
	for unit: Dictionary in emergency:
		var supplied: bool = supply_available(unit.circuit)
		if supplied:
			unit.charge = minf(EMERGENCY_SECONDS, unit.charge + delta * 0.25)
		else:
			unit.charge = maxf(0.0, unit.charge - delta)
		var active: bool = not supplied and unit.charge > 0.0
		unit.light.visible = active
		unit.surface.emission_enabled = active

func detail_box(parent: Node3D, label: String, location: Vector3, size: Vector3, surface: Material) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	instance.name = label
	var mesh := BoxMesh.new()
	mesh.size = size
	instance.mesh = mesh
	instance.material_override = surface
	instance.position = location
	parent.add_child(instance,true)
	return instance

func flat_material(color: String) -> StandardMaterial3D:
	var surface := StandardMaterial3D.new()
	surface.albedo_color = Color(color)
	surface.roughness = 0.72
	return surface

func build_panel(garage: Node3D) -> void:
	var panel := Node3D.new()
	panel.name = "DistributionPanel"
	panel.position = Vector3(8.25,1.68,4.0)
	panel.rotation.y = PI * 0.5
	garage.add_child(panel)
	var casing := flat_material("b8b8af")
	var rail := flat_material("434a48")
	detail_box(panel,"Enclosure",Vector3(0,0,0.035),Vector3(0.43,0.34,0.07),casing)
	for index: int in range(CIRCUITS.size()):
		var key: String = CIRCUITS[index]
		var x: float = (float(index % 5)-2.0)*0.074
		var y: float = 0.077 if index < 5 else -0.077
		var base: Vector3 = Vector3(x,y,0.075)
		detail_box(panel,"BreakerBody",base,Vector3(0.065,0.12,0.025),rail)
		var handle := detail_box(panel,"BreakerHandle",base+Vector3(0,0.014,0.023),Vector3(0.035,0.038,0.022),casing)
		breaker_handles[key] = handle
		var indicator := flat_material("809b77")
		detail_box(panel,"BreakerIndicator",base+Vector3(0,-0.033,0.018),Vector3(0.024,0.014,0.006),indicator)
		breaker_indicators[key] = indicator

func add_emergency(parent: Node3D, key: String, location: Vector3) -> void:
	var holder := Node3D.new()
	holder.name = "EmergencyLuminaire"
	holder.position = location
	parent.add_child(holder,true)
	detail_box(holder,"Housing",Vector3.ZERO,Vector3(0.22,0.075,0.12),flat_material("777a74"))
	var surface := flat_material("dddccc")
	surface.emission = Color("e3f1ff")
	surface.emission_energy_multiplier = 0.65
	var lens := detail_box(holder,"Lens",Vector3(0,-0.042,0),Vector3(0.19,0.025,0.095),surface)
	lens.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var light := OmniLight3D.new()
	light.name = "EmergencyLight"
	light.position.y = -0.09
	light.light_color = Color("e3f1ff")
	light.light_energy = 0.45
	light.omni_range = 2.2
	light.shadow_enabled = true
	holder.add_child(light)
	emergency.append({"circuit":key,"light":light,"surface":surface,"charge":EMERGENCY_SECONDS,"holder":holder})
