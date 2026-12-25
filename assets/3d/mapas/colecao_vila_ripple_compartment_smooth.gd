extends "res://assets/3d/mapas/colecao_vila_ripple_compartment_surface.gd"
## Cache connected corner components once per topology. Average gradients
## only within the same component, never across disconnected wall faces.
const OFFSETS := [Vector2i(-1,-1),Vector2i(1,-1),Vector2i(-1,1),Vector2i(1,1)]

# CPU cost is per publication/job; GPU timing is for the whole viewport.
# A conservative load controller, not an isolated GPU profiler.
class SurfaceBudget:
	const DWELL := .35
	const COOLDOWN := .6
	var mode := 0
	var cpu_mean := 0.0
	var gpu_mean := 0.0
	var pressure := 0.0
	var direction := 0
	var cooldown := 0.0

	func reset() -> void:
		mode = 0
		cpu_mean = 0.0
		gpu_mean = 0.0
		pressure = 0.0
		direction = 0
		cooldown = 0.0

	func observe(cpu_us: float,gpu_ms: float,delta: float,cpu_budget: float,gpu_budget: float,cap: int) -> int:
		mode = mini(mode,clampi(cap,0,3))
		if not is_finite(delta) or delta<=0.0:
			return mode
		if not is_finite(cpu_budget) or cpu_budget<=0.0 or not is_finite(gpu_budget) or gpu_budget<=0.0:
			reset()
			return mode
		var elapsed := minf(delta,.1)
		var valid_cpu := is_finite(cpu_us) and cpu_us>0.0
		var valid_gpu := is_finite(gpu_ms) and gpu_ms>0.0
		var alpha := 1.0-exp(-elapsed*5.0)
		if valid_cpu:
			cpu_mean = cpu_us if cpu_mean<=0.0 else lerpf(cpu_mean,cpu_us,alpha)
		if valid_gpu:
			gpu_mean = gpu_ms if gpu_mean<=0.0 else lerpf(gpu_mean,gpu_ms,alpha)
		cooldown = maxf(0.0,cooldown-elapsed)
		var wanted := 0
		if not valid_gpu or (gpu_ms>gpu_budget*1.10 and gpu_mean>gpu_budget*1.10):
			wanted = -1 if mode>0 else 0
		elif valid_cpu and cpu_us>cpu_budget*1.10 and cpu_mean>cpu_budget*1.10 and gpu_ms<gpu_budget*.75 and gpu_mean<gpu_budget*.75 and mode<cap:
			wanted = 1
		if cooldown>0.0 or wanted==0:
			pressure = 0.0
			direction = 0
			return mode
		if wanted!=direction:
			pressure = 0.0
			direction = wanted
		pressure += elapsed
		if pressure>=DWELL:
			mode = clampi(mode+wanted,0,clampi(cap,0,3))
			cpu_mean = 0.0
			gpu_mean = 0.0
			pressure = 0.0
			direction = 0
			cooldown = COOLDOWN
		return mode

# Temporal quality ladder: none, linear, cubic, conservative.
# Compact is a bandwidth preference, not a cheaper CPU tier.
class TemporalBudget:
	var mode := 0
	var cpu_mean := 0.0
	var gpu_mean := 0.0
	var dwell := 0.0
	var direction := 0
	var cooldown := 0.0

	func reset() -> void:
		mode = 0
		cpu_mean = 0.0
		gpu_mean = 0.0
		dwell = 0.0
		direction = 0
		cooldown = 0.0

	func observe(cpu_us: float,gpu_ms: float,delta: float,cpu_limit: float,gpu_limit: float,cap: int) -> int:
		mode = mini(mode,clampi(cap,0,3))
		if not is_finite(cpu_limit) or cpu_limit<=0.0 or not is_finite(gpu_limit) or gpu_limit<=0.0:
			reset()
			return mode
		if not is_finite(delta) or delta<=0.0:
			return mode
		var dt := minf(delta,.1)
		var valid := is_finite(cpu_us) and cpu_us>0.0 and is_finite(gpu_ms) and gpu_ms>0.0
		if valid:
			var alpha := 1.0-exp(-dt*5.0)
			cpu_mean = cpu_us if cpu_mean<=0.0 else lerpf(cpu_mean,cpu_us,alpha)
			gpu_mean = gpu_ms if gpu_mean<=0.0 else lerpf(gpu_mean,gpu_ms,alpha)
		cooldown = maxf(0.0,cooldown-dt)
		var wanted := 0
		if not valid or (cpu_us>cpu_limit*1.1 and cpu_mean>cpu_limit*1.1) or (gpu_ms>gpu_limit*1.1 and gpu_mean>gpu_limit*1.1):
			wanted = -1 if mode>0 else 0
		elif cpu_us<cpu_limit*.55 and cpu_mean<cpu_limit*.55 and gpu_ms<gpu_limit*.75 and gpu_mean<gpu_limit*.75 and mode<clampi(cap,0,3):
			wanted = 1
		if wanted==0 or cooldown>0.0:
			direction = 0
			dwell = 0.0
			return mode
		if direction!=wanted:
			dwell = 0.0
			direction = wanted
		dwell += dt
		if dwell>=(.4 if wanted<0 else 1.5):
			mode = clampi(mode+wanted,0,clampi(cap,0,3))
			cooldown = 1.0
			cpu_mean = 0.0
			gpu_mean = 0.0
			dwell = 0.0
			direction = 0
		return mode

