extends Node3D
## Reference-driven residential quality scene; campaign entry point stays intact.
## This static authored slice can use SDFGI; streamed campaign cutaways cannot
## inherit this profile without their own voxel-invalidation validation.
@export var enable_sdfgi: bool = true
@export_enum("Original", "Layered", "Sprays", "Mixed") var garden_variant: String = "Mixed"
@export var garden_wind_enabled: bool = true
const GardenWindController = preload("res://codigo/mundo/residencial/residential_wind_controller.gd")
const RESIDENTIAL_PROFILE = preload("res://dados/iluminacao/residencial.tres")
var materials: Dictionary = {}
var camera: Camera3D
var lighting: RefCounted
var residence: Node3D
var landscape: Node3D
var controls: CanvasLayer
var target := Vector3(1.0, 3.8, -1.0)
var azimuth: float = -43.0
var elevation: float = 37.0
var view_size: float = 20.6
var dragging: bool = false
var interior_view: String = "Exterior"
var door_status: Label
var selected_door: Node3D
var room_lighting: Node
var power_status: Label
var room_weathering: Node
var weather_status: Label
var indoor_climate: Node
var climate_status: Label
var climate_mode: int = 0

func _ready() -> void:
	materials = load("res://codigo/mundo/residencial/residential_materials.gd").create()
	var site: Node3D = load("res://codigo/mundo/residencial/residential_site_geometry.gd").build(self, materials)
	site.get_node("GardenSoil").material_override = load("res://codigo/mundo/residencial/residential_materials.gd").create_ground_material(materials.soil)
	var paving: Material = load("res://codigo/mundo/residencial/residential_materials.gd").create_ground_material(materials.concrete, 0.40)
	for mesh: MeshInstance3D in site.find_children("*", "MeshInstance3D", true, false):
		if str(mesh.name).begins_with("SidewalkPanel") or str(mesh.name).begins_with("FarSidewalk") or str(mesh.name).begins_with("Approach_") or str(mesh.name).begins_with("Driveway_") or str(mesh.name).begins_with("NeighbourDriveway_"):
			mesh.material_override = paving
	site.get_node("Road").material_override = load("res://codigo/mundo/residencial/residential_materials.gd").create_ground_material(materials.asphalt, 0.5, 1.3)
	residence = load("res://codigo/mundo/residencial/residential_house_detail.gd").build(self, materials)
	room_lighting = load("res://codigo/mundo/residencial/residential_room_lighting.gd").install(residence)
	room_weathering = load("res://codigo/mundo/residencial/residential_room_weathering.gd").install(residence)
	indoor_climate = load("res://codigo/mundo/residencial/residential_indoor_climate.gd").install(residence,room_weathering)
	landscape = load("res://codigo/mundo/residencial/residential_landscape_detail.gd").build(self, materials, 17321)
	load("res://codigo/mundo/residencial/residential_botanical_detail.gd").build(self, 17321)
	if not load("res://codigo/mundo/residencial/residential_garden_composition.gd").apply(self):
		push_error("Residential garden composition failed; inspection scene stopped")
		return
	if not load("res://codigo/mundo/residencial/residential_garden_structure.gd").apply(self):
		push_error("Residential garden structure failed; inspection scene stopped")
		return
	if not load("res://codigo/mundo/residencial/residential_medium_botany.gd").apply(self):
		push_error("Residential medium botany failed; inspection scene stopped")
		return
	if garden_variant in ["Layered", "Sprays", "Mixed"]:
		if not load("res://codigo/mundo/residencial/residential_layered_planting.gd").apply(self):
			push_error("Residential layered planting failed; inspection scene stopped")
			return
		if garden_variant in ["Sprays", "Mixed"]:
			if not load("res://codigo/mundo/residencial/residential_leaf_bearing_sprays.gd").apply(self):
				push_error("Residential leaf-bearing sprays failed; inspection scene stopped")
				return
			if garden_variant == "Mixed":
				if not load("res://codigo/mundo/residencial/residential_mixed_leaf_profiles.gd").apply(self):
					push_error("Residential mixed leaf profiles failed; inspection scene stopped")
					return
	elif garden_variant != "Original":
		push_error("Unknown residential garden variant: " + garden_variant)
		return
	_build_periphery()
	for node: MultiMeshInstance3D in find_children("*", "MultiMeshInstance3D", true, false):
		node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	lighting = load("res://codigo/apresentacao/iluminacao/rig_iluminacao_3d.gd").new()
	lighting.profile = RESIDENTIAL_PROFILE
	lighting.setup(self)
	set_time(870.0)
	var environment: Environment = lighting.environment
	environment.sdfgi_enabled = enable_sdfgi
	environment.ssao_intensity = lighting.profile.ssao_intensity
	environment.ssil_intensity = lighting.profile.ssil_intensity
	environment.fog_density = lighting.profile.fog_density
	camera = Camera3D.new()
	camera.name = "ResidentialInspectionCamera"
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.near = 0.2
	camera.far = 150.0
	add_child(camera)
	camera.current = true
	update_camera()
	_build_controls()
	if garden_wind_enabled and garden_variant == "Mixed":
		if GardenWindController.apply(self):
			if not load("res://codigo/mundo/residencial/residential_garden_contact.gd").apply(self):
				push_error("Residential garden contact integration failed")

