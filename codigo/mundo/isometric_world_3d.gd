extends Node3D

const ACTOR := preload("res://codigo/jogador/isometric_actor_3d.gd")
const IsometricCamera = preload("res://codigo/apresentacao/camera_isometrica.gd")
const REQUIRED := 3
const START := Vector3(-1.0, 0.0, 3.0)
const BASE := Vector3(-8.0, 0.0, 5.0)

var player: CharacterBody3D
var enemies: Array[CharacterBody3D] = []
var pickups: Array[Node3D] = []
var finished := false
var _interact_requested := false
var _restart_requested := false
var won := false
var actors: Node3D
var camera: Camera3D
var health_label: Label
var objective_label: Label
var hint_label: Label
var ending_panel: PanelContainer
var notice_time := 0.0
var attack_cooldown := 0.0
var scene_lighting: RefCounted

func _ready() -> void:
	_build_environment()
	_build_arena()
	actors = Node3D.new()
	actors.name = "Actors"
	add_child(actors)
	_spawn_player()
	_spawn_loot("Enlatado", Vector3(2.6, 0.0, 1.0), "#d0a354")
	_spawn_loot("Água", Vector3(-5.0, 0.0, -1.1), "#7299a0")
	_spawn_loot("Medicamento", Vector3(5.8, 0.0, -1.9), "#c8c3a0")
	_spawn_loot("Enlatado", Vector3(0.6, 0.0, -4.0), "#c1824e")
	_spawn_enemy(Vector3(3.9, 0.0, 3.0), 1.05)
	_spawn_enemy(Vector3(-6.2, 0.0, 0.5), 0.98)
	_spawn_enemy(Vector3(5.9, 0.0, -4.1), 1.1)
	_build_camera()
	_build_hud()
	_update_hud()

func _build_environment() -> void:
	scene_lighting = load("res://codigo/apresentacao/iluminacao/rig_iluminacao_3d.gd").new()
	scene_lighting.setup(self)

func _material(color: Color, roughness := 0.9, metallic := 0.0) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = roughness
	material.metallic = metallic
	return material

func _textured_material(path: String, tint: Color, roughness := 0.95) -> StandardMaterial3D:
	var material := _material(tint, roughness)
	material.albedo_texture = load(path)
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	return material

func _add_mesh(parent: Node3D, name: String, mesh: Mesh, at: Vector3, material: Material, scale_value := Vector3.ONE) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	instance.name = name
	instance.mesh = mesh
	instance.position = at
	instance.scale = scale_value
	instance.material_override = material
	parent.add_child(instance)
	return instance

func _add_box(parent: Node3D, name: String, at: Vector3, size: Vector3, material: Material, collision := false) -> Node3D:
	var holder: Node3D = parent
	if collision:
		var body := StaticBody3D.new()
		body.name = name + "Body"
		body.position = at
		body.collision_layer = 1
		body.collision_mask = 0
		var shape_node := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = size
		shape_node.shape = shape
		body.add_child(shape_node)
		parent.add_child(body)
		holder = body
		at = Vector3.ZERO
	var mesh := BoxMesh.new()
	mesh.size = size
	return _add_mesh(holder, name, mesh, at, material)

