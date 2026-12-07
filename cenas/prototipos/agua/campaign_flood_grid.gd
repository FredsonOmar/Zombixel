extends RefCounted
## Bounded hydraulic window in campaign world coordinates. Its state is independent
## of rendered chunks. Closed outer boundary; no implicit water loss at chunk seams.
const DX := 0.5
const AREA := DX * DX
const STEP := 0.1
const INFILTRATION := 0.000015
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
	var walls: Array[Rect2] = []
	var window := Rect2(origin,Vector2(size)*DX)
	for building: Dictionary in layout.buildings:
		var center := Vector2(building.position.x,building.position.z)
		if not Rect2(center-building.size*0.5,building.size).grow(1.0).intersects(window):
			continue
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
			for tree: Vector3 in layout.vegetation_data(Vector2i(cx,cz)):
				if window.grow(1.0).has_point(Vector2(tree.x,tree.z)):
					tree_points.append(Vector2(tree.x,tree.z))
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
	for z in range(size.y):
		for x in range(size.x):
			var i := z*size.x+x
			if x+1<size.x:
				_add_face(i,i+1)
			if z+1<size.y:
				_add_face(i,i+size.x)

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
	if dt<=0.0:
		return
	var count := ceili(dt/STEP)
	var sub := dt/float(count)
	for k in range(count):
		delta.fill(0.0)
		for face in faces:
			var a := face.x
			var b := face.y
			var h := bed[a]+water[a]/AREA-bed[b]-water[b]/AREA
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
			var seep := minf(water[i],INFILTRATION*AREA*sub)
			water[i]-=seep
			infiltrated+=seep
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
		heights.append(bed[i])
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
	return {"stored_m3":stored,"input_m3":input_total,"infiltrated_m3":infiltrated,"error_m3":stored+infiltrated-input_total,"solid_m3":blocked,"minimum_m3":min_volume,"wet_cells":wet,"seam_faces":seam_faces.size(),"seam_transfer_m3":seam_transfer,"wall_cells":wall_cells,"bank_cells":bank_cells,"chunks":chunk_cells.size()}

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
	return {"version":1,"seed":layout.seed_value,"generation":layout.generation_version,"origin":origin,"size":size,"bed":bed.duplicate(),"solid":solid.duplicate(),"water":water.duplicate(),"wetness":wetness.duplicate(),"input":input_total,"infiltrated":infiltrated,"seam":seam_transfer}

func restore_state(state: Dictionary) -> bool:
	if state.get("version")!=1 or state.get("seed")!=layout.seed_value or state.get("generation")!=layout.generation_version or state.get("origin")!=origin or state.get("size")!=size:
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
	var total := 0.0
	for i in range(w.size()):
		if not is_finite(w[i]) or w[i]<0.0 or (solid[i]!=0 and w[i]!=0.0) or not is_finite(m[i]) or m[i]<0.0 or m[i]>1.0:
			return false
		total+=w[i]
	if absf(total+state.infiltrated-state.input)>maxf(0.000001,state.input*0.000000001):
		return false
	water=w.duplicate()
	wetness=m.duplicate()
	input_total=state.input
	infiltrated=state.infiltrated
	seam_transfer=state.seam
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