# Shared arbiter: x = geometry offload, y = temporal quality, z = foam.
# Decisions are serialized, and one fresh measurement window follows
# every change. Explicit caps/disabled features always win.
class CoordinatedBudget:
	var cpu_mean := 0.0
	var gpu_mean := 0.0
	var dwell := 0.0
	var cooldown := 0.0
	var pending := Vector3i.ZERO
	var last_reason := ""
	var switches := 0
	# Measured costs and failed upward transitions are session-local.
	# A failed trial is retried after a substantial load change or expiry.
	var predictive_enabled := false
	var costs: Dictionary = {}
	var rejected: Dictionary = {}
	var blocked := 0
	var clock := 0.0
	var trial: Dictionary = {}

	func reset_history() -> void:
		reset()
		costs.clear()
		rejected.clear()
		trial.clear()
		clock = 0.0

	func _remember(mode: Vector3i,cpu: float,gpu: float) -> void:
		if not is_finite(cpu) or cpu<=0.0 or not is_finite(gpu) or gpu<=0.0:
			return
		costs[mode] = {"cpu":cpu,"gpu":gpu,"at":clock}

	func _transition_key(from: Vector3i,to: Vector3i) -> Vector2i:
		return Vector2i(from.x*12+from.y*3+from.z,to.x*12+to.y*3+to.z)

	func _blocked_trial(from: Vector3i,to: Vector3i,cpu: float,gpu: float) -> bool:
		var key := _transition_key(from,to)
		if not rejected.has(key):
			return false
		var record: Dictionary = rejected[key]
		if clock>=float(record.until) or (record.cpu_failed and is_finite(cpu) and cpu>0.0 and cpu<float(record.cpu)*.8 and (not record.gpu_failed or (is_finite(gpu) and gpu>0.0 and gpu<float(record.gpu)*.8))) or (not record.cpu_failed and record.gpu_failed and is_finite(gpu) and gpu>0.0 and gpu<float(record.gpu)*.8):
			rejected.erase(key)
			return false
		return true

	func reset() -> void:
		cpu_mean = 0.0
		gpu_mean = 0.0
		dwell = 0.0
		cooldown = 0.0
		pending = Vector3i.ZERO
		last_reason = ""

	func observe(current: Vector3i,allowed: Vector3i,caps: Vector3i,cpu_us: float,gpu_ms: float,delta: float,cpu_limit: float,gpu_limit: float) -> Vector3i:
		var mode := current
		for i in range(3):
			if allowed[i]!=0:
				mode[i] = clampi(mode[i],0,caps[i])
		if mode.x!=3 and allowed.y!=0:
			mode.y = 0
		if mode!=current:
			trial.clear()
			reset()
			last_reason = "cap"
			switches += 1
			return mode
		if not is_finite(delta) or delta<=0.0 or not is_finite(cpu_limit) or cpu_limit<=0.0 or not is_finite(gpu_limit) or gpu_limit<=0.0:
			return mode
		var dt := minf(delta,.1)
		if predictive_enabled:
			clock += dt
			if not trial.is_empty() and (trial.to!=mode or clock-float(trial.at)>5.0):
				trial.clear()
		else:
			trial.clear()
		var valid_cpu := is_finite(cpu_us) and cpu_us>0.0
		var valid_gpu := is_finite(gpu_ms) and gpu_ms>0.0
		var alpha := 1.0-exp(-dt*5.0)
		if valid_cpu:
			cpu_mean = cpu_us if cpu_mean<=0.0 else lerpf(cpu_mean,cpu_us,alpha)
		if valid_gpu:
			gpu_mean = gpu_ms if gpu_mean<=0.0 else lerpf(gpu_mean,gpu_ms,alpha)
		cooldown = maxf(0.0,cooldown-dt)
		var cpu_high := valid_cpu and cpu_us>cpu_limit*1.1 and cpu_mean>cpu_limit*1.1
		var gpu_high := valid_gpu and gpu_ms>gpu_limit*1.1 and gpu_mean>gpu_limit*1.1
		var gpu_room := valid_gpu and gpu_ms<gpu_limit*.75 and gpu_mean<gpu_limit*.75
		var cpu_room := valid_cpu and cpu_us<cpu_limit*.55 and cpu_mean<cpu_limit*.55
		var change := Vector3i.ZERO
		var reason := ""
		var delay := .4
		if not valid_gpu or gpu_high:
			reason = "gpu_missing" if not valid_gpu else "gpu_pressure"
			if allowed.z!=0 and mode.z>0:
				change.z = -1
			elif allowed.y!=0 and mode.y>0:
				change.y = -1
			elif allowed.x!=0 and mode.x>0:
				change.x = -1
		elif cpu_high:
			reason = "cpu_pressure"
			if allowed.y!=0 and mode.y>0:
				change.y = -1
			elif gpu_room and allowed.x!=0 and mode.x<caps.x:
				change.x = 1
		elif gpu_room and cpu_room:
			reason = "recovery"
			delay = 1.5
			if allowed.z!=0 and mode.z<caps.z:
				change.z = 1
			elif allowed.y!=0 and mode.x==3 and mode.y<caps.y:
				change.y = 1
		if predictive_enabled and cooldown<=0.0 and valid_cpu and valid_gpu:
			_remember(mode,cpu_mean,gpu_mean)
		if change==Vector3i.ZERO or cooldown>0.0:
			pending = Vector3i.ZERO
			dwell = 0.0
			return mode
		if pending!=change:
			pending = change
			dwell = 0.0
		dwell += dt
		if dwell>=delay:
			var target := mode+change
			if target.x!=3 and allowed.y!=0:
				target.y = 0
			if predictive_enabled:
				# Only reject optional upgrades, never a pressure-relief
				# downgrade. Missing telemetry cannot establish a failure.
				var upward := change.x>0 or change.y>0 or change.z>0
				_remember(mode,cpu_mean if valid_cpu else NAN,gpu_mean if valid_gpu else NAN)
				if upward and _blocked_trial(mode,target,cpu_us,gpu_ms):
					blocked += 1
					dwell = 0.0
					pending = Vector3i.ZERO
					return mode
				if not trial.is_empty() and trial.to==mode and valid_cpu and valid_gpu:
					var gpu_failed := gpu_high
					var cpu_failed: bool = cpu_high and trial.to.x<=trial.from.x
					if gpu_failed or cpu_failed:
						rejected[_transition_key(trial.from,trial.to)] = {"cpu":trial.cpu,"gpu":trial.gpu,"cpu_failed":cpu_failed,"gpu_failed":gpu_failed,"until":clock+12.0}
				trial.clear()
				if upward and valid_cpu and valid_gpu:
					trial = {"from":mode,"to":target,"cpu":cpu_mean,"gpu":gpu_mean,"at":clock}
			mode = target
			reset()
			cooldown = 1.0
			last_reason = reason
			switches += 1
		return mode