func _build_arena() -> void:
	var asphalt := _textured_material("res://assets/3d/mapas/environment_3d/asphalt_weathered.png", Color("#898a83"))
	var concrete := _textured_material("res://assets/3d/mapas/environment_3d/concrete_weathered.png", Color("#aaa596"))
	var brick := _textured_material("res://assets/3d/mapas/environment_3d/brick_weathered.png", Color.WHITE)
	var dark_concrete := _material(Color("#4d4b43"), 0.98)
	var trim := _material(Color("#756f61"), 0.88)
	var glass := _material(Color("#26343a"), 0.2, 0.22)
	var rust := _material(Color("#815140"), 0.82, 0.08)
	var metal := _material(Color("#555b55"), 0.48, 0.62)
	var vegetation := _material(Color("#394a39"), 1.0)
	var ground := PlaneMesh.new()
	ground.size = Vector2(34.0, 30.0)
	var floor_body := StaticBody3D.new()
	floor_body.name = "GroundCollision"
	floor_body.collision_layer = 1
	var floor_shape := CollisionShape3D.new()
	var floor_box := BoxShape3D.new()
	floor_box.size = Vector3(34.0, 0.25, 30.0)
	floor_shape.shape = floor_box
	floor_shape.position.y = -0.12
	floor_body.add_child(floor_shape)
	add_child(floor_body)
	# Align the rendered surface with the top of the unchanged physics floor.
	var asphalt_y := floor_shape.position.y + floor_box.size.y * 0.5
	_add_mesh(self, "WeatheredAsphalt", ground, Vector3(0.0, asphalt_y, 1.0), asphalt)
	_add_box(self, "RaisedSidewalk", Vector3(0, 0.06, -7.0), Vector3(30.0, 0.32, 3.2), concrete, true)
	_add_box(self, "Curb", Vector3(0, 0.17, -5.3), Vector3(30.0, 0.34, 0.22), _material(Color("#756f61"),0.88))
	_add_box(self, "Gutter", Vector3(0, 0.012, -5.05), Vector3(30.0, 0.025, 0.24), dark_concrete)
	_add_box(self, "AbandonedStore", Vector3(0.0, 3.5, -10.0), Vector3(30.0, 7.0, 1.4), brick, true)
	_add_box(self, "PlasterBand", Vector3(0.0, 6.25, -9.24), Vector3(29.7, 1.5, 0.12), concrete)
	_add_box(self, "Foundation", Vector3(0.0, 0.46, -9.18), Vector3(29.8, 0.52, 0.34), dark_concrete)
	_add_box(self, "Lintel", Vector3(0.0, 4.35, -9.17), Vector3(29.5, 0.24, 0.3), _material(Color("#756f61"),0.88))
	for x in [-11.0, -7.4, -3.8, -0.2, 3.4, 7.0, 10.6]:
		_add_box(self, "StorefrontGlass", Vector3(x, 2.35, -9.19), Vector3(3.15, 3.3, 0.08), glass)
		_add_box(self, "StorefrontFrame", Vector3(x-1.62, 2.35, -9.08), Vector3(0.13, 3.58, 0.18), rust)
		_add_box(self, "StorefrontFrame", Vector3(x+1.62, 2.35, -9.08), Vector3(0.13, 3.58, 0.18), rust)
		_add_box(self, "WindowMullion", Vector3(x, 2.35, -9.04), Vector3(0.09, 3.36, 0.16), metal)
		_add_box(self, "WindowRail", Vector3(x, 2.35, -9.03), Vector3(3.22, 0.1, 0.16), metal)
	for x in [-12.1, -4.0, 8.6, 12.2]:
		_add_box(self, "PlywoodBoard", Vector3(x, 1.85, -8.98), Vector3(0.82, 1.42, 0.12), _material(Color("#625747"),0.99))
		for y in [1.25, 1.8, 2.35]:
			_add_box(self, "BoardSeam", Vector3(x, y, -8.89), Vector3(0.86, 0.035, 0.025), _material(Color("#756f61"),0.88))
	for x in [-10.5, -2.0, 6.6, 11.3]:
		_add_box(self, "ACUnit", Vector3(x, 5.0, -9.16), Vector3(1.0, 0.62, 0.44), metal)
		_add_box(self, "ACGrille", Vector3(x, 5.0, -8.91), Vector3(0.54, 0.36, 0.035), dark_concrete)
	_add_box(self, "BentAwning", Vector3(6.8, 4.15, -8.2), Vector3(7.6, 0.16, 1.9), rust)
	_add_box(self, "AwningSupport", Vector3(3.2, 3.1, -8.8), Vector3(0.11, 2.3, 0.12), metal)
	_add_box(self, "AwningSupport", Vector3(10.2, 3.1, -8.8), Vector3(0.11, 2.3, 0.12), metal)
	_add_box(self, "LeftBuildingReturn", Vector3(-16.2, 3.0, 0.0), Vector3(1.0, 6.0, 22.0), concrete, true)
	_add_box(self, "RightBuildingReturn", Vector3(16.2, 3.0, 0.0), Vector3(1.0, 6.0, 22.0), concrete, true)
	var paint := _material(Color("#b5a783"), 0.93)
	for z in [4.6, 5.1, 5.6]:
		_add_box(self, "FadedRoadMark", Vector3(0.0, 0.008, z), Vector3(2.2, 0.015, 0.07), paint)
	_add_box(self, "DrainGrate", Vector3(8.0, 0.03, -5.0), Vector3(1.1, 0.035, 0.44), metal)
	for x in range(6):
		_add_box(self, "DrainSlot", Vector3(7.57 + x*0.17, 0.052, -5.0), Vector3(0.045, 0.012, 0.35), dark_concrete)
	_build_car(Vector3(-9.0, 0.0, 1.8), Color("#43575b"), _material(Color("#815140"),0.82,0.08))
	_build_car(Vector3(8.4, 0.0, 6.5), Color("#6c4439"), _material(Color("#815140"),0.82,0.08))
	_build_car(Vector3(11.3, 0.0, -2.0), Color("#50595c"), _material(Color("#815140"),0.82,0.08))
	_build_tree(Vector3(-12.4, 0.0, -4.3), vegetation, _material(Color("#574739"),0.95))
	_build_tree(Vector3(13.0, 0.0, -4.0), vegetation, _material(Color("#574739"),0.95))
	var debris_materials := [_material(Color("#815140"),0.82,0.08), dark_concrete]
	var debris_data := [[-6.0,0.12,-5.5,0.62,0.23,0.4],[4.6,0.12,-5.7,0.45,0.18,0.55],[-13.5,0.12,4.1,0.7,0.24,0.6],[12.7,0.12,2.5,0.55,0.16,0.4],[-1.5,0.08,-4.7,0.3,0.12,0.25]]
	for i in range(debris_data.size()):
		var entry: Array = debris_data[i]
		var debris := _add_box(self, "BrokenMasonry", Vector3(entry[0], entry[1], entry[2]), Vector3(entry[3], entry[4], entry[5]), debris_materials[i%2])
		debris.rotation.y = deg_to_rad(float(int(entry[0]) * 7))
	_add_box(self, "SafehouseDoor", BASE + Vector3(0.0, 1.0, 0.0), Vector3(1.6, 2.0, 0.16), _material(Color("#4b6552"), 0.83))
	_add_box(self, "SafehouseLintel", BASE + Vector3(0.0, 2.18, 0.05), Vector3(2.2, 0.18, 0.32), paint)
	_add_box(self, "SafehouseLamp", BASE + Vector3(0.0, 2.7, 0.1), Vector3(0.45, 0.16, 0.16), _material(Color("#f1d79e"), 0.4))
	for x in [-1,1]:
		_add_box(self, "SafehouseBeacon", BASE + Vector3(float(x)*1.15, 0.8, 0.05), Vector3(0.08, 1.5, 0.12), _material(Color("#815140"),0.82,0.08))
	_add_box(self, "NorthBoundary", Vector3(0, 1, -14.5), Vector3(32, 2, 0.5), dark_concrete, true)
	_add_box(self, "SouthBoundary", Vector3(0, 1, 14.5), Vector3(32, 2, 0.5), dark_concrete, true)
	# Close the actual ground perimeter; the decorative walls leave corner gaps.
	for edge in [[Vector3(-17.25, 1, 1), Vector3(0.5, 2, 31)], [Vector3(17.25, 1, 1), Vector3(0.5, 2, 31)], [Vector3(0, 1, -14.25), Vector3(34, 2, 0.5)], [Vector3(0, 1, 16.25), Vector3(34, 2, 0.5)]]:
		var boundary := StaticBody3D.new()
		boundary.name = "GroundPerimeter"
		boundary.position = edge[0]
		boundary.collision_layer = 1
		boundary.collision_mask = 0
		var collider := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = edge[1]
		collider.shape = shape
		boundary.add_child(collider)
		add_child(boundary)

