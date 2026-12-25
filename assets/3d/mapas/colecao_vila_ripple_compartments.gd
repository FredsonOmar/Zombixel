extends RefCounted
## V78 bounded linear shallow-water reference model on a certified wet grid.
## Cell volume perturbations exchange through shared wet faces. No gameplay
## water authority; the supplied adapter must certify the local footprint.
const Circulation = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_circulation.gd")
const Foam = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_foam.gd")
const Particles = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_particles.gd")
const GRAVITY := 9.81
const MAX_SIDE := 15
const MIN_DEPTH := .005
const MAX_DEPTH := .25
const STEP := 1.0/120.0
const MAX_STEPS := 24
const MAX_HEIGHT := .002
const MAX_FIELD_HEIGHT := .012
const MIN_APERTURE := .01
const MAX_QUADRATIC_DRAG := 2.0e7
var cells: Array[Dictionary] = []
var edges: Array[Dictionary] = []
var indices: Dictionary = {}
var bounds := Rect2()
var spacing := Vector2.ZERO
var grid := Vector2i.ZERO
var samples := 0
var debt := 0.0
var steps := 0
var dropped_time := 0.0
var last_step_cost_us := 0.0
# Experimental packed sweep; dictionaries remain authoritative at all
# public boundaries and between auxiliary substeps.
var packed_sweep_enabled := false
var packed_sweep_steps := 0
var _packed_heights := PackedFloat64Array()
var _packed_fluxes := PackedFloat64Array()
var _packed_a := PackedInt32Array()
var _packed_b := PackedInt32Array()
var _packed_coefficients := PackedFloat64Array()
# Reused by validation only; live heights and fluxes are never changed.
var _probe_depths := PackedFloat64Array()
var _probe_centers := PackedVector2Array()
var _candidate_faces: Array[Vector2i] = []
var _edge_lookup: Dictionary = {}
var local_auxiliary_enabled := true
var last_local_loops := 0
var last_local_particle_refs := 0
var turbulence_enabled := false
var turbulence_loss := 0.0
var circulation_enabled := false
var circulation_loss := 0.0
var circulation := Circulation.new()
var foam_enabled := false
var foam := Foam.new()
var particles_enabled := false
var tracers := Particles.new()

func build(area: Rect2,dimensions: Vector2i,depth_at: Callable,face_open: Callable = Callable()) -> bool:
	cells.clear()
	edges.clear()
	indices.clear()
	samples = 0
	debt = 0.0
	steps = 0
	dropped_time = 0.0
	last_step_cost_us = 0.0
	packed_sweep_steps = 0
	turbulence_loss = 0.0
	circulation_loss = 0.0
	circulation.loops.clear()
	foam.setup(cells,Vector2.ZERO)
	tracers.setup(cells,edges,Vector2.ZERO)
	_probe_depths.clear()
	_probe_centers.clear()
	_candidate_faces.clear()
	_edge_lookup.clear()
	last_local_loops = 0
	last_local_particle_refs = 0
	if not area.position.is_finite() or not area.size.is_finite() or area.size.x<=0.0 or area.size.y<=0.0 or area.size.length()>1.4 or dimensions.x<2 or dimensions.y<2 or dimensions.x>MAX_SIDE or dimensions.y>MAX_SIDE or not depth_at.is_valid():
		return false
	bounds = area
	grid = dimensions
	spacing = area.size/Vector2(grid)
	_probe_centers.resize(grid.x*grid.y)
	for y in range(grid.y):
		for x in range(grid.x):
			var id := Vector2i(x,y)
			var p := area.position+(Vector2(id)+Vector2(.5,.5))*spacing
			_probe_centers[y*grid.x+x] = p
			var depth := _depth(depth_at,p)
			if depth<MIN_DEPTH:
				continue
			indices[id] = cells.size()
			cells.append({"id":id,"point":p,"depth":depth,"h":0.0})
	for cell in cells:
		var id: Vector2i = cell.id
		var a: int = indices[id]
		for direction in [Vector2i.RIGHT,Vector2i.DOWN]:
			var neighbor: Vector2i = id+direction
			if not indices.has(neighbor):
				continue
			var b: int = indices[neighbor]
			_candidate_faces.append(Vector2i(a,b))
			var p: Vector2 = cell.point
			var q: Vector2 = cells[b].point
			var aperture := 1.0
			if face_open.is_valid():
				aperture = opening_fraction(face_open.call(p,q))
			if aperture<MIN_APERTURE:
				continue
			var depth := minf(float(cell.depth),minf(float(cells[b].depth),_depth(depth_at,(p+q)*.5)))
			if depth<MIN_DEPTH:
				continue
			var length := spacing.x if direction==Vector2i.RIGHT else spacing.y
			var width := spacing.y if direction==Vector2i.RIGHT else spacing.x
			var edge := _make_edge(a,b,depth,aperture,length,width)
			edges.append(edge)
			_edge_lookup[Vector2i(a,b)] = edge
	circulation.setup(cells,edges,spacing)
	foam.setup(cells,spacing)
	tracers.setup(cells,edges,spacing)
	_probe_depths.resize(cells.size())
	return not cells.is_empty()

