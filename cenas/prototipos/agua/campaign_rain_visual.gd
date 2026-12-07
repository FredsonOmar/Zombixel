extends RefCounted
## Visual-only GPU animated instances. No physics bodies or per-drop CPU updates.
const SHADER := preload("res://cenas/prototipos/agua/campaign_rain_particles.gdshader")
const MAX_SAMPLES := 1200
const MAX_EAVES := 256
const MAX_INSTANCES := MAX_SAMPLES*2+MAX_EAVES

# Shuffle once globally, so density and placement do not change with streaming.
static func select_cells(grid: RefCounted) -> Dictionary:
	var candidates:=PackedInt32Array()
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

static func build(grid: RefCounted, key: Vector2i, material: ShaderMaterial, chosen: Dictionary) -> MultiMeshInstance3D:
	var cells: PackedInt32Array=grid.chunk_cells[key]
	var eaves: Array=grid.roof_weights.keys()
	eaves.sort()
	var roof_stride := maxi(1,ceili(float(eaves.size())/MAX_EAVES))
	var samples: Array[Vector4]=[]
	var metadata: Array[Color]=[]
	var rng := RandomNumberGenerator.new()
	rng.seed=int(grid.layout.seed_value)+key.x*8317+key.y*131
	for i in cells:
		if not chosen.has(i):
			continue
		var p: Vector2=grid.center_at(i)-grid.origin+Vector2(rng.randf_range(-0.20,0.20),rng.randf_range(-0.20,0.20))
		var phase:=rng.randf()
		var threshold:=rng.randf()
		var h: float=grid.weather_bed[i]
		samples.append(Vector4(p.x,h,p.y,0))
		metadata.append(Color(phase,threshold,0,0))
		samples.append(Vector4(p.x,h,p.y,0))
		metadata.append(Color(phase,threshold,0.5,0))
	for j in range(0,eaves.size(),roof_stride):
		var i: int=eaves[j]
		if grid.layout.chunk_key(grid.center_at(i))!=key:
			continue
		var p: Vector2=grid.center_at(i)-grid.origin
		var height: float=grid.layout.FLOOR_HEIGHT
		# Match the nearest existing building's approximate eave height.
		var nearest:=INF
		for b: Dictionary in grid.layout.buildings:
			var center:=Vector2(b.position.x,b.position.z)
			var rect:=Rect2(center-b.size*0.5,b.size)
			if not rect.grow(2.0).has_point(grid.center_at(i)):
				continue
			var d:=center.distance_squared_to(grid.center_at(i))
			if d<nearest:
				nearest=d
				height=float(b.floors)*grid.layout.FLOOR_HEIGHT
		samples.append(Vector4(p.x,grid.weather_bed[i],p.y,0))
		metadata.append(Color(rng.randf(),rng.randf()*0.6,1,clampf(height/12.0,0.08,1.0)))
	var mm:=MultiMesh.new()
	mm.transform_format=MultiMesh.TRANSFORM_3D
	mm.use_custom_data=true
	var quad:=QuadMesh.new()
	quad.size=Vector2.ONE
	mm.mesh=quad
	mm.instance_count=samples.size()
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
