extends RefCounted
## Topology-aware reconstruction of the finite-volume cosmetic field.
## Interpolation is restricted to cells connected through wet faces.
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
var model: Model
var links: Dictionary = {}
var mesh: ArrayMesh

func setup(source: Model) -> bool:
	model = source
	links.clear()
	mesh = null
	if model==null or model.cells.is_empty():
		return false
	for edge in model.edges:
		var a: Vector2i = model.cells[edge.a].id
		var b: Vector2i = model.cells[edge.b].id
		links[Vector4i(a.x,a.y,b.x,b.y)] = true
		links[Vector4i(b.x,b.y,a.x,a.y)] = true
	return true

func connected(a: Vector2i,b: Vector2i) -> bool:
	return links.has(Vector4i(a.x,a.y,b.x,b.y))

# Use the local connected component of the four cells touching a corner.
# All cells joined by an open face agree on the shared corner, including
# asymmetric L-shaped junctions. Fully separated components never mix.
func corner(id: Vector2i,offset: Vector2i) -> float:
	var candidates: Array[Vector2i] = [id,id+Vector2i(offset.x,0),id+Vector2i(0,offset.y),id+offset]
	var members: Array[Vector2i] = [id]
	var cursor := 0
	while cursor<members.size():
		var from := members[cursor]
		cursor += 1
		for candidate in candidates:
			if not members.has(candidate) and connected(from,candidate):
				members.append(candidate)
	members.sort_custom(func(a: Vector2i,b: Vector2i):return a.y<b.y if a.y!=b.y else a.x<b.x)
	var total := 0.0
	for member in members:
		total += model.height_at(member)
	return total/float(members.size())

# A separate quad for each wet cell, so no triangle spans a dry cell.
# Rebuild vertex values after simulation; no terrain query or physics writes.
func update_mesh(surface: float = 0.0) -> ArrayMesh:
	if model==null or model.cells.is_empty() or not is_finite(surface):
		return null
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	for cell in model.cells:
		var id: Vector2i = cell.id
		var center: Vector2 = cell.point-model.bounds.get_center()
		var heights := PackedFloat32Array()
		for offset in [Vector2i(-1,-1),Vector2i(1,-1),Vector2i(-1,1),Vector2i(1,1)]:
			heights.append(corner(id,offset))
		var start := vertices.size()
		for i in range(4):
			var sx := -1.0 if i%2==0 else 1.0
			var sy := -1.0 if i<2 else 1.0
			var x := center.x+sx*model.spacing.x*.5
			var y := center.y+sy*model.spacing.y*.5
			vertices.append(Vector3(x,surface+heights[i],y))
			var dx := (heights[1+(i/2)*2]-heights[(i/2)*2])/model.spacing.x
			var dz := (heights[2+i%2]-heights[i%2])/model.spacing.y
			normals.append(Vector3(-dx,1,-dz).normalized())
		indices.append_array(PackedInt32Array([start,start+1,start+2,start+1,start+3,start+2]))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = indices
	# Signed values remain in geometry/normals; no color channel quantization.
	if mesh==null:
		mesh = ArrayMesh.new()
	else:
		mesh.clear_surfaces()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	return mesh