func _make_edge(a: int,b: int,depth: float,aperture: float,length: float,width: float) -> Dictionary:
	# Inertance and phenomenological contraction loss in volume-flux coordinates.
	var section := depth*width*aperture
	var loss := (1.0-aperture)*(1.0-aperture)
	var drag := minf(MAX_QUADRATIC_DRAG,loss/(2.0*length*section))
	var inertia := length/section
	var damping := .55+.012/depth+2.0*(1.0-aperture)
	var omega := sqrt(2.0*GRAVITY/(spacing.x*spacing.y*inertia))
	var phase := omega*(STEP*.5)
	return {"a":a,"b":b,"inertance":inertia,"q":0.0,"damping":damping,"aperture":aperture,"quadratic_drag":drag,"omega":omega,"cos_half":cos(phase),"sin_half":sin(phase),"fade_half":exp(-damping*(STEP*.5))}

# -1: changed wet cells/depths require legacy rebuild; 0: within existing
# tolerances; positive: number of changed faces. No mutation before validation.
func refresh_faces(depth_at: Callable,face_open: Callable = Callable()) -> int:
	if cells.is_empty() or not depth_at.is_valid():
		return -1
	for y in range(grid.y):
		for x in range(grid.x):
			var depth := _depth(depth_at,_probe_centers[y*grid.x+x])
			var index: int = indices.get(Vector2i(x,y),-1)
			if index<0:
				if depth>=MIN_DEPTH:
					return -1
			elif depth!=float(cells[index].depth):
				return -1
	var next: Array[Dictionary] = []
	var changed_pairs: Array[Vector2i] = []
	var opened: Array[Vector2i] = []
	var remap := PackedInt32Array()
	remap.resize(edges.size())
	remap.fill(-1)
	var old_cursor := 0
	var changed := 0
	var significant := false
	for pair in _candidate_faces:
		var a := pair.x
		var b := pair.y
		var p: Vector2 = cells[a].point
		var q: Vector2 = cells[b].point
		var old: Dictionary = _edge_lookup.get(pair,{})
		var old_index := -1
		if not old.is_empty():
			old_index = old_cursor
			old_cursor += 1
		var aperture := opening_fraction(face_open.call(p,q)) if face_open.is_valid() else 1.0
		var depth := minf(float(cells[a].depth),minf(float(cells[b].depth),_depth(depth_at,(p+q)*.5))) if aperture>=MIN_APERTURE else 0.0
		if depth<MIN_DEPTH:
			if not old.is_empty():
				changed += 1
				changed_pairs.append(pair)
				significant = true
			continue
		if old_index>=0:
			remap[old_index] = next.size()
		else:
			opened.append(pair)
		var horizontal: bool = cells[a].id.x!=cells[b].id.x
		var length := spacing.x if horizontal else spacing.y
		var width := spacing.y if horizontal else spacing.x
		var inertia := length/(depth*width*aperture)
		if not old.is_empty() and float(old.aperture)==aperture and float(old.inertance)==inertia:
			next.append(old)
			continue
		changed += 1
		changed_pairs.append(pair)
		significant = significant or old.is_empty() or absf(float(old.aperture)-aperture)>.001 or absf(float(old.inertance)-inertia)>float(old.inertance)*.05
		var edge := _make_edge(a,b,depth,aperture,length,width)
		if not old.is_empty():
			edge.q = float(old.q)*minf(1.0,sqrt(float(old.inertance)/float(edge.inertance)))
		next.append(edge)
	if not significant:
		return 0
	var by_pair := {}
	_edge_lookup.clear()
	for i in range(next.size()):
		var edge := next[i]
		var pair := Vector2i(edge.a,edge.b)
		_edge_lookup[pair] = edge
		by_pair[pair] = i
	# Only changed squares need new coefficients; indices of other loops
	# and particles are remapped without reconstructing their geometry.
	if local_auxiliary_enabled:
		last_local_loops = circulation.refresh_local(cells,next,spacing,indices,by_pair,changed_pairs,remap)
		last_local_particle_refs = tracers.refresh_local(cells,edges,opened,by_pair,remap)
		edges.assign(next)
	else:
		edges.assign(next)
		circulation.setup(cells,edges,spacing)
		tracers.refresh_faces(cells,edges)
		last_local_loops = cells.size()
		last_local_particle_refs = edges.size()*2
	foam.deformation.fill(Vector2.ZERO)
	foam.invalidate_transport_faces()
	last_step_cost_us = 0.0
	return changed

