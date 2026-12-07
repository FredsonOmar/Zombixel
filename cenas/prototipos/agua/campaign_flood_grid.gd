extends RefCounted
## Bounded hydraulic window in campaign world coordinates. Its state is independent
## of rendered chunks. Closed outer boundary; no implicit water loss at chunk seams.
const DX := 0.5
const AREA := DX * DX
const STEP := 0.1
const INFILTRATION := 0.000015
const ROAD_INFILTRATION := 0.0000008
const MAX_RAIN_MM_H := 500.0
const MAX_DRAIN_M3_S := 0.25
var rain_exposed := PackedByteArray()
var paved := PackedByteArray()
var weather_bed := PackedFloat64Array()
var weather_surface := false
# V33 subgrid relief and roof collection are explicit, reproducible model options.
var natural_weather := true
var natural_bed := PackedFloat64Array()
var roof_targets := PackedInt32Array()
var roof_weights: Dictionary = {}
var roof_unrouted_cells := 0
var roof_rain_total := 0.0
var roof_out_total := 0.0
var rain_rate := 0.0
var rain_total := 0.0
var drained_total := 0.0
var weather_remainder := 0.0
var drains: Dictionary = {}
var layout: RefCounted
var origin: Vector2
var size: Vector2i
var bed := PackedFloat64Array()
var water := PackedFloat64Array()
var delta := PackedFloat64Array()
var wetness := PackedFloat32Array()
var solid := PackedByteArray()
var chunk_cells: Dictionary = {}
var faces: Array[Vector2i] = []
var seam_faces: Dictionary = {}
var resident: Dictionary = {}
var input_total := 0.0
var infiltrated := 0.0
var seam_transfer := 0.0
var wall_cells := 0
var bank_cells := 0

func _init(world: RefCounted, at: Vector2, dimensions: Vector2i) -> void:
	assert(dimensions.x>0 and dimensions.y>0 and dimensions.x*dimensions.y<=16384)
	assert(at.is_equal_approx((at/DX).round()*DX))
	layout=world
	origin=at
	size=dimensions
	assert(layout.bounds.encloses(Rect2(origin,Vector2(size)*DX)))
	var n := size.x*size.y
	bed.resize(n)
	water.resize(n)
	delta.resize(n)
	wetness.resize(n)
	solid.resize(n)
	rain_exposed.resize(n)
	paved.resize(n)
	weather_bed.resize(n)
	natural_bed.resize(n)
	roof_targets.resize(n)
	roof_targets.fill(-2)
	var walls: Array[Rect2] = []
	var roofs: Array[Rect2] = []
	var roads: Array[Rect2] = []
	var window := Rect2(origin,Vector2(size)*DX)
	for building: Dictionary in layout.buildings:
		var center := Vector2(building.position.x,building.position.z)
		if not Rect2(center-building.size*0.5,building.size).grow(1.0).intersects(window):
			continue
		roofs.append(Rect2(center-building.size*0.5,building.size))
		for wall: Dictionary in building.walls:
			if int(wall.floor)==0:
				walls.append(Rect2(center+wall.rect.position,wall.rect.size))
	var channels: Array[Rect2] = []
	for body: Dictionary in layout.water:
		if body.type=="drainage_channel" and body.rect.intersects(window):
			channels.append(body.rect)
	var tree_points: Array[Vector2] = []
	var first: Vector2i=layout.chunk_key(window.position)
	var last: Vector2i=layout.chunk_key(window.end-Vector2.ONE*0.001)
	for cz in range(first.y,last.y+1):
		for cx in range(first.x,last.x+1):
			for road: Dictionary in layout.chunk_data(Vector2i(cx,cz)).roads:
				if road.get("type","road") != "trail":
					var rect := Rect2(road.a,Vector2.ZERO).expand(road.b).grow(float(road.width)*0.5)
					if rect.intersects(window) and not roads.has(rect):
						roads.append(rect)
			for tree: Vector3 in layout.vegetation_data(Vector2i(cx,cz)):
				if window.grow(1.0).has_point(Vector2(tree.x,tree.z)):
					tree_points.append(Vector2(tree.x,tree.z))
	var micro := FastNoiseLite.new()
	micro.seed=int(layout.seed_value)
	micro.frequency=0.31
	micro.fractal_octaves=2
	for z in range(size.y):
		for x in range(size.x):
			var i := z*size.x+x
			var p := center_at(i)
			var cell := Rect2(p-Vector2.ONE*DX*0.5,Vector2.ONE*DX)
			var key: Vector2i=layout.chunk_key(p)
			if not chunk_cells.has(key):
				chunk_cells[key]=PackedInt32Array()
			var indices: PackedInt32Array=chunk_cells[key]
			indices.append(i)
			chunk_cells[key]=indices
			bed[i]=layout.height_at(p)
			for channel in channels:
				if channel.intersects(cell):
					if channel.grow(-0.24).encloses(cell):
						bed[i]=-0.65 # actual streamed ChannelBed top
					else:
						solid[i]=1
						bank_cells+=1
			for wall in walls:
				if cell.intersects(wall):
					solid[i]=1
					wall_cells+=1
					break
			for tree in tree_points:
				if cell.grow(0.20).has_point(tree):
					solid[i]=1
					break
			for cliff: Rect2 in layout.cliffs:
				if cell.intersects(cliff):
					solid[i]=1
			if solid[i]==0:
				rain_exposed[i]=1
				for roof in roofs:
					if roof.has_point(p):
						rain_exposed[i]=0
						break
				for road in roads:
					if road.has_point(p):
						paved[i]=1
						break
			weather_bed[i]=maxf(bed[i],0.012) if paved[i]!=0 else bed[i]
			# Nonnegative virtual micro-ridges represent subgrid storage contrast;
			# never lower the optical surface beneath the actual opaque ground.
			var noise := clampf(0.5+0.7*micro.get_noise_2d(p.x,p.y),0.0,1.0)
			natural_bed[i]=weather_bed[i]+noise*(0.009 if paved[i]!=0 else 0.018)
	_build_roof_routes(roofs)
	for z in range(size.y):
		for x in range(size.x):
			var i := z*size.x+x
			if x+1<size.x:
				_add_face(i,i+1)
			if z+1<size.y:
				_add_face(i,i+size.x)