var groups: Array[Dictionary] = []
var corner_groups := PackedInt32Array()
var vertices := PackedVector3Array()
var triangles := PackedInt32Array()
var last_corner_rebuilds := 0
var _corner_vertices: Dictionary = {}
var _vertex_keys: Array[Vector4i] = []
# Experimental direct upload; opt in only after renderer-specific tests.
var dynamic_upload_enabled := false
var dynamic_uploads := 0
var dynamic_fallbacks := 0
var surface_rebuilds := 0
var attribute_uploads := 0
var _uploaded_uv := PackedVector2Array()
var _dynamic_layout := false
var _normal_words := PackedInt32Array()
var _uploaded_normals := PackedVector3Array()
var normal_uploads := 0
var gpu_mesh: ArrayMesh
var gpu_field: ImageTexture
var gpu_uploads := 0
var gpu_geometry_builds := 0
var _gpu_dirty := true
var _gpu_stencils: Array[Dictionary] = []
var _gpu_values := PackedFloat32Array()
var _gpu_image: Image
# Optional V118 compact field: one scalar per connected corner or fan centre.
const GPU_STENCIL_WIDTH := 10
var gpu_gradients_enabled := false
var gpu_cell_field_enabled := false
const GPU_CELL_STENCIL_WIDTH := 17
var _gpu_prepared_cells := false
var gpu_cell_stencil_texture: ImageTexture
var gpu_stencil_texture: ImageTexture
var gpu_payload_bytes := 0
var _gpu_prepared_gradients := false
var _gpu_height_values := PackedFloat32Array()
# V121: alternate two scalar textures; one new field per publication.
var gpu_temporal_enabled := false
var gpu_cubic_enabled := false
var gpu_conservative_enabled := false
var gpu_conservative_compact_enabled := false
var _gpu_compact_active := false
var _gpu_compact_values := PackedFloat32Array()
var gpu_conservative_blends := 0
var _gpu_conservative_active := false
var _gpu_snapshot := PackedFloat32Array()
var _gpu_volume_weights := PackedFloat64Array()
var _gpu_components: Array = []
var gpu_cubic_blends := 0
var _gpu_cubic_active := false
var _gpu_sample_step := -1
var gpu_temporal_period := 1.0/30.0
var gpu_temporal_alpha := 1.0
var gpu_temporal_previous: ImageTexture
var gpu_temporal_blends := 0
var gpu_temporal_resets := 0
var _gpu_temporal_ready := false
var _gpu_temporal_duration := 0.0

func setup(source: Model) -> bool:
	groups.clear()
	corner_groups.clear()
	vertices.clear()
	triangles.clear()
	_corner_vertices.clear()
	_vertex_keys.clear()
	last_corner_rebuilds = 0
	dynamic_uploads = 0
	dynamic_fallbacks = 0
	surface_rebuilds = 0
	attribute_uploads = 0
	_uploaded_uv.clear()
	_dynamic_layout = false
	_uploaded_normals.clear()
	normal_uploads = 0
	gpu_mesh = null
	gpu_field = null
	gpu_stencil_texture = null
	gpu_cell_stencil_texture = null
	_gpu_image = null
	gpu_payload_bytes = 0
	gpu_temporal_previous = null
	gpu_temporal_alpha = 1.0
	gpu_temporal_blends = 0
	gpu_cubic_blends = 0
	gpu_conservative_blends = 0
	_gpu_conservative_active = false
	_gpu_snapshot.clear()
	_gpu_compact_values.clear()
	_gpu_compact_active = false
	_gpu_volume_weights.clear()
	_gpu_components.clear()
	_gpu_cubic_active = false
	_gpu_sample_step = -1
	gpu_temporal_resets = 0
	_gpu_temporal_ready = false
	gpu_uploads = 0
	gpu_geometry_builds = 0
	_gpu_dirty = true
	_gpu_stencils.clear()
	if not super.setup(source):
		return false
	for cell in model.cells:
		var id: Vector2i = cell.id
		var center: Vector2 = cell.point-model.bounds.get_center()
		var start := vertices.size()
		for offset in OFFSETS:
			var corner_id: Vector2i = id*2+offset
			if not _corner_vertices.has(corner_id):
				_corner_vertices[corner_id] = []
			_corner_vertices[corner_id].append(vertices.size())
			_vertex_keys.append(_component_key(id,offset))
			vertices.append(Vector3(center.x+float(offset.x)*model.spacing.x*.5,0,center.y+float(offset.y)*model.spacing.y*.5))
		triangles.append_array(PackedInt32Array([start,start+1,start+2,start+1,start+3,start+2]))
	_reindex_groups({})
	return true

func _component_key(id: Vector2i,offset: Vector2i) -> Vector4i:
	var candidates: Array[Vector2i] = [id,id+Vector2i(offset.x,0),id+Vector2i(0,offset.y),id+offset]
	var members: Array[Vector2i] = [id]
	var cursor := 0
	while cursor<members.size():
		var from := members[cursor]
		cursor += 1
		for candidate in candidates:
			if not members.has(candidate) and connected(from,candidate):
				members.append(candidate)
	members.sort_custom(func(a,b):return a.y<b.y if a.y!=b.y else a.x<b.x)
	var corner_id := id*2+offset
	return Vector4i(corner_id.x,corner_id.y,members[0].x,members[0].y)

func _reindex_groups(affected: Dictionary) -> void:
	var previous := {}
	for group in groups:
		var key: Vector4i = group.key
		if not affected.has(Vector2i(key.x,key.y)):
			previous[key] = group
	groups.clear()
	corner_groups.resize(vertices.size())
	var group_keys := {}
	for v in range(vertices.size()):
		var key := _vertex_keys[v]
		if not group_keys.has(key):
			group_keys[key] = groups.size()
			if previous.has(key):
				groups.append(previous[key])
			else:
				groups.append({"key":key,"members":PackedInt32Array(),"vertices":[]})
		var index: int = group_keys[key]
		corner_groups[v] = index
		if not previous.has(key):
			var refs: PackedInt32Array = groups[index].members
			refs.append(floori(float(v)/4.0))
			groups[index].members = refs
			groups[index].vertices.append(v)

