extends RefCounted
## Nested 25/12.5 cm lattice. Refinement region uses global coarse-cell indices.
## Both patches independently agree on shared edge midpoint placement.
const STEP:=0.25
const HALF:=0.125
const SIDE:=32

static func region_for(local: Vector2,extent: Vector2) -> Rect2i:
	var limit:=Vector2i((extent/STEP).round())
	var span:=Vector2i(mini(SIDE,limit.x),mini(SIDE,limit.y))
	var center:=Vector2i((local/STEP).floor())
	var start:=Vector2i(clampi(center.x-span.x/2,0,limit.x-span.x),clampi(center.y-span.y/2,0,limit.y-span.y))
	return Rect2i(start,span)

static func build(base: ArrayMesh,patch: Rect2,origin: Vector2,extent: Vector2,region: Rect2i) -> ArrayMesh:
	var offset:=Vector2i(((patch.position-origin)/STEP).round())
	var dims:=Vector2i((patch.size/STEP).round())
	if not Rect2i(offset,dims).grow(1).intersects(region): return base
	var arrays:=base.surface_get_arrays(0)
	var verts: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
	var uvs: PackedVector2Array=arrays[Mesh.ARRAY_TEX_UV]
	var normals: PackedVector3Array=arrays[Mesh.ARRAY_NORMAL]
	var colors: PackedColorArray=arrays[Mesh.ARRAY_COLOR]
	var indices:=PackedInt32Array()
	var original: PackedInt32Array=arrays[Mesh.ARRAY_INDEX]
	var affected:=Rect2i(offset,dims).intersection(region.grow(1))
	var extra: Dictionary={}
	var base_count:=verts.size()
	# Preserve unchanged triangles in contiguous runs; only visit nearby cells.
	var first:=affected.position-offset
	var last:=affected.end-offset
	indices.append_array(original.slice(0,first.y*dims.x*6))
	for z in range(first.y,last.y):
		var row_start:=z*dims.x*6
		indices.append_array(original.slice(row_start,row_start+first.x*6))
		for x in range(first.x,last.x):
			var cell:=offset+Vector2i(x,z)
			var a:=z*(dims.x+1)+x
			var b:=a+1
			var c:=a+dims.x+1
			var d:=c+1
			var fine:=region.has_point(cell)
			var top:=fine or region.has_point(cell+Vector2i(0,-1))
			var right:=fine or region.has_point(cell+Vector2i(1,0))
			var bottom:=fine or region.has_point(cell+Vector2i(0,1))
			var left:=fine or region.has_point(cell+Vector2i(-1,0))
			if not (top or right or bottom or left):
				indices.append_array(PackedInt32Array([a,b,c,b,d,c]))
				continue
			var p:=cell*2
			# Clockwise perimeter in XZ, same face orientation as the original.
			var ring:=PackedInt32Array([a])
			if top: ring.append(add_point(p+Vector2i(1,0),extra,base_count))
			ring.append(b)
			if right: ring.append(add_point(p+Vector2i(2,1),extra,base_count))
			ring.append(d)
			if bottom: ring.append(add_point(p+Vector2i(1,2),extra,base_count))
			ring.append(c)
			if left: ring.append(add_point(p+Vector2i(0,1),extra,base_count))
			var mid:=add_point(p+Vector2i(1,1),extra,base_count)
			if fine:
				# Four nested quads, matching an ordinary uniform fine grid.
				for quad in [[a,ring[1],ring[7],mid],[ring[1],b,mid,ring[3]],[ring[7],mid,c,ring[5]],[mid,ring[3],ring[5],d]]:
					indices.append_array(PackedInt32Array([quad[0],quad[1],quad[2],quad[1],quad[3],quad[2]]))
			else:
				for i in ring.size(): indices.append_array(PackedInt32Array([ring[i],ring[(i+1)%ring.size()],mid]))
		indices.append_array(original.slice(row_start+last.x*6,row_start+dims.x*6))
	indices.append_array(original.slice(last.y*dims.x*6))
	# Packed arrays use copy-on-write; append from this owning scope.
	verts.resize(base_count+extra.size())
	uvs.resize(verts.size())
	normals.resize(verts.size())
	colors.resize(verts.size())
	for p: Vector2i in extra:
		var i: int=extra[p]
		var at:=Vector2(p)*HALF
		verts[i]=Vector3(at.x,0,at.y)
		uvs[i]=at/extent
		normals[i]=Vector3.UP
		colors[i]=Color.WHITE
	arrays[Mesh.ARRAY_TANGENT]=null # The engine may generate tangents for the base mesh.
	arrays[Mesh.ARRAY_VERTEX]=verts
	arrays[Mesh.ARRAY_TEX_UV]=uvs
	arrays[Mesh.ARRAY_NORMAL]=normals
	arrays[Mesh.ARRAY_COLOR]=colors
	arrays[Mesh.ARRAY_INDEX]=indices
	var result:=ArrayMesh.new()
	result.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	return result if result.get_surface_count()==1 else base

static func add_point(p: Vector2i,extra: Dictionary,base_count: int) -> int:
	if extra.has(p): return extra[p]
	var index:=base_count+extra.size()
	extra[p]=index
	return index