func _build_car(at: Vector3, paint_color: Color, rust: Material) -> void:
	var group := Node3D.new()
	group.name = "AbandonedSedan"
	group.position = at
	add_child(group)
	var body_mat := _material(paint_color, 0.62, 0.2)
	var window_mat := _material(Color("#253137"), 0.18, 0.25)
	var tire_mat := _material(Color("#20211f"), 0.98)
	var rim_mat := _material(Color("#66675e"), 0.36, 0.62)
	_add_box(group, "LowerBody", Vector3(0,0.62,0), Vector3(3.7,0.8,1.8), body_mat, true)
	_add_box(group, "Cabin", Vector3(0,1.22,-0.05), Vector3(2.1,0.72,1.48), body_mat)
	_add_box(group, "Windshield", Vector3(0,1.25,0.72), Vector3(1.8,0.52,0.045), window_mat)
	_add_box(group, "RearGlass", Vector3(0,1.25,-0.80), Vector3(1.65,0.46,0.045), window_mat)
	for x in [-0.72,0.72]:
		_add_box(group, "SideWindow", Vector3(x,1.28,-0.03), Vector3(0.04,0.45,1.32), window_mat)
	for x in [-1.82,1.82]:
		var wheel := MeshInstance3D.new()
		wheel.name = "ExposedTire"
		var wheel_mesh := CylinderMesh.new()
		wheel_mesh.top_radius = 0.38
		wheel_mesh.bottom_radius = 0.38
		wheel_mesh.height = 0.2
		wheel.mesh = wheel_mesh
		wheel.material_override = tire_mat
		wheel.position = Vector3(x,0.38,0.56)
		wheel.rotation.z = PI/2
		group.add_child(wheel)
		var wheel2 := wheel.duplicate() as MeshInstance3D
		wheel2.position.z = -0.56
		group.add_child(wheel2)
		var hub := MeshInstance3D.new()
		var hub_mesh := CylinderMesh.new()
		hub_mesh.top_radius = 0.15
		hub_mesh.bottom_radius = 0.15
		hub_mesh.height = 0.23
		hub.mesh = hub_mesh
		hub.material_override = rim_mat
		hub.position = Vector3(x,0.38,0.56)
		hub.rotation.z = PI/2
		group.add_child(hub)
	_add_box(group, "RustPatch", Vector3(-1.1,0.85,0.91), Vector3(0.65,0.2,0.025), rust)
	_add_box(group, "Headlamp", Vector3(0.0,0.7,0.93), Vector3(0.72,0.16,0.035), _material(Color("#b1a27d"),0.4))

