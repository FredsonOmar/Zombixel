extends RefCounted
## Visual-only GPU animated instances. No physics bodies or per-drop CPU updates.
const SHADER := preload("res://cenas/prototipos/agua/campaign_rain_particles_v111.gdshader")
const MAX_SAMPLES := 1200
const MAX_EAVES := 256
const MAX_INSTANCES := MAX_SAMPLES*2+MAX_EAVES

# Shuffle once globally, so density and placement do not change with streaming.
static func select_cells(grid: RefCounted,fast_scan: bool=false) -> Dictionary:
	var candidates:=PackedInt32Array()
	if fast_scan:
		var exposed: PackedByteArray=grid.rain_exposed
		for i in exposed.size():
			if exposed[i]!=0: candidates.append(i)
	else:
		for i in grid.water.size():
			if grid.rain_exposed[i]!=0:
				candidates.append(i)
	var rng:=RandomNumberGenerator.new()
	rng.seed=int(grid.layout.seed_value)+roundi(grid.origin.x*41.0)+roundi(grid.origin.y*73.0)
	var chosen: Dictionary={}
	for i in mini(MAX_SAMPLES,candidates.size()):
		var j:=rng.randi_range(i,candidates.size()-1)
		var a:=candidates[i]
		candidates[i]=candidates[j]
		candidates[j]=a
		chosen[candidates[i]]=true
	return chosen

