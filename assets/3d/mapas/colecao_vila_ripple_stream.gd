extends "res://assets/3d/mapas/colecao_vila_stream_preview.gd"
## V64 opt-in review streamer. Original marks remain authoritative for
## lifetime, shoreline contraction and streaming. Only rendering is grouped.
const Interference = preload("res://assets/3d/mapas/colecao_vila_ripple_interference.gd")
var ripple_groups_enabled := true
var ripple_groups: Dictionary = {}
var ripple_group_builds := 0
var ripple_group_updates := 0
var ripple_group_overflow := 0
var ripple_group_shader: Shader
# Opt-in until the far tier shows a repeatable GPU benefit.
var ripple_visual_lod_enabled := false

func ripple_detail_for(origin: Vector3) -> float:
	if not ripple_visual_lod_enabled or spill_lod_focuses.is_empty():
		return 5.0
	var nearest := INF
	for at in spill_lod_focuses:
		nearest = minf(nearest,Vector2(at.x-origin.x,at.z-origin.z).length())
	return Interference.detail_cutoff(nearest)
const DepthProfile = preload("res://assets/3d/mapas/colecao_vila_ripple_depth_profile.gd")
var ripple_depth_enabled := false
var ripple_depth_samples := 0
var ripple_depth_builds := 0
# Optional adapter: returns one explicitly rigid wall per wave in world XZ.
# Empty result means an absorbing shoreline, not a reflector.
var ripple_wall_source: Callable
const ReflectionPath = preload("res://assets/3d/mapas/colecao_vila_ripple_path_mask.gd")
const PATH_REFRESH_INTERVAL := .10
var ripple_path_samples := 0
var ripple_path_builds := 0
var ripple_path_cursor := 0
const DiffractionMask = preload("res://assets/3d/mapas/colecao_vila_ripple_diffraction_mask.gd")
var ripple_diffraction_enabled := false
var ripple_edge_samples := 0
var ripple_edge_builds := 0
var ripple_edge_cursor := 0

func _update_diffraction_paths() -> void:
	var stale: Array[Dictionary] = []
	var residency := hash(chunks.keys())
	for mark in spill_fx_marks:
		if not mark.ring or not is_instance_valid(mark.node):
			continue
		var wall: Dictionary = mark.get("reflection_wall",{})
		if not ripple_diffraction_enabled or wall.is_empty():
			mark.erase("edge_limits")
			mark.erase("edge_key")
			continue
		var key := [mark.node.global_position,wall.duplicate(true),mark.sectors.duplicate(),residency,spill_water_depth_source]
		if mark.get("edge_key",[])!=key or float(mark.age)-float(mark.get("edge_age",-1.0))>=PATH_REFRESH_INTERVAL:
			mark.edge_limits = PackedFloat32Array()
			stale.append({"mark":mark,"key":key})
	if stale.is_empty():
		return
	var selected := stale[posmod(ripple_edge_cursor,stale.size())]
	ripple_edge_cursor += 1
	var mark: Dictionary = selected.mark
	var at: Vector3 = mark.node.global_position
	var surface := float(mark.surface_y)
	var wet := func(p: Vector2) -> bool:
		if not chunks.has(cart_chunk(Vector3(p.x,surface,p.y))):
			return false
		var ground := spill_terrain_height(p)
		var depth := spill_water_depth(Vector3(p.x,ground,p.y))
		return depth>=.005 and absf(ground+depth-surface)<=.025
	var mask := DiffractionMask.new()
	mask.build(Vector2(at.x,at.z),mark.reflection_wall,wet)
	mark.edge_limits = mask.limits
	mark.edge_key = selected.key
	mark.edge_age = float(mark.age)
	ripple_edge_samples += mask.samples
	ripple_edge_builds += 1