# The wet footprint and cell depths are unchanged by an incremental
# face update. Only its two incident corners can split or merge.
func refresh_topology(source: Model) -> bool:
	if source==null or source!=model or vertices.size()!=source.cells.size()*4:
		return false
	var next_links := {}
	var affected := {}
	for edge in model.edges:
		var a: Vector2i = model.cells[edge.a].id
		var b: Vector2i = model.cells[edge.b].id
		var key := Vector4i(a.x,a.y,b.x,b.y)
		next_links[key] = true
		next_links[Vector4i(b.x,b.y,a.x,a.y)] = true
		if not links.has(key):
			_mark_corners(a,b,affected)
	for key in links:
		if not next_links.has(key):
			_mark_corners(Vector2i(key.x,key.y),Vector2i(key.z,key.w),affected)
	last_corner_rebuilds = affected.size()
	if affected.is_empty():
		return true
	links = next_links
	for corner_id in affected:
		for v in _corner_vertices.get(corner_id,[]):
			var id: Vector2i = model.cells[floori(float(v)/4.0)].id
			_vertex_keys[v] = _component_key(id,OFFSETS[v%4])
	_reindex_groups(affected)
	_gpu_dirty = true
	return true

static func _mark_corners(a: Vector2i,b: Vector2i,affected: Dictionary) -> void:
	var mid := a+b
	var side := Vector2i.DOWN if a.y==b.y else Vector2i.RIGHT
	affected[mid-side] = true
	affected[mid+side] = true

func _corner_height(_index: int,height: float) -> float:
	return height

func _decorate_arrays(arrays: Array,_surface: float) -> Array:
	return arrays

# Static footprint; topology changes rebuild only the cached field mapping.
# The GPU reads per-vertex height and slope, never a spatially filtered
# texture across a wall. UVs retain the native shoreline attributes.
func _gpu_prepare() -> bool:
	if model==null or groups.is_empty():
		return false
	_gpu_stencils.clear()
	for group in groups:
		var x := {}
		var z := {}
		for v in group.vertices:
			var start: int = v-v%4
			var j: int = v%4
			var row := 0 if j<2 else 2
			var left := corner_groups[start+row]
			var right := corner_groups[start+row+1]
			var top := corner_groups[start+j%2]
			var bottom := corner_groups[start+2+j%2]
			var weight := 1.0/float(group.vertices.size())
			x[left] = float(x.get(left,0.0))-weight/model.spacing.x
			x[right] = float(x.get(right,0.0))+weight/model.spacing.x
			z[top] = float(z.get(top,0.0))-weight/model.spacing.y
			z[bottom] = float(z.get(bottom,0.0))+weight/model.spacing.y
		_gpu_stencils.append({"x":x,"z":z})
	var flat := vertices.duplicate()
	var normals := PackedVector3Array()
	normals.resize(flat.size())
	normals.fill(Vector3.UP)
	for i in range(flat.size()):
		flat[i].y = 0.0
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = flat
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = triangles
	arrays = _gpu_static_arrays(arrays)
	if gpu_cell_field_enabled:
		if not _gpu_prepare_cell_mapping(arrays):
			return false
	elif gpu_gradients_enabled and not _gpu_prepare_gradient_mapping(arrays):
		return false
	if gpu_mesh==null:
		gpu_mesh = ArrayMesh.new()
	else:
		gpu_mesh.clear_surfaces()
	gpu_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	var size := model.bounds.size
	gpu_mesh.custom_aabb = AABB(Vector3(-size.x*.5-.001,-.025,-size.y*.5-.001),Vector3(size.x+.002,.05,size.y+.002))
	gpu_geometry_builds += 1
	_gpu_dirty = false
	_gpu_temporal_ready = false
	_gpu_prepared_gradients = gpu_gradients_enabled
	_gpu_prepared_cells = gpu_cell_field_enabled
	return true

# UV2 carries an exact integer sample ID. Static stencils use group
# IDs, not spatial neighbours, so walls cannot leak through a texture.
func _gpu_prepare_gradient_mapping(arrays: Array) -> bool:
	var stencils: Array[Dictionary] = _gpu_stencils.duplicate()
	_gpu_extra_stencils(stencils)
	var count: int = arrays[Mesh.ARRAY_VERTEX].size()
	if count<vertices.size() or stencils.size()!=groups.size()+count-vertices.size():
		return false
	var uv2 := PackedVector2Array()
	uv2.resize(count)
	for i in range(count):
		var sample_id := corner_groups[i] if i<vertices.size() else groups.size()+i-vertices.size()
		uv2[i] = Vector2(float(sample_id),0.0)
	var packed := PackedFloat32Array()
	packed.resize(GPU_STENCIL_WIDTH*stencils.size()*4)
	for i in range(stencils.size()):
		var stencil := stencils[i]
		var ids := {}
		for id in stencil.x:
			ids[id] = true
		for id in stencil.z:
			ids[id] = true
		var start := i*GPU_STENCIL_WIDTH*4
		var n := 0
		for id in ids:
			var wx: float = stencil.x.get(id,0.0)
			var wz: float = stencil.z.get(id,0.0)
			if wx==0.0 and wz==0.0:
				continue
			if n>=GPU_STENCIL_WIDTH-1 or id<0 or id>=groups.size():
				return false
			var offset := start+(n+1)*4
			packed[offset] = float(id)
			packed[offset+1] = wx
			packed[offset+2] = wz
			n += 1
		packed[start] = float(n)
	var image := Image.create_from_data(GPU_STENCIL_WIDTH,stencils.size(),false,Image.FORMAT_RGBAF,packed.to_byte_array())
	gpu_stencil_texture = ImageTexture.create_from_image(image)
	arrays[Mesh.ARRAY_TEX_UV2] = uv2
	return true