func _build_periphery() -> void:
	var planting: GDScript = load("res://codigo/mundo/residencial/residential_landscape_detail.gd")
	var rng := RandomNumberGenerator.new()
	rng.seed = 30119
	var transforms: Array[Transform3D] = []
	var colors: Array[Color] = []
	for index in range(65000):
		var at := Vector3(rng.randf_range(-12.0, 18.0), 0.024, rng.randf_range(-24.0, 20.0))
		if at.x < 2 and at.z > -9.6 and at.z < 10.9: continue
		if at.x > 1.8 and at.x < 13.3 and at.z > -9.3 and at.z < 2.3: continue
		if at.x > 7.7 and at.x < 15.6 and at.z > 1.7 and at.z < 15.2: continue
		if Rect2(-12.7, 8.7, 18.65, 1.9).has_point(Vector2(at.x, at.z)): continue
		if Rect2(4.05, 1.7, 1.9, 8.25).has_point(Vector2(at.x, at.z)): continue
		if at.x > -8.1 and at.x < -1.1 and at.z > -18.2 and at.z < -10.1: continue
		var height: float = rng.randf_range(0.08, 0.33)
		var basis := Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(0.85, height, 0.85))
		transforms.append(Transform3D(basis, at))
		colors.append(Color("4b5828").lerp(Color("817444"), rng.randf()) * rng.randf_range(0.8, 1.1))
	planting._batch(self, "NeighbourhoodGrass", planting._blade_mesh(3), planting._foliage_material(), transforms, colors)

func update_camera() -> void:
	var yaw: float = deg_to_rad(azimuth)
	var pitch: float = deg_to_rad(elevation)
	camera.position = target + Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch)) * 48.0
	camera.size = view_size
	camera.look_at(target)

func set_time(minute: float) -> void:
	lighting.set_time(minute)

func reset_view() -> void:
	azimuth = -43.0
	elevation = 37.0
	view_size = 20.6
	target = Vector3(1.0, 3.8, -1.0)
	update_camera()

func set_interior_view(mode: String) -> void:
	if mode not in ["Exterior", "GroundFloor", "UpperFloor"]:
		push_error("Unknown residential floor view: " + mode)
		return
	interior_view = mode
	selected_door = null
	if is_instance_valid(door_status):
		door_status.text = ""
	# Inspection-only cutaway of the real assembly; collisions remain intact.
	for child: Node in residence.get_children():
		if child is Node3D and child.name not in ["Interior", "Furniture", "WindowAssemblies"]:
			child.visible = mode == "Exterior" or (mode == "GroundFloor" and child.name == "GarageDoor")
	for assembly: String in ["Interior", "Furniture"]:
		var group: Node3D = residence.get_node_or_null(assembly)
		if group == null:
			continue
		for child: Node in group.get_children():
			if child is Node3D:
				child.visible = mode == "Exterior" or (child.name in ["GroundFloor", "Garage"] and mode == "GroundFloor") or (child.name == "UpperFloor" and mode == "UpperFloor") or child.name == "Stairs"
	for window in residence.get_node("WindowAssemblies").get_children():
		window.visible = mode == "Exterior" or window.floor_name == mode
	if mode == "Exterior":
		reset_view()
	else:
		azimuth = 0.0
		elevation = 72.0
		view_size = 22.0 if mode == "GroundFloor" else 15.8
		target = Vector3(8.0, 1.0, 0.0) if mode == "GroundFloor" else Vector3(7.5, 3.6, -3.5)
		update_camera()

