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
const CANOPY:=preload("res://cenas/prototipos/agua/campaign_rain_shelter.gd")
const CANOPY_CAPACITY_M:=0.0006
const CANOPY_DRAIN_SECONDS:=45.0
var canopy_enabled:=false
var canopy_water:=PackedFloat64Array()
var canopy_capacity:=PackedFloat64Array()
var canopy_coverage:=PackedFloat32Array()
var canopy_targets:=PackedInt32Array()
var canopy_cells:=PackedInt32Array()
var canopy_shelter: Image
var rain_exposed := PackedByteArray()
var paved := PackedByteArray()
var weather_bed := PackedFloat64Array()
var weather_surface := false
# V33 subgrid relief and roof collection are explicit, reproducible model options.
var natural_weather := true
# V35 opt-in: pore storage is a subset of cumulative infiltration.
const SOIL_CAPACITY_M := 0.018
const SOIL_PERCOLATION_M_S := 0.0000015
var soil_weather := false
var soil_water := PackedFloat64Array()
var soil_capacity := PackedFloat64Array()
var distributed_drains: Dictionary = {}
var distributed_out := 0.0
var wind := Vector2.ZERO
var storm_enabled := false
var storm_peak := 0.0
var storm_duration := 0.0
var storm_elapsed := 0.0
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
# Diagnostic transport velocity from actual conservative face fluxes.
var flow := PackedVector2Array()
var contact_enabled := false
# V40 optional conservative suspended/settled sediment tracer (kg).
var sediment_enabled := false
var suspended := PackedFloat64Array()
var settled := PackedFloat64Array()
var sediment_delta := PackedFloat64Array()
var foam_mass := PackedFloat64Array() # visual scalar times water volume, not physical mass
var foam_delta := PackedFloat64Array()
var sediment_input := 0.0
var sediment_out := 0.0
var wetness := PackedFloat32Array()
var solid := PackedByteArray()
var chunk_cells: Dictionary = {}
var _faces: Array[Vector2i] = []
# Preserve the public mutable Array API. Once an alias escapes, even a
# read-only use is conservatively treated as a possible future edit.
var _native_faces_exposed:=false
var _native_face_dimensions:=Vector2i.ZERO
var faces: Array[Vector2i]:
	get:
		_native_faces_exposed=true
		return _faces
	set(value):
		_native_faces_exposed=true
		_faces=value
var seam_faces: Dictionary = {}
var resident: Dictionary = {}
var input_total := 0.0
var infiltrated := 0.0
var seam_transfer := 0.0
var wall_cells := 0
var bank_cells := 0
# Opt-in timing only; not serialized.
var profile_weather:=false
var fast_solver:=true
var fast_cell_updates:=true
var fast_wet_updates:=true
var fast_face_terms:=true
var fast_face_guards:=true
var fast_empty_mobile_transport:=true
var fast_specialized_faces:=true
var fast_clear_faces:=true
var fast_specialized_cells:=true
var specialized_cell_steps:=0
var clear_face_steps:=0
var specialized_face_steps:=0
var empty_mobile_steps:=0
var fast_seam_filter:=false
var fast_inline_infiltration:=true
var fast_tracer_endpoints:=false
var fast_empty_entrainment:=false
var fast_soil_locals:=true
var fast_drain_guards:=true
var fast_rain_scan:=false
var fast_quiescent_window:=true
var fast_dry_faces:=true
var fast_dry_cells:=true
var fast_wetness_only:=true
var fast_single_wetness_write:=true
var fast_sparse_faces:=false
var fast_block_faces:=false
var fast_ordered_faces:=false
var fast_native_face_proof:=false
var native_face_proof_steps:=0
var ordered_face_key: Array[Vector2i]=[]
var ordered_face_valid:=false
var ordered_face_dimensions:=Vector2i.ZERO
var ordered_face_cell_count:=0
var ordered_face_checks:=0
var ordered_face_steps:=0
var ordered_face_candidates:=0
var ordered_face_rejects:=0
var fast_block_preflight:=false
var block_preflight_checks:=0
var block_preflight_rejects:=0
var block_face_steps:=0
var block_face_candidates:=0
var block_face_builds:=0
var block_face_fallbacks:=0
var block_face_key: Array[Vector2i]=[]
var block_face_bounds: Array[Vector2i]=[]
var sparse_face_steps:=0
var sparse_face_candidates:=0
var sparse_face_key: Array[Vector2i]=[]
var sparse_face_slots:=PackedInt32Array()
var sparse_face_index_valid:=false
var single_wetness_steps:=0
var wetness_only_steps:=0
var dry_cell_steps:=0
var dry_face_steps:=0
var quiescent_steps:=0
var rain_mask_key:=PackedByteArray()
var exposed_rain_cells:=PackedInt32Array()
var seam_key: Dictionary={}
var seam_origins:=PackedByteArray()
var fast_foam_shelter:=true
var foam_solid_key:=PackedByteArray()
var foam_sheltered:=PackedByteArray()
var face_power:=PackedFloat64Array()
var profile_step_phases:=false
var phase_rain_us:=0
var phase_faces_us:=0
var phase_cells_us:=0
var last_weather_us:=0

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
	face_power.resize(n)
	delta.resize(n)
	flow.resize(n)
	suspended.resize(n)
	settled.resize(n)
	sediment_delta.resize(n)
	foam_mass.resize(n)
	foam_delta.resize(n)
	wetness.resize(n)
	solid.resize(n)
	rain_exposed.resize(n)
	paved.resize(n)
	weather_bed.resize(n)
	natural_bed.resize(n)
	soil_water.resize(n)
	soil_capacity.resize(n)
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
			if solid[i]==0 and paved[i]==0:
				soil_capacity[i]=SOIL_CAPACITY_M*AREA*lerpf(0.65,1.35,noise)
	_build_roof_routes(roofs)
	_build_canopy_routes()
	for z in range(size.y):
		for x in range(size.x):
			var i := z*size.x+x
			if x+1<size.x:
				_add_face(i,i+1)
			if z+1<size.y:
				_add_face(i,i+size.x)
	_native_face_dimensions=size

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

func _build_canopy_routes() -> void:
	canopy_water.resize(water.size())
	canopy_capacity.resize(water.size())
	canopy_coverage.resize(water.size())
	canopy_targets.resize(water.size())
	canopy_targets.fill(-1)
	canopy_shelter=CANOPY.build(self)
	for i in water.size():
		var c:=canopy_shelter.get_pixel(i%size.x,i/size.x)
		if rain_exposed[i]==0 or c.a>0.5 or c.b<=0.01: continue
		canopy_coverage[i]=c.b
		canopy_capacity[i]=CANOPY_CAPACITY_M*AREA*c.b
		canopy_cells.append(i)
	for i in canopy_cells:
		var x:=i%size.x
		var z:=i/size.x
		var best:=INF
		var target:=i
		# Prefer nearby exposed canopy margins, but keep water in the window.
		for dz in range(-2,3):
			for dx in range(-2,3):
				if x+dx<0 or x+dx>=size.x or z+dz<0 or z+dz>=size.y: continue
				var j: int=(z+dz)*size.x+x+dx
				if rain_exposed[j]==0: continue
				var score:=float(dx*dx+dz*dz)*0.12+canopy_coverage[j]
				if score<best:
					best=score
					target=j
		canopy_targets[i]=target

