extends Node3D
## Child of ChannelWater. Its origin follows the upper face, including parent scale.
var _damp: ShaderMaterial
var _mesh: Mesh

func bind_surface(water: MeshInstance3D, damp: ShaderMaterial) -> void:
	_damp = damp
	_mesh = water.mesh
	_mesh.changed.connect(_place_marker)
	_place_marker()
	_damp.set_shader_parameter("water_y", (water.transform * position).y)
	set_notify_transform(true)
	water.add_child(self)

func _place_marker() -> void:
	position.y = _mesh.get_aabb().end.y

func _enter_tree() -> void:
	_damp.set_shader_parameter("water_y", global_position.y)

func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSFORM_CHANGED and is_inside_tree():
		_damp.set_shader_parameter("water_y", global_position.y)