# Approximate drainage toward the nearest rectangular eave, not an invented gutter.
# A roof cell whose eave is outside the domain is accounted as an external outlet.
func _build_roof_routes(roofs: Array[Rect2]) -> void:
	for i in range(water.size()):
		var p := center_at(i)
		for roof in roofs:
			if not roof.has_point(p):
				continue
			var edges := [p-roof.position,roof.end-p]
			var distance := INF
			var eave := p
			for side in range(4):
				var d: float=edges[side/2][side%2]
				if d<distance:
					distance=d
					eave=p
					if side==0: eave.x=roof.position.x-DX
					elif side==1: eave.y=roof.position.y-DX
					elif side==2: eave.x=roof.end.x+DX
					else: eave.y=roof.end.y+DX
			var target := -1
			var local := (eave-origin)/DX
			if Rect2(Vector2.ZERO,Vector2(size)).has_point(local):
				var base := Vector2i(local.floor())
				var best := INF
				for z in range(maxi(0,base.y-3),mini(size.y,base.y+4)):
					for x in range(maxi(0,base.x-3),mini(size.x,base.x+4)):
						var j := z*size.x+x
						if rain_exposed[j]==0:
							continue
						var dist := center_at(j).distance_squared_to(eave)
						if dist<best and dist<=2.25:
							best=dist
							target=j
			roof_targets[i]=target
			if target>=0:
				roof_weights[target]=int(roof_weights.get(target,0))+1
			else:
				roof_unrouted_cells+=1
			break

func center_at(i: int) -> Vector2:
	return origin+Vector2(float(i%size.x)+0.5,float(i/size.x)+0.5)*DX

func _add_face(a: int,b: int) -> void:
	if solid[a]!=0 or solid[b]!=0:
		return
	var face := Vector2i(a,b)
	faces.append(face)
	if layout.chunk_key(center_at(a))!=layout.chunk_key(center_at(b)):
		seam_faces[face]=true

func inject(i: int, volume: float) -> bool:
	if i<0 or i>=water.size() or solid[i]!=0 or volume<0.0 or not is_finite(volume):
		return false
	water[i]+=volume
	input_total+=volume
	return true

func advance(dt: float) -> void:
	if not is_finite(dt) or dt<=0.0:
		return
	var count := ceili(dt/STEP)
	var sub := dt/float(count)
	for k in range(count):
		_step(sub,false)

func set_rainfall(mm_per_hour: float) -> bool:
	if not is_finite(mm_per_hour) or mm_per_hour<0.0 or mm_per_hour>MAX_RAIN_MM_H:
		return false
	rain_rate=mm_per_hour
	return true

func set_drain(cell: int, capacity_m3_s: float) -> bool:
	if cell<0 or cell>=water.size() or solid[cell]!=0 or not is_finite(capacity_m3_s) or capacity_m3_s<0.0 or capacity_m3_s>MAX_DRAIN_M3_S:
		return false
	if capacity_m3_s==0.0:
		drains.erase(cell)
	else:
		drains[cell]=capacity_m3_s
	return true