func canopy_stored() -> float:
	var total:=0.0
	for i in canopy_cells: total+=canopy_water[i]
	return total

func enable_canopy_weather() -> bool:
	if not natural_weather: return false
	canopy_enabled=true
	return true

func _release_canopy(sub: float) -> void:
	var fraction:=1.0-exp(-sub/CANOPY_DRAIN_SECONDS)
	for i in canopy_cells:
		var released:=canopy_water[i]*fraction
		if canopy_water[i]-released<0.000000000001: released=canopy_water[i]
		canopy_water[i]-=released
		var target:=canopy_targets[i]
		water[target]+=released
		if released>0.0: wetness[target]=maxf(wetness[target],smoothstep(0.0,0.00001,released))

func center_at(i: int) -> Vector2:
	return origin+Vector2(float(i%size.x)+0.5,float(i/size.x)+0.5)*DX

func _add_face(a: int,b: int) -> void:
	if _native_face_dimensions!=Vector2i.ZERO: _native_faces_exposed=true
	if solid[a]!=0 or solid[b]!=0:
		return
	var face := Vector2i(a,b)
	_faces.append(face)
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

# Experimental low points along paved edges, not authored storm sewer locations.
func enable_soil_weather() -> bool:
	if not natural_weather:
		return false
	soil_weather=true
	distributed_drains.clear()
	var candidates: Array[int]=[]
	for i in water.size():
		if paved[i]==0 or rain_exposed[i]==0:
			continue
		var x:=i%size.x
		var z:=i/size.x
		if x==0 or x==size.x-1 or z==0 or z==size.y-1:
			continue
		if paved[i-1]==0 or paved[i+1]==0 or paved[i-size.x]==0 or paved[i+size.x]==0:
			candidates.append(i)
	candidates.sort_custom(func(a: int,b: int) -> bool: return natural_bed[a]<natural_bed[b])
	var chosen: Array[int]=[]
	for i in candidates:
		var separated:=true
		for j in chosen:
			if center_at(i).distance_to(center_at(j))<6.0:
				separated=false
				break
		if separated:
			chosen.append(i)
			distributed_drains[i]=0.0015
		if chosen.size()>=64:
			break
	return true

func set_wind(value: Vector2) -> bool:
	if not value.is_finite() or value.length()>20.0:
		return false
	wind=value
	return true

# Smooth deterministic storm envelope in simulated seconds, not real-world forecast.
func start_storm(peak_mm_h: float,duration: float,wind_m_s: Vector2) -> bool:
	if not soil_weather or not is_finite(peak_mm_h) or peak_mm_h<0.0 or peak_mm_h>MAX_RAIN_MM_H or not is_finite(duration) or duration<10.0 or duration>86400.0 or not set_wind(wind_m_s):
		return false
	storm_peak=peak_mm_h
	storm_duration=duration
	storm_elapsed=0.0
	storm_enabled=true
	rain_rate=0.0
	return true

func saturation(i: int) -> float:
	return clampf(soil_water[i]/soil_capacity[i],0.0,1.0) if soil_capacity[i]>0.0 else 0.0

func set_rainfall(mm_per_hour: float) -> bool:
	if not is_finite(mm_per_hour) or mm_per_hour<0.0 or mm_per_hour>MAX_RAIN_MM_H:
		return false
	rain_rate=mm_per_hour
	storm_enabled=false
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
	var profile_start:=Time.get_ticks_usec() if profile_weather else 0
	weather_remainder+=dt
	var steps := floori((weather_remainder+0.000000001)/STEP)
	weather_remainder=maxf(0.0,weather_remainder-steps*STEP)
	if steps>0:
		weather_surface=true
	for k in range(steps):
		if storm_enabled:
			storm_elapsed=minf(storm_duration,storm_elapsed+STEP)
			var t:=storm_elapsed/storm_duration
			rain_rate=storm_peak*smoothstep(0.0,0.18,t)*(1.0-smoothstep(0.65,1.0,t))*(0.82+0.18*sin(t*31.0))
			if storm_elapsed>=storm_duration-0.000000001:
				storm_elapsed=storm_duration
				storm_enabled=false
				rain_rate=0.0
		_step(STEP,true)
	if profile_weather: last_weather_us=Time.get_ticks_usec()-profile_start
	return steps

func enable_sediments() -> void:
	sediment_enabled=true

func add_sediment(i: int,kg: float) -> bool:
	if not sediment_enabled or i<0 or i>=water.size() or solid[i]!=0 or not is_finite(kg) or kg<0.0 or kg>100.0:
		return false
	settled[i]+=kg
	sediment_input+=kg
	return true

func sediment_concentration(i: int) -> float:
	return suspended[i]/maxf(water[i],0.000001)

func foam_fraction(i: int) -> float:
	return clampf(foam_mass[i]/maxf(water[i],0.000001),0.0,1.0)

# Illustrative foam retention in sheltered wet cells bordering solid obstacles.
# Derived from the existing solid mask, so no new checkpoint fields are needed.
func foam_lifetime(i: int,speed: float) -> float:
	var x:=i%size.x
	var z:=i/size.x
	var adjacent: bool=(x>0 and solid[i-1]!=0) or (x+1<size.x and solid[i+1]!=0) or (z>0 and solid[i-size.x]!=0) or (z+1<size.y and solid[i+size.x]!=0)
	if not adjacent or solid[i]!=0: return 4.0
	return lerpf(4.0,6.0,1.0-smoothstep(0.06,0.35,speed))

# Derived only from the current obstacle mask; never serialized.
func _refresh_foam_shelter() -> void:
	if foam_solid_key==solid and foam_sheltered.size()==solid.size(): return
	foam_solid_key=solid.duplicate()
	foam_sheltered.resize(solid.size())
	for i in solid.size():
		var x:=i%size.x
		var z:=i/size.x
		var adjacent: bool=(x>0 and solid[i-1]!=0) or (x+1<size.x and solid[i+1]!=0) or (z>0 and solid[i-size.x]!=0) or (z+1<size.y and solid[i+size.x]!=0)
		foam_sheltered[i]=int(adjacent and solid[i]==0)


func _remove_tracers(i: int,amount: float,drain: bool) -> void:
	if not sediment_enabled or amount<=0.0:
		return
	var fraction:=clampf(amount/maxf(water[i],0.000000000001),0.0,1.0)
	var removed:=suspended[i]*fraction
	suspended[i]-=removed
	if drain:
		sediment_out+=removed
	else:
		# Infiltration filters the particles back onto the bed.
		settled[i]+=removed
	foam_mass[i]*=1.0-fraction

