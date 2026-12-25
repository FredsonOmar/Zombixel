extends RefCounted
const State = preload("res://assets/3d/mapas/colecao_vila_ripple_resonance_2d.gd")
static func clear(material: ShaderMaterial) -> void:
	if is_instance_valid(material):
		material.set_shader_parameter("resonance_2d_active",false)

static func update(material: ShaderMaterial,state: State,origin: Vector2) -> bool:
	if not is_instance_valid(material):
		return false
	if state==null or state.basin.is_empty() or not origin.is_finite():
		clear(material)
		return false
	var basin := state.basin
	var at := Vector2(basin.origin)-origin
	var axis: Vector2 = basin.axis
	var modes := PackedVector4Array()
	for i in range(state.states.size()):
		var k: Vector4 = basin.modes[i]
		modes.append(Vector4(k.x,k.y,state.states[i].x,0.0))
	material.set_shader_parameter("resonance_2d_frame",Vector4(at.x,at.y,axis.x,axis.y))
	material.set_shader_parameter("resonance_2d_size",basin.size)
	material.set_shader_parameter("resonance_2d_modes",modes)
	material.set_shader_parameter("resonance_2d_active",true)
	return true