# Compose the linear height and slope operators once. Each sample
# references only certified wet cells through its connected corner groups.
# The largest possible support is a 4x4 block around an interior corner.
func _gpu_prepare_cell_mapping(arrays: Array) -> bool:
	var slopes: Array[Dictionary] = _gpu_stencils.duplicate()
	_gpu_extra_stencils(slopes)
	var count: int = arrays[Mesh.ARRAY_VERTEX].size()
	if count<vertices.size() or slopes.size()!=groups.size()+count-vertices.size():
		return false
	var height_maps: Array[Dictionary] = []
	for i in range(groups.size()):
		var weights := {}
		var members: PackedInt32Array = groups[i].members
		var scale := _corner_height(i,1.0)/float(members.size())
		for member in members:
			weights[member] = scale
		height_maps.append(weights)
	_gpu_extra_cell_weights(height_maps)
	if height_maps.size()!=slopes.size():
		return false
	_prepare_volume_weights(arrays,height_maps)
	var uv2 := PackedVector2Array()
	uv2.resize(count)
	for i in range(count):
		var sample_id := corner_groups[i] if i<vertices.size() else groups.size()+i-vertices.size()
		uv2[i] = Vector2(float(sample_id),0.0)
	var packed := PackedFloat32Array()
	packed.resize(GPU_CELL_STENCIL_WIDTH*slopes.size()*4)
	for i in range(slopes.size()):
		var combined := {}
		for member in height_maps[i]:
			combined[member] = Vector3(float(height_maps[i][member]),0,0)
		for axis in ["x","z"]:
			for group_id in slopes[i][axis]:
				var coefficient: float = slopes[i][axis][group_id]
				if coefficient==0.0:
					continue
				for member in height_maps[group_id]:
					var weights: Vector3 = combined.get(member,Vector3.ZERO)
					var value := coefficient*float(height_maps[group_id][member])
					if axis=="x":
						weights.y += value
					else:
						weights.z += value
					combined[member] = weights
		var start := i*GPU_CELL_STENCIL_WIDTH*4
		var n := 0
		for member in combined:
			var weights: Vector3 = combined[member]
			if weights==Vector3.ZERO:
				continue
			if n>=GPU_CELL_STENCIL_WIDTH-1 or member<0 or member>=model.cells.size():
				return false
			var at := start+(n+1)*4
			packed[at] = float(member)
			packed[at+1] = weights.x
			packed[at+2] = weights.y
			packed[at+3] = weights.z
			n += 1
		packed[start] = float(n)
	var image := Image.create_from_data(GPU_CELL_STENCIL_WIDTH,slopes.size(),false,Image.FORMAT_RGBAF,packed.to_byte_array())
	gpu_cell_stencil_texture = ImageTexture.create_from_image(image)
	arrays[Mesh.ARRAY_TEX_UV2] = uv2
	return true

# Projected triangle integral: each vertex contributes one third of
# the triangle's horizontal area. Normalize by the common wet cell area.
func _prepare_volume_weights(arrays: Array,height_maps: Array[Dictionary]) -> void:
	var flat: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var ids: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	_gpu_volume_weights.resize(model.cells.size())
	_gpu_volume_weights.fill(0.0)
	var area := model.spacing.x*model.spacing.y
	for j in range(0,ids.size(),3):
		var a := flat[ids[j]]
		var b := flat[ids[j+1]]
		var c := flat[ids[j+2]]
		var weight := absf((b-a).cross(c-a).y)/(6.0*area)
		for k in range(3):
			var v := ids[j+k]
			var group := corner_groups[v] if v<vertices.size() else groups.size()+v-vertices.size()
			for cell in height_maps[group]:
				_gpu_volume_weights[cell] += weight*float(height_maps[group][cell])
	var adjacency: Array = []
	adjacency.resize(model.cells.size())
	for i in range(adjacency.size()):
		adjacency[i] = []
	for edge in model.edges:
		adjacency[edge.a].append(edge.b)
		adjacency[edge.b].append(edge.a)
	var seen := PackedByteArray()
	seen.resize(adjacency.size())
	_gpu_components.clear()
	for i in range(adjacency.size()):
		if seen[i]:
			continue
		var members := PackedInt32Array([i])
		seen[i] = 1
		var cursor := 0
		while cursor<members.size():
			for neighbor in adjacency[members[cursor]]:
				if not seen[neighbor]:
					seen[neighbor] = 1
					members.append(neighbor)
			cursor += 1
		_gpu_components.append(members)

# Cubic Bezier controls start from a linear trajectory. Project the
# velocity-derived deviations onto both conservation constraints, then
# apply one common limiter per component to keep the controls ordered.
# This conserves both the cell integral and the shoreline-weighted mesh
# integral relative to the linear interpolation of the endpoint volumes.
static func conservative_controls(previous: PackedFloat32Array,current: PackedFloat32Array,dt: float,weights: PackedFloat64Array,components: Array) -> PackedFloat32Array:
	var count := weights.size()
	var result := PackedFloat32Array()
	result.resize(count*2)
	var x := PackedFloat64Array()
	var y := PackedFloat64Array()
	x.resize(count)
	y.resize(count)
	for members in components:
		var active := PackedInt32Array()
		var sum_w := 0.0
		var sum_x := 0.0
		var sum_y := 0.0
		for i in members:
			var a := float(previous[4*i])
			var b := float(current[4*i])
			var d := b-a
			result[2*i] = a+d/3.0
			result[2*i+1] = b-d/3.0
			if absf(d)<=1e-10:
				continue
			active.append(i)
			x[i] = (float(previous[4*i+1])*dt-d)/3.0
			y[i] = (d-float(current[4*i+1])*dt)/3.0
			sum_x += x[i]
			sum_y += y[i]
			sum_w += weights[i]
		if active.size()<2:
			continue
		var mean_w := sum_w/float(active.size())
		var mean_x := sum_x/float(active.size())
		var mean_y := sum_y/float(active.size())
		var variance := 0.0
		var wx := 0.0
		var wy := 0.0
		for i in active:
			var w := weights[i]-mean_w
			x[i] -= mean_x
			y[i] -= mean_y
			variance += w*w
			wx += w*x[i]
			wy += w*y[i]
		var factor := 1.0
		for i in active:
			if variance>1e-24:
				x[i] -= (weights[i]-mean_w)*wx/variance
				y[i] -= (weights[i]-mean_w)*wy/variance
			var d := float(current[4*i])-float(previous[4*i])
			var sign_d := signf(d)
			var gap := absf(d)/3.0
			for shift in [sign_d*x[i],sign_d*(y[i]-x[i]),-sign_d*y[i]]:
				if shift<0.0:
					factor = minf(factor,gap/-shift)
		for i in active:
			var a := float(previous[4*i])
			var d := float(current[4*i])-a
			result[2*i] = a+d/3.0+factor*x[i]
			result[2*i+1] = a+2.0*d/3.0+factor*y[i]
	return result

