extends "res://assets/3d/mapas/colecao_vila_ripple_compartment_smooth.gd"
## V81 conservative shoreline fade. No new wet area or gameplay changes.
## Missing cells are dry; a closed face between two wet cells is a wall.
## UV stores distance to dry edge in metres and local certified depth.
const FADE_WIDTH := .035
var shore_segments: Array[Vector4] = []
var group_data := PackedVector2Array()
var center_data := PackedVector2Array()
var shore_queries := 0
var _corner_distances: Dictionary = {}

func setup(source: Model) -> bool:
	shore_segments.clear()
	group_data.clear()
	center_data.clear()
	shore_queries = 0
	_corner_distances.clear()
	if not super.setup(source):
		return false
	for cell in model.cells:
		var center: Vector2 = cell.point-model.bounds.get_center()
		for direction in [Vector2i.LEFT,Vector2i.RIGHT,Vector2i.UP,Vector2i.DOWN]:
			if model.indices.has(cell.id+direction):
				continue
			var mid := center+Vector2(direction)*model.spacing*.5
			var half := Vector2(0,model.spacing.y*.5) if direction.x!=0 else Vector2(model.spacing.x*.5,0)
			var a := mid-half
			var b := mid+half
			shore_segments.append(Vector4(a.x,a.y,b.x,b.y))
	_refresh_group_data()
	for cell in model.cells:
		center_data.append(Vector2(_distance(Vector2(cell.point)-model.bounds.get_center()),float(cell.depth)))
	return true

func refresh_topology(source: Model) -> bool:
	if not super.refresh_topology(source):
		return false
	if last_corner_rebuilds>0:
		_refresh_group_data()
	return true

func _refresh_group_data() -> void:
	group_data.resize(groups.size())
	for i in range(groups.size()):
		var group := groups[i]
		if not group.has("shore_data"):
			var at: Vector3 = vertices[group.vertices[0]]
			var point := Vector2(at.x,at.z)
			if not _corner_distances.has(point):
				_corner_distances[point] = _distance(point)
			var depth := INF
			for member in group.members:
				depth = minf(depth,float(model.cells[member].depth))
			group.shore_data = Vector2(_corner_distances[point],depth)
		group_data[i] = group.shore_data

func _distance(p: Vector2) -> float:
	var best := FADE_WIDTH
	for segment in shore_segments:
		var a := Vector2(segment.x,segment.y)
		var b := Vector2(segment.z,segment.w)
		shore_queries += 1
		best = minf(best,p.distance_to(Geometry2D.get_closest_point_to_segment(p,a,b)))
	return 0.0 if best<.00001 else best

static func displacement_weight(data: Vector2) -> float:
	return smoothstep(0.0,FADE_WIDTH,data.x)*lerpf(.35,1.0,smoothstep(.005,.035,data.y))

func _corner_height(index: int,height: float) -> float:
	return height*displacement_weight(group_data[index])

func _gpu_static_arrays(arrays: Array) -> Array:
	var result := _decorate_arrays(arrays,0.0)
	var flat: PackedVector3Array = result[Mesh.ARRAY_VERTEX]
	for i in range(flat.size()):
		flat[i].y = 0.0
	result[Mesh.ARRAY_VERTEX] = flat
	var normals := PackedVector3Array()
	normals.resize(flat.size())
	normals.fill(Vector3.UP)
	result[Mesh.ARRAY_NORMAL] = normals
	return result

func _gpu_extra_cell_weights(weights: Array[Dictionary]) -> void:
	for i in range(model.cells.size()):
		var entry := {}
		entry[i] = displacement_weight(center_data[i])
		weights.append(entry)

func _gpu_extra_stencils(stencils: Array[Dictionary]) -> void:
	for i in range(model.cells.size()):
		var x := {}
		var z := {}
		for j in range(4):
			var id := corner_groups[i*4+j]
			x[id] = float(x.get(id,0.0))+(1.0 if j%2==1 else -1.0)/(2.0*model.spacing.x)
			z[id] = float(z.get(id,0.0))+(1.0 if j>=2 else -1.0)/(2.0*model.spacing.y)
		stencils.append({"x":x,"z":z})

func _gpu_extra_heights(values: PackedFloat32Array) -> void:
	for i in range(model.cells.size()):
		values[groups.size()+i] = float(model.cells[i].h)*displacement_weight(center_data[i])

func _gpu_extra_values(heights: PackedFloat32Array,values: PackedFloat32Array) -> void:
	for i in range(model.cells.size()):
		var start := i*4
		var h0 := heights[corner_groups[start]]
		var h1 := heights[corner_groups[start+1]]
		var h2 := heights[corner_groups[start+2]]
		var h3 := heights[corner_groups[start+3]]
		var at := (vertices.size()+i)*4
		values[at] = float(model.cells[i].h)*displacement_weight(center_data[i])
		values[at+1] = (h1+h3-h0-h2)/(2.0*model.spacing.x)
		values[at+2] = (h2+h3-h0-h1)/(2.0*model.spacing.y)

# Retain shared corners and add a centre sample to each cell, so narrow
# wet channels retain their interior response even if every corner is dry.
func _decorate_arrays(arrays: Array,surface: float) -> Array:
	# Packed arrays stored in Array are passed by reference. Copy before
	# appending the fan centres; the base corner cache must stay unchanged.
	var v: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX].duplicate()
	var n: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL].duplicate()
	var uv := PackedVector2Array()
	for group in corner_groups:
		uv.append(group_data[group])
	var ids := PackedInt32Array()
	for i in range(model.cells.size()):
		var start := 4*i
		var center: Vector2 = model.cells[i].point-model.bounds.get_center()
		var center_index := v.size()
		var height := float(model.cells[i].h)*displacement_weight(center_data[i])
		v.append(Vector3(center.x,surface+height,center.y))
		var grad := Vector2((v[start+1].y+v[start+3].y-v[start].y-v[start+2].y)/(2.0*model.spacing.x),(v[start+2].y+v[start+3].y-v[start].y-v[start+1].y)/(2.0*model.spacing.y))
		n.append(Vector3(-grad.x,1,-grad.y).normalized())
		uv.append(center_data[i])
		ids.append_array(PackedInt32Array([start,start+1,center_index,start+1,start+3,center_index,start+3,start+2,center_index,start+2,start,center_index]))
	arrays[Mesh.ARRAY_VERTEX] = v
	arrays[Mesh.ARRAY_NORMAL] = n
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_INDEX] = ids
	return arrays
