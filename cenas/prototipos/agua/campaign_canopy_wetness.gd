extends RefCounted
## Local PBR material variants, owned by the experimental flood adapter.
## No mutation of shared materials and no extra persisted moisture state.
var enabled:=true
var organic:=true
var fast_override_updates:=true
var override_writes:=0
var film=preload("res://cenas/prototipos/agua/campaign_canopy_film.gd").new()
var entries: Dictionary={}

func bind_chunk(key: Vector2i,chunk: Node3D,grid: RefCounted) -> void:
	var list: Array[Dictionary]=[]
	var window:=Rect2(grid.origin,Vector2(grid.size)*grid.DX)
	for tree in chunk.get_children():
		if not tree is Node3D or tree.get_meta("model_source","")!="isometric_world_3d.gd::_build_tree": continue
		var center:=Vector2(tree.global_position.x,tree.global_position.z)
		if not window.grow(2.0).has_point(center): continue
		var cells:=PackedInt32Array()
		var crowns: Array[MeshInstance3D]=[]
		for node in tree.get_children():
			if node is MeshInstance3D and node.mesh is SphereMesh: crowns.append(node)
		for i in grid.canopy_cells:
			var p: Vector2=grid.center_at(i)
			for crown in crowns:
				var c:=Vector2(crown.global_position.x,crown.global_position.z)
				var radius: float=crown.mesh.radius
				var d: Vector2=(p-c)/(Vector2(crown.scale.x,crown.scale.z)*radius)
				if d.length_squared()<1.0:
					cells.append(i)
					break
		if cells.is_empty(): continue
		var parts: Array[Dictionary]=[]
		for node in tree.get_children():
			if not node is MeshInstance3D or not node.material_override is StandardMaterial3D: continue
			if not (node.mesh is SphereMesh or node.mesh is CylinderMesh): continue
			var original: StandardMaterial3D=node.material_override
			parts.append({"node":node,"original":original,"wet":original.duplicate(),"bark":node.mesh is CylinderMesh,"film_level":-1,"film_mode":false})
		if not parts.is_empty(): list.append({"tree":tree,"cells":cells,"parts":parts,"fill":0.0})
	entries[key]=list

func update(grid: RefCounted) -> void:
	for list in entries.values():
		for e in list:
			var amount:=0.0
			var capacity:=0.0
			if enabled and grid.canopy_enabled and grid.weather_surface:
				for i in e.cells:
					amount+=grid.canopy_water[i]
					capacity+=grid.canopy_capacity[i]
			var fill:=clampf(amount/maxf(capacity,0.000000001),0.0,1.0)
			e.fill=fill
			for part in e.parts:
				var node: MeshInstance3D=part.node
				if not is_instance_valid(node): continue
				var original: StandardMaterial3D=part.original
				var wet: StandardMaterial3D=part.wet
				# Never replace an override supplied by another subsystem.
				var current:=node.material_override
				if current!=original and current!=wet: continue
				if fill<=0.001:
					if current==wet: node.material_override=original
					continue
				var strength:=fill*(0.78 if part.bark else 1.0)
				# Native flat PBR materials only; textured assets retain their own maps.
				if organic and original.albedo_texture==null and original.roughness_texture==null and not original.normal_enabled:
					var level:=clampi(roundi(strength*film.LEVELS),0,film.LEVELS)
					if not part.film_mode or part.film_level!=level:
						film.apply(wet,original,strength,part.bark)
						part.film_level=level
						part.film_mode=true
					wet.normal_scale=strength*(0.46 if part.bark else 0.35)
					if not fast_override_updates or current!=wet:
						node.material_override=wet
						override_writes+=1
					continue
				if part.film_mode:
					wet.albedo_texture=original.albedo_texture
					wet.roughness_texture=original.roughness_texture
					wet.normal_enabled=original.normal_enabled
					wet.normal_texture=original.normal_texture
					wet.normal_scale=original.normal_scale
					wet.uv1_triplanar=original.uv1_triplanar
					wet.uv1_world_triplanar=original.uv1_world_triplanar
					wet.uv1_scale=original.uv1_scale
					wet.texture_filter=original.texture_filter
					part.film_mode=false
				var darken:=1.0-strength*(0.38 if part.bark else 0.25)
				var color:=original.albedo_color
				wet.albedo_color=Color(color.r*darken,color.g*darken,color.b*darken,color.a)
				wet.roughness=lerpf(original.roughness,minf(original.roughness,0.24 if part.bark else 0.32),strength)
				# Godot's dielectric specular stays bounded; no metalness or emission.
				wet.metallic_specular=lerpf(original.metallic_specular,maxf(original.metallic_specular,0.55),strength)
				if not fast_override_updates or current!=wet:
					node.material_override=wet
					override_writes+=1

func release_chunk(key: Vector2i) -> void:
	for e in entries.get(key,[]):
		for part in e.parts:
			if is_instance_valid(part.node) and part.node.material_override==part.wet:
				part.node.material_override=part.original
	entries.erase(key)