# Inspect the visible leaf in the selected cutaway; hidden floor colliders
# intentionally remain active, so selection uses screen-space geometry.
func toggle_door_at_cursor(action: String = "toggle") -> void:
	if interior_view == "Exterior" or not is_instance_valid(camera):
		return
	var pointer: Vector2 = get_viewport().get_mouse_position()
	var best: Node3D = null
	var best_distance: float = 18.0
	for door in get_tree().get_nodes_in_group("residential_swing_doors"):
		if not residence.is_ancestor_of(door) or not door.is_visible_in_tree():
			continue
		var a: Vector2 = camera.unproject_position(door.to_global(Vector3(0, 1.05, 0)))
		var b: Vector2 = camera.unproject_position(door.to_global(Vector3(0.85, 1.05, 0)))
		var distance: float = pointer.distance_to(Geometry2D.get_closest_point_to_segment(pointer, a, b))
		if distance < best_distance:
			best_distance = distance
			best = door
	selected_door = best
	if best == null:
		door_status.text = "Nenhuma porta sob o cursor"
		return
	match action:
		"lock":
			if not best.call("set_locked", not best.get("locked")):
				door_status.text = "Feche a porta antes de trancar"
				selected_door = null
		"ajar": best.call("toggle_ajar")
		_: best.call("toggle")

func interact_window(action: String) -> void:
	if not is_instance_valid(camera):
		return
	var pointer: Vector2 = get_viewport().get_mouse_position()
	var best: Node3D
	var distance: float = 24.0
	for window in residence.get_node("WindowAssemblies").get_children():
		if not window.is_visible_in_tree():
			continue
		var d: float = pointer.distance_to(camera.unproject_position(window.global_position))
		if d < distance:
			best = window
			distance = d
	if best == null:
		return
	match action:
		"break": best.set_broken(not best.broken)
		"curtain": best.toggle_curtain()
		"wear": best.set_wear(0.0 if best.wear > 0.0 else 1.0)
		_: best.toggle()

func toggle_light_at_cursor(action: String = "switch") -> void:
	if interior_view == "Exterior" or not is_instance_valid(room_lighting):
		return
	var pointer: Vector2 = get_viewport().get_mouse_position()
	var best: String = ""
	var best_distance: float = 20.0
	for key: String in room_lighting.switches:
		var fixture: Node3D = room_lighting.switches[key]
		if action == "breaker":
			fixture = room_lighting.breaker_handles[key]
		if not fixture.is_visible_in_tree():
			continue
		var distance: float = pointer.distance_to(camera.unproject_position(fixture.global_position))
		if distance < best_distance:
			best_distance = distance
			best = key
	if not best.is_empty():
		match action:
			"breaker", "breaker_switch": room_lighting.toggle_breaker(best)
			"fault": room_lighting.set_fault(best, not room_lighting.faults[best])
			"unstable": room_lighting.set_unstable(best, not room_lighting.unstable[best])
			_: room_lighting.toggle_circuit(best)
		update_power_status()

func update_power_status() -> void:
	if not is_instance_valid(power_status) or not is_instance_valid(room_lighting):
		return
	var count: int = 0
	var isolated: int = 0
	var fault_count: int = 0
	var backup: int = 0
	for key: String in room_lighting.requested:
		if room_lighting.is_energized(key):
			count += 1
		if not room_lighting.breaker_closed[key]:
			isolated += 1
		if room_lighting.faults[key]:
			fault_count += 1
	for unit: Dictionary in room_lighting.emergency:
		if unit.light.visible:
			backup += 1
	power_status.text = "Energia: %s | %d/10 ativos | %d isolados | %d falhas | %d emergenciais" % ["Ligada" if room_lighting.powered else "Desligada", count, isolated, fault_count, backup]