# Invalidated paths stay dark until their new mask is computed.
# At most one full mask is rebuilt per sync, round-robin over stale marks.
func _update_reflection_paths() -> void:
	var stale: Array[Dictionary] = []
	var residency := hash(chunks.keys())
	for mark in spill_fx_marks:
		if not mark.ring or not is_instance_valid(mark.node):
			continue
		var wall: Dictionary = mark.get("reflection_wall",{})
		if wall.is_empty():
			mark.erase("path_limits")
			mark.erase("path_key")
			continue
		var at: Vector3 = mark.node.global_position
		var key := [at,wall.duplicate(true),mark.sectors.duplicate(),residency,spill_water_depth_source]
		if mark.get("path_key",[])!=key or float(mark.age)-float(mark.get("path_age",-1.0))>=PATH_REFRESH_INTERVAL:
			mark.path_limits = PackedFloat32Array()
			stale.append({"mark":mark,"key":key})
	if stale.is_empty():
		return
	var selected := stale[posmod(ripple_path_cursor,stale.size())]
	ripple_path_cursor += 1
	var mark: Dictionary = selected.mark
	var at: Vector3 = mark.node.global_position
	var surface := float(mark.surface_y)
	var wet := func(p: Vector2) -> bool:
		if not chunks.has(cart_chunk(Vector3(p.x,surface,p.y))):
			return false
		var ground := spill_terrain_height(p)
		var depth := spill_water_depth(Vector3(p.x,ground,p.y))
		return depth>=.005 and absf(ground+depth-surface)<=.025
	var mask := ReflectionPath.new()
	mask.build(Vector2(at.x,at.z),mark.reflection_wall,wet)
	mark.path_limits = mask.limits
	mark.path_key = selected.key
	mark.path_age = float(mark.age)
	ripple_path_samples += mask.samples
	ripple_path_builds += 1

# Refresh at most one cached radial travel-time profile per group sync.
# The current shoreline mask always remains authoritative.
func _update_ripple_depth_profiles() -> void:
	var built := false
	for mark in spill_fx_marks:
		if not mark.ring or not is_instance_valid(mark.node):
			continue
		if not ripple_depth_enabled:
			mark.erase("angular")
			mark.erase("depth_profile")
			continue
		var node: MeshInstance3D = mark.node
		var center := Vector2(node.global_position.x,node.global_position.z)
		var surface := float(mark.surface_y)
		var caps: PackedFloat32Array = mark.sectors
		var profile: DepthProfile = mark.get("depth_profile")
		var stale: bool = profile == null or center.distance_to(mark.get("depth_center",center))>=.025 or caps!=mark.get("depth_caps",caps) or absf(surface-float(mark.get("depth_surface",surface)))>.005
		if stale and not built:
			profile = DepthProfile.new()
			var depth_at := func(p: Vector2) -> float:
				if not chunks.has(cart_chunk(Vector3(p.x,surface,p.y))):
					return 0.0
				var ground := spill_terrain_height(p)
				var depth := spill_water_depth(Vector3(p.x,ground,p.y))
				return depth if absf(ground+depth-surface)<=.025 else 0.0
			if profile.build(center,caps,float(mark.radius),depth_at):
				mark.depth_profile = profile
				mark.depth_center = center
				mark.depth_caps = caps.duplicate()
				mark.depth_surface = surface
				ripple_depth_samples += profile.samples
				ripple_depth_builds += 1
				built = true
		if profile != null:
			var angular := PackedVector2Array()
			for i in range(DepthProfile.SECTORS):
				var sample := profile.sector_at(i,float(mark.age))
				angular.append(Vector2(minf(sample.x,caps[i]),sample.y))
			mark.angular = angular

static func _group_source(mark: Dictionary) -> Dictionary:
	var node: MeshInstance3D = mark.node
	var tint: Color = mark.tint
	var flow := Vector2.ZERO
	var job: Variant = mark.get("flow_job")
	if is_instance_valid(job):
		var value: Variant = job.get("velocity")
		if value is Vector2 and value.is_finite():
			flow = value
	return {"diffraction_enabled":mark.has("edge_limits"),"edge_limits":mark.get("edge_limits"),"path_limits":mark.get("path_limits"),"wall":mark.get("reflection_wall",{}),"angular":mark.get("angular"),"flow":flow,"center":node.global_position,"radius":float(mark.radius)+float(mark.speed)*float(mark.age),"strength":tint.a/.56,"age":float(mark.age),"lifetime":float(mark.lifetime),"sectors":mark.sectors,"cap":float(mark.bank_limit),"owner":node.get_parent(),"id":node.get_instance_id(),"node":node}

static func _group_overlap(a: Dictionary,b: Dictionary) -> bool:
	var p: Vector3 = a.center
	var q: Vector3 = b.center
	var reach_a := .49 if a.get("diffraction_enabled",false) else float(a.cap)
	var reach_b := .49 if b.get("diffraction_enabled",false) else float(b.cap)
	return a.owner==b.owner and absf(p.y-q.y)<=.004 and Vector2(p.x-q.x,p.z-q.z).length()<reach_a+reach_b

func _clear_ripple_groups() -> void:
	for group in ripple_groups.values():
		if is_instance_valid(group.node):
			group.node.free()
	ripple_groups.clear()
	for mark in spill_fx_marks:
		if mark.ring and is_instance_valid(mark.node):
			mark.node.visible = true