func _gpu_extra_cell_weights(_weights: Array[Dictionary]) -> void:
	pass

func _gpu_extra_stencils(_stencils: Array[Dictionary]) -> void:
	pass

func _gpu_extra_heights(_values: PackedFloat32Array) -> void:
	pass

func _gpu_static_arrays(arrays: Array) -> Array:
	return arrays

func _gpu_extra_values(_heights: PackedFloat32Array,_values: PackedFloat32Array) -> void:
	pass

func update_gpu_mesh(material: ShaderMaterial) -> ArrayMesh:
	if material==null or DisplayServer.get_name()=="headless" or model==null:
		return null
	if (_gpu_dirty or _gpu_prepared_gradients!=gpu_gradients_enabled or _gpu_prepared_cells!=gpu_cell_field_enabled) and not _gpu_prepare():
		return null
	if gpu_cell_field_enabled:
		return _gpu_upload_cells(material)
	var heights := PackedFloat32Array()
	heights.resize(groups.size())
	for i in range(groups.size()):
		var group := groups[i]
		var total := 0.0
		for member in group.members:
			total += float(model.cells[member].h)
		heights[i] = _corner_height(i,total/float(group.members.size()))
	if gpu_gradients_enabled:
		return _gpu_upload_heights(material,heights)
	var count := gpu_mesh.surface_get_array_len(0)
	var width := 256
	var rows := ceili(float(count)/width)
	_gpu_values.resize(width*rows*4)
	for i in range(groups.size()):
		var stencil := _gpu_stencils[i]
		var dx := 0.0
		var dz := 0.0
		for j in stencil.x:
			dx += float(stencil.x[j])*heights[j]
		for j in stencil.z:
			dz += float(stencil.z[j])*heights[j]
		for v in groups[i].vertices:
			_gpu_values[v*4] = heights[i]
			_gpu_values[v*4+1] = dx
			_gpu_values[v*4+2] = dz
	_gpu_extra_values(heights,_gpu_values)
	var bytes := _gpu_values.to_byte_array()
	gpu_payload_bytes = bytes.size()
	if _gpu_image==null or _gpu_image.get_height()!=rows or _gpu_image.get_format()!=Image.FORMAT_RGBAF:
		_gpu_image = Image.create_from_data(width,rows,false,Image.FORMAT_RGBAF,bytes)
		gpu_field = ImageTexture.create_from_image(_gpu_image)
	else:
		_gpu_image.set_data(width,rows,false,Image.FORMAT_RGBAF,bytes)
		if gpu_field==null:
			gpu_field = ImageTexture.create_from_image(_gpu_image)
		else:
			gpu_field.update(_gpu_image)
	material.set_shader_parameter("compartment_gpu_field",gpu_field)
	material.set_shader_parameter("compartment_gpu_active",true)
	material.set_shader_parameter("compartment_gpu_gradients",false)
	material.set_shader_parameter("compartment_gpu_cells",false)
	reset_gpu_temporal(material)
	gpu_uploads += 1
	return gpu_mesh

func _gpu_upload_heights(material: ShaderMaterial,heights: PackedFloat32Array) -> ArrayMesh:
	var width := 256
	var samples := groups.size()+gpu_mesh.surface_get_array_len(0)-vertices.size()
	var rows := ceili(float(samples)/width)
	_gpu_height_values.resize(width*rows)
	for i in range(heights.size()):
		_gpu_height_values[i] = heights[i]
	_gpu_extra_heights(_gpu_height_values)
	var bytes := _gpu_height_values.to_byte_array()
	gpu_payload_bytes = bytes.size()
	if _gpu_image==null or _gpu_image.get_height()!=rows or _gpu_image.get_format()!=Image.FORMAT_RF:
		_gpu_image = Image.create_from_data(width,rows,false,Image.FORMAT_RF,bytes)
		gpu_field = ImageTexture.create_from_image(_gpu_image)
	else:
		_gpu_image.set_data(width,rows,false,Image.FORMAT_RF,bytes)
		gpu_field.update(_gpu_image)
	material.set_shader_parameter("compartment_gpu_field",gpu_field)
	material.set_shader_parameter("compartment_gpu_stencils",gpu_stencil_texture)
	material.set_shader_parameter("compartment_gpu_gradients",true)
	material.set_shader_parameter("compartment_gpu_cells",false)
	material.set_shader_parameter("compartment_gpu_active",true)
	reset_gpu_temporal(material)
	gpu_uploads += 1
	return gpu_mesh

# Discontinuities (new impact, topology or render mode) snap to the
# current field. No extrapolation and no simulation writes.
func reset_gpu_temporal(material: ShaderMaterial) -> void:
	_gpu_temporal_ready = false
	_gpu_cubic_active = false
	_gpu_conservative_active = false
	_gpu_compact_active = false
	_gpu_sample_step = -1
	gpu_temporal_alpha = 1.0
	if material!=null:
		material.set_shader_parameter("compartment_gpu_cubic",false)
		material.set_shader_parameter("compartment_gpu_conservative",false)
		material.set_shader_parameter("compartment_gpu_conservative_compact",false)
		material.set_shader_parameter("compartment_gpu_temporal",false)
		material.set_shader_parameter("compartment_gpu_alpha",1.0)

func advance_gpu_temporal(delta: float,material: ShaderMaterial) -> void:
	if not gpu_temporal_enabled:
		if _gpu_temporal_ready:
			reset_gpu_temporal(material)
		return
	if (_gpu_cubic_active and not gpu_cubic_enabled) or (_gpu_conservative_active and not gpu_conservative_enabled) or (_gpu_compact_active and not gpu_conservative_compact_enabled):
		reset_gpu_temporal(material)
		return
	if not _gpu_temporal_ready or gpu_temporal_alpha>=1.0 or not is_finite(delta) or delta<=0.0:
		return
	gpu_temporal_alpha = minf(1.0,gpu_temporal_alpha+delta/_gpu_temporal_duration)
	material.set_shader_parameter("compartment_gpu_alpha",gpu_temporal_alpha)
	if gpu_temporal_alpha>=1.0:
		material.set_shader_parameter("compartment_gpu_temporal",false)

