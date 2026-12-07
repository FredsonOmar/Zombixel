extends RefCounted
const SHADER:=preload("res://cenas/prototipos/agua/campaign_canopy_drips.gdshader")
const MAX_PAIRS:=128
const MIN_FILL:=0.025
static func targets(grid: RefCounted) -> Dictionary:
	var result: Dictionary={}
	for i in grid.canopy_cells:
		var j: int=grid.canopy_targets[i]
		if not result.has(j): result[j]=[]
		result[j].append(i)
	return result
static func update_field(grid: RefCounted, routes: Dictionary, field: Image) -> Dictionary:
	var active: Dictionary={}
	field.fill(Color(0,0,0,0))
	for j: int in routes:
		var capacity:=0.0
		var volume:=0.0
		var height:=0.0
		for i: int in routes[j]:
			var c: float=grid.canopy_capacity[i]
			capacity+=c
			volume+=grid.canopy_water[i]
			height+=c*grid.canopy_shelter.get_pixel(i%grid.size.x,i/grid.size.x).r
		var fill:=volume/maxf(capacity,0.000000001)
		field.set_pixel(j%grid.size.x,j/grid.size.x,Color(fill,height/maxf(capacity,0.000000001),0,1))
		if fill>MIN_FILL: active[grid.layout.chunk_key(grid.center_at(j))]=true
	return active
static func select(routes: Dictionary) -> Array[int]:
	var keys:=routes.keys()
	keys.sort()
	var selected: Array[int]=[]
	var stride:=maxi(1,ceili(float(keys.size())/MAX_PAIRS))
	for i in range(0,keys.size(),stride): selected.append(keys[i])
	return selected
static func build(grid: RefCounted,key: Vector2i,material: ShaderMaterial,selected: Array[int]) -> MultiMeshInstance3D:
	var local: Array[int]=[]
	for j in selected:
		if grid.layout.chunk_key(grid.center_at(j))==key: local.append(j)
	var node:=MultiMeshInstance3D.new()
	node.name="CanopyDripVisual"
	var mm:=MultiMesh.new()
	mm.transform_format=MultiMesh.TRANSFORM_3D
	mm.use_custom_data=true
	var mesh:=QuadMesh.new()
	mesh.size=Vector2.ONE
	mm.mesh=mesh
	var copies:=mini(3,maxi(1,MAX_PAIRS/maxi(1,selected.size())))
	mm.instance_count=local.size()*copies*2
	var n:=0
	for j in local:
		var rng:=RandomNumberGenerator.new()
		rng.seed=int(grid.layout.seed_value)+j*7919
		for k in copies:
			var p: Vector2=grid.center_at(j)-grid.origin+Vector2(rng.randf_range(-0.13,0.13),rng.randf_range(-0.13,0.13))
			var phase:=rng.randf()
			var threshold:=lerpf(MIN_FILL,0.80,float(k)/float(copies))
			var pose:=Transform3D(Basis.IDENTITY,Vector3(p.x,grid.weather_bed[j],p.y))
			for kind in 2:
				mm.set_instance_transform(n,pose)
				mm.set_instance_custom_data(n,Color(phase,threshold,float(kind),0))
				n+=1
	node.multimesh=mm
	node.material_override=material
	node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.custom_aabb=mm.get_aabb().grow(8.0)
	return node