func surface_bed(i: int) -> float:
	return (natural_bed[i] if natural_weather else weather_bed[i]) if weather_surface else bed[i]

# Keep face indices in the original traversal order, even at chunk seams.
# Cache the actual topology rather than deriving faces from the solid mask.
func _sparse_faces(internal: bool=false) -> Array[Vector2i]:
	var n:=water.size()
	if sparse_face_key!=_faces or sparse_face_slots.size()!=n*4:
		sparse_face_key=_faces.duplicate()
		sparse_face_slots.resize(n*4)
		sparse_face_slots.fill(-1)
		sparse_face_index_valid=true
		for j in _faces.size():
			var face:=_faces[j]
			for endpoint in [face.x,face.y]:
				var slot: int=endpoint*4
				var limit:=slot+4
				while slot<limit and sparse_face_slots[slot]!=-1: slot+=1
				if slot==limit:
					sparse_face_index_valid=false
					return _faces if internal else faces
				sparse_face_slots[slot]=j
	if not sparse_face_index_valid: return _faces if internal else faces
	var ids:=PackedInt32Array()
	for i in n:
		# NaN is not equal to zero and must take the reference path.
		if water[i]==0.0: continue
		var first:=i*4
		for slot in range(first,first+4):
			var id:=sparse_face_slots[slot]
			if id<0: break
			ids.append(id)
	ids.sort()
	var selected: Array[Vector2i]=[]
	var last:=-1
	for id in ids:
		if id==last: continue
		selected.append(_faces[id])
		last=id
	sparse_face_steps+=1
	sparse_face_candidates+=selected.size()
	return selected

# A block is safe to omit only if its entire endpoint interval is zero.
# Keep the real topology and order, including edited or duplicate edges.
# Heuristic only: reject scattered water before building any topology cache.
# No transfer is omitted here; a rejection returns the full reference list.
func _block_preflight() -> bool:
	const BAND:=128
	var n:=water.size()
	var bands:=ceili(float(n)/BAND)
	var limit:=maxi(1,bands/4)
	var occupied:=0
	block_preflight_checks+=1
	for first in range(0,n,BAND):
		var end:=mini(first+BAND,n)
		if water.slice(first,end).count(0.0)==end-first: continue
		occupied+=1
		if occupied>limit:
			block_preflight_rejects+=1
			return false
	return true

func _block_faces(internal: bool=false) -> Array[Vector2i]:
	const BLOCK:=64
	var n:=water.size()
	if block_face_key!=_faces:
		block_face_key=_faces.duplicate()
		block_face_bounds.clear()
		for first in range(0,_faces.size(),BLOCK):
			var lo:=n
			var hi:=-1
			for j in range(first,mini(first+BLOCK,_faces.size())):
				var face:=_faces[j]
				lo=mini(lo,mini(face.x,face.y))
				hi=maxi(hi,maxi(face.x,face.y))
			block_face_bounds.append(Vector2i(lo,hi+1))
		block_face_builds+=1
	var active_blocks:=PackedInt32Array()
	var covered:=0
	for block in block_face_bounds.size():
		var bounds:=block_face_bounds[block]
		var span:=bounds.y-bounds.x
		if water.slice(bounds.x,bounds.y).count(0.0)==span: continue
		var first:=block*BLOCK
		covered+=mini(BLOCK,_faces.size()-first)
		# Widely scattered water can activate most intervals despite a
		# low cell density. Avoid materializing a nearly complete face list.
		if covered*2>_faces.size():
			block_face_fallbacks+=1
			return _faces if internal else faces
		active_blocks.append(block)
	var selected: Array[Vector2i]=[]
	for block in active_blocks:
		var first:=block*BLOCK
		selected.append_array(_faces.slice(first,mini(first+BLOCK,_faces.size())))
	block_face_steps+=1
	block_face_candidates+=selected.size()
	return selected

# Binary search by origin, preserving duplicates and the actual face order.
func _face_lower_bound(origin_index: int) -> int:
	var lo:=0
	var hi:=_faces.size()
	while lo<hi:
		var mid:=(lo+hi)/2
		if _faces[mid].x<origin_index: lo=mid+1
		else: hi=mid
	return lo

func _ordered_faces(internal: bool=false) -> Array[Vector2i]:
	const BAND:=128
	var n:=water.size()
	var width:=size.x
	var intervals: Array[Vector2i]=[]
	var occupied:=0
	var limit:=maxi(1,ceili(float(n)/BAND)/4)
	for first in range(0,n,BAND):
		var end:=mini(first+BAND,n)
		if water.slice(first,end).count(0.0)==end-first: continue
		occupied+=1
		if occupied>limit:
			ordered_face_rejects+=1
			return _faces if internal else faces
		var lo:=maxi(0,first-width)
		if not intervals.is_empty() and intervals[-1].y>=lo:
			intervals[-1]=Vector2i(intervals[-1].x,end)
		else: intervals.append(Vector2i(lo,end))
	# Public topology can be edited in place: never trust only size or hash.
	# Verify once per distinct list. No incidence table or interval cache.
	var native_proof:=fast_native_face_proof and not _native_faces_exposed and size==_native_face_dimensions and n==size.x*size.y
	if native_proof:
		native_face_proof_steps+=1
	elif ordered_face_key!=_faces or ordered_face_dimensions!=size or ordered_face_cell_count!=n:
		ordered_face_key=_faces.duplicate()
		ordered_face_dimensions=size
		ordered_face_cell_count=n
		ordered_face_checks+=1
		ordered_face_valid=true
		var previous:=-1
		for face in _faces:
			if face.x<previous or face.x<0 or face.y>=n or face.y<face.x or face.y-face.x>width:
				ordered_face_valid=false
				break
			previous=face.x
	if not native_proof and not ordered_face_valid:
		ordered_face_rejects+=1
		return _faces if internal else faces
	var ranges: Array[Vector2i]=[]
	var covered:=0
	for interval in intervals:
		var first:=_face_lower_bound(interval.x)
		var end:=_face_lower_bound(interval.y)
		covered+=end-first
		if covered*2>_faces.size():
			ordered_face_rejects+=1
			return _faces if internal else faces
		ranges.append(Vector2i(first,end))
	var selected: Array[Vector2i]=[]
	for span in ranges:
		selected.append_array(_faces.slice(span.x,span.y))
	ordered_face_steps+=1
	ordered_face_candidates+=selected.size()
	return selected

