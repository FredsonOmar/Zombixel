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

static func build(base: ArrayMesh,patch: Rect2,origin: Vector2,extent: Vector2,region: Rect2i,fast: bool=true,dense_points: bool=false) -> ArrayMesh:
	if fast and dense_points: return build_dense(base,patch,origin,extent,region)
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
	var ring:=PackedInt32Array()
	if fast: ring.resize(8)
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
				if fast: indices.append_array(original.slice(row_start+x*6,row_start+x*6+6))
				else: indices.append_array(PackedInt32Array([a,b,c,b,d,c]))
				continue
			var p:=cell*2
			# Clockwise perimeter in XZ, same face orientation as the original.
			if fast:
				# Fine cells have a known perimeter; avoid constructing temporary
				# packed rings and triangle arrays for every cell.
				if fine:
					var t:=add_point(p+Vector2i(1,0),extra,base_count)
					var r:=add_point(p+Vector2i(2,1),extra,base_count)
					var bot:=add_point(p+Vector2i(1,2),extra,base_count)
					var l:=add_point(p+Vector2i(0,1),extra,base_count)
					var mid:=add_point(p+Vector2i(1,1),extra,base_count)
					indices.append_array(PackedInt32Array([a,t,l,t,mid,l,t,b,mid,b,r,mid,l,mid,c,mid,bot,c,mid,r,bot,r,d,bot]))
				else:
					var n:=1
					ring[0]=a
					if top:
						ring[n]=add_point(p+Vector2i(1,0),extra,base_count)
						n+=1
					ring[n]=b
					n+=1
					if right:
						ring[n]=add_point(p+Vector2i(2,1),extra,base_count)
						n+=1
					ring[n]=d
					n+=1
					if bottom:
						ring[n]=add_point(p+Vector2i(1,2),extra,base_count)
						n+=1
					ring[n]=c
					n+=1
					if left:
						ring[n]=add_point(p+Vector2i(0,1),extra,base_count)
						n+=1
					var mid:=add_point(p+Vector2i(1,1),extra,base_count)
					for i in n:
						indices.append(ring[i])
						indices.append(ring[(i+1)%n])
						indices.append(mid)
			else:
				var legacy_ring:=PackedInt32Array([a])
				if top: legacy_ring.append(add_point(p+Vector2i(1,0),extra,base_count))
				legacy_ring.append(b)
				if right: legacy_ring.append(add_point(p+Vector2i(2,1),extra,base_count))
				legacy_ring.append(d)
				if bottom: legacy_ring.append(add_point(p+Vector2i(1,2),extra,base_count))
				legacy_ring.append(c)
				if left: legacy_ring.append(add_point(p+Vector2i(0,1),extra,base_count))
				var mid:=add_point(p+Vector2i(1,1),extra,base_count)
				if fine:
					# Four nested quads, matching an ordinary uniform fine grid.
					var t:=legacy_ring[1]
					var r:=legacy_ring[3]
					var bot:=legacy_ring[5]
					var l:=legacy_ring[7]
					indices.append_array(PackedInt32Array([a,t,l,t,mid,l,t,b,mid,b,r,mid,l,mid,c,mid,bot,c,mid,r,bot,r,d,bot]))
				else:
					for i in legacy_ring.size(): indices.append_array(PackedInt32Array([legacy_ring[i],legacy_ring[(i+1)%legacy_ring.size()],mid]))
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

static func build_dense(base: ArrayMesh,patch: Rect2,origin: Vector2,extent: Vector2,region: Rect2i) -> ArrayMesh:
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
	# Bounded half-cell lattice covering only affected cells, not the full window.
	var point_origin:=affected.position*2
	var point_dims:=affected.size*2+Vector2i.ONE
	var point_ids: Array[int]=[]
	var points: Array[Vector2i]=[]
	point_ids.resize(point_dims.x*point_dims.y)
	point_ids.fill(-1)
	var base_count:=verts.size()
	var ring:=PackedInt32Array()
	ring.resize(8)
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
				indices.append_array(original.slice(row_start+x*6,row_start+x*6+6))
				continue
			var p:=cell*2
			# Clockwise perimeter in XZ, same face orientation as the original.

			# Fine cells have a known perimeter; avoid constructing temporary
			# packed rings and triangle arrays for every cell.
			if fine:
				var slot: int=(p.y-point_origin.y)*point_dims.x+p.x-point_origin.x
				var t_slot:=slot+1
				var t: int=point_ids[t_slot]
				if t<0:
					t=base_count+points.size()
					point_ids[t_slot]=t
					points.append(p+Vector2i(1,0))
				var r_slot:=slot+point_dims.x+2
				var r: int=point_ids[r_slot]
				if r<0:
					r=base_count+points.size()
					point_ids[r_slot]=r
					points.append(p+Vector2i(2,1))
				var bot_slot:=slot+point_dims.x*2+1
				var bot: int=point_ids[bot_slot]
				if bot<0:
					bot=base_count+points.size()
					point_ids[bot_slot]=bot
					points.append(p+Vector2i(1,2))
				var l_slot:=slot+point_dims.x
				var l: int=point_ids[l_slot]
				if l<0:
					l=base_count+points.size()
					point_ids[l_slot]=l
					points.append(p+Vector2i(0,1))
				var mid_slot:=slot+point_dims.x+1
				var mid: int=point_ids[mid_slot]
				if mid<0:
					mid=base_count+points.size()
					point_ids[mid_slot]=mid
					points.append(p+Vector2i(1,1))
				indices.append_array(PackedInt32Array([a,t,l,t,mid,l,t,b,mid,b,r,mid,l,mid,c,mid,bot,c,mid,r,bot,r,d,bot]))
			else:
				var n:=1
				ring[0]=a
				if top:
					ring[n]=dense_index(p+Vector2i(1,0),base_count,point_ids,points,point_origin,point_dims.x)
					n+=1
				ring[n]=b
				n+=1
				if right:
					ring[n]=dense_index(p+Vector2i(2,1),base_count,point_ids,points,point_origin,point_dims.x)
					n+=1
				ring[n]=d
				n+=1
				if bottom:
					ring[n]=dense_index(p+Vector2i(1,2),base_count,point_ids,points,point_origin,point_dims.x)
					n+=1
				ring[n]=c
				n+=1
				if left:
					ring[n]=dense_index(p+Vector2i(0,1),base_count,point_ids,points,point_origin,point_dims.x)
					n+=1
				var mid:=dense_index(p+Vector2i(1,1),base_count,point_ids,points,point_origin,point_dims.x)
				for i in n:
					indices.append(ring[i])
					indices.append(ring[(i+1)%n])
					indices.append(mid)
		indices.append_array(original.slice(row_start+last.x*6,row_start+dims.x*6))
	indices.append_array(original.slice(last.y*dims.x*6))
	# Packed arrays use copy-on-write; append from this owning scope.
	verts.resize(base_count+points.size())
	uvs.resize(verts.size())
	normals.resize(verts.size())
	colors.resize(verts.size())
	for j in points.size():
		var p: Vector2i=points[j]
		var i:=base_count+j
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

static func dense_index(p: Vector2i,base_count: int,ids: Array[int],points: Array[Vector2i],origin: Vector2i,stride: int) -> int:
	var slot: int=(p.y-origin.y)*stride+p.x-origin.x
	var existing: int=ids[slot]
	if existing>=0: return existing
	var index:=base_count+points.size()
	ids[slot]=index
	points.append(p)
	return index