# Fixed 100 ms simulated steps; substep remainder retained across frames.
# Reject oversized calls, rather than silently discarding elapsed time.
func advance_weather(dt: float) -> int:
	if not is_finite(dt) or dt<0.0 or dt>1.0:
		return -1
	weather_remainder+=dt
	var steps := floori((weather_remainder+0.000000001)/STEP)
	weather_remainder=maxf(0.0,weather_remainder-steps*STEP)
	if steps>0:
		weather_surface=true
	for k in range(steps):
		_step(STEP,true)
	return steps

func surface_bed(i: int) -> float:
	return (natural_bed[i] if natural_weather else weather_bed[i]) if weather_surface else bed[i]

func _step(sub: float, weather: bool) -> void:
	var floor_heights := (natural_bed if natural_weather else weather_bed) if weather_surface else bed
	if weather and rain_rate>0.0:
		var amount := rain_rate*0.001/3600.0*AREA*sub
		for i in range(water.size()):
			if rain_exposed[i]!=0:
				water[i]+=amount
				rain_total+=amount
				input_total+=amount
				wetness[i]=maxf(wetness[i],clampf(rain_rate/20.0,0.0,1.0))
		if natural_weather:
			var roof_amount := 0.0
			for target in roof_weights:
				var runoff := amount*int(roof_weights[target])
				water[target]+=runoff
				roof_amount+=runoff
				wetness[target]=1.0
			var outside := amount*roof_unrouted_cells
			roof_out_total+=outside
			roof_amount+=outside
			roof_rain_total+=roof_amount
			rain_total+=roof_amount
			input_total+=roof_amount
	delta.fill(0.0)
	for face in faces:
		var a := face.x
		var b := face.y
		var h := floor_heights[a]+water[a]/AREA-floor_heights[b]-water[b]/AREA
		if absf(h)<0.000000001:
			continue
		var donor := a if h>0 else b
		var receiver := b if h>0 else a
		if water[donor]<=0.0:
			continue
		var amount := minf(water[donor]*0.25,0.65*pow(water[donor]/AREA,1.5)*sqrt(absf(h)/DX)*DX*sub)
		delta[donor]-=amount
		delta[receiver]+=amount
		if seam_faces.has(face):
			seam_transfer+=amount
	for i in range(water.size()):
		water[i]+=delta[i]
		var rate := ROAD_INFILTRATION if weather and paved[i]!=0 else INFILTRATION
		var seep := minf(water[i],rate*AREA*sub)
		water[i]-=seep
		infiltrated+=seep
		if weather and drains.has(i):
			var outflow := minf(maxf(0.0,water[i]-0.002*AREA),float(drains[i])*sub)
			water[i]-=outflow
			drained_total+=outflow
		wetness[i]=maxf(wetness[i]*exp(-sub/150.0),smoothstep(0.001,0.018,water[i]/AREA))

# Residency is only a consumer of state, not the owner of simulation data.
func set_resident(keys: Array) -> void:
	resident.clear()
	for key in keys:
		if chunk_cells.has(key):
			resident[key]=true

func render_snapshot(key: Vector2i) -> Dictionary:
	if not resident.has(key):
		return {}
	var cells: PackedInt32Array=chunk_cells[key]
	var positions := PackedVector2Array()
	var heights := PackedFloat32Array()
	var depths := PackedFloat32Array()
	var moisture := PackedFloat32Array()
	var blocked := PackedByteArray()
	for i in cells:
		positions.append(center_at(i))
		heights.append(surface_bed(i))
		depths.append(water[i]/AREA)
		moisture.append(wetness[i])
		blocked.append(solid[i])
	return {"positions":positions,"heights":heights,"depths":depths,"moisture":moisture,"solid":blocked}

func diagnostics() -> Dictionary:
	var stored := 0.0
	var blocked := 0.0
	var wet := 0
	var min_volume := INF
	for i in range(water.size()):
		stored+=water[i]
		min_volume=minf(min_volume,water[i])
		if solid[i]!=0:
			blocked+=water[i]
		elif water[i]/AREA>0.002:
			wet+=1
	return {"stored_m3":stored,"input_m3":input_total,"infiltrated_m3":infiltrated,"rain_m3":rain_total,"drained_m3":drained_total,"roof_rain_m3":roof_rain_total,"roof_out_m3":roof_out_total,"error_m3":stored+infiltrated+drained_total+roof_out_total-input_total,"solid_m3":blocked,"minimum_m3":min_volume,"wet_cells":wet,"seam_faces":seam_faces.size(),"seam_transfer_m3":seam_transfer,"wall_cells":wall_cells,"bank_cells":bank_cells,"chunks":chunk_cells.size()}