func _step(sub: float, weather: bool) -> void:
	var phase_start:=Time.get_ticks_usec() if profile_step_phases else 0
	var floor_heights := (natural_bed if natural_weather else weather_bed) if weather_surface else bed
	var track_flow:=contact_enabled or sediment_enabled
	var wet_decay:=exp(-sub/150.0)
	var entrain_rate:=1.0-exp(-sub*0.8)
	var rain_wet:=clampf(rain_rate/20.0,0.0,1.0)
	if weather and rain_rate>0.0:
		var amount := rain_rate*0.001/3600.0*AREA*sub
		if fast_rain_scan:
			if rain_mask_key!=rain_exposed or rain_mask_key.is_empty():
				rain_mask_key=rain_exposed.duplicate()
				exposed_rain_cells.clear()
				for i in rain_exposed.size():
					if rain_exposed[i]!=0: exposed_rain_cells.append(i)
			# Preserve ascending indices, including canopy runoff into later cells.
			var use_canopy:=canopy_enabled
			for i in exposed_rain_cells:
				var intercepted:=0.0
				if use_canopy and canopy_capacity[i]>0.0:
					intercepted=amount*0.65*canopy_coverage[i]
					var retained:=minf(intercepted,maxf(0.0,canopy_capacity[i]-canopy_water[i]))
					canopy_water[i]+=retained
					water[canopy_targets[i]]+=intercepted-retained
				water[i]+=amount-intercepted
				rain_total+=amount
				input_total+=amount
				wetness[i]=maxf(wetness[i],rain_wet)
		else:
			for i in range(water.size()):
				if rain_exposed[i]!=0:
					var intercepted:=0.0
					if canopy_enabled and canopy_capacity[i]>0.0:
						intercepted=amount*0.65*canopy_coverage[i]
						var retained:=minf(intercepted,maxf(0.0,canopy_capacity[i]-canopy_water[i]))
						canopy_water[i]+=retained
						water[canopy_targets[i]]+=intercepted-retained
					water[i]+=amount-intercepted
					rain_total+=amount
					input_total+=amount
					wetness[i]=maxf(wetness[i],rain_wet)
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
	if weather and canopy_enabled: _release_canopy(sub)
	delta.fill(0.0)
	if contact_enabled or sediment_enabled:
		flow.fill(Vector2.ZERO)
	if sediment_enabled:
		sediment_delta.fill(0.0)
		foam_delta.fill(0.0)
	if profile_step_phases:
		phase_rain_us=Time.get_ticks_usec()-phase_start
		phase_start=Time.get_ticks_usec()
	# All scratch deltas and tracked flow have already been reset.
	# Match the existing per-cell quiescence guard, without scanning faces.
	var dry_faces:=false
	if fast_dry_faces and fast_solver and (not weather or rain_rate<=0.0):
		dry_faces=water.count(0.0)==water.size()
	if fast_quiescent_window and fast_solver and fast_cell_updates and (not weather or rain_rate<=0.0):
		var n:=water.size()
		if (dry_faces or (not fast_dry_faces and water.count(0.0)==n)) and wetness.count(0.0)==n:
			if (not weather or not soil_weather or soil_water.count(0.0)==n) and (not sediment_enabled or (suspended.count(0.0)==n and foam_mass.count(0.0)==n)):
				quiescent_steps+=1
				if fast_face_terms: face_power.fill(-1.0)
				if profile_step_phases:
					phase_faces_us=Time.get_ticks_usec()-phase_start
					phase_cells_us=0
				return
	var has_seams:=not seam_faces.is_empty()
	var filter_seams:=fast_seam_filter and has_seams
	var check_seams:=not fast_wet_updates or has_seams
	var regular_axis:=fast_solver and fast_face_terms and size.x>1
	if filter_seams and (seam_key!=seam_faces or seam_origins.size()!=water.size()):
		seam_key=seam_faces.duplicate()
		seam_origins.resize(water.size())
		seam_origins.fill(0)
		for seam: Vector2i in seam_faces:
			seam_origins[seam.x]=1
	# Lazy per-substep cache: water is read-only throughout face transfer.
	if fast_face_terms: face_power.fill(-1.0)
	var transport_tracers:=sediment_enabled
	if fast_empty_mobile_transport and sediment_enabled and fast_wet_updates and not dry_faces:
		if suspended.count(0.0)==water.size() and foam_mass.count(0.0)==water.size():
			transport_tracers=false
			empty_mobile_steps+=1
	if dry_faces:
		dry_face_steps+=1
	else:
		var active_faces: Array[Vector2i]=_faces
		if fast_ordered_faces and fast_solver and water.size()>=1024 and (not weather or rain_rate<=0.0) and water.count(0.0)*100>=water.size()*98:
			active_faces=_ordered_faces(true)
		elif fast_block_faces and fast_solver and water.size()>=1024 and (not weather or rain_rate<=0.0) and water.count(0.0)*100>=water.size()*98:
			if not fast_block_preflight or _block_preflight(): active_faces=_block_faces(true)
		elif fast_sparse_faces and fast_solver and water.size()>=1024 and (not weather or rain_rate<=0.0) and water.count(0.0)*100>=water.size()*98:
			active_faces=_sparse_faces(true)
		if fast_specialized_faces and regular_axis and fast_face_guards and fast_wet_updates and track_flow and transport_tracers and not filter_seams:
			specialized_face_steps+=1
			for face in active_faces:
				var a := face.x
				var b := face.y
				var wa:=water[a]
				var wb:=water[b]
				if wa<=0.0 and wb<=0.0: continue
				var h := floor_heights[a]+wa/AREA-floor_heights[b]-wb/AREA
				var head_difference:=absf(h)
				if head_difference<0.000000001:
					continue
				var donor := a if h>0 else b
				var receiver := b if h>0 else a
				var donor_water:=wa if h>0.0 else wb
				if donor_water<=0.0:
					continue
				var power: float=face_power[donor]
				if power<0.0:
					power=0.65*pow(donor_water/AREA,1.5)
					face_power[donor]=power
				var amount := minf(donor_water*0.25,power*sqrt(head_difference/DX)*DX*sub)
				delta[donor]-=amount
				delta[receiver]+=amount
				if suspended[donor]!=0.0 or foam_mass[donor]!=0.0:
					var fraction:=amount/donor_water
					var kg:=suspended[donor]*fraction
					var bubbles:=foam_mass[donor]*fraction
					sediment_delta[donor]-=kg
					sediment_delta[receiver]+=kg
					foam_delta[donor]-=bubbles
					foam_delta[receiver]+=bubbles
				var axis:=Vector2.RIGHT if b-a==1 else Vector2.DOWN
				var direction:=axis if donor==a else -axis
				var transport:=direction*amount/sub
				flow[donor]+=transport
				flow[receiver]+=transport
				if has_seams and seam_faces.has(face):
					seam_transfer+=amount
		elif fast_clear_faces and regular_axis and fast_face_guards and fast_wet_updates and track_flow and not transport_tracers and not filter_seams:
			clear_face_steps+=1
			for face in active_faces:
				var a := face.x
				var b := face.y
				var wa:=water[a]
				var wb:=water[b]
				if wa<=0.0 and wb<=0.0: continue
				var h := floor_heights[a]+wa/AREA-floor_heights[b]-wb/AREA
				var head_difference:=absf(h)
				if head_difference<0.000000001:
					continue
				var donor := a if h>0 else b
				var receiver := b if h>0 else a
				var donor_water:=wa if h>0.0 else wb
				if donor_water<=0.0:
					continue
				var power: float=face_power[donor]
				if power<0.0:
					power=0.65*pow(donor_water/AREA,1.5)
					face_power[donor]=power
				var amount := minf(donor_water*0.25,power*sqrt(head_difference/DX)*DX*sub)
				delta[donor]-=amount
				delta[receiver]+=amount
				var axis:=Vector2.RIGHT if b-a==1 else Vector2.DOWN
				var direction:=axis if donor==a else -axis
				var transport:=direction*amount/sub
				flow[donor]+=transport
				flow[receiver]+=transport
				if has_seams and seam_faces.has(face):
					seam_transfer+=amount
		else:
			for face in active_faces:
				var a := face.x
				var b := face.y
				var wa:=water[a]
				var wb:=water[b]
				if fast_solver and wa<=0.0 and wb<=0.0: continue
				var h := floor_heights[a]+wa/AREA-floor_heights[b]-wb/AREA
				var head_difference:=absf(h)
				if head_difference<0.000000001:
					continue
				var donor := a if h>0 else b
				var receiver := b if h>0 else a
				var donor_water:=wa if h>0.0 else wb
				if donor_water<=0.0:
					continue
				var power: float
				if fast_face_terms:
					power=face_power[donor]
					if power<0.0:
						power=0.65*pow(donor_water/AREA,1.5)
						face_power[donor]=power
				else:
					power=0.65*pow(donor_water/AREA,1.5)
				var amount := minf(donor_water*0.25,power*sqrt((head_difference if fast_face_guards else absf(h))/DX)*DX*sub)
				delta[donor]-=amount
				delta[receiver]+=amount
				if transport_tracers and (not fast_wet_updates or suspended[donor]!=0.0 or foam_mass[donor]!=0.0):
					var fraction:=amount/donor_water
					var kg:=suspended[donor]*fraction
					var bubbles:=foam_mass[donor]*fraction
					sediment_delta[donor]-=kg
					sediment_delta[receiver]+=kg
					foam_delta[donor]-=bubbles
					foam_delta[receiver]+=bubbles
				if track_flow:
					var direction: Vector2
					if fast_face_guards and regular_axis:
						var axis:=Vector2.RIGHT if b-a==1 else Vector2.DOWN
						direction=axis if donor==a else -axis
					elif fast_solver:
						# Faces are axis neighbours on a half-metre lattice.
						var axis:=Vector2.RIGHT if b-a==1 and (size.x>1 if fast_face_terms else a/size.x==b/size.x) else Vector2.DOWN
						direction=axis if donor==a else -axis
					else:
						direction=(center_at(receiver)-center_at(donor))/DX
					var transport:=direction*amount/sub
					flow[donor]+=transport
					flow[receiver]+=transport
				if (check_seams if fast_face_guards else (not fast_wet_updates or has_seams)) and (not filter_seams or seam_origins[a]!=0) and seam_faces.has(face):
					seam_transfer+=amount
	if profile_step_phases:
		phase_faces_us=Time.get_ticks_usec()-phase_start
		phase_start=Time.get_ticks_usec()
	var soil_active:=weather and soil_weather
	var manual_outlets:=weather and not drains.is_empty()
	var automatic_outlets:=soil_active and not distributed_drains.is_empty()
	var local_soil:=fast_soil_locals and soil_active and fast_wet_updates
	var percolation:=SOIL_PERCOLATION_M_S*AREA*sub
	var natural_seep:=INFILTRATION*AREA*sub
	var road_seep:=ROAD_INFILTRATION*AREA*sub
	var cached_foam:=fast_foam_shelter and sediment_enabled
	var low_deposit:=0.0
	var high_deposit:=0.0
	var sheltered_decay:=0.0
	var endpoint_tracers:=fast_tracer_endpoints and sediment_enabled
	if endpoint_tracers:
		# Use the original expressions at the clamped smoothstep endpoints.
		low_deposit=1.0-exp(-sub*lerpf(0.35,0.025,0.0))
		high_deposit=1.0-exp(-sub*lerpf(0.35,0.025,1.0))
		sheltered_decay=exp(-sub/lerpf(4.0,6.0,1.0))
	var exposed_decay:=0.0
	if cached_foam:
		_refresh_foam_shelter()
		exposed_decay=exp(-sub/4.0)
	var dry_cell_path:=fast_dry_cells and dry_faces and fast_cell_updates and fast_wet_updates and (not soil_active or local_soil)
	# Once every active reservoir and mobile tracer is zero, only wetness
	# evolves. Keep V142 and the existing fast-cell guard as prerequisites.
	if fast_wetness_only and dry_cell_path:
		var n:=water.size()
		if (not soil_active or soil_water.count(0.0)==n) and (not sediment_enabled or (suspended.count(0.0)==n and foam_mass.count(0.0)==n)):
			wetness_only_steps+=1
			if fast_single_wetness_write:
				# The first clamp is already nonnegative after float32 rounding.
				# Retain the zero guard, including untouched signed zero cells.
				for i in n:
					var value:=wetness[i]
					if value!=0.0: wetness[i]=maxf(value*wet_decay,0.0)
				single_wetness_steps+=1
			else:
				for i in n:
					if wetness[i]!=0.0:
						wetness[i]=maxf(wetness[i]*wet_decay,0.0)
						if local_soil: wetness[i]=maxf(wetness[i],0.0)
			if profile_step_phases: phase_cells_us=Time.get_ticks_usec()-phase_start
			return
	if dry_cell_path: dry_cell_steps+=1
	if fast_specialized_cells and local_soil and not dry_cell_path and sediment_enabled and fast_cell_updates and fast_solver and fast_inline_infiltration and fast_drain_guards and cached_foam:
		specialized_cell_steps+=1
		for i in range(water.size()):
			# Quiescent cells cannot infiltrate, drain, or exchange tracers this substep.
			# Keep residual soil moisture, wetness, and incoming flux on the full path.
			if water[i]==0.0 and delta[i]==0.0 and wetness[i]==0.0:
				if soil_water[i]==0.0 and flow[i]==Vector2.ZERO:
					if suspended[i]==0.0 and sediment_delta[i]==0.0 and foam_mass[i]==0.0 and foam_delta[i]==0.0:
						continue
			water[i]+=delta[i]
			suspended[i]=maxf(0.0,suspended[i]+sediment_delta[i])
			foam_mass[i]=maxf(0.0,foam_mass[i]+foam_delta[i])
			var road_cell:=paved[i]!=0
			var seep := minf(water[i],road_seep if road_cell else natural_seep)
			var cap:=soil_capacity[i]
			var stored:=0.0
			if cap>0.0:
				stored=soil_water[i]
				stored-=minf(stored,percolation)
				var sat:=clampf(stored/cap,0.0,1.0)
				seep=minf(water[i],minf(cap-stored,natural_seep*lerpf(1.0,0.12,sat)))
				stored+=seep
				soil_water[i]=stored
			if seep>0.0 and (suspended[i]!=0.0 or foam_mass[i]!=0.0):
				var fraction:=clampf(seep/maxf(water[i],0.000000000001),0.0,1.0)
				var removed:=suspended[i]*fraction
				suspended[i]-=removed
				settled[i]+=removed
				foam_mass[i]*=1.0-fraction
			water[i]-=seep
			infiltrated+=seep
			if manual_outlets and drains.has(i):
				var outflow := minf(maxf(0.0,water[i]-0.002*AREA),float(drains[i])*sub)
				_remove_tracers(i,outflow,true)
				water[i]-=outflow
				drained_total+=outflow
			elif automatic_outlets and distributed_drains.has(i):
				var outlet:=minf(maxf(0.0,water[i]-0.001*AREA),float(distributed_drains[i])*sub)
				_remove_tracers(i,outlet,true)
				water[i]-=outlet
				drained_total+=outlet
				distributed_out+=outlet
			wetness[i]=maxf(wetness[i]*wet_decay,smoothstep(0.001,0.018,water[i]/AREA))
			var sat:=clampf(stored/cap,0.0,1.0) if cap>0.0 else 0.0
			wetness[i]=maxf(wetness[i],sat*0.8)
			if flow[i]!=Vector2.ZERO:
				flow[i]=(flow[i]/maxf(water[i],0.001)*DX*0.5).limit_length(2.0)
			if solid[i]==0:
				var depth:=water[i]/AREA
				# Bounded illustrative entrainment/deposition, not calibrated erosion.
				if depth<0.0005:
					settled[i]+=suspended[i]
					suspended[i]=0.0
					foam_mass[i]=0.0
				else:
					var speed:=flow[i].length()
					# With no settled material, entrainment is exactly zero.
					if not fast_empty_entrainment or settled[i]!=0.0:
						var entrain:=minf(settled[i],maxf(0.0,0.7*water[i]-suspended[i])*smoothstep(0.08,0.6,speed)*entrain_rate)
						settled[i]-=entrain
						suspended[i]+=entrain
					if suspended[i]!=0.0:
						var deposit_fraction: float
						if endpoint_tracers and speed<=0.02:
							deposit_fraction=low_deposit
						elif endpoint_tracers and speed>=0.4:
							deposit_fraction=high_deposit
						else:
							deposit_fraction=1.0-exp(-sub*lerpf(0.35,0.025,smoothstep(0.02,0.4,speed)))
						var deposit:=suspended[i]*deposit_fraction
						suspended[i]-=deposit
						settled[i]+=deposit
					var production:=smoothstep(0.12,0.7,speed)*smoothstep(0.015,0.12,depth)
					if foam_mass[i]>0.0 or production>0.0:
						var decay: float
						if foam_sheltered[i]==0 or (endpoint_tracers and speed>=0.35):
							decay=exposed_decay
						elif endpoint_tracers and speed<=0.06:
							decay=sheltered_decay
						else:
							decay=exp(-sub/lerpf(4.0,6.0,1.0-smoothstep(0.06,0.35,speed)))
						foam_mass[i]=minf(water[i],foam_mass[i]*decay+water[i]*production*sub*0.6)
	else:
		for i in range(water.size()):
			# Quiescent cells cannot infiltrate, drain, or exchange tracers this substep.
			# Keep residual soil moisture, wetness, and incoming flux on the full path.
			if fast_cell_updates and water[i]==0.0 and delta[i]==0.0 and wetness[i]==0.0:
				if (not weather or not soil_weather or soil_water[i]==0.0) and (not track_flow or flow[i]==Vector2.ZERO):
					if not sediment_enabled or (suspended[i]==0.0 and sediment_delta[i]==0.0 and foam_mass[i]==0.0 and foam_delta[i]==0.0):
						continue
			if dry_cell_path:
				var dry_cap:=soil_capacity[i] if local_soil else 0.0
				var dry_stored:=soil_water[i] if dry_cap>0.0 else 0.0
				# An edited, overfull pore reservoir can make seep negative in
				# the reference solver. Retain the full path for such cells.
				if dry_cap<=0.0 or dry_stored<=dry_cap:
					water[i]+=delta[i]
					water[i]-=0.0
					if dry_cap>0.0:
						dry_stored-=minf(dry_stored,percolation)
						dry_stored+=0.0
						soil_water[i]=dry_stored
					wetness[i]=maxf(wetness[i]*wet_decay,0.0)
					if local_soil:
						var dry_sat:=clampf(dry_stored/dry_cap,0.0,1.0) if dry_cap>0.0 else 0.0
						wetness[i]=maxf(wetness[i],dry_sat*0.8)
					if sediment_enabled:
						suspended[i]=maxf(0.0,suspended[i]+sediment_delta[i])
						foam_mass[i]=maxf(0.0,foam_mass[i]+foam_delta[i])
						if solid[i]==0:
							settled[i]+=suspended[i]
							suspended[i]=0.0
							foam_mass[i]=0.0
					continue
			water[i]+=delta[i]
			if sediment_enabled:
				suspended[i]=maxf(0.0,suspended[i]+sediment_delta[i])
				foam_mass[i]=maxf(0.0,foam_mass[i]+foam_delta[i])
			var road_cell:=weather and paved[i]!=0
			var seep := minf(water[i],(road_seep if road_cell else natural_seep) if fast_wet_updates else (ROAD_INFILTRATION if road_cell else INFILTRATION)*AREA*sub)
			var cap:=0.0
			var stored:=0.0
			if local_soil:
				cap=soil_capacity[i]
				if cap>0.0:
					stored=soil_water[i]
					stored-=minf(stored,percolation)
					var sat:=clampf(stored/cap,0.0,1.0)
					seep=minf(water[i],minf(cap-stored,natural_seep*lerpf(1.0,0.12,sat)))
					stored+=seep
					soil_water[i]=stored
			elif weather and soil_weather and soil_capacity[i]>0.0:
				# Percolation frees finite pore space; surface infiltration slows as pores fill.
				soil_water[i]-=minf(soil_water[i],percolation)
				var sat:=clampf(soil_water[i]/soil_capacity[i],0.0,1.0) if fast_wet_updates else saturation(i)
				seep=minf(water[i],minf(soil_capacity[i]-soil_water[i],natural_seep*lerpf(1.0,0.12,sat)))
				soil_water[i]+=seep
			if not fast_solver or (sediment_enabled and seep>0.0 and (not fast_wet_updates or suspended[i]!=0.0 or foam_mass[i]!=0.0)):
				# The fast-solver guard above already requires tracers and positive seep.
				if fast_inline_infiltration and fast_solver:
					var fraction:=clampf(seep/maxf(water[i],0.000000000001),0.0,1.0)
					var removed:=suspended[i]*fraction
					suspended[i]-=removed
					settled[i]+=removed
					foam_mass[i]*=1.0-fraction
				else:
					_remove_tracers(i,seep,false)
			water[i]-=seep
			infiltrated+=seep
			if fast_drain_guards:
				if manual_outlets and drains.has(i):
					var outflow := minf(maxf(0.0,water[i]-0.002*AREA),float(drains[i])*sub)
					_remove_tracers(i,outflow,true)
					water[i]-=outflow
					drained_total+=outflow
				elif automatic_outlets and distributed_drains.has(i):
					var outlet:=minf(maxf(0.0,water[i]-0.001*AREA),float(distributed_drains[i])*sub)
					_remove_tracers(i,outlet,true)
					water[i]-=outlet
					drained_total+=outlet
					distributed_out+=outlet
			else:
				if weather and drains.has(i):
					var outflow := minf(maxf(0.0,water[i]-0.002*AREA),float(drains[i])*sub)
					_remove_tracers(i,outflow,true)
					water[i]-=outflow
					drained_total+=outflow
				if weather and soil_weather and distributed_drains.has(i) and not drains.has(i):
					var outlet:=minf(maxf(0.0,water[i]-0.001*AREA),float(distributed_drains[i])*sub)
					_remove_tracers(i,outlet,true)
					water[i]-=outlet
					drained_total+=outlet
					distributed_out+=outlet
			wetness[i]=maxf(wetness[i]*wet_decay,smoothstep(0.001,0.018,water[i]/AREA))
			if local_soil:
				var sat:=clampf(stored/cap,0.0,1.0) if cap>0.0 else 0.0
				wetness[i]=maxf(wetness[i],sat*0.8)
			elif soil_active:
				var sat:= (clampf(soil_water[i]/soil_capacity[i],0.0,1.0) if soil_capacity[i]>0.0 else 0.0) if fast_wet_updates else saturation(i)
				wetness[i]=maxf(wetness[i],sat*0.8)
			if track_flow and (not fast_cell_updates or flow[i]!=Vector2.ZERO):
				flow[i]=(flow[i]/maxf(water[i],0.001)*DX*0.5).limit_length(2.0)
			if sediment_enabled and solid[i]==0:
				var depth:=water[i]/AREA
				# Bounded illustrative entrainment/deposition, not calibrated erosion.
				if depth<0.0005:
					settled[i]+=suspended[i]
					suspended[i]=0.0
					foam_mass[i]=0.0
				else:
					var speed:=flow[i].length()
					# With no settled material, entrainment is exactly zero.
					if not fast_empty_entrainment or settled[i]!=0.0:
						var entrain:=minf(settled[i],maxf(0.0,0.7*water[i]-suspended[i])*smoothstep(0.08,0.6,speed)*entrain_rate)
						settled[i]-=entrain
						suspended[i]+=entrain
					if not fast_wet_updates or suspended[i]!=0.0:
						var deposit_fraction: float
						if endpoint_tracers and speed<=0.02:
							deposit_fraction=low_deposit
						elif endpoint_tracers and speed>=0.4:
							deposit_fraction=high_deposit
						else:
							deposit_fraction=1.0-exp(-sub*lerpf(0.35,0.025,smoothstep(0.02,0.4,speed)))
						var deposit:=suspended[i]*deposit_fraction
						suspended[i]-=deposit
						settled[i]+=deposit
					var production:=smoothstep(0.12,0.7,speed)*smoothstep(0.015,0.12,depth)
					if not fast_cell_updates or foam_mass[i]>0.0 or production>0.0:
						var decay: float
						if cached_foam:
							if foam_sheltered[i]==0 or (endpoint_tracers and speed>=0.35):
								decay=exposed_decay
							elif endpoint_tracers and speed<=0.06:
								decay=sheltered_decay
							else:
								decay=exp(-sub/lerpf(4.0,6.0,1.0-smoothstep(0.06,0.35,speed)))
						else:
							decay=exp(-sub/foam_lifetime(i,speed))
						foam_mass[i]=minf(water[i],foam_mass[i]*decay+water[i]*production*sub*0.6)
	if profile_step_phases: phase_cells_us=Time.get_ticks_usec()-phase_start