var power_status_timer: float = 0.0

func _process(_delta: float) -> void:
	power_status_timer += _delta
	if power_status_timer >= 0.25:
		power_status_timer = 0.0
		update_power_status()
		update_climate_status()
	if not is_instance_valid(door_status) or not is_instance_valid(selected_door):
		return
	if interior_view == "Exterior" or not selected_door.is_visible_in_tree():
		selected_door = null
		door_status.text = ""
		return
	var fraction: float = selected_door.call("openness")
	var state: String = "Trancada" if selected_door.get("locked") else "Obstruída" if selected_door.get("obstructed") else "Destrancada"
	door_status.text = "Porta: %d%% aberta | %s" % [roundi(fraction * 100.0), state]

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT: dragging = event.pressed
		if event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			view_size = clampf(view_size * (0.9 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 1.1), 9.0, 42.0)
			update_camera()
	if event is InputEventMouseMotion and dragging:
		azimuth -= event.relative.x * 0.2
		elevation = clampf(elevation + event.relative.y * 0.15, 20.0, 75.0)
		update_camera()
	if event is InputEventKey and event.pressed and not event.echo:
		match event.physical_keycode:
			KEY_F: toggle_door_at_cursor("ajar" if event.shift_pressed else "toggle")
			KEY_L: toggle_door_at_cursor("lock")
			KEY_E: toggle_light_at_cursor()
			KEY_B: toggle_light_at_cursor("breaker_switch" if event.shift_pressed else "breaker")
			KEY_G: toggle_light_at_cursor("fault")
			KEY_X: toggle_light_at_cursor("unstable")
			KEY_J: interact_window("break" if event.shift_pressed else "open")
			KEY_C: interact_window("curtain")
			KEY_N: interact_window("wear")
			KEY_T:
				if is_instance_valid(indoor_climate):
					climate_mode = (climate_mode+1)%4
					match climate_mode:
						0: indoor_climate.set_weather(0.0,Vector2.ZERO)
						1: indoor_climate.set_weather(1.0,Vector2(0,-1))
						2: indoor_climate.set_weather(1.0,Vector2(1,0))
						3: indoor_climate.set_weather(0.0,Vector2(0.7,0.7))
					update_climate_status()
			KEY_M:
				if is_instance_valid(room_weathering):
					room_weathering.set_profile((room_weathering.profile + 1) % 3)
					update_weather_status()
			KEY_P:
				room_lighting.set_power(not room_lighting.powered)
				update_power_status()
			KEY_R: set_interior_view("Exterior")
			KEY_I:
				var next: String = "GroundFloor" if interior_view == "Exterior" else "UpperFloor" if interior_view == "GroundFloor" else "Exterior"
				set_interior_view(next)
			KEY_1: set_time(870.0)
			KEY_2: set_time(1020.0)
			KEY_3: set_time(0.0)
			KEY_H: controls.visible = not controls.visible

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT: dragging = false

func update_weather_status() -> void:
	if is_instance_valid(weather_status) and is_instance_valid(room_weathering):
		weather_status.text = "M: estado dos interiores | %s" % ["Conservado", "Desgastado", "Abandonado"][room_weathering.profile]

func update_climate_status() -> void:
	if is_instance_valid(climate_status) and is_instance_valid(indoor_climate):
		climate_status.text = "T: clima interno | %s | agua retida %.2f L" % [["Seco/calmo","Chuva do sul","Chuva do oeste","Ventilacao seca"][climate_mode],indoor_climate.stored_litres()]

