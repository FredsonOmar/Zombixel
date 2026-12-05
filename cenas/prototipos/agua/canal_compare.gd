extends Node3D
## Isolated visual comparison; no campaign state or gameplay changes.
const WATER := preload("res://assets/materials/canal_surface.tres")
const WATER_V2 := preload("res://cenas/prototipos/agua/canal_v2.gdshader")

func _ready() -> void:
	var concrete := _material(Color("b6b0a0"))
	var ground := _material(Color("73774d"))
	WATER.set_shader_parameter("sun_direction", $Sun.global_basis.z.normalized())
	WATER.set_shader_parameter("sun_strength", $Sun.light_energy * 0.9)
	var old_water := ShaderMaterial.new()
	old_water.shader = WATER_V2
	var right := Vector3(1.0, 0.0, -1.0).normalized()
	_build_channel(-right * 8.5, old_water, concrete, ground)
	_build_channel(right * 8.5, WATER, concrete, ground)
	$Camera.look_at(Vector3.ZERO, Vector3.UP)
	var args := OS.get_cmdline_user_args()
	if args.size() >= 2 and args[0] == "--capture":
		for path: String in args.slice(1):
			await get_tree().create_timer(1.0).timeout
			await RenderingServer.frame_post_draw
			var result := get_viewport().get_texture().get_image().save_png(path)
			if result != OK:
				push_error("Water preview capture failed: %s" % result)
				get_tree().quit(result)
				return
		get_tree().quit(0)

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
		var surface := _box(origin + Vector3(0.0, -0.36, z), Vector3(8.0, 0.025, 8.0), water)
		surface.set_instance_shader_parameter("bank_bounds", bounds)
	_box(origin + Vector3(0.0, -0.71, 0.0), Vector3(8.0, 0.12, 16.0), ground)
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
		_box(origin + Vector3(side * 3.45, -0.56, 0.0), Vector3(0.64, 0.12, 16.0), ground)
	for side: float in [-1.0, 1.0]:
		_box(origin + Vector3(side * 3.88, -0.34, 0.0), Vector3(0.24, 0.66, 16.0), concrete)
		_box(origin + Vector3(side * 4.9, -0.12, 0.0), Vector3(1.8, 0.24, 16.0), ground)