func _build_tree(at: Vector3, leaves: Material, bark: Material) -> void:
	var trunk := MeshInstance3D.new()
	var trunk_mesh := CylinderMesh.new()
	trunk_mesh.top_radius = 0.14
	trunk_mesh.bottom_radius = 0.24
	trunk_mesh.height = 2.8
	trunk.mesh = trunk_mesh
	trunk.material_override = bark
	trunk.position = at + Vector3(0,1.4,0)
	add_child(trunk)
	for cloud in [[-0.55,3.1,0.0,1.0],[0.45,3.25,0.15,1.05],[0.0,4.0,-0.05,0.9],[-0.2,2.8,-0.5,0.8]]:
		var crown := MeshInstance3D.new()
		var mesh := SphereMesh.new()
		mesh.radius = float(cloud[3])
		mesh.height = float(cloud[3])*1.7
		crown.mesh = mesh
		crown.material_override = leaves
		crown.position = at + Vector3(cloud[0],cloud[1],cloud[2])
		crown.scale = Vector3(1.1,0.8,0.9)
		add_child(crown)

func _build_camera() -> void:
	camera = IsometricCamera.build(self)
	_follow_camera(0.0)

var _camera_follow_id := 0
var _camera_follow_position := Vector3.INF
var _camera_follow_transform := Transform3D.IDENTITY
# The isometric rig keeps a fixed orientation while tracking translation.
var _camera_follow_basis := Basis.looking_at(Vector3(-10, -16, -10), Vector3.UP)

func _follow_camera(_delta: float) -> void:
	if not is_instance_valid(camera) or not is_instance_valid(player):
		return
	var at: Vector3 = player.global_position
	var id := camera.get_instance_id()
	if id == _camera_follow_id and at == _camera_follow_position and camera.global_transform == _camera_follow_transform:
		return
	# Apply position and orientation together instead of translating then look_at.
	var target := at + Vector3(0, 0, -0.2)
	camera.global_transform = Transform3D(_camera_follow_basis, target + Vector3(10, 16, 10))
	_camera_follow_id = id
	_camera_follow_position = at
	_camera_follow_transform = camera.global_transform

