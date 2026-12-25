extends SceneTree
const Preview = preload("res://assets/3d/mapas/colecao_vila_preview.gd")

func _initialize() -> void:
	call_deferred("_run")

# Compare actual transformed vertex positions, not merged AABBs: a rotated
# batch can have a larger conservative AABB than the individual boxes.
func signature(holder: Node3D) -> Dictionary:
	var points: Array[Vector3] = []
	var triangles := 0
	var meshes := holder.find_children("*","MeshInstance3D",true,false)
	for item in meshes:
		var instance := item as MeshInstance3D
		for surface in range(instance.mesh.get_surface_count()):
			var a := instance.mesh.surface_get_arrays(surface)
			var vertices: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
			var indices: PackedInt32Array = a[Mesh.ARRAY_INDEX]
			triangles += (indices.size() if not indices.is_empty() else vertices.size()) / 3
			# Quantized world-space position; counts compare indexed triangle
			# corners, so importer vertex deduplication cannot change the result.
			var count := indices.size() if not indices.is_empty() else vertices.size()
			for j in range(count):
				var point := instance.global_transform * vertices[indices[j] if not indices.is_empty() else j]
				points.append(point)
	return {"points":points,"triangles":triangles,"meshes":meshes.size()}

# Use neighbouring spatial buckets and consume each matched vertex once.
# This avoids false differences at rounding boundaries.
func equivalent(a: Array, b: Array) -> bool:
	if a.size() != b.size():
		return false
	var buckets := {}
	const CELL := 0.0001
	for point: Vector3 in b:
		var key := Vector3i((point / CELL).floor())
		if not buckets.has(key):
			buckets[key] = []
		buckets[key].append(point)
	for point: Vector3 in a:
		var key := Vector3i((point / CELL).floor())
		var matched := false
		for x in range(-1,2):
			for y in range(-1,2):
				for z in range(-1,2):
					var near := key+Vector3i(x,y,z)
					if not buckets.has(near):
						continue
					var candidates: Array = buckets[near]
					for j in range(candidates.size()):
						if point.distance_to(candidates[j]) <= CELL:
							candidates.remove_at(j)
							matched = true
							break
					if matched:
						break
				if matched:
					break
			if matched:
				break
		if not matched:
			return false
	return true

func _run() -> void:
	var original := Preview.new()
	var batched := Preview.new()
	root.add_child(original)
	root.add_child(batched)
	if not original.build(false) or not batched.build(true):
		quit(1)
		return
	var ok := true
	var source_meshes := 0
	var batch_meshes := 0
	var triangles := 0
	for opened in [false,true,false]:
		original.set_preview_pose(opened)
		batched.set_preview_pose(opened)
		for i in range(original.props.size()):
			var a := signature(original.props[i])
			var b := signature(batched.props[i])
			var same: bool = a["triangles"] == b["triangles"] and equivalent(a["points"],b["points"])
			ok = ok and same
			print(original.props[i].name," OPEN=",opened," TRIANGLES=",a["triangles"]," MESHES=",a["meshes"],"->",b["meshes"]," GEOMETRY=",same)
			if not opened:
				source_meshes += a["meshes"]
				batch_meshes += b["meshes"]
				triangles += a["triangles"]
	print("TOTAL MESHES=",source_meshes/2,"->",batch_meshes/2," TRIANGLES=",triangles/2)
	print("BATCH_VALIDATION=", "PASS" if ok else "FAIL")
	quit(0 if ok else 1)
