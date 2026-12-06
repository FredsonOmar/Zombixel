extends Node3D
## Isolated visual comparison; no campaign state or gameplay changes.
const WATER := preload("res://assets/materials/canal_surface.tres")
const WATER_V5 := preload("res://cenas/prototipos/agua/canal_v5.gdshader")
const BED_SHADER := preload("res://cenas/prototipos/agua/canal_bed.gdshader")
var _v6_surfaces: Array[MeshInstance3D] = []
var _v6_origin := Vector3.ZERO
var _impact_pos := Vector2.ZERO
var _impact_age := -1.0
const BANK_SHADER := preload("res://cenas/prototipos/agua/canal_bank.gdshader")
var _reflection: SubViewport
var _mirror_camera: Camera3D
const FLOW_SIM := preload("res://cenas/prototipos/agua/local_water_sim.gd")
var _sim: RefCounted
var _old_water: ShaderMaterial

func _ready() -> void:
	var concrete := ShaderMaterial.new()
	concrete.shader = BANK_SHADER
	var ground := _material(Color("73774d"))
	WATER.set_shader_parameter("sun_direction", $Sun.global_basis.z.normalized())
	WATER.set_shader_parameter("sun_strength", $Sun.light_energy * 0.9)
	var old_water := ShaderMaterial.new()
	old_water.shader = WATER_V5
	_old_water = old_water
	old_water.set_shader_parameter("sun_direction", $Sun.global_basis.z.normalized())
	old_water.set_shader_parameter("sun_strength", $Sun.light_energy * 0.9)
	var right := Vector3(1.0, 0.0, -1.0).normalized()
	_build_channel(-right * 8.5, old_water, concrete, ground)
	_v6_origin = right * 8.5
	_build_channel(_v6_origin, WATER, concrete, ground)
	var center := Vector2(_v6_origin.x, _v6_origin.z)
	_sim = FLOW_SIM.new(Rect2(center-Vector2(4,8), Vector2(8,16)), center+Vector2(-0.55,-1.6), 0.42)
	WATER.set_shader_parameter("flow_field", _sim.texture)
	WATER.set_shader_parameter("flow_simulation_enabled", true)
	$Camera.look_at(Vector3.ZERO, Vector3.UP)
	var args := OS.get_cmdline_user_args()
	if "--bridge" in args:
		var bridge_scene := load("res://assets/3d/mapas/environment_3d/pedestrian_footbridge/passarela_metalica.glb") as PackedScene
		if bridge_scene == null:
			push_error("Could not load campaign footbridge")
			get_tree().quit(1)
			return
		for origin: Vector3 in [-right * 8.5, _v6_origin]:
			var bridge := bridge_scene.instantiate() as Node3D
			add_child(bridge)
			bridge.position = origin + Vector3(0.0, 0.0, 2.8)
			for instance: Node in bridge.find_children("*", "MeshInstance3D", true, false):
				(instance as MeshInstance3D).layers = 3
		args.erase("--bridge")
	if "--lowangle" in args:
		$Camera.projection = Camera3D.PROJECTION_PERSPECTIVE
		$Camera.position = _v6_origin + Vector3(2.2, 1.6, 8.9)
		$Camera.look_at(_v6_origin + Vector3(0, -0.18, -2.2), Vector3.UP)
		$Camera.fov = 52.0
		$Legend.hide()
		args.erase("--lowangle")
	if "--closeup" in args:
		$Camera.position = _v6_origin + Vector3(10, 16, 10)
		$Camera.look_at(_v6_origin, Vector3.UP)
		$Camera.size = 12.5
		$Legend.hide()
		args.erase("--closeup")
	if "--check-flow" in args:
		_sim.impact(center+Vector2(1.2,1.4))
		for i in range(30):
			_sim.advance(1.0/30.0)
		var first: Dictionary = _sim.diagnostics()
		for i in range(150):
			_sim.advance(1.0/30.0)
		var last: Dictionary = _sim.diagnostics()
		print("FLOW after 1s: ",first," after 6s: ",last)
		var ok: bool = first.peak > 0.001 and first.peak < 0.12 and first.foam > 0.0 and last.solid_peak == 0.0 and last.energy < first.energy
		print("FLOW CHECK ","PASS" if ok else "FAIL")
		get_tree().quit(0 if ok else 1)
		return
	_setup_reflection()
	if "--impact" in args:
		_trigger_impact(Vector2(_v6_origin.x, _v6_origin.z))
		args.erase("--impact")
	if args.size() >= 2 and args[0] == "--capture":
		for path: String in args.slice(1):
			await get_tree().create_timer(1.0).timeout
			await RenderingServer.frame_post_draw
			var result := get_viewport().get_texture().get_image().save_png(path)
			if path.ends_with("lowangle_hd.png"):
				var mirror_result := _reflection.get_texture().get_image().save_png(path.get_basename() + "_mirror.png")
				if mirror_result != OK:
					push_error("Mirror capture failed: %s" % mirror_result)
					get_tree().quit(mirror_result)
					return
			if result != OK:
				push_error("Water preview capture failed: %s" % result)
				get_tree().quit(result)
				return
		get_tree().quit(0)

func _setup_reflection() -> void:
	_reflection = SubViewport.new()
	_reflection.size = Vector2i(get_viewport().get_visible_rect().size * 0.75)
	_reflection.world_3d = get_world_3d()
	_reflection.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_reflection.use_hdr_2d = true
	add_child(_reflection)
	_mirror_camera = Camera3D.new()
	_mirror_camera.cull_mask = 2
	_reflection.add_child(_mirror_camera)
	_mirror_camera.current = true
	_sync_reflection()
	WATER.set_shader_parameter("planar_reflection", _reflection.get_texture())
	WATER.set_shader_parameter("planar_enabled", true)
	_old_water.set_shader_parameter("planar_reflection", _reflection.get_texture())
	_old_water.set_shader_parameter("planar_enabled", true)