func _spawn_player() -> void:
	player = ACTOR.new()
	player.name = "Survivor"
	player.is_player = true
	player.actor_kind = "survivor"
	player.health = 100
	player.position = START
	actors.add_child(player)

func _spawn_enemy(at: Vector3, speed: float) -> void:
	var enemy: CharacterBody3D = ACTOR.new()
	enemy.name = "Infected"
	enemy.is_player = false
	enemy.actor_kind = "infected"
	enemy.health = 50
	enemy.walk_speed = speed
	enemy.position = at
	enemies.append(enemy)
	actors.add_child(enemy)

func _spawn_loot(label: String, at: Vector3, tint: String) -> void:
	var item := Node3D.new()
	item.name = "Loot_" + label
	item.position = at
	item.set_meta("label", label)
	item.set_meta("collected", false)
	var material := _material(Color(tint), 0.38, 0.18)
	if label == "Água":
		var bottle := CylinderMesh.new()
		bottle.top_radius = 0.12
		bottle.bottom_radius = 0.17
		bottle.height = 0.48
		_add_mesh(item, "Bottle", bottle, Vector3(0,0.28,0), material)
	else:
		var can := CylinderMesh.new()
		can.top_radius = 0.16
		can.bottom_radius = 0.16
		can.height = 0.3
		var body := _add_mesh(item, "Supply", can, Vector3(0,0.18,0), material)
		body.rotation.z = deg_to_rad(-12)
	var base_ring := TorusMesh.new()
	base_ring.inner_radius = 0.2
	base_ring.outer_radius = 0.28
	_add_mesh(item, "LootMarker", base_ring, Vector3(0,0.025,0), _material(Color("#d1bf7c"),0.6))
	pickups.append(item)
	actors.add_child(item)

func _build_hud() -> void:
	var layer := CanvasLayer.new()
	layer.name = "HUD"
	add_child(layer)
	var title_panel := ColorRect.new()
	title_panel.position = Vector2(14, 8)
	title_panel.size = Vector2(300, 29)
	title_panel.color = Color(0.07,0.08,0.07,0.88)
	layer.add_child(title_panel)
	var title := Label.new()
	title.text = "SANTA LUZ  /  EXPEDIÇÃO 01"
	title.position = Vector2(20, 10)
	title.add_theme_font_size_override("font_size", 16)
	title.add_theme_color_override("font_color", Color("#e6dcc2"))
	layer.add_child(title)
	var objective_panel := ColorRect.new()
	objective_panel.position = Vector2(356, 8)
	objective_panel.size = Vector2(270, 31)
	objective_panel.color = Color(0.07,0.08,0.07,0.88)
	layer.add_child(objective_panel)
	objective_label = Label.new()
	objective_label.position = Vector2(362, 11)
	objective_label.size = Vector2(258, 25)
	objective_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	objective_label.add_theme_font_size_override("font_size", 14)
	objective_label.add_theme_color_override("font_color", Color("#e5d2a7"))
	layer.add_child(objective_label)
	var left_panel := ColorRect.new()
	left_panel.position = Vector2(16, 40)
	left_panel.size = Vector2(266, 56)
	left_panel.color = Color(0.08,0.095,0.085,0.92)
	layer.add_child(left_panel)
	health_label = Label.new()
	health_label.position = Vector2(27, 47)
	health_label.add_theme_font_size_override("font_size", 15)
	health_label.add_theme_color_override("font_color", Color("#ded7c4"))
	layer.add_child(health_label)
	var bottom_panel := ColorRect.new()
	bottom_panel.position = Vector2(13, 308)
	bottom_panel.size = Vector2(614, 39)
	bottom_panel.color = Color(0.07,0.08,0.07,0.88)
	layer.add_child(bottom_panel)
	hint_label = Label.new()
	hint_label.position = Vector2(20, 313)
	hint_label.size = Vector2(600, 30)
	hint_label.add_theme_font_size_override("font_size", 13)
	hint_label.add_theme_color_override("font_color", Color("#e1ddcf"))
	layer.add_child(hint_label)
	ending_panel = PanelContainer.new()
	ending_panel.position = Vector2(150, 132)
	ending_panel.size = Vector2(340, 86)
	ending_panel.visible = false
	layer.add_child(ending_panel)
	var ending_text := Label.new()
	ending_text.name = "EndingText"
	ending_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ending_text.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	ending_text.add_theme_font_size_override("font_size", 22)
	ending_text.add_theme_color_override("font_color", Color("#eee4cd"))
	ending_panel.add_child(ending_text)

