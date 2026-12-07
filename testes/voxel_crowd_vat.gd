extends RefCounted
## Bake nine existing compact poses, preserving triangle order, normals and palette.
const ShaderCode = preload("res://testes/voxel_crowd_vat.gdshader")
const FRAMES := 9

static func bake(rig: Node3D) -> Dictionary:
	var base: ArrayMesh = rig._crowd_mesh(0)
	var arrays: Array = base.surface_get_arrays(0)
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
	var width := vertices.size()
	var image := Image.create_empty(width,FRAMES*2,false,Image.FORMAT_RGBAF)
	var bounds := base.get_aabb()
	for frame in range(FRAMES):
		var pose: ArrayMesh = rig._crowd_mesh(frame)
		var data := pose.surface_get_arrays(0)
		var pos: PackedVector3Array = data[Mesh.ARRAY_VERTEX]
		var normals: PackedVector3Array = data[Mesh.ARRAY_NORMAL]
		var tint: PackedColorArray = data[Mesh.ARRAY_COLOR]
		var order: PackedInt32Array = data[Mesh.ARRAY_INDEX]
		if order.size()!=indices.size():
			return {}
		# Map by triangle corner rather than assuming SurfaceTool deduplicates
		# identically in every pose. Reject incompatible maps.
		var mapped := PackedInt32Array()
		mapped.resize(width)
		mapped.fill(-1)
		for i in range(indices.size()):
			var dst := indices[i]
			var src := order[i]
			if mapped[dst]>=0 and mapped[dst]!=src:
				var prior := mapped[dst]
				if not pos[prior].is_equal_approx(pos[src]) or not normals[prior].is_equal_approx(normals[src]):
					return {}
			if not colors[dst].is_equal_approx(tint[src]):
				return {}
			mapped[dst] = src
		for i in range(width):
			var src := mapped[i]
			if src<0:
				return {}
			var p := pos[src]
			var n := normals[src]
			image.set_pixel(i,frame*2,Color(p.x,p.y,p.z,1))
			image.set_pixel(i,frame*2+1,Color(n.x,n.y,n.z,1))
		bounds = bounds.merge(pose.get_aabb())
	var result := ArrayMesh.new()
	result.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	var material := ShaderMaterial.new()
	material.shader = ShaderCode
	material.set_shader_parameter("poses",ImageTexture.create_from_image(image))
	result.surface_set_material(0,material)
	result.custom_aabb = bounds
	return {"mesh":result,"bounds":bounds,"image":image}