func _sync_reflection() -> void:
	if not is_instance_valid(_mirror_camera):
		return
	var camera: Camera3D = $Camera
	var target_size := Vector2i(get_viewport().get_visible_rect().size * 0.75)
	if _reflection.size != target_size:
		_reflection.size = target_size
	var pos := camera.global_position
	pos.y = 2.0 * -0.3475 - pos.y
	var forward := -camera.global_basis.z
	forward.y = -forward.y
	var up := camera.global_basis.y
	up.y = -up.y
	_mirror_camera.global_position = pos
	_mirror_camera.look_at(pos + forward, up)
	_mirror_camera.projection = camera.projection
	_mirror_camera.size = camera.size
	_mirror_camera.fov = camera.fov
	_mirror_camera.near = camera.near
	_mirror_camera.far = camera.far

func _trigger_impact(at: Vector2) -> void:
	_impact_pos = at
	_impact_age = 0.0
	if _sim != null:
		_sim.impact(at)

func _process(delta: float) -> void:
	_sync_reflection()
	if _sim != null:
		_sim.advance(delta)
	if _impact_age < 0.0:
		return
	_impact_age += delta
	for surface in _v6_surfaces:
		surface.set_instance_shader_parameter("ripple_event", Vector4(_impact_pos.x, _impact_pos.y, _impact_age, 1.0))
	if _impact_age > 5.0:
		_impact_age = -1.0

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var camera: Camera3D = $Camera
		var ray_origin := camera.project_ray_origin(event.position)
		var ray_dir := camera.project_ray_normal(event.position)
		var hit: Variant = Plane(Vector3.UP, -0.3475).intersects_ray(ray_origin, ray_dir)
		if hit is Vector3 and abs(hit.x - _v6_origin.x) < 3.7 and abs(hit.z - _v6_origin.z) < 7.7:
			_trigger_impact(Vector2(hit.x, hit.z))

func _material(color: Color) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = 0.96
	return mat

func _box(pos: Vector3, size: Vector3, mat: Material) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	instance.mesh = mesh
	instance.material_override = mat
	instance.position = pos
	add_child(instance)
	return instance

func _build_channel(origin: Vector3, water: Material, concrete: Material, ground: Material) -> void:
	# Match the campaign's 8 m drainage channel dimensions and surface level.
	# Split into two meshes so the preview also exposes a possible seam.
	var bounds := Vector4(origin.x - 4.0, origin.z - 8.0, origin.x + 4.0, origin.z + 8.0)
	for z: float in [-4.0, 4.0]:
		var surface := _box(origin + Vector3(0.0, -0.3475, z), Vector3(8.0, 0.025, 8.0), water)
		var grid := PlaneMesh.new()
		grid.size = Vector2(8.0, 8.0)
		grid.subdivide_width = 95
		grid.subdivide_depth = 95
		surface.mesh = grid
		surface.extra_cull_margin = 0.15
		surface.set_instance_shader_parameter("bank_bounds", bounds)
		if water == WATER:
			_v6_surfaces.append(surface)
		surface.set_instance_shader_parameter("obstacle", Vector4(origin.x - 0.55, origin.z - 1.6, 0.42, 1.0))
	# Identical pier/obstacles and above-water structures in both samples.
	var pier := _box(origin + Vector3(-0.55, 0.05, -1.6), Vector3(0.7, 1.4, 0.7), concrete)
	pier.layers = 3
	var post_mat := _material(Color("66503a"))
	for z: float in [-4.0, 0.0, 4.0]:
		var post := _box(origin + Vector3(-4.65, 0.65, z), Vector3(0.14, 1.3, 0.14), post_mat)
		post.layers = 3
	var rail := _box(origin + Vector3(-4.65, 0.98, 0.0), Vector3(0.12, 0.12, 9.0), post_mat)
	rail.layers = 3
	var sediment := ShaderMaterial.new()
	sediment.shader = BED_SHADER
	_box(origin + Vector3(0.0, -0.71, 0.0), Vector3(8.0, 0.12, 16.0), sediment)
	# Identical submerged gravel and shallows in both specimens.
	var rng := RandomNumberGenerator.new()
	rng.seed = 2203
	for i in range(85):
		var x := rng.randf_range(-3.5, 3.5)
		var z := rng.randf_range(-7.6, 7.6)
		var s := rng.randf_range(0.12, 0.52)
		var stone := _material(Color("656358").lerp(Color("a49b7d"), rng.randf()))
		var pebble := _box(origin + Vector3(x, -0.62, z), Vector3(s, rng.randf_range(0.07, 0.22), s * rng.randf_range(0.6, 1.5)), stone)
		var rounded := SphereMesh.new()
		rounded.radius = s * 0.5
		rounded.height = s
		rounded.radial_segments = 7
		rounded.rings = 3
		pebble.mesh = rounded
		pebble.scale = Vector3(1.0, 0.4, 0.85)
		pebble.rotation.y = rng.randf_range(0.0, TAU)
	for side: float in [-1.0, 1.0]:
		_box(origin + Vector3(side * 3.45, -0.56, 0.0), Vector3(0.64, 0.12, 16.0), sediment)
	for side: float in [-1.0, 1.0]:
		var bank := _box(origin + Vector3(side * 3.88, -0.34, 0.0), Vector3(0.24, 0.66, 16.0), concrete)
		bank.layers = 3
		_box(origin + Vector3(side * 4.9, -0.12, 0.0), Vector3(1.8, 0.24, 16.0), ground)