func _physics_process(delta: float) -> void:
	# Latch one discrete input until the next physics step.
	var interact_requested := _interact_requested
	var restart_requested := _restart_requested
	_interact_requested = false
	_restart_requested = false
	attack_cooldown = maxf(0.0, attack_cooldown-delta)
	notice_time = maxf(0.0, notice_time-delta)
	if finished:
		if restart_requested:
			get_tree().reload_current_scene()
		return
	if player.health <= 0:
		_finish(false)
		return
	if interact_requested:
		interact_nearest()
	_update_hud()
	_follow_camera(delta)

func _loot_available(item: Node3D) -> bool:
	return is_instance_valid(item) and not item.is_queued_for_deletion() and item.is_inside_tree() and item.is_visible_in_tree() and not bool(item.get_meta("collected", false))

func _new_loot_ray(origin: Vector3, target: Vector3) -> PhysicsRayQueryParameters3D:
	var ray := PhysicsRayQueryParameters3D.create(origin, target, 1)
	ray.hit_from_inside = true
	return ray

func nearest_loot() -> Node3D:
	if not is_instance_valid(player):
		return null
	var origin: Vector3 = player.global_position
	var candidates: Array = []
	for index in range(pickups.size()):
		var item = pickups[index]
		if not is_instance_valid(item) or not item.is_inside_tree():
			continue
		var at: Vector3 = item.global_position
		var distance_squared := Vector2(origin.x - at.x, origin.z - at.z).length_squared()
		if distance_squared < 1.25 * 1.25:
			candidates.append([distance_squared, index, item])
	# Nearest first; preserve original pickup order for equal distances.
	if candidates.size() > 1:
		candidates.sort_custom(func(a, b): return a[1] < b[1] if a[0] == b[0] else a[0] < b[0])
	var height := Vector3(0, 0.4, 0)
	var ray: PhysicsRayQueryParameters3D
	var space: PhysicsDirectSpaceState3D
	for candidate in candidates:
		var item: Node3D = candidate[2]
		if not _loot_available(item):
			continue
		# Allocate lazily, then change only the destination for each fresh raycast.
		if ray == null:
			ray = _new_loot_ray(origin + height, item.global_position + height)
			space = get_world_3d().direct_space_state
		else:
			ray.to = item.global_position + height
		if space.intersect_ray(ray).is_empty():
			return item
	return null

func interact_nearest() -> void:
	if finished:
		return
	if Vector2(player.global_position.x-BASE.x, player.global_position.z-BASE.z).length() < 1.5:
		if player.supplies >= REQUIRED:
			_finish(true)
		else:
			_show_notice("Faltam %d suprimentos para o abrigo." % (REQUIRED-player.supplies))
		return
	var item := nearest_loot()
	if item != null:
		item.set_meta("collected", true)
		player.supplies += 1
		item.visible = false
		pickups.erase(item)
		_show_notice("Recolhido: " + str(item.get_meta("label")))

func player_attack(attacker: CharacterBody3D, direction: Vector2) -> void:
	if finished or attacker != player or not player.active or attack_cooldown > 0.0:
		return
	attack_cooldown = 0.08
	var right := Vector3(0.7071,0.0,-0.7071)
	var down := Vector3(0.7071,0.0,0.7071)
	var world_direction := (right*direction.x+down*direction.y).normalized()
	for enemy in _sweep_targets(attacker.global_position, world_direction, 0.0, true, true):
		enemy.take_damage(25)
		if enemy.health <= 0:
			enemies.erase(enemy)
			enemy.queue_free()
			_show_notice("Infectado eliminado")