# Validate wet centres and every candidate face in the original ordering.
# Closed/dry faces are checked too, so openings cannot be missed.
# Same tolerances as the previous full rebuild comparison.
func topology_matches(depth_at: Callable,face_open: Callable = Callable()) -> bool:
	if cells.is_empty() or not depth_at.is_valid():
		return false
	var cursor := 0
	for y in range(grid.y):
		for x in range(grid.x):
			var depth := _depth(depth_at,_probe_centers[y*grid.x+x])
			var id := Vector2i(x,y)
			if depth<MIN_DEPTH:
				if indices.has(id):
					return false
				continue
			if cursor>=cells.size() or cells[cursor].id!=id or absf(depth-float(cells[cursor].depth))>.001:
				return false
			_probe_depths[cursor] = depth
			cursor += 1
	if cursor!=cells.size():
		return false
	var edge_cursor := 0
	for a in range(cells.size()):
		var id: Vector2i = cells[a].id
		var p: Vector2 = cells[a].point
		for direction in [Vector2i.RIGHT,Vector2i.DOWN]:
			var neighbor: Vector2i = id+direction
			if not indices.has(neighbor):
				continue
			var b: int = indices[neighbor]
			var q: Vector2 = cells[b].point
			var aperture := opening_fraction(face_open.call(p,q)) if face_open.is_valid() else 1.0
			if aperture<MIN_APERTURE:
				continue
			var depth := minf(_probe_depths[a],minf(_probe_depths[b],_depth(depth_at,(p+q)*.5)))
			if depth<MIN_DEPTH:
				continue
			if edge_cursor>=edges.size():
				return false
			var edge := edges[edge_cursor]
			var length := spacing.x if direction==Vector2i.RIGHT else spacing.y
			var width := spacing.y if direction==Vector2i.RIGHT else spacing.x
			var inertia := length/(depth*width*aperture)
			if edge.a!=a or edge.b!=b or absf(float(edge.aperture)-aperture)>.001 or absf(float(edge.inertance)-inertia)>float(edge.inertance)*.05:
				return false
			edge_cursor += 1
	return edge_cursor==edges.size()

# Backward compatible boolean gate, or finite fractional opening.
static func opening_fraction(value: Variant) -> float:
	if value is bool:
		return 1.0 if value else 0.0
	if (value is float or value is int) and is_finite(float(value)):
		return clampf(float(value),0.0,1.0)
	return 0.0

func _depth(source: Callable,p: Vector2) -> float:
	samples += 1
	var value: Variant = source.call(p)
	if not (value is float or value is int) or not is_finite(float(value)):
		return 0.0
	return clampf(float(value),0.0,MAX_DEPTH)

# Instantaneous continuity equation (m/s). The oriented edge flux is
# positive from a to b. Read-only; no influence on the integrator.
func height_rates() -> PackedFloat32Array:
	var rates := PackedFloat64Array()
	rates.resize(cells.size())
	var area := spacing.x*spacing.y
	if area>0.0:
		for edge in edges:
			var rate := float(edge.q)/area
			rates[edge.a] -= rate
			rates[edge.b] += rate
	var result := PackedFloat32Array()
	result.resize(rates.size())
	for i in range(rates.size()):
		result[i] = rates[i]
	return result

func volume() -> float:
	var sum := 0.0
	for cell in cells:
		sum += float(cell.h)*spacing.x*spacing.y
	return sum

func energy() -> float:
	var sum := 0.0
	var area := spacing.x*spacing.y
	for cell in cells:
		sum += .5*GRAVITY*area*float(cell.h)*float(cell.h)
	for edge in edges:
		sum += .5*float(edge.inertance)*float(edge.q)*float(edge.q)
	return sum