func _gpu_upload_cells(material: ShaderMaterial) -> ArrayMesh:
	var width := 256
	var rows := ceili(float(model.cells.size())/width)
	var temporal := gpu_temporal_enabled and is_finite(gpu_temporal_period) and gpu_temporal_period>0.0
	var cubic := temporal and gpu_cubic_enabled
	var conservative := cubic and gpu_conservative_enabled
	var channels := 4 if conservative else (2 if cubic else 1)
	# Keep rates and the full-precision controls on CPU. The shader only
	# needs the current height and the two controls, not the rate.
	var compact := conservative and gpu_conservative_compact_enabled and model.cells.size()<=256
	var format := Image.FORMAT_RF if compact else (Image.FORMAT_RGBAF if conservative else (Image.FORMAT_RGF if cubic else Image.FORMAT_RF))
	var texture_width := model.cells.size() if compact else width
	var texture_rows := 3 if compact else rows
	_gpu_height_values.resize(width*rows*channels)
	var rates := model.height_rates() if cubic else PackedFloat32Array()
	for i in range(model.cells.size()):
		_gpu_height_values[i*channels] = float(model.cells[i].h)
		if cubic:
			_gpu_height_values[i*channels+1] = rates[i]
	var compatible := _gpu_image!=null and _gpu_image.get_width()==texture_width and _gpu_image.get_height()==texture_rows and _gpu_image.get_format()==format and gpu_field!=null
	var blend := temporal and _gpu_temporal_ready and compatible and gpu_temporal_alpha>=1.0
	var sample_dt := float(model.steps-_gpu_sample_step)*Model.STEP
	var cubic_blend := blend and cubic and _gpu_sample_step>=0 and sample_dt>0.0 and sample_dt<=.25
	var conservative_blend := cubic_blend and conservative and _gpu_snapshot.size()==_gpu_height_values.size() and _gpu_volume_weights.size()==model.cells.size()
	if conservative_blend:
		var controls := conservative_controls(_gpu_snapshot,_gpu_height_values,sample_dt,_gpu_volume_weights,_gpu_components)
		for i in range(model.cells.size()):
			_gpu_height_values[4*i+2] = controls[2*i]
			_gpu_height_values[4*i+3] = controls[2*i+1]
	elif conservative:
		for i in range(model.cells.size()):
			_gpu_height_values[4*i+2] = _gpu_height_values[4*i]
			_gpu_height_values[4*i+3] = _gpu_height_values[4*i]
	_gpu_snapshot = _gpu_height_values.duplicate() if conservative else PackedFloat32Array()
	var bytes: PackedByteArray
	if compact:
		_gpu_compact_values.resize(texture_width*3)
		for i in range(texture_width):
			_gpu_compact_values[i] = _gpu_height_values[4*i]
			_gpu_compact_values[texture_width+i] = _gpu_height_values[4*i+2]
			_gpu_compact_values[2*texture_width+i] = _gpu_height_values[4*i+3]
		bytes = _gpu_compact_values.to_byte_array()
	else:
		bytes = _gpu_height_values.to_byte_array()
	gpu_payload_bytes = bytes.size()
	if not compatible:
		_gpu_image = Image.create_from_data(texture_width,texture_rows,false,format,bytes)
		gpu_field = ImageTexture.create_from_image(_gpu_image)
		gpu_temporal_previous = null
	else:
		_gpu_image.set_data(texture_width,texture_rows,false,format,bytes)
		if blend:
			var spare := gpu_temporal_previous
			gpu_temporal_previous = gpu_field
			if spare==null or spare.get_width()!=texture_width or spare.get_height()!=texture_rows or spare.get_format()!=format or spare==gpu_field:
				gpu_field = ImageTexture.create_from_image(_gpu_image)
			else:
				gpu_field = spare
				gpu_field.update(_gpu_image)
		else:
			gpu_field.update(_gpu_image)
	if blend:
		_gpu_temporal_duration = clampf(gpu_temporal_period,1.0/120.0,.25)
		gpu_temporal_alpha = 0.0
		gpu_temporal_blends += 1
		material.set_shader_parameter("compartment_gpu_previous",gpu_temporal_previous)
		material.set_shader_parameter("compartment_gpu_alpha",0.0)
		material.set_shader_parameter("compartment_gpu_temporal",true)
	else:
		gpu_temporal_alpha = 1.0
		if temporal:
			gpu_temporal_resets += 1
		material.set_shader_parameter("compartment_gpu_alpha",1.0)
		material.set_shader_parameter("compartment_gpu_temporal",false)
	_gpu_temporal_ready = temporal
	_gpu_sample_step = model.steps if temporal else -1
	cubic_blend = cubic_blend and (not conservative or conservative_blend)
	_gpu_cubic_active = cubic_blend
	_gpu_conservative_active = conservative_blend
	_gpu_compact_active = compact
	material.set_shader_parameter("compartment_gpu_conservative_compact",compact)
	if conservative_blend:
		gpu_conservative_blends += 1
	material.set_shader_parameter("compartment_gpu_conservative",conservative_blend)
	if cubic_blend:
		gpu_cubic_blends += 1
	material.set_shader_parameter("compartment_gpu_cubic",cubic_blend)
	material.set_shader_parameter("compartment_gpu_sample_dt",sample_dt if cubic_blend else 0.0)
	material.set_shader_parameter("compartment_gpu_field",gpu_field)
	material.set_shader_parameter("compartment_gpu_cell_stencils",gpu_cell_stencil_texture)
	material.set_shader_parameter("compartment_gpu_cells",true)
	material.set_shader_parameter("compartment_gpu_gradients",false)
	material.set_shader_parameter("compartment_gpu_active",true)
	gpu_uploads += 1
	return gpu_mesh

