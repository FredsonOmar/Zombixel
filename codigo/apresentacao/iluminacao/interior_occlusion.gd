extends RefCounted
## Local ambient occlusion for revealed interiors without a reflection atlas.
## Only opaque StandardMaterial3D-compatible surfaces without authored AO are changed.
## Originals are restored when the cutaway closes; shared materials are never mutated.
const FLOOR_HEIGHT := 3.2
var _active: Dictionary = {}
var _variants: Dictionary = {}
var _ao: ImageTexture
var _factor: float = -1.0
var _structural_guard:=false
var _floor_depth_fix:=false
const FLOOR_VISUAL_OFFSET:=0.008
const FLOOR_GUARD=preload("res://codigo/apresentacao/iluminacao/structural_solar_guard.gdshader")

func sync(buildings: Dictionary, enabled: bool, factor: float, structural_guard:bool=false, floor_depth_fix:bool=false) -> void:
	if not enabled or not is_equal_approx(factor, _factor) or structural_guard!=_structural_guard or floor_depth_fix!=_floor_depth_fix:
		for key: int in _active.keys():
			_release(key)
		_variants.clear()
		_ao = null
		_factor = factor
		_structural_guard=structural_guard
		_floor_depth_fix=floor_depth_fix
	if not enabled:
		return
	if _ao == null:
		var im := Image.create(2, 2, false, Image.FORMAT_RGBA8)
		im.fill(Color(factor, factor, factor, 1.0))
		_ao = ImageTexture.create_from_image(im)
	var wanted: Dictionary = {}
	for value: Variant in buildings.values():
		if not is_instance_valid(value):
			continue
		var building := value as Node3D
		if building == null or not building.is_inside_tree():
			continue
		var state: Vector2i = building.get_meta("cutaway", Vector2i.ZERO)
		var plan: Dictionary = building.get_meta("plan", {})
		if state.x != 1 or plan.is_empty() or state.y < 0 or state.y >= int(plan.get("floors", 0)):
			continue
		var key := building.get_instance_id()
		wanted[key] = true
		if _active.has(key) and _active[key].state == state:
			continue
		_release(key)
		_active[key] = {"state":state, "changes":_apply(building, plan, state.y)}
	for key: int in _active.keys():
		if not wanted.has(key):
			_release(key)
	# Keep only variants referenced by active overrides, never retain streamed assets indefinitely.
	if _active.is_empty():
		_variants.clear()

func _apply(building: Node3D, plan: Dictionary, floor_index: int) -> Array[Dictionary]:
	var changes: Array[Dictionary] = []
	var half: Vector2 = plan.size * 0.5
	var low := floor_index * FLOOR_HEIGHT
	var roof := building.get_node_or_null("Roof")
	for node: Node in building.find_children("*", "MeshInstance3D", true, false):
		var m := node as MeshInstance3D
		if m.mesh == null or not m.is_visible_in_tree() or m.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
			continue
		if roof != null and roof.is_ancestor_of(m):
			continue
		if m.has_meta("floor") and int(m.get_meta("floor")) != floor_index:
			continue
		var bounds: AABB = (building.global_transform.affine_inverse() * m.global_transform) * m.get_aabb()
		var is_floor := str(m.name).begins_with("Floor") and m.has_meta("floor")
		var margin := -0.08 if is_floor else 0.12
		if bounds.position.x < -half.x + margin or bounds.end.x > half.x - margin or bounds.position.z < -half.y + margin or bounds.end.z > half.y - margin:
			continue
		if bounds.get_center().y < low - 0.26 or bounds.end.y > low + FLOOR_HEIGHT + 0.02:
			continue
		if _floor_depth_fix and is_floor and _can_separate_floor(building,plan,floor_index,m,bounds):
			var original_position:=m.position
			var offset_position:=original_position+Vector3.UP*FLOOR_VISUAL_OFFSET
			changes.append({"mesh":weakref(m),"surface":-2,"original":original_position,"variant":offset_position})
			m.position=offset_position
		if m.material_override != null:
			var original := m.material_override
			var variant:Material = _variant(original)
			if _structural_guard and is_floor and variant!=null:
				var guarded:=_floor_guard(building,plan,floor_index,m,variant)
				if guarded!=null:variant=guarded
			if variant != null:
				changes.append({"mesh":weakref(m),"surface":-1,"original":original,"variant":variant})
				m.material_override = variant
		else:
			for i: int in range(m.mesh.get_surface_count()):
				var original := m.get_surface_override_material(i)
				var variant := _variant(m.get_active_material(i))
				if variant != null:
					changes.append({"mesh":weakref(m),"surface":i,"original":original,"variant":variant})
					m.set_surface_override_material(i,variant)
	return changes

func _variant(source: Material) -> BaseMaterial3D:
	if not source is BaseMaterial3D:
		return null
	var base := source as BaseMaterial3D
	if base.ao_enabled or base.disable_ambient_light or base.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED or base.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED:
		return null
	var key := base.get_instance_id()
	if _variants.has(key):
		return _variants[key]
	var result := base.duplicate() as BaseMaterial3D
	result.ao_enabled = true
	result.ao_texture = _ao
	result.ao_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
	result.ao_light_affect = 0.0
	_variants[key] = result
	return result

