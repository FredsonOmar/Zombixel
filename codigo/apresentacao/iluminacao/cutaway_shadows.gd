extends RefCounted
## Preserve structural shadow casters when the streaming cutaway hides their meshes.
## Owned shadow-only instances live under the source building and die with its chunk.

var _active: Dictionary = {}

func sync(buildings: Dictionary, enabled: bool) -> void:
	var wanted: Dictionary = {}
	if enabled:
		for value: Variant in buildings.values():
			if not is_instance_valid(value):
				continue
			var building := value as Node3D
			if building == null or not building.is_inside_tree():
				continue
			var state: Vector2i = building.get_meta("cutaway", Vector2i.ZERO)
			if state.x != 1:
				continue
			var key := building.get_instance_id()
			wanted[key] = true
			var entry: Dictionary = _active.get(key, {})
			if not entry.is_empty() and entry.state == state and is_instance_valid(entry.holder):
				continue
			_release(key)
			var holder := _build_shadow_group(building, state.y)
			_active[key] = {"state": state, "holder": holder}
	for key: int in _active.keys():
		if not wanted.has(key):
			_release(key)

func _release(key: int) -> void:
	if not _active.has(key):
		return
	var holder: Variant = _active[key].holder
	if is_instance_valid(holder):
		holder.free()
	_active.erase(key)

func _build_shadow_group(building: Node3D, visible_floor: int) -> Node3D:
	var sources: Array[MeshInstance3D] = []
	var roof := building.get_node_or_null("Roof") as Node3D
	if roof != null and not roof.visible:
		for node: Node in roof.find_children("*", "MeshInstance3D", true, false):
			var source := node as MeshInstance3D
			# The roof ancestor is hidden; keep only normally visible roof pieces.
			if source.visible:
				sources.append(source)
	for node: Node in building.find_children("*", "MeshInstance3D", true, false):
		var source := node as MeshInstance3D
		if roof != null and roof.is_ancestor_of(source):
			continue
		if source.visible or not source.has_meta("floor"):
			continue
		if int(source.get_meta("floor")) <= visible_floor:
			continue
		if str(source.name).begins_with("Floor") or str(source.name).begins_with("Wall"):
			sources.append(source)
	var holder := Node3D.new()
	holder.name = "LightingCutawayShadows"
	building.add_child(holder)
	for source: MeshInstance3D in sources:
		if source.mesh == null or source.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
			continue
		var proxy := MeshInstance3D.new()
		proxy.mesh = source.mesh
		proxy.material_override = source.material_override
		for surface: int in range(source.get_surface_override_material_count()):
			proxy.set_surface_override_material(surface, source.get_surface_override_material(surface))
		proxy.layers = source.layers
		proxy.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		proxy.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		proxy.transform = building.global_transform.affine_inverse() * source.global_transform
		holder.add_child(proxy)
	return holder