# A zero-net-volume impulse: raise one cell, lower its connected
# neighbors. No transfer through a closed edge and no uniform mode.
func impact(id: Vector2i,height: float) -> bool:
	if not indices.has(id) or not is_finite(height):
		return false
	var a: int = indices[id]
	var neighbors: Array[int] = []
	for edge in edges:
		if edge.a==a:
			neighbors.append(edge.b)
		elif edge.b==a:
			neighbors.append(edge.a)
	if neighbors.is_empty():
		return false
	var h := clampf(height,-MAX_HEIGHT,MAX_HEIGHT)
	var area := spacing.x*spacing.y
	var average := 0.0
	for b in neighbors:
		average += float(cells[b].h)/float(neighbors.size())
	var linear := GRAVITY*area*h*(float(cells[a].h)-average)
	var quadratic := .5*GRAVITY*area*h*h*(1.0+1.0/float(neighbors.size()))
	var budget := .5*GRAVITY*area*MAX_FIELD_HEIGHT*MAX_FIELD_HEIGHT
	if quadratic>0.0 and energy()+linear+quadratic>budget:
		var available := maxf(0.0,budget-energy())
		h *= clampf((-linear+sqrt(linear*linear+4.0*quadratic*available))/(2.0*quadratic),0.0,1.0)
	cells[a].h += h
	for b in neighbors:
		cells[b].h -= h/float(neighbors.size())
	if foam_enabled:
		foam.seed(a,.12*absf(h)/MAX_HEIGHT)
	if particles_enabled:
		tracers.seed(id,absf(h)/MAX_HEIGHT)
	return true

# Exact two-cell oscillator. Each subflow preserves volume and the
# quadratic energy before damping. Symmetric sweeps avoid direction bias.
func _pair(edge: Dictionary,dt: float) -> void:
	var area := spacing.x*spacing.y
	var a: Dictionary = cells[edge.a]
	var b: Dictionary = cells[edge.b]
	var inertia := float(edge.inertance)
	var omega: float = edge.omega
	var cosine: float = edge.cos_half
	var sine: float = edge.sin_half
	var fade: float = edge.fade_half
	if dt!=STEP*.5:
		cosine = cos(omega*dt)
		sine = sin(omega*dt)
		fade = exp(-float(edge.damping)*dt)
	var mean := (float(a.h)+float(b.h))*.5
	var difference := float(a.h)-float(b.h)
	var flux := float(edge.q)
	var next_difference := difference*cosine-2.0*flux*sine/(area*omega)
	var next_flux := flux*cosine+GRAVITY*difference*sine/(inertia*omega)
	a.h = mean+next_difference*.5
	b.h = mean-next_difference*.5
	var damped := next_flux*fade
	if turbulence_enabled:
		# Exact update for dq/dt=-c*q*abs(q); sign is preserved.
		var reduced := damped/(1.0+float(edge.quadratic_drag)*absf(damped)*dt)
		turbulence_loss += .5*inertia*maxf(0.0,damped*damped-reduced*reduced)
		damped = reduced
	edge.q = damped

# Optional soft wall-clock budget: choose a cap using measured cost of
# preceding substeps. A minimum of one step prevents total starvation.
# The integration step never changes; unserved time stays in bounded debt.
func budget_cap(budget_us: float) -> int:
	if not is_finite(budget_us) or budget_us<=0.0:
		return MAX_STEPS
	if last_step_cost_us<=0.0:
		return 1
	return int(clampf(floor(budget_us/last_step_cost_us),1.0,float(MAX_STEPS)))

