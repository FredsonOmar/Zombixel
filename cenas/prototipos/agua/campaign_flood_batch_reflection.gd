extends RefCounted
const GRASS:=preload("res://cenas/prototipos/agua/campaign_flood_grass_reflection.gdshader")
const ORIGINAL:=preload("res://assets/shaders/grass_contact.gdshader")
const PARAMS: Array[String]=["contact_enabled","capsule_count","capsule_feet","capsule_heights","root_bound"]
const MAX_BATCH:=768

static func is_grass(node: MultiMeshInstance3D) -> bool:
	return node.material_override is ShaderMaterial and node.material_override.shader==ORIGINAL

static func bounds_for(node: MultiMeshInstance3D) -> AABB:
	var local:=node.custom_aabb
	if not local.has_volume(): local=node.get_aabb()
	return node.global_transform*local

static func supported(node: Node,level: float) -> bool:
	if not node is MultiMeshInstance3D or node.multimesh==null or node.multimesh.mesh==null or node.multimesh.instance_count<=0 or node.multimesh.instance_count>MAX_BATCH: return false
	if node.multimesh.transform_format!=MultiMesh.TRANSFORM_3D: return false
	var bounds:=bounds_for(node)
	if bounds.end.y<=level: return false
	if is_grass(node): return true
	# Only completely emerged opaque standard batches; no unverified custom shaders.
	if bounds.position.y<level: return false
	if node.material_override!=null:
		return node.material_override is StandardMaterial3D and node.material_override.transparency==BaseMaterial3D.TRANSPARENCY_DISABLED
	for i in node.multimesh.mesh.get_surface_count():
		var m: Material=node.multimesh.mesh.surface_get_material(i)
		if not m is StandardMaterial3D or m.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED: return false
	return true

static func create(source: MultiMeshInstance3D,level: float) -> MultiMeshInstance3D:
	var proxy:=MultiMeshInstance3D.new()
	proxy.multimesh=source.multimesh
	proxy.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if is_grass(source):
		var mat:=ShaderMaterial.new()
		mat.shader=GRASS
		mat.set_shader_parameter("water_level",level)
		proxy.material_override=mat
	else: proxy.material_override=source.material_override
	return proxy

static func sync(source: MultiMeshInstance3D,proxy: MultiMeshInstance3D,level: float) -> bool:
	if not supported(source,level) or not source.is_visible_in_tree() or source.multimesh!=proxy.multimesh: return false
	var grass:=is_grass(source)
	if grass:
		if not proxy.material_override is ShaderMaterial or proxy.material_override.shader!=GRASS: return false
		for key in PARAMS:
			var value: Variant=source.material_override.get_shader_parameter(key)
			if value!=null: proxy.material_override.set_shader_parameter(key,value)
	elif proxy.material_override!=source.material_override: return false
	proxy.global_transform=source.global_transform
	proxy.custom_aabb=source.custom_aabb
	return true
