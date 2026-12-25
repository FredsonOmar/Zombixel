extends RefCounted
## Bind one certified modal state in composite-local coordinates.
## No texture uploads or additional transparent geometry.
const State = preload("res://assets/3d/mapas/colecao_vila_ripple_resonance_state.gd")

static func clear(material: ShaderMaterial) -> void:
	if is_instance_valid(material):
		material.set_shader_parameter("resonance_active",false)
		material.set_shader_parameter("resonance_amplitudes",Vector3.ZERO)

static func update(material: ShaderMaterial,state: State,origin: Vector2) -> bool:
	if not is_instance_valid(material):
		return false
	if state==null or state.basin.is_empty() or not origin.is_finite():
		clear(material)
		return false
	var b := state.basin
	var at := Vector2(b.origin)-origin
	var axis: Vector2 = b.axis
	var amplitudes := state.amplitudes()
	if not amplitudes.is_finite():
		clear(material)
		return false
	material.set_shader_parameter("resonance_frame",Vector4(at.x,at.y,axis.x,axis.y))
	material.set_shader_parameter("resonance_size",Vector2(b.width,b.span))
	material.set_shader_parameter("resonance_amplitudes",amplitudes)
	material.set_shader_parameter("resonance_active",true)
	return true