# Gather once per advance, not once per substep. Preserve the original
# arithmetic and traversal order, including quadratic drag accounting.
# Synchronize dictionaries before auxiliary solvers on each substep;
# circulation changes fluxes, so import those corrections before sweeping.
# No cached topology or coefficient assumptions across public calls.
func _advance_packed(cap: int) -> int:
	var n := edges.size()
	_packed_heights.resize(cells.size())
	_packed_fluxes.resize(n)
	_packed_a.resize(n)
	_packed_b.resize(n)
	_packed_coefficients.resize(n*6)
	var area := spacing.x*spacing.y
	for i in range(cells.size()):
		_packed_heights[i] = float(cells[i].h)
	for i in range(n):
		var e := edges[i]
		var k := i*6
		_packed_a[i] = e.a
		_packed_b[i] = e.b
		_packed_fluxes[i] = e.q
		_packed_coefficients[k] = e.cos_half
		_packed_coefficients[k+1] = e.sin_half
		_packed_coefficients[k+2] = area*float(e.omega)
		_packed_coefficients[k+3] = float(e.inertance)*float(e.omega)
		_packed_coefficients[k+4] = e.fade_half
		_packed_coefficients[k+5] = e.quadratic_drag
	var count := 0
	var auxiliary := circulation_enabled or foam_enabled or particles_enabled
	while debt>=STEP-.000000001 and count<cap:
		for j in range(2*n):
			var i := j if j<n else 2*n-1-j
			var k := i*6
			var a := _packed_a[i]
			var b := _packed_b[i]
			var ha := _packed_heights[a]
			var hb := _packed_heights[b]
			var q := _packed_fluxes[i]
			var mean := (ha+hb)*.5
			var difference := ha-hb
			var cosine := _packed_coefficients[k]
			var sine := _packed_coefficients[k+1]
			var next_difference := difference*cosine-2.0*q*sine/_packed_coefficients[k+2]
			var next_flux := q*cosine+GRAVITY*difference*sine/_packed_coefficients[k+3]
			_packed_heights[a] = mean+next_difference*.5
			_packed_heights[b] = mean-next_difference*.5
			var damped := next_flux*_packed_coefficients[k+4]
			if turbulence_enabled:
				var reduced := damped/(1.0+_packed_coefficients[k+5]*absf(damped)*(STEP*.5))
				turbulence_loss += .5*float(edges[i].inertance)*maxf(0.0,damped*damped-reduced*reduced)
				damped = reduced
			_packed_fluxes[i] = damped
		if auxiliary:
			_publish_packed_state()
			_advance_auxiliary()
			if circulation_enabled:
				for i in range(n):
					_packed_fluxes[i] = float(edges[i].q)
		debt = maxf(0.0,debt-STEP)
		count += 1
	if not auxiliary:
		_publish_packed_state()
	packed_sweep_steps += count
	return count

func _publish_packed_state() -> void:
	for i in range(cells.size()):
		cells[i].h = _packed_heights[i]
	for i in range(edges.size()):
		edges[i].q = _packed_fluxes[i]

func _advance_auxiliary() -> void:
	if circulation_enabled:
		circulation_loss += circulation.dissipate(edges,STEP)
	if foam.fused_faces_enabled and (foam_enabled or particles_enabled):
		foam.prepare_faces(cells,edges,spacing,foam_enabled)
	if foam_enabled or particles_enabled:
		if foam.deformation_enabled:
			foam.advance_deformation(cells,edges,spacing,STEP)
	if foam_enabled:
		if foam.total>0.0:
			foam.exchange(cells,edges,circulation.loops,spacing,STEP)
			if foam.adjacency_transport_enabled and foam.sparse_transport_enabled:
				foam.prepare_transport_faces(edges)
			foam.advance(edges,STEP,Foam.DECAY,true)
		if foam.generation_enabled:
			foam.generate(cells,edges,spacing,STEP)
		if foam.packing_enabled:
			foam.advance_packing(edges,STEP)
	if foam.fused_faces_enabled:
		foam.finish_faces()
	if particles_enabled:
		tracers.advance(edges,STEP)

func advance(delta: float,step_cap: int = MAX_STEPS,measure: bool = false) -> int:
	if not is_finite(delta) or delta<=0.0 or cells.is_empty():
		return 0
	var pending := debt+delta
	debt = minf(pending,STEP*MAX_STEPS)
	dropped_time += maxf(0.0,pending-debt)
	var cap := clampi(step_cap,1,MAX_STEPS)
	var start := Time.get_ticks_usec() if measure else 0
	var count := 0
	if packed_sweep_enabled and debt>=STEP-.000000001:
		count = _advance_packed(cap)
	while debt>=STEP-.000000001 and count<cap:
		for edge in edges:
			_pair(edge,STEP*.5)
		for i in range(edges.size()-1,-1,-1):
			_pair(edges[i],STEP*.5)
		_advance_auxiliary()
		debt = maxf(0.0,debt-STEP)
		count += 1
	steps += count
	if measure and count>0:
		var cost := maxf(1.0,float(Time.get_ticks_usec()-start)/float(count))
		last_step_cost_us = cost if last_step_cost_us<=0.0 else lerpf(last_step_cost_us,cost,.25)
	return count

func height_at(id: Vector2i) -> float:
	return float(cells[indices[id]].h) if indices.has(id) else 0.0
