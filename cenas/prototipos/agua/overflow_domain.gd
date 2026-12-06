extends RefCounted
## Conservative, simplified downstream surface routing (not a shallow-water momentum solver).
const NX := 24
const NZ := 36
const DX := 0.5
const AREA := DX * DX
const STEP := 0.1
const INFILTRATION := 0.000015 # m/s, illustrative soil
var bed := PackedFloat64Array()
var water := PackedFloat64Array() # cell volume m3
var delta := PackedFloat64Array()
var incoming := 0.0
var infiltrated := 0.0
var discharged := 0.0
var max_depth := 0.0
var solid := PackedByteArray()
var contact := PackedFloat32Array()
var inlet_cells := PackedInt32Array()
var blocked_faces := 0

# Optional sampled topography and immutable impermeable obstacle mask.
# All arrays are row-major, in metres and in the same grid datum.
func _init(custom_bed: PackedFloat64Array = PackedFloat64Array(), obstacles: PackedByteArray = PackedByteArray()) -> void:
	assert(custom_bed.is_empty() or custom_bed.size()==NX*NZ)
	assert(obstacles.is_empty() or obstacles.size()==NX*NZ)
	bed.resize(NX * NZ)
	water.resize(NX * NZ)
	delta.resize(NX * NZ)
	solid.resize(NX * NZ)
	contact.resize(NX * NZ)
	for z in range(NZ):
		for x in range(NX):
			var side := (float(x) - 11.5 - 2.2 * sin(float(z)*0.19)) * DX
			bed[z*NX+x] = 0.55 - float(z)*0.018 + 0.006*side*side - 0.09*exp(-pow((float(z)-15.0)/5.0,2.0)-pow(side/1.8,2.0))

	if not custom_bed.is_empty():
		bed=custom_bed.duplicate()
	if not obstacles.is_empty():
		solid=obstacles.duplicate()
	for x in range(10,14):
		if solid[x]==0:
			inlet_cells.append(x)
	# A sealed inlet is invalid: never silently lose the prescribed volume.
	assert(not inlet_cells.is_empty())
	for z in range(NZ):
		for x in range(NX):
			var i := z*NX+x
			if solid[i]!=0:
				continue
			var n := 0
			for offset in [Vector2i(-1,0),Vector2i(1,0),Vector2i(0,-1),Vector2i(0,1)]:
				var q := Vector2i(x,z)+Vector2i(offset)
				if q.x>=0 and q.x<NX and q.y>=0 and q.y<NZ and solid[q.y*NX+q.x]!=0:
					n+=1
			contact[i]=minf(float(n)*0.5,1.0)
			blocked_faces+=n

func advance(dt: float, spill_m3: float) -> void:
	if dt <= 0.0:
		return
	var steps := maxi(1,ceili(dt/STEP))
	var sub_dt := dt / steps
	var portion := maxf(0.0,spill_m3) / steps
	incoming += maxf(0.0,spill_m3)
	for s in range(steps):
		_step(sub_dt,portion)

func _step(dt: float, input: float) -> void:
	for i in inlet_cells:
		water[i] += input/float(inlet_cells.size())
	delta.fill(0.0)
	for z in range(NZ):
		for x in range(NX):
			var a := z*NX+x
			if x+1<NX:
				_face(a,a+1,dt)
			if z+1<NZ:
				_face(a,a+NX,dt)
	for i in range(water.size()):
		water[i] += delta[i]
		var seep := minf(water[i],INFILTRATION*AREA*dt)
		water[i] -= seep
		infiltrated += seep
		if i >= NX*(NZ-1):
			var drain := minf(water[i],0.7*pow(water[i]/AREA,1.5)*DX*dt)
			water[i] -= drain
			discharged += drain
		max_depth = maxf(max_depth,water[i]/AREA)

func _face(a: int,b: int,dt: float) -> void:
	if solid[a]!=0 or solid[b]!=0:
		return
	var dh := bed[a]+water[a]/AREA-bed[b]-water[b]/AREA
	if is_zero_approx(dh):
		return
	var donor := a if dh>0.0 else b
	var receiver := b if dh>0.0 else a
	var depth := water[donor]/AREA
	# Each of at most four faces may export at most 1/4 of original donor storage.
	# Shared face increments conserve mass without order-dependent overdrafts.
	var rate := 0.65*pow(depth,1.5)*sqrt(absf(dh)/DX)*DX
	var transfer := minf(water[donor]*0.25,rate*dt)
	delta[donor] -= transfer
	delta[receiver] += transfer

func diagnostics() -> Dictionary:
	var stored := 0.0
	var wet := 0
	var min_depth := INF
	var furthest := 0
	var solid_volume := 0.0
	var contact_wet := 0
	var solid_count := 0
	for i in range(water.size()):
		if solid[i]!=0:
			solid_count+=1
			solid_volume+=water[i]
		elif contact[i]>0.0 and water[i]/AREA>0.002:
			contact_wet+=1
		stored += water[i]
		min_depth = minf(min_depth,water[i]/AREA)
		if water[i]/AREA>0.002:
			wet += 1
			furthest = maxi(furthest,i/NX)
	return {"received_m3":incoming,"stored_m3":stored,"infiltrated_m3":infiltrated,"discharged_m3":discharged,"balance_error_m3":stored+infiltrated+discharged-incoming,"wet_cells":wet,"furthest_m":float(furthest)*DX,"peak_depth_m":max_depth,"min_depth_m":min_depth,"solid_cells":solid_count,"solid_volume_m3":solid_volume,"blocked_faces":blocked_faces,"contact_wet_cells":contact_wet}

func diagnostic_image() -> Image:
	var img := Image.create(NX,NZ,false,Image.FORMAT_RGB8)
	for z in range(NZ):
		for x in range(NX):
			var i := z*NX+x
			var shade := clampf((bed[i]+0.2)/1.2,0.0,1.0)
			var ground := Color(0.20,0.15,0.09).lerp(Color(0.60,0.52,0.33),shade)
			var depth := water[i]/AREA
			var liquid := Color(0.13,0.63,0.75).lerp(Color(0.015,0.13,0.35),clampf(depth/0.5,0.0,1.0))
			img.set_pixel(x,z,ground.lerp(liquid,smoothstep(0.001,0.02,depth)))
	img.resize(NX*16,NZ*16,Image.INTERPOLATE_NEAREST)
	return img