func sample_contact(foot: Vector3) -> Dictionary:
	if not foot.is_finite():
		return {}
	var p:=Vector2(foot.x,foot.z)
	var cell:=Vector2i(((p-origin)/DX).floor())
	if cell.x<0 or cell.y<0 or cell.x>=size.x or cell.y>=size.y:
		return {}
	var i:=cell.y*size.x+cell.x
	var ground:=weather_bed[i] if weather_surface else bed[i]
	if solid[i]!=0 or absf(foot.y-ground)>0.35:
		return {}
	return {"index":i,"depth":water[i]/AREA,"wetness":wetness[i],"mud":saturation(i) if soil_weather and paved[i]==0 else 0.0,"ground":ground,"surface":surface_bed(i)+water[i]/AREA,"flow":flow[i] if contact_enabled else Vector2.ZERO}

func contact_speed(foot: Vector3) -> float:
	if not contact_enabled:
		return 1.0
	var s:=sample_contact(foot)
	if s.is_empty():
		return 1.0
	return clampf((1.0-0.45*smoothstep(0.025,0.55,s.depth))*(1.0-0.18*smoothstep(0.35,0.95,s.mud)),0.45,1.0)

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

func sediment_budget() -> Dictionary:
	var in_water:=0.0
	var on_bed:=0.0
	var bubbles:=0.0
	for i in water.size():
		in_water+=suspended[i]
		on_bed+=settled[i]
		bubbles+=foam_mass[i]
	return {"input_kg":sediment_input,"suspended_kg":in_water,"settled_kg":on_bed,"out_kg":sediment_out,"error_kg":in_water+on_bed+sediment_out-sediment_input,"foam_volume_index":bubbles}