func update_mesh(surface: float = 0.0) -> ArrayMesh:
	if model==null or groups.is_empty() or not is_finite(surface):
		return null
	var heights := PackedFloat32Array()
	heights.resize(groups.size())
	var gradients := PackedVector2Array()
	gradients.resize(groups.size())
	gradients.fill(Vector2.ZERO)
	for i in range(groups.size()):
		var group := groups[i]
		var total := 0.0
		for member in group.members:
			total += float(model.cells[member].h)
		heights[i] = _corner_height(i,total/float(group.members.size()))
	for start in range(0,vertices.size(),4):
		var h := PackedFloat32Array()
		for j in range(4):
			h.append(heights[corner_groups[start+j]])
		for j in range(4):
			var row := 0 if j<2 else 2
			var dx := (h[row+1]-h[row])/model.spacing.x
			var dz := (h[2+j%2]-h[j%2])/model.spacing.y
			gradients[corner_groups[start+j]] += Vector2(dx,dz)
	var normals := PackedVector3Array()
	normals.resize(vertices.size())
	for i in range(groups.size()):
		var group := groups[i]
		var grad := gradients[i]/float(group.vertices.size())
		var normal := Vector3(-grad.x,1,-grad.y).normalized()
		for index in group.vertices:
			vertices[index].y = surface+heights[i]
			normals[index] = normal
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = triangles
	return _upload_arrays(_decorate_arrays(arrays,surface),surface)

func _upload_arrays(arrays: Array,surface: float) -> ArrayMesh:
	if mesh==null:
		mesh = ArrayMesh.new()
	if dynamic_upload_enabled and _dynamic_layout and _upload_dynamic(arrays,surface):
		dynamic_uploads += 1
		return mesh
	if dynamic_upload_enabled and _dynamic_layout:
		dynamic_fallbacks += 1
	mesh.clear_surfaces()
	mesh.custom_aabb = AABB()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays,[],{},Mesh.ARRAY_FLAG_USE_DYNAMIC_UPDATE if dynamic_upload_enabled else 0)
	surface_rebuilds += 1
	_dynamic_layout = dynamic_upload_enabled and _supports_layout(arrays)
	_uploaded_uv = arrays[Mesh.ARRAY_TEX_UV] if arrays[Mesh.ARRAY_TEX_UV]!=null else PackedVector2Array()
	if _dynamic_layout:
		_uploaded_normals = arrays[Mesh.ARRAY_NORMAL]
		_update_dynamic_aabb(arrays[Mesh.ARRAY_VERTEX],surface)
	return mesh

func _supports_layout(arrays: Array) -> bool:
	if mesh.get_surface_count()!=1 or DisplayServer.get_name()=="headless":
		return false
	var count: int = arrays[Mesh.ARRAY_VERTEX].size()
	var format := mesh.surface_get_format(0)
	if format&Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES or not format&Mesh.ARRAY_FLAG_USE_DYNAMIC_UPDATE:
		return false
	if RenderingServer.mesh_surface_get_format_vertex_stride(format,count)!=12 or RenderingServer.mesh_surface_get_format_normal_tangent_stride(format,count)!=8 or RenderingServer.mesh_surface_get_format_offset(format,count,Mesh.ARRAY_VERTEX)!=0 or RenderingServer.mesh_surface_get_format_offset(format,count,Mesh.ARRAY_NORMAL)!=count*12 or RenderingServer.mesh_surface_get_format_offset(format,count,Mesh.ARRAY_TANGENT)!=count*12+4:
		return false
	return arrays[Mesh.ARRAY_TEX_UV]==null or (RenderingServer.mesh_surface_get_format_attribute_stride(format,count)==8 and RenderingServer.mesh_surface_get_format_offset(format,count,Mesh.ARRAY_TEX_UV)==0)

static func _oct_word(oct: Vector2) -> int:
	return int(clampf(oct.x*65535.0,0.0,65535.0)) | (int(clampf(oct.y*65535.0,0.0,65535.0))<<16)

func _upload_dynamic(arrays: Array,surface: float) -> bool:
	var positions: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var count := positions.size()
	if mesh.get_surface_count()!=1 or mesh.surface_get_array_len(0)!=count or normals.size()!=count or mesh.surface_get_array_index_len(0)!=arrays[Mesh.ARRAY_INDEX].size():
		return false
	var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV] if arrays[Mesh.ARRAY_TEX_UV]!=null else PackedVector2Array()
	if uv.size()!=_uploaded_uv.size():
		return false
	# Godot's uncompressed layout stores float32 positions followed by
	# octahedral uint16 normal/tangent pairs. Match the generated tangent.
	var position_bytes := positions.to_byte_array()
	if position_bytes.size()!=count*12:
		return false
	mesh.surface_update_vertex_region(0,0,position_bytes)
	if normals!=_uploaded_normals:
		_normal_words.resize(count*2)
		var encoded := {}
		for i in range(count):
			var n := normals[i]
			if not encoded.has(n):
				var tangent := Vector3(n.z,-n.x,n.y).cross(n.normalized()).normalized().octahedron_encode()
				tangent.y = maxf(tangent.y,1.0/32767.0)*.5+.5
				var word := _oct_word(tangent)
				# A uint32 pair is stored in signed int32 words unchanged.
				encoded[n] = Vector2i(_oct_word(n.octahedron_encode()),-1 if word==0xffff0000 else word)
			var pair: Vector2i = encoded[n]
			_normal_words[2*i] = pair.x
			_normal_words[2*i+1] = pair.y
		mesh.surface_update_vertex_region(0,count*12,_normal_words.to_byte_array())
		_uploaded_normals = normals
		normal_uploads += 1
	if uv!=_uploaded_uv:
		mesh.surface_update_attribute_region(0,0,uv.to_byte_array())
		_uploaded_uv = uv
		attribute_uploads += 1
	_update_dynamic_aabb(positions,surface)
	return true

func _update_dynamic_aabb(positions: PackedVector3Array,surface: float) -> void:
	# Keep a conservative culling box, including the fixed-step height bound.
	# For externally supplied larger heights, expand rather than clip.
	var low := surface-.025
	var high := surface+.025
	for p in positions:
		low = minf(low,p.y)
		high = maxf(high,p.y)
	var size := model.bounds.size
	var box := AABB(Vector3(-size.x*.5-.001,low,-size.y*.5-.001),Vector3(size.x+.002,high-low,size.y+.002))
	if mesh.custom_aabb!=box:
		mesh.custom_aabb = box
