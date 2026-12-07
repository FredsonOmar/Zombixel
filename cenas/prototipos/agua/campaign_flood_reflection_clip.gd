extends RefCounted
## Clip rigid triangle meshes in local coordinates against a world-space water plane.
## Preserve ordinary vertex attributes; unsupported custom/skinned surfaces fail closed.
const MAX_TRIANGLES:=20000
const ATTRS: Array[int]=[Mesh.ARRAY_NORMAL,Mesh.ARRAY_TANGENT,Mesh.ARRAY_COLOR,Mesh.ARRAY_TEX_UV,Mesh.ARRAY_TEX_UV2]

static func build(mesh: Mesh,pose: Transform3D,level: float) -> ArrayMesh:
	var result:=ArrayMesh.new()
	var triangles:=0
	for surface in mesh.get_surface_count():
		if mesh is ArrayMesh:
			if mesh.surface_get_primitive_type(surface)!=Mesh.PRIMITIVE_TRIANGLES: return null
		elif not mesh is PrimitiveMesh or mesh is PointMesh:
			return null
		var a:=mesh.surface_get_arrays(surface)
		var positions: PackedVector3Array=a[Mesh.ARRAY_VERTEX]
		var indices: PackedInt32Array=a[Mesh.ARRAY_INDEX] if a[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
		var count:=indices.size() if not indices.is_empty() else positions.size()
		triangles+=count/3
		if triangles>MAX_TRIANGLES or count%3!=0: return null
		for k in [Mesh.ARRAY_CUSTOM0,Mesh.ARRAY_CUSTOM1,Mesh.ARRAY_CUSTOM2,Mesh.ARRAY_CUSTOM3,Mesh.ARRAY_BONES,Mesh.ARRAY_WEIGHTS]:
			if a[k]!=null and not a[k].is_empty(): return null
		var out: Array=[]
		out.resize(Mesh.ARRAY_MAX)
		out[Mesh.ARRAY_VERTEX]=PackedVector3Array()
		for k in ATTRS:
			if a[k]!=null and not a[k].is_empty():
				out[k]=a[k].duplicate()
				out[k].clear()
		for i in range(0,count,3):
			var polygon: Array[Dictionary]=[]
			for j in 3:
				var id:=indices[i+j] if not indices.is_empty() else i+j
				var v: Dictionary={Mesh.ARRAY_VERTEX:positions[id]}
				for k in ATTRS:
					if out[k]==null: continue
					if k==Mesh.ARRAY_TANGENT:
						v[k]=Vector4(a[k][id*4],a[k][id*4+1],a[k][id*4+2],a[k][id*4+3])
					else: v[k]=a[k][id]
				v["distance"]=(pose*positions[id]).y-level
				polygon.append(v)
			var clipped: Array[Dictionary]=[]
			for j in 3:
				var first: Dictionary=polygon[j]
				var next: Dictionary=polygon[(j+1)%3]
				var d: float=first.distance
				var e: float=next.distance
				if d>=0.0: clipped.append(first)
				if (d>=0.0)!=(e>=0.0):
					var t:=d/(d-e)
					var cross: Dictionary={}
					for k in first:
						if k is String: continue
						cross[k]=lerp(first[k],next[k],t)
					clipped.append(cross)
			for j in range(1,clipped.size()-1):
				for v in [clipped[0],clipped[j],clipped[j+1]]:
					out[Mesh.ARRAY_VERTEX].append(v[Mesh.ARRAY_VERTEX])
					for k in ATTRS:
						if out[k]==null: continue
						if k==Mesh.ARRAY_TANGENT:
							var tangent: Vector4=v[k]
							var direction:=Vector3(tangent.x,tangent.y,tangent.z).normalized()
							out[k].append_array(PackedFloat32Array([direction.x,direction.y,direction.z,1.0 if tangent.w>=0.0 else -1.0]))
						elif k==Mesh.ARRAY_NORMAL: out[k].append(v[k].normalized())
						else: out[k].append(v[k])
		# Record the original surface index even when a submerged surface is skipped.
		if out[Mesh.ARRAY_VERTEX].is_empty():
			continue
		result.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,out)
		result.surface_set_material(result.get_surface_count()-1,mesh.surface_get_material(surface))
		result.set_meta("source_surface_"+str(result.get_surface_count()-1),surface)
	return result if result.get_surface_count()>0 else null