func sync_ripple_groups() -> void:
	if not ripple_groups_enabled or not spill_fx_enabled:
		_clear_ripple_groups()
		return
	_update_ripple_depth_profiles()
	var sources: Array[Dictionary] = []
	for mark in spill_fx_marks:
		if mark.ring and is_instance_valid(mark.node):
			mark.node.visible = true
			mark.erase("reflection_wall")
			if ripple_wall_source.is_valid():
				var wall: Variant = ripple_wall_source.call(mark.node.global_position)
				if wall is Dictionary and not wall.is_empty():
					mark.reflection_wall = wall
	_update_reflection_paths()
	_update_diffraction_paths()
	for mark in spill_fx_marks:
		if mark.ring and is_instance_valid(mark.node):
			sources.append(_group_source(mark))
	var used := {}
	var wanted := {}
	# Full connected components prevent partial grouping of >4 intersecting
	# sources (which would otherwise double-composite the overlap).
	for i in range(sources.size()):
		if used.has(i):
			continue
		var members: Array = [i]
		used[i] = true
		var cursor := 0
		while cursor<members.size():
			var index: int = members[cursor]
			cursor += 1
			for j in range(sources.size()):
				if not used.has(j) and _group_overlap(sources[index],sources[j]):
					used[j] = true
					members.append(j)
		# Flow-deformed singleton waves use the same signed field shader.
		# In still water keep the original single-source renderer.
		if members.size()<2 and Vector2(sources[i].flow).length_squared()<.000001 and sources[i].angular==null and sources[i].wall.is_empty():
			continue
		if members.size()>Interference.MAX_SOURCES:
			ripple_group_overflow += 1
			continue
		var candidates: Array = []
		var ids := PackedStringArray()
		var bounds := Rect2()
		var y := 0.0
		for index in members:
			var source := sources[int(index)]
			var p: Vector3 = source.center
			var extent := Vector2.ONE*(.49 if source.diffraction_enabled else float(source.cap))
			var rect := Rect2(Vector2(p.x,p.z)-extent,extent*2.0)
			bounds = rect if candidates.is_empty() else bounds.merge(rect)
			y += p.y
			ids.append(str(source.id))
			candidates.append(source)
		var center := bounds.get_center()
		var origin := Vector3(center.x,y/float(candidates.size()),center.y)
		var prepared := Interference.prepare_sources(origin,candidates)
		if prepared.size()!=candidates.size() or bounds.size.x>1.8 or bounds.size.y>1.8:
			continue
		ids.sort()
		var key := ":".join(ids)
		var group: Dictionary = ripple_groups.get(key,{})
		if group.is_empty() or not is_instance_valid(group.node):
			var node := MeshInstance3D.new()
			node.name = "CargoRippleComposite"
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var plane := PlaneMesh.new()
			plane.size = bounds.size
			node.mesh = plane
			var material: ShaderMaterial
			if ripple_group_shader==null:
				material = Interference.make_material(prepared)
				ripple_group_shader = material.shader
			else:
				material = ShaderMaterial.new()
				material.shader = ripple_group_shader
				material.render_priority = 2
				Interference.update_material(material,prepared)
			node.material_override = material
			candidates[0].owner.add_child(node)
			node.global_position = origin
			group = {"node":node,"bounds":bounds}
			ripple_group_builds += 1
		else:
			var node: MeshInstance3D = group.node
			if group.bounds!=bounds:
				node.mesh.size = bounds.size
				group.bounds = bounds
			node.global_position = origin
			Interference.update_material(node.material_override,prepared)
			ripple_group_updates += 1
		var composite: MeshInstance3D = group.node
		composite.material_override.set_shader_parameter("packet_cutoff",ripple_detail_for(origin))
		wanted[key] = group
		for source in candidates:
			source.node.visible = false
	for key in ripple_groups:
		if not wanted.has(key) and is_instance_valid(ripple_groups[key].node):
			ripple_groups[key].node.free()
	ripple_groups = wanted

func _emit_spill_mark(point: Vector3,direction: Vector3,energy: float,trail: bool) -> void:
	super._emit_spill_mark(point,direction,energy,trail)
	sync_ripple_groups()

func step_spill_fx(delta: float) -> void:
	super.step_spill_fx(delta)
	sync_ripple_groups()

func _refresh_positions(positions: Array[Vector3],force: bool) -> void:
	super._refresh_positions(positions,force)
	sync_ripple_groups()

func clear_spill_fx() -> void:
	_clear_ripple_groups()
	super.clear_spill_fx()