static func build(grid: RefCounted, key: Vector2i, material: ShaderMaterial, chosen: Dictionary,fast: bool=true,cold_fast: bool=false,direct_pack: bool=false,shared_quad: ArrayMesh=null) -> MultiMeshInstance3D:
	var cells: PackedInt32Array=grid.chunk_cells[key]
	var eaves: Array=grid.roof_weights.keys()
	eaves.sort()
	var roof_stride := maxi(1,ceili(float(eaves.size())/MAX_EAVES))
	var samples: Array[Vector4]=[]
	var metadata: Array[Color]=[]
	var direct:=fast and direct_pack
	var buffer:=PackedFloat32Array()
	var used:=0
	if direct:
		buffer.resize((mini(cells.size(),chosen.size())*2+ceili(float(eaves.size())/roof_stride))*16)
	var rng := RandomNumberGenerator.new()
	rng.seed=int(grid.layout.seed_value)+key.x*8317+key.y*131
	var origin: Vector2=grid.origin
	var width: int=grid.size.x
	var step: float=grid.DX
	var heights: PackedFloat64Array=grid.weather_bed
	for i in cells:
		if not chosen.has(i):
			continue
		var world: Vector2=(origin+Vector2(float(i%width)+0.5,float(i/width)+0.5)*step) if cold_fast else grid.center_at(i)
		var p: Vector2=world-origin+Vector2(rng.randf_range(-0.20,0.20),rng.randf_range(-0.20,0.20))
		var phase:=rng.randf()
		var threshold:=rng.randf()
		var h: float=heights[i] if cold_fast else grid.weather_bed[i]
		if direct:
			# Match Vector4/Color float32 conversion before writing the two instances.
			var pose:=Vector4(p.x,h,p.y,0)
			var color:=Color(phase,threshold,0,0)
			for layer in 2:
				var j:=used*16
				buffer[j]=1.0
				buffer[j+3]=pose.x
				buffer[j+5]=1.0
				buffer[j+7]=pose.y
				buffer[j+10]=1.0
				buffer[j+11]=pose.z
				buffer[j+12]=color.r
				buffer[j+13]=color.g
				buffer[j+14]=float(layer)*0.5
				used+=1
		else:
			samples.append(Vector4(p.x,h,p.y,0))
			metadata.append(Color(phase,threshold,0,0))
			samples.append(Vector4(p.x,h,p.y,0))
			metadata.append(Color(phase,threshold,0.5,0))
	# Filter once per patch; preserve original building order for equal-distance ties.
	var candidates: Array=grid.layout.buildings
	var filtered:=false
	if fast and not cold_fast:
		filtered=true
		candidates=[]
		var patch:=Rect2(Vector2(key)*grid.layout.CHUNK,Vector2.ONE*grid.layout.CHUNK)
		for b: Dictionary in grid.layout.buildings:
			var center:=Vector2(b.position.x,b.position.z)
			if Rect2(center-b.size*0.5,b.size).grow(2.0).intersects(patch,true):
				candidates.append(b)
	for j in range(0,eaves.size(),roof_stride):
		var i: int=eaves[j]
		var world: Vector2=grid.center_at(i)
		if grid.layout.chunk_key(world)!=key:
			continue
		# No building scan at all for patches without sampled eaves.
		if fast and cold_fast and not filtered:
			filtered=true
			candidates=[]
			var patch:=Rect2(Vector2(key)*grid.layout.CHUNK,Vector2.ONE*grid.layout.CHUNK)
			for b: Dictionary in grid.layout.buildings:
				var center:=Vector2(b.position.x,b.position.z)
				if Rect2(center-b.size*0.5,b.size).grow(2.0).intersects(patch,true):
					candidates.append(b)
		var p: Vector2=world-grid.origin
		var height: float=grid.layout.FLOOR_HEIGHT
		# Match the nearest existing building's approximate eave height.
		var nearest:=INF
		for b: Dictionary in candidates:
			var center:=Vector2(b.position.x,b.position.z)
			var rect:=Rect2(center-b.size*0.5,b.size)
			if not rect.grow(2.0).has_point(world):
				continue
			var d:=center.distance_squared_to(world)
			if d<nearest:
				nearest=d
				height=float(b.floors)*grid.layout.FLOOR_HEIGHT
		var pose:=Vector4(p.x,grid.weather_bed[i],p.y,0)
		var color:=Color(rng.randf(),rng.randf()*0.6,1,clampf(height/12.0,0.08,1.0))
		if direct:
			var slot:=used*16
			buffer[slot]=1.0
			buffer[slot+3]=pose.x
			buffer[slot+5]=1.0
			buffer[slot+7]=pose.y
			buffer[slot+10]=1.0
			buffer[slot+11]=pose.z
			buffer[slot+12]=color.r
			buffer[slot+13]=color.g
			buffer[slot+14]=color.b
			buffer[slot+15]=color.a
			used+=1
		else:
			samples.append(pose)
			metadata.append(color)
	var mm:=MultiMesh.new()
	mm.transform_format=MultiMesh.TRANSFORM_3D
	mm.use_custom_data=true
	var quad:=shared_quad if shared_quad!=null else make_quad()
	mm.mesh=quad
	mm.instance_count=used if direct else samples.size()
	if direct:
		buffer.resize(used*16)
		if used>0: mm.buffer=buffer
	elif fast and not samples.is_empty():
		buffer.resize(samples.size()*16)
		for i in samples.size():
			var p:=samples[i]
			var c:=metadata[i]
			var j:=i*16
			buffer[j]=1.0
			buffer[j+3]=p.x
			buffer[j+5]=1.0
			buffer[j+7]=p.y
			buffer[j+10]=1.0
			buffer[j+11]=p.z
			buffer[j+12]=c.r
			buffer[j+13]=c.g
			buffer[j+14]=c.b
			buffer[j+15]=c.a
		mm.buffer=buffer
	else:
		for i in samples.size():
			var p:=samples[i]
			mm.set_instance_transform(i,Transform3D(Basis.IDENTITY,Vector3(p.x,p.y,p.z)))
			mm.set_instance_custom_data(i,metadata[i])
	var node:=MultiMeshInstance3D.new()
	node.name="RainVisual"
	node.multimesh=mm
	node.material_override=material
	node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# GPU vertices move beyond the resting quad. Expand bounds for height and depth.
	var box:=mm.get_aabb()
	node.custom_aabb=box.grow(27.0)
	node.custom_aabb=AABB(node.custom_aabb.position,node.custom_aabb.size+Vector3(0,14,0))
	return node

static func make_quad() -> ArrayMesh:
	# Two sheets per instance: the original streak/ring and an optional crown.
	# The shader collapses the second sheet for non-splash instances.
	var arrays:=[]
	arrays.resize(Mesh.ARRAY_MAX)
	var verts:=PackedVector3Array()
	var uv:=PackedVector2Array()
	var uv2:=PackedVector2Array()
	var idx:=PackedInt32Array()
	for layer in 2:
		var start:=verts.size()
		verts.append_array(PackedVector3Array([Vector3(-0.5,-0.5,0),Vector3(0.5,-0.5,0),Vector3(-0.5,0.5,0),Vector3(0.5,0.5,0)]))
		uv.append_array(PackedVector2Array([Vector2(0,1),Vector2(1,1),Vector2(0,0),Vector2(1,0)]))
		for j in 4: uv2.append(Vector2(float(layer),0))
		idx.append_array(PackedInt32Array([start,start+2,start+1,start+1,start+2,start+3]))
	arrays[Mesh.ARRAY_VERTEX]=verts
	arrays[Mesh.ARRAY_TEX_UV]=uv
	arrays[Mesh.ARRAY_TEX_UV2]=uv2
	arrays[Mesh.ARRAY_INDEX]=idx
	var quad:=ArrayMesh.new()
	quad.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	return quad