func diagnostics() -> Dictionary:
	var stored := 0.0
	var blocked := 0.0
	var wet := 0
	var min_volume := INF
	var pore_volume := 0.0
	var saturated := 0
	for i in range(water.size()):
		pore_volume+=soil_water[i]
		if saturation(i)>0.8: saturated+=1
		stored+=water[i]
		min_volume=minf(min_volume,water[i])
		if solid[i]!=0:
			blocked+=water[i]
		elif water[i]/AREA>0.002:
			wet+=1
	return {"stored_m3":stored,"soil_m3":pore_volume,"deep_infiltrated_m3":maxf(0.0,infiltrated-pore_volume),"saturated_cells":saturated,"distributed_drain_m3":distributed_out,"input_m3":input_total,"infiltrated_m3":infiltrated,"rain_m3":rain_total,"drained_m3":drained_total,"roof_rain_m3":roof_rain_total,"roof_out_m3":roof_out_total,"canopy_m3":canopy_stored(),"error_m3":stored+canopy_stored()+infiltrated+drained_total+roof_out_total-input_total,"solid_m3":blocked,"minimum_m3":min_volume,"wet_cells":wet,"seam_faces":seam_faces.size(),"seam_transfer_m3":seam_transfer,"wall_cells":wall_cells,"bank_cells":bank_cells,"chunks":chunk_cells.size()}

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
	return {"version":6,"canopy_enabled":canopy_enabled,"canopy_water":canopy_water.duplicate(),"sediment_enabled":sediment_enabled,"suspended":suspended.duplicate(),"settled":settled.duplicate(),"foam_mass":foam_mass.duplicate(),"sediment_input":sediment_input,"sediment_out":sediment_out,"soil_weather":soil_weather,"soil_water":soil_water.duplicate(),"distributed_drains":distributed_drains.duplicate(),"distributed_out":distributed_out,"wind":wind,"storm_enabled":storm_enabled,"storm_peak":storm_peak,"storm_duration":storm_duration,"storm_elapsed":storm_elapsed,"natural_weather":natural_weather,"roof_rain":roof_rain_total,"roof_out":roof_out_total,"weather_surface":weather_surface,"rain_total":rain_total,"drained_total":drained_total,"rain_rate":rain_rate,"weather_remainder":weather_remainder,"drains":drains.duplicate(),"seed":layout.seed_value,"generation":layout.generation_version,"origin":origin,"size":size,"bed":bed.duplicate(),"solid":solid.duplicate(),"water":water.duplicate(),"wetness":wetness.duplicate(),"input":input_total,"infiltrated":infiltrated,"seam":seam_transfer}