func _release(key: int) -> void:
	if not _active.has(key):
		return
	for change: Dictionary in _active[key].changes:
		var m: Variant = change.mesh.get_ref()
		if not is_instance_valid(m):
			continue
		if change.surface == -2:
			if m.position==change.variant:m.position=change.original
			continue
		if change.surface == -1:
			if m.material_override == change.variant:
				m.material_override = change.original
		elif m.get_surface_override_material(change.surface) == change.variant:
			m.set_surface_override_material(change.surface,change.original)
	_active.erase(key)
	# Avoid retaining material variants for a removed building. Current overrides own their copies.
	_variants.clear()

# Conservative support: authored axis-aligned residential and hospital
# slabs with the known uniform AO and matte concrete material.
# Only the lower 1.22m of opaque authored walls are considered, below all
# facade window openings. Authored door gaps remain unmodified.
func _floor_guard(building:Node3D,plan:Dictionary,floor_index:int,m:MeshInstance3D,source:Material)->ShaderMaterial:
	if floor_index<0 or floor_index>=int(plan.get("floors",0)) or plan.get("type","") not in ["house","hospital"] or not m.mesh is BoxMesh:return null
	if plan.get("type","")=="house" and int(plan.get("floors",0))!=1:return null
	if not building.global_basis.is_equal_approx(Basis.IDENTITY) or not m.global_basis.is_equal_approx(Basis.IDENTITY):return null
	var mat:=source as StandardMaterial3D
	if mat==null or mat.albedo_texture==null or not mat.uv1_triplanar or not mat.uv1_world_triplanar or mat.albedo_texture.resource_path!="res://assets/3d/mapas/environment_3d/concrete_weathered.png":return null
	if mat.metallic!=0.0 or mat.normal_enabled or mat.emission_enabled or mat.roughness_texture!=null or mat.metallic_texture!=null or mat.ao_texture!=_ao or mat.roughness<0.8:return null
	var lows:=PackedVector3Array()
	var highs:=PackedVector3Array()
	for wall:Dictionary in plan.get("walls",[]):
		if int(wall.floor)!=floor_index:continue
		var r:Rect2=wall.rect
		if minf(r.size.x,r.size.y)<0.08:return null
		lows.append(Vector3(r.position.x,0,r.position.y))
		highs.append(Vector3(r.end.x,1.22,r.end.y))
	var count:=lows.size()
	if count==0 or count>48:return null
	lows.resize(48)
	highs.resize(48)
	var sm:=ShaderMaterial.new()
	sm.shader=FLOOR_GUARD
	sm.set_meta("structural_floor_source",mat)
	sm.set_shader_parameter("base_color",mat.albedo_color)
	sm.set_shader_parameter("albedo_map",mat.albedo_texture)
	sm.set_shader_parameter("uv_scale",mat.uv1_scale)
	sm.set_shader_parameter("uv_offset",mat.uv1_offset)
	sm.set_shader_parameter("sharpness",mat.uv1_triplanar_sharpness)
	sm.set_shader_parameter("roughness_value",mat.roughness)
	sm.set_shader_parameter("specular_value",mat.metallic_specular)
	sm.set_shader_parameter("ao_value",_factor)
	sm.set_shader_parameter("wall_count",count)
	sm.set_shader_parameter("wall_min",lows)
	sm.set_shader_parameter("wall_max",highs)
	sm.set_shader_parameter("building_origin",building.global_position+Vector3.UP*floor_index*FLOOR_HEIGHT)
	var size:Vector2=plan.size
	sm.set_shader_parameter("envelope_min",Vector3(-size.x*0.5,-0.02,-size.y*0.5))
	sm.set_shader_parameter("envelope_max",Vector3(size.x*0.5,0.08,size.y*0.5))
	sm.set_shader_parameter("structural_guard",true)
	sm.set_shader_parameter("refined_contact",true)
	return sm

# The streamed terrain and authored ground slab share the same top plane.
# Separate only the rendering child; the StaticBody and CollisionShape stay put.
func _can_separate_floor(building:Node3D,plan:Dictionary,floor_index:int,m:MeshInstance3D,bounds:AABB)->bool:
	if floor_index!=0 or plan.get("type","") not in ["house","hospital"] or not m.mesh is BoxMesh:return false
	if not building.global_basis.is_equal_approx(Basis.IDENTITY) or not m.global_basis.is_equal_approx(Basis.IDENTITY):return false
	if not m.get_parent() is StaticBody3D or absf(bounds.end.y)>0.001:return false
	var body:=m.get_parent() as StaticBody3D
	if not body.global_basis.is_equal_approx(Basis.IDENTITY) or not m.position.is_zero_approx():return false
	if body.get_child_count()<2:return false
	var terrain:=building.get_parent().get_node_or_null("Terrain") as MeshInstance3D
	if terrain==null:return false
	var collider:CollisionShape3D=null
	for child in body.get_children():
		if child is CollisionShape3D:
			collider=child
			break
	if collider==null or not collider.shape is BoxShape3D:return false
	return collider.shape.size.is_equal_approx(m.mesh.size) and collider.position.is_zero_approx()