func _build_controls() -> void:
	controls = CanvasLayer.new()
	controls.name = "InspectionControls"
	add_child(controls)
	var label := Label.new()
	label.position = Vector2(10, 338)
	label.text = "I: exterior / térreo / andar superior  ·  V: visitar jardim  ·  Arrastar: orbitar  ·  Roda: zoom  ·  1/2/3: luz  ·  R: exterior  ·  H: ocultar"
	label.add_theme_font_size_override("font_size", 11)
	label.add_theme_color_override("font_color", Color("e5e7de"))
	label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	label.add_theme_constant_override("shadow_offset_x", 1)
	label.add_theme_constant_override("shadow_offset_y", 1)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	controls.add_child(label)
	var door_hint := Label.new()
	door_hint.position = Vector2(10, 320)
	door_hint.text = "Portas: cursor + F abrir/fechar | Shift+F entreabrir | L trancar/destrancar"
	door_hint.add_theme_font_size_override("font_size", 11)
	door_hint.add_theme_color_override("font_color", Color("e5e7de"))
	door_hint.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	door_hint.add_theme_constant_override("shadow_offset_x", 1)
	door_hint.add_theme_constant_override("shadow_offset_y", 1)
	door_hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	controls.add_child(door_hint)
	door_status = Label.new()
	door_status.position = Vector2(10, 302)
	door_status.add_theme_font_size_override("font_size", 11)
	door_status.add_theme_color_override("font_color", Color("e5e7de"))
	door_status.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	door_status.add_theme_constant_override("shadow_offset_x", 1)
	door_status.add_theme_constant_override("shadow_offset_y", 1)
	door_status.mouse_filter = Control.MOUSE_FILTER_IGNORE
	controls.add_child(door_status)
	power_status = Label.new()
	power_status.position = Vector2(10, 284)
	power_status.add_theme_font_size_override("font_size", 11)
	power_status.add_theme_color_override("font_color", Color("e5e7de"))
	power_status.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	power_status.add_theme_constant_override("shadow_offset_x", 1)
	power_status.add_theme_constant_override("shadow_offset_y", 1)
	power_status.mouse_filter = Control.MOUSE_FILTER_IGNORE
	controls.add_child(power_status)
	update_power_status()
	var power_hint := Label.new()
	power_hint.position = Vector2(10, 266)
	power_hint.text = "E: luz | P: energia | B: quadro | Shift+B: disjuntor via interruptor | G: falha | X: oscilacao"
	power_hint.add_theme_font_size_override("font_size", 11)
	power_hint.add_theme_color_override("font_color", Color("e5e7de"))
	power_hint.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	power_hint.add_theme_constant_override("shadow_offset_x", 1)
	power_hint.add_theme_constant_override("shadow_offset_y", 1)
	power_hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	controls.add_child(power_hint)
	weather_status = Label.new()
	weather_status.position = Vector2(10, 248)
	weather_status.add_theme_font_size_override("font_size", 11)
	weather_status.add_theme_color_override("font_color", Color("e5e7de"))
	weather_status.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	weather_status.add_theme_constant_override("shadow_offset_x", 1)
	weather_status.add_theme_constant_override("shadow_offset_y", 1)
	weather_status.mouse_filter = Control.MOUSE_FILTER_IGNORE
	controls.add_child(weather_status)
	update_weather_status()
	var window_hint := Label.new()
	window_hint.position = Vector2(10,230)
	window_hint.text = "J: janela | Shift+J: quebrar/repor vidro | C: cortina | N: desgaste (cursor na janela)"
	window_hint.add_theme_font_size_override("font_size",11)
	window_hint.add_theme_color_override("font_color",Color("e5e7de"))
	window_hint.add_theme_color_override("font_shadow_color",Color(0,0,0,0.9))
	window_hint.add_theme_constant_override("shadow_offset_x",1)
	window_hint.add_theme_constant_override("shadow_offset_y",1)
	window_hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	controls.add_child(window_hint)
	climate_status = Label.new()
	climate_status.position = Vector2(10,212)
	climate_status.add_theme_font_size_override("font_size",11)
	climate_status.add_theme_color_override("font_color",Color("e5e7de"))
	climate_status.add_theme_color_override("font_shadow_color",Color(0,0,0,0.9))
	climate_status.add_theme_constant_override("shadow_offset_x",1)
	climate_status.add_theme_constant_override("shadow_offset_y",1)
	climate_status.mouse_filter = Control.MOUSE_FILTER_IGNORE
	controls.add_child(climate_status)
	update_climate_status()