func restore_state(state: Dictionary) -> bool:
	if state.get("version") not in [1,2,3,4,5,6] or state.get("seed")!=layout.seed_value or state.get("generation")!=layout.generation_version or state.get("origin")!=origin or state.get("size")!=size:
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
	if state.version>=3:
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
	var pore:=PackedFloat64Array()
	pore.resize(water.size())
	var soil_on:=false
	var automatic: Dictionary={}
	var auto_out:=0.0
	var breeze:=Vector2.ZERO
	var storm_on:=false
	var peak:=0.0
	var duration:=0.0
	var elapsed:=0.0
	if state.version>=4:
		if not state.get("soil_weather") is bool or not state.get("soil_water") is PackedFloat64Array or state.soil_water.size()!=water.size() or not state.get("distributed_drains") is Dictionary or not state.get("wind") is Vector2 or not state.get("storm_enabled") is bool:
			return false
		soil_on=state.soil_weather
		pore=state.soil_water
		automatic=state.distributed_drains
		breeze=state.wind
		storm_on=state.storm_enabled
		for key in ["distributed_out","storm_peak","storm_duration","storm_elapsed"]:
			if not state.get(key) is float or not is_finite(state[key]) or state[key]<0.0:
				return false
		auto_out=state.distributed_out
		peak=state.storm_peak
		duration=state.storm_duration
		elapsed=state.storm_elapsed
		if auto_out>drained or not breeze.is_finite() or breeze.length()>20.0 or peak>MAX_RAIN_MM_H or duration>86400.0 or elapsed>duration or (storm_on and (not soil_on or duration<10.0)) or (soil_on and not natural) or automatic.size()>64:
			return false
		for i in automatic:
			if not i is int or i<0 or i>=water.size() or paved[i]==0 or rain_exposed[i]==0 or not automatic[i] is float or not is_finite(automatic[i]) or automatic[i]<=0.0 or automatic[i]>MAX_DRAIN_M3_S:
				return false
		var pore_total:=0.0
		for i in pore.size():
			if not is_finite(pore[i]) or pore[i]<0.0 or pore[i]>soil_capacity[i]+0.000000001:
				return false
			pore_total+=pore[i]
		if pore_total>state.infiltrated+0.000001 or (not soil_on and (pore_total>0.0 or not automatic.is_empty() or auto_out>0.0)):
			return false
	var tracer_on:=false
	var suspended_candidate:=PackedFloat64Array()
	var settled_candidate:=PackedFloat64Array()
	var foam_candidate:=PackedFloat64Array()
	suspended_candidate.resize(water.size())
	settled_candidate.resize(water.size())
	foam_candidate.resize(water.size())
	var kg_input:=0.0
	var kg_out:=0.0
	if state.version>=5:
		if not state.get("sediment_enabled") is bool:
			return false
		tracer_on=state.sediment_enabled
		for key in ["suspended","settled","foam_mass"]:
			if not state.get(key) is PackedFloat64Array or state[key].size()!=water.size():
				return false
		for key in ["sediment_input","sediment_out"]:
			if not state.get(key) is float or not is_finite(state[key]) or state[key]<0.0:
				return false
		suspended_candidate=state.suspended
		settled_candidate=state.settled
		foam_candidate=state.foam_mass
		kg_input=state.sediment_input
		kg_out=state.sediment_out
		var kg_sum:=kg_out
		for i in water.size():
			var a:=suspended_candidate[i]
			var b:=settled_candidate[i]
			var f:=foam_candidate[i]
			if not is_finite(a) or not is_finite(b) or not is_finite(f) or a<0.0 or b<0.0 or f<0.0 or f>w[i]+0.000000001 or (solid[i]!=0 and (a+b+f)>0.0) or (not tracer_on and a+b+f>0.0):
				return false
			kg_sum+=a+b
		if absf(kg_sum-kg_input)>maxf(0.00000001,kg_input*0.000000001) or (not tracer_on and kg_input>0.0):
			return false
	var canopy_on:=false
	var canopy_candidate:=PackedFloat64Array()
	canopy_candidate.resize(water.size())
	var canopy_total:=0.0
	if state.version>=6:
		if not state.get("canopy_enabled") is bool or not state.get("canopy_water") is PackedFloat64Array or state.canopy_water.size()!=water.size(): return false
		canopy_on=state.canopy_enabled
		canopy_candidate=state.canopy_water
		if canopy_on and not natural: return false
		for i in water.size():
			var value:=canopy_candidate[i]
			if not is_finite(value) or value<0.0 or value>canopy_capacity[i]+0.000000000001 or (not canopy_on and value>0.0) or (canopy_capacity[i]==0.0 and value>0.0): return false
			canopy_total+=value
		if canopy_total>rain+0.000000001: return false
	var total := 0.0
	for i in range(w.size()):
		if not is_finite(w[i]) or w[i]<0.0 or (solid[i]!=0 and w[i]!=0.0) or not is_finite(m[i]) or m[i]<0.0 or m[i]>1.0:
			return false
		total+=w[i]
	if absf(total+canopy_total+state.infiltrated+drained+roof_out-state.input)>maxf(0.000001,state.input*0.000000001):
		return false
	canopy_enabled=canopy_on
	canopy_water=canopy_candidate.duplicate()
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
	soil_weather=soil_on
	soil_water=pore.duplicate()
	distributed_drains=automatic.duplicate()
	distributed_out=auto_out
	wind=breeze
	storm_enabled=storm_on
	storm_peak=peak
	storm_duration=duration
	storm_elapsed=elapsed
	sediment_enabled=tracer_on
	suspended=suspended_candidate.duplicate()
	settled=settled_candidate.duplicate()
	foam_mass=foam_candidate.duplicate()
	sediment_input=kg_input
	sediment_out=kg_out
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