# Select living, reachable sweep targets in original actor order. Scenery-only
# rays can share parameters; the later damage loop may remove actors safely.
func _sweep_targets(origin: Vector3, direction: Vector3, minimum_dot: float, include_boundary: bool, prune_invalid := false) -> Array[CharacterBody3D]:
	var targets: Array[CharacterBody3D] = []
	var height := Vector3(0, 0.45, 0)
	var query: PhysicsRayQueryParameters3D
	var space: PhysicsDirectSpaceState3D
	# Only the pruning caller needs a snapshot; target damage happens later.
	var candidates: Array[CharacterBody3D] = enemies.duplicate() if prune_invalid else enemies
	for enemy in candidates:
		if not is_instance_valid(enemy):
			if prune_invalid:
				enemies.erase(enemy)
			continue
		# The validity check above already covered freed actors.
		if enemy.is_queued_for_deletion() or enemy.get_parent() != actors or not enemy.active or enemy.health <= 0:
			continue
		var at: Vector3 = enemy.global_position
		var flat := at - origin
		flat.y = 0.0
		if flat.length_squared() > 1.45 * 1.45:
			continue
		var alignment := direction.dot(flat.normalized())
		if alignment < minimum_dot or (not include_boundary and alignment == minimum_dot):
			continue
		if query == null:
			query = PhysicsRayQueryParameters3D.create(origin + height, at + height, 1)
			query.hit_from_inside = true
			space = get_world_3d().direct_space_state
		else:
			query.to = at + height
		if space.intersect_ray(query).is_empty():
			targets.append(enemy)
	return targets

func _clear_combat_line(origin: Vector3, destination: Vector3) -> bool:
	var height := Vector3(0, 0.45, 0)
	var ray := PhysicsRayQueryParameters3D.create(origin + height, destination + height, 1)
	ray.hit_from_inside = true
	return get_world_3d().direct_space_state.intersect_ray(ray).is_empty()

# Iteration over enemies already establishes membership; callbacks do not.
func _live_enemy_actor(enemy) -> bool:
	return is_instance_valid(enemy) and not enemy.is_queued_for_deletion() and enemy.get_parent() == actors and enemy.active and enemy.health > 0

func _enemy_can_impact(enemy: CharacterBody3D) -> bool:
	return _live_enemy_actor(enemy) and enemy in enemies

func enemy_attack(enemy: CharacterBody3D) -> void:
	if finished or not is_instance_valid(player) or not player.active:
		return
	if not _enemy_can_impact(enemy):
		return
	if enemy.global_position.distance_to(player.global_position) > 1.15 or not _clear_combat_line(enemy.global_position, player.global_position):
		return
	player.take_damage(10)
	if player.health <= 0:
		_finish(false)
	else:
		_update_hud()

func _show_notice(message: String) -> void:
	hint_label.text = message
	notice_time = 2.2

func _update_hud() -> void:
	if not is_instance_valid(player) or health_label == null:
		return
	health_label.text = "SAÚDE  %03d        SUPRIMENTOS  %d/%d" % [player.health, player.supplies, REQUIRED]
	objective_label.text = "RECOLHA SUPRIMENTOS  %d/%d" % [player.supplies, REQUIRED]
	if notice_time <= 0.0:
		var near := nearest_loot()
		if Vector2(player.global_position.x-BASE.x, player.global_position.z-BASE.z).length() < 1.5:
			hint_label.text = "[F] Entrar no abrigo"
		elif near != null:
			hint_label.text = "[F] Recolher " + str(near.get_meta("label"))
		else:
			hint_label.text = "WASD mover   •   ESPAÇO atacar   •   F interagir   •   R reiniciar"

func _finish(success: bool) -> void:
	# The first terminal event is authoritative, as in the urban prototype.
	if finished:
		return
	finished = true
	_interact_requested = false
	_restart_requested = false
	won = success and player.health > 0
	player.active = false
	player.attack_pending = false
	player.attack_time = 0.0
	player.velocity = Vector3.ZERO
	for enemy in enemies:
		enemy.active = false
		enemy.attack_pending = false
		enemy.attack_time = 0.0
		enemy.velocity = Vector3.ZERO
	_update_hud()
	hint_label.text = "[R] Reiniciar expedição"
	ending_panel.visible = true
	var text := ending_panel.get_node("EndingText") as Label
	text.text = "VOCÊ CHEGOU AO ABRIGO" if won else "A EXPEDIÇÃO TERMINOU"

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("interact") and not finished:
		_interact_requested = true
	elif event.is_action_pressed("restart") and finished:
		_restart_requested = true
	if event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
		get_tree().quit()