func diagnostic_image() -> Image:
	var img := Image.create_empty(size.x,size.y,false,Image.FORMAT_RGB8)
	for i in range(water.size()):
		var base := Color(0.36,0.31,0.22).lerp(Color(0.15,0.12,0.09),wetness[i]*0.55)
		var color := base.lerp(Color(0.03,0.47,0.66),smoothstep(0.001,0.055,water[i]/AREA))
		if solid[i]!=0:
			color=Color(0.72,0.65,0.53)
		img.set_pixel(i%size.x,i/size.x,color)
	img.resize(size.x*12,size.y*12,Image.INTERPOLATE_NEAREST)
	return img


# Versioned, self-contained state for the same generated hydraulic window.
func export_state() -> Dictionary:
	return {"version":3,"natural_weather":natural_weather,"roof_rain":roof_rain_total,"roof_out":roof_out_total,"weather_surface":weather_surface,"rain_total":rain_total,"drained_total":drained_total,"rain_rate":rain_rate,"weather_remainder":weather_remainder,"drains":drains.duplicate(),"seed":layout.seed_value,"generation":layout.generation_version,"origin":origin,"size":size,"bed":bed.duplicate(),"solid":solid.duplicate(),"water":water.duplicate(),"wetness":wetness.duplicate(),"input":input_total,"infiltrated":infiltrated,"seam":seam_transfer}

func restore_state(state: Dictionary) -> bool:
	if state.get("version") not in [1,2,3] or state.get("seed")!=layout.seed_value or state.get("generation")!=layout.generation_version or state.get("origin")!=origin or state.get("size")!=size:
		return false
	if state.get("bed")!=bed or state.get("solid")!=solid:
		return false
	var w: Variant=state.get("water")
	var m: Variant=state.get("wetness")
	if not w is PackedFloat64Array or not m is PackedFloat32Array or w.size()!=water.size() or m.size()!=wetness.size():
		return false
	for key in ["input","infiltrated","seam"]:
		if not state.get(key) is float or not is_finite(state[key]) or state[key]<0.0:
			return false
	var rain: float=0.0
	var drained: float=0.0
	var rate: float=0.0
	var remainder: float=0.0
	var outlets: Dictionary={}
	var use_weather_bed := false
	if state.version>=2:
		if not state.get("weather_surface") is bool:
			return false
		use_weather_bed=state.weather_surface
		for key in ["rain_total","drained_total","rain_rate","weather_remainder"]:
			if not state.get(key) is float or not is_finite(state[key]) or state[key]<0.0:
				return false
		rain=state.rain_total
		drained=state.drained_total
		rate=state.rain_rate
		remainder=state.weather_remainder
		if rain>state.input or rate>MAX_RAIN_MM_H or remainder>=STEP or not state.get("drains") is Dictionary:
			return false
		outlets=state.drains
		for i in outlets:
			if not i is int or i<0 or i>=water.size() or solid[i]!=0 or not outlets[i] is float or not is_finite(outlets[i]) or outlets[i]<=0.0 or outlets[i]>MAX_DRAIN_M3_S:
				return false
	var roof_rain := 0.0
	var roof_out := 0.0
	var natural := false
	if state.version==3:
		if not state.get("natural_weather") is bool:
			return false
		natural=state.natural_weather
		for key in ["roof_rain","roof_out"]:
			if not state.get(key) is float or not is_finite(state[key]) or state[key]<0.0:
				return false
		roof_rain=state.roof_rain
		roof_out=state.roof_out
		if roof_out>roof_rain or roof_rain>rain or (not natural and roof_rain>0.0):
			return false
	var total := 0.0
	for i in range(w.size()):
		if not is_finite(w[i]) or w[i]<0.0 or (solid[i]!=0 and w[i]!=0.0) or not is_finite(m[i]) or m[i]<0.0 or m[i]>1.0:
			return false
		total+=w[i]
	if absf(total+state.infiltrated+drained+roof_out-state.input)>maxf(0.000001,state.input*0.000000001):
		return false
	water=w.duplicate()
	wetness=m.duplicate()
	input_total=state.input
	infiltrated=state.infiltrated
	seam_transfer=state.seam
	rain_total=rain
	drained_total=drained
	rain_rate=rate
	weather_remainder=remainder
	drains=outlets.duplicate()
	weather_surface=use_weather_bed
	natural_weather=natural
	roof_rain_total=roof_rain
	roof_out_total=roof_out
	return true

func write_state(path: String) -> bool:
	var file := FileAccess.open(path,FileAccess.WRITE)
	if file==null:
		return false
	file.store_var(export_state(),false)
	file.flush()
	var ok := file.get_error()==OK
	file.close()
	return ok

func read_state(path: String) -> bool:
	var file := FileAccess.open(path,FileAccess.READ)
	if file==null or file.get_length()>1024*1024:
		return false
	var data: Variant=file.get_var(false)
	return file.get_error()==OK and data is Dictionary and restore_state(data)
