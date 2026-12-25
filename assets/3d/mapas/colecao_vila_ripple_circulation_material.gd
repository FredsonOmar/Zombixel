extends RefCounted
## Cosmetic micro-normal field sourced from signed wet-loop circulation.
## No extra mesh, texture, gameplay energy or terrain queries.
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const MAX_LOOPS := 4
const MIN_CURL := .0005
const MAX_CURL := .05

static func prepare(model: Model,origin: Vector2) -> Dictionary:
	var out := PackedVector4Array()
	out.resize(MAX_LOOPS)
	out.fill(Vector4.ZERO)
	if model==null or not origin.is_finite():
		return {"count":0,"loops":out,"phase":0.0}
	var ranked: Array[Dictionary] = []
	for i in range(model.circulation.loops.size()):
		var loop := model.circulation.loops[i]
		var curl := model.Circulation.circulation(loop,model.edges)/float(loop.area)
		if is_finite(curl) and absf(curl)>=MIN_CURL:
			ranked.append({"index":i,"curl":curl})
	ranked.sort_custom(func(a,b):return absf(a.curl)>absf(b.curl) if absf(a.curl)!=absf(b.curl) else a.index<b.index)
	var count := mini(MAX_LOOPS,ranked.size())
	var radius := minf(model.spacing.x,model.spacing.y)*.48
	for i in range(count):
		var item := ranked[i]
		var center := Vector2(model.circulation.loops[item.index].center)-origin
		var strength := signf(item.curl)*smoothstep(MIN_CURL,MAX_CURL,absf(item.curl))
		out[i] = Vector4(center.x,center.y,radius,strength)
	return {"count":count,"loops":out,"phase":fmod(float(model.steps)*Model.STEP*4.0,TAU)}

static func clear(material: ShaderMaterial) -> void:
	if is_instance_valid(material):
		material.set_shader_parameter("circulation_count",0)

static func update(material: ShaderMaterial,model: Model,origin: Vector2) -> int:
	if not is_instance_valid(material):
		return 0
	var field := prepare(model,origin)
	material.set_shader_parameter("circulation_count",field.count)
	material.set_shader_parameter("circulation_loops",field.loops)
	material.set_shader_parameter("circulation_phase",field.phase)
	return field.count
