extends RefCounted
## Passive surface tracer: transports a bounded cosmetic foam quantity
## through certified wet faces. No feedback into water or gameplay.
const MAX_MASS := 1.0
const DECAY := 1.8
const MAX_FACE_FRACTION := .25
const GENERATION_RATE := .35
const SHEAR_THRESHOLD := .015
const SHEAR_FULL := .12
const BANK_DECAY := .9
var bank := PackedFloat64Array()
var generation_enabled := false
var retention_enabled := false
var retained := PackedFloat64Array()
# Mass-weighted maturity moments: fresh foam has zero maturity.
var aging_enabled := false
var deformation_enabled := false
var packing_enabled := false
var packing := PackedFloat32Array()
const PACKING_RATE := 6.0
const UNPACKING_RATE := 3.0
# Double-angle anisotropy: reversal preserves the same ellipse axis.
var deformation := PackedVector2Array()
const DEFORMATION_RATE := 9.0
const RELAXATION_RATE := 4.0
const MAX_DEFORMATION := .35
var mature := PackedFloat64Array()
var mature_retained := PackedFloat64Array()
const AGING_RATE := 1.4
const RETAINED_AGING_RATE := .8
const CAPTURE_RATE := 4.0
const RELEASE_RATE := 7.0
const RETAINED_DECAY := .6
var mass := PackedFloat64Array()
var volumes := PackedFloat64Array()
var total := 0.0
# Scratch storage belongs to this model; never shared across jobs.
var requests := PackedFloat64Array()
var velocities := PackedVector2Array()
var counts := PackedVector2Array()
var inflow := PackedFloat64Array()
var speeds := PackedFloat64Array()
var curl := PackedFloat64Array()
var changes := PackedFloat64Array()
var age_changes := PackedFloat64Array()
var exposure := PackedFloat64Array()
# Only valid inside one auxiliary substep, after circulation corrections.
var fused_faces_enabled := false
# Exact zero support only; no visual epsilon or mass truncation.
var sparse_transport_enabled := false
var sparse_skipped_faces := 0
var sparse_skipped_cells := 0
var sparse_skipped_exchange := 0
# Certified model topology only. Standalone callers retain the full scan
# unless they explicitly certify a freshly prepared adjacency cache.
var adjacency_transport_enabled := false
var adjacency_builds := 0
var adjacency_steps := 0
var adjacency_visited_faces := 0
var adjacency_avoided_faces := 0
var _adjacency: Array[PackedInt32Array] = []
var _adjacency_marks := PackedByteArray()
var _adjacency_candidates: Array[int] = []
var _adjacency_active_cells: Array[int] = []
var _adjacency_edge_count := -1

func invalidate_transport_faces() -> void:
	_adjacency_edge_count = -1
	_adjacency.clear()
	_adjacency_candidates.clear()
	_adjacency_active_cells.clear()
	_adjacency_marks.clear()

func prepare_transport_faces(edges: Array[Dictionary]) -> void:
	if _adjacency_edge_count==edges.size() and _adjacency.size()==mass.size():
		return
	invalidate_transport_faces()
	_adjacency.resize(mass.size())
	for i in range(mass.size()):
		_adjacency[i] = PackedInt32Array()
	for i in range(edges.size()):
		var edge := edges[i]
		var a: int = edge.a
		var b: int = edge.b
		var row := _adjacency[a]
		row.append(i)
		_adjacency[a] = row
		row = _adjacency[b]
		row.append(i)
		_adjacency[b] = row
	_adjacency_marks.resize(edges.size())
	_adjacency_edge_count = edges.size()
	adjacency_builds += 1

# Deduplicate incident faces and restore the original global edge order.
# Fall back on dense support; no approximate threshold on individual mass.
func _select_transport_faces(edges: Array[Dictionary],certified: bool) -> bool:
	if not sparse_transport_enabled or not adjacency_transport_enabled or not certified or _adjacency_edge_count!=edges.size() or _adjacency.size()!=mass.size():
		return false
	_adjacency_candidates.clear()
	_adjacency_active_cells.clear()
	for i in range(mass.size()):
		if mass[i]==0.0 and (not aging_enabled or mature[i]==0.0):
			continue
		_adjacency_active_cells.append(i)
		if _adjacency_active_cells.size()*4>mass.size():
			return false
	_adjacency_marks.fill(0)
	for i in _adjacency_active_cells:
		for index in _adjacency[i]:
			if _adjacency_marks[index]==0:
				_adjacency_marks[index] = 1
				_adjacency_candidates.append(index)
	_adjacency_candidates.sort()
	adjacency_steps += 1
	adjacency_visited_faces += _adjacency_candidates.size()
	adjacency_avoided_faces += edges.size()-_adjacency_candidates.size()
	return true
var fused_face_passes := 0
var _fused_active := false
var _fused_request := 0.0

func prepare_faces(cells: Array[Dictionary],edges: Array[Dictionary],spacing: Vector2,active_foam: bool) -> void:
	_fused_active = false
	if not fused_faces_enabled or spacing.x<=0.0 or spacing.y<=0.0:
		return
	var deform := deformation_enabled
	var exchange_active := active_foam and total>0.0 and retention_enabled
	var generate_active := active_foam and generation_enabled
	var pack := active_foam and packing_enabled
	# A single effect is cheaper on its original specialized path.
	if int(deform)+int(exchange_active)+int(generate_active)+int(pack)<2:
		return
	if deform:
		velocities.fill(Vector2.ZERO)
		counts.fill(Vector2.ZERO)
	if exchange_active:
		speeds.fill(0.0)
		curl.fill(0.0)
		for i in range(bank.size()):
			exposure[i] = bank[i]
	if generate_active:
		requests.fill(0.0)
	if pack:
		inflow.fill(0.0)
	_fused_request = 0.0
	for edge in edges:
		var ai: int = edge.a
		var bi: int = edge.b
		var q := float(edge.q)
		var direction := Vector2(cells[bi].id-cells[ai].id)
		var length := spacing.x if direction.x!=0.0 else spacing.y
		var inertia := float(edge.inertance)
		var aperture := float(edge.aperture)
		var restriction := 1.0-aperture
		if deform:
			var signed_speed := q*inertia*aperture/length
			if is_finite(signed_speed):
				var velocity := direction*signed_speed
				var count := direction.abs()
				velocities[ai] += velocity
				velocities[bi] += velocity
				counts[ai] += count
				counts[bi] += count
		var speed := absf(q)*inertia/length
		if exchange_active and is_finite(speed):
			speeds[ai] = maxf(speeds[ai],speed)
			speeds[bi] = maxf(speeds[bi],speed)
			exposure[ai] = maxf(exposure[ai],restriction)
			exposure[bi] = maxf(exposure[bi],restriction)
		if generate_active and is_finite(q) and absf(q)>=1e-12:
			var receiver := bi if q>0.0 else ai
			var shear := speed*(restriction+.35*bank[receiver])
			var strength := smoothstep(SHEAR_THRESHOLD,SHEAR_FULL,shear)
			requests[receiver] += strength
			_fused_request += strength
		if pack and is_finite(q):
			inflow[ai] -= q
			inflow[bi] += q
	_fused_active = true
	fused_face_passes += 1

func finish_faces() -> void:
	_fused_active = false

func setup(cells: Array[Dictionary],spacing: Vector2) -> void:
	mass.resize(cells.size())
	mass.fill(0.0)
	retained.resize(cells.size())
	retained.fill(0.0)
	mature.resize(cells.size())
	mature.fill(0.0)
	mature_retained.resize(cells.size())
	mature_retained.fill(0.0)
	deformation.resize(cells.size())
	deformation.fill(Vector2.ZERO)
	packing.resize(cells.size())
	packing.fill(0.0)
	volumes.resize(cells.size())
	bank.resize(cells.size())
	requests.resize(cells.size())
	velocities.resize(cells.size())
	counts.resize(cells.size())
	inflow.resize(cells.size())
	speeds.resize(cells.size())
	curl.resize(cells.size())
	changes.resize(cells.size())
	age_changes.resize(cells.size())
	exposure.resize(cells.size())
	var occupied := {}
	for cell in cells:
		occupied[cell.id] = true
	for i in range(cells.size()):
		var missing := 0
		for direction in [Vector2i.LEFT,Vector2i.RIGHT,Vector2i.UP,Vector2i.DOWN]:
			missing += int(not occupied.has(cells[i].id+direction))
		bank[i] = float(missing)/4.0
		volumes[i] = maxf(1e-12,float(cells[i].depth)*spacing.x*spacing.y)
	total = 0.0
	_fused_active = false
	fused_face_passes = 0
	sparse_skipped_faces = 0
	sparse_skipped_cells = 0
	sparse_skipped_exchange = 0
	invalidate_transport_faces()
	adjacency_builds = 0
	adjacency_steps = 0
	adjacency_visited_faces = 0
	adjacency_avoided_faces = 0

func seed(index: int,amount: float) -> bool:
	if index<0 or index>=mass.size() or not is_finite(amount) or amount<=0.0:
		return false
	var added := minf(amount,maxf(0.0,MAX_MASS-total))
	mass[index] += added
	total += added
	return added>0.0

# A cosmetic source proportional to constriction shear and bank exposure.
# Sources are downstream only, based on certified wet faces, and share a
# global production budget. No physical energy is added.
func generate(cells: Array[Dictionary],edges: Array[Dictionary],spacing: Vector2,dt: float) -> float:
	if not generation_enabled or not is_finite(dt) or dt<=0.0 or spacing.x<=0.0 or spacing.y<=0.0:
		return 0.0
	var total_request := _fused_request if _fused_active else 0.0
	if not _fused_active:
		requests.fill(0.0)
		for edge in edges:
			var q := float(edge.q)
			if not is_finite(q) or absf(q)<1e-12:
				continue
			var a: Vector2i = cells[edge.a].id
			var b: Vector2i = cells[edge.b].id
			var length := spacing.x if a.x!=b.x else spacing.y
			var speed := absf(q)*float(edge.inertance)/length
			var receiver: int = edge.b if q>0.0 else edge.a
			var restriction := 1.0-float(edge.aperture)
			var shear := speed*(restriction+.35*bank[receiver])
			var strength := smoothstep(SHEAR_THRESHOLD,SHEAR_FULL,shear)
			requests[receiver] += strength
			total_request += strength
	if total_request<=0.0:
		return 0.0
	var budget := minf(maxf(0.0,MAX_MASS-total),GENERATION_RATE*dt*minf(total_request,1.0))
	for i in range(requests.size()):
		mass[i] += budget*requests[i]/total_request
	total += budget
	return budget

static func deformation_target(velocity: Vector2) -> Vector2:
	if not velocity.is_finite() or velocity.length_squared()<1e-10:
		return Vector2.ZERO
	var axis := velocity.normalized()
	return Vector2(axis.x*axis.x-axis.y*axis.y,2.0*axis.x*axis.y)*MAX_DEFORMATION*smoothstep(.005,.12,velocity.length())

func advance_deformation(cells: Array[Dictionary],edges: Array[Dictionary],spacing: Vector2,dt: float) -> void:
	if not is_finite(dt) or dt<=0.0 or spacing.x<=0.0 or spacing.y<=0.0:
		return
	if not deformation_enabled:
		deformation.fill(Vector2.ZERO)
		return
	if not _fused_active:
		velocities.fill(Vector2.ZERO)
		counts.fill(Vector2.ZERO)
		for edge in edges:
			var direction := Vector2(cells[edge.b].id-cells[edge.a].id)
			var length := spacing.x if direction.x!=0.0 else spacing.y
			var speed := float(edge.q)*float(edge.inertance)*float(edge.aperture)/length
			if not is_finite(speed):
				continue
			var a: int = edge.a
			var b: int = edge.b
			var velocity := direction*speed
			var count := direction.abs()
			velocities[a] += velocity
			velocities[b] += velocity
			counts[a] += count
			counts[b] += count
	for i in range(cells.size()):
		var velocity := velocities[i]/Vector2(maxf(1.0,counts[i].x),maxf(1.0,counts[i].y))
		var target := deformation_target(velocity)
		var rate := DEFORMATION_RATE if target.length_squared()>deformation[i].length_squared() else RELAXATION_RATE
		deformation[i] = deformation[i].lerp(target,1.0-exp(-rate*dt)).limit_length(MAX_DEFORMATION)

# Local cosmetic packing: crowding plus net convergence of certified
# face fluxes. This is not a bubble collision or pressure solver.
func advance_packing(edges: Array[Dictionary],dt: float) -> void:
	if not is_finite(dt) or dt<=0.0:
		return
	if not packing_enabled:
		packing.fill(0.0)
		return
	if not _fused_active:
		inflow.fill(0.0)
		for edge in edges:
			var q := float(edge.q)
			if not is_finite(q):
				continue
			inflow[edge.a] -= q
			inflow[edge.b] += q
	for i in range(mass.size()):
		var crowd := smoothstep(.015,.12,visible_mass(i))
		var compression := clampf(inflow[i]/volumes[i],-8.0,8.0)
		var converge := smoothstep(0.0,4.0,compression)
		var disperse := smoothstep(0.0,4.0,-compression)
		var target := clampf(crowd*(.65+.35*converge)*(1.0-.7*disperse),0.0,1.0)
		var rate := PACKING_RATE if target>packing[i] else UNPACKING_RATE
		packing[i] = clampf(lerpf(packing[i],target,1.0-exp(-rate*dt)),0.0,1.0)

func visible_mass(index: int) -> float:
	return mass[index]+retained[index]

func maturity(index: int) -> float:
	return clampf((mature[index]+mature_retained[index])/maxf(visible_mass(index),1e-12),0.0,1.0) if aging_enabled else 0.0

# Exchange between mobile and locally retained cosmetic tracer. Exposure
# comes from dry neighbours, restricted faces and measured loop circulation.
# Strong currents release retained foam. No change to hydraulic state.
func exchange(cells: Array[Dictionary],edges: Array[Dictionary],loops: Array[Dictionary],spacing: Vector2,dt: float) -> void:
	if not is_finite(dt) or dt<=0.0 or spacing.x<=0.0 or spacing.y<=0.0:
		return
	if not retention_enabled:
		for i in range(mass.size()):
			mass[i] += retained[i]
			mature[i] += mature_retained[i]
			mature_retained[i] = 0.0
			retained[i] = 0.0
		return
	if not _fused_active:
		speeds.fill(0.0)
		curl.fill(0.0)
		for i in range(bank.size()):
			exposure[i] = bank[i]
		for edge in edges:
			var a: Vector2i = cells[edge.a].id
			var b: Vector2i = cells[edge.b].id
			var length := spacing.x if a.x!=b.x else spacing.y
			var speed := absf(float(edge.q))*float(edge.inertance)/length
			if not is_finite(speed):
				continue
			var ai: int = edge.a
			var bi: int = edge.b
			var restriction := 1.0-float(edge.aperture)
			speeds[ai] = maxf(speeds[ai],speed)
			speeds[bi] = maxf(speeds[bi],speed)
			exposure[ai] = maxf(exposure[ai],restriction)
			exposure[bi] = maxf(exposure[bi],restriction)
	for loop in loops:
		var circulation := 0.0
		for j in range(4):
			var edge := edges[int(loop.refs[j])]
			circulation += (1.0 if j<2 else -1.0)*float(edge.inertance)*float(edge.q)
		var strength := smoothstep(.005,.08,absf(circulation)/float(loop.area))
		for ref in loop.refs:
			var edge := edges[int(ref)]
			curl[edge.a] = maxf(curl[edge.a],strength)
			curl[edge.b] = maxf(curl[edge.b],strength)
	var skipped := 0
	for i in range(mass.size()):
		if sparse_transport_enabled and mass[i]==0.0 and retained[i]==0.0 and mature[i]==0.0 and mature_retained[i]==0.0:
			skipped += 1
			continue
		var moving := smoothstep(.001,.015,speeds[i])
		var flush := smoothstep(.025,.12,speeds[i])
		var trap := maxf(exposure[i],curl[i])*moving*(1.0-flush)
		var release := 1.0-exp(-RELEASE_RATE*maxf(flush,1.0-maxf(exposure[i],curl[i]))*dt)
		var released := retained[i]*release
		var old_released := mature_retained[i]*release
		retained[i] -= released
		mature_retained[i] -= old_released
		mass[i] += released
		mature[i] += old_released
		var fraction := 1.0-exp(-CAPTURE_RATE*trap*dt)
		var captured := mass[i]*fraction
		var old_captured := mature[i]*fraction
		mass[i] -= captured
		mature[i] -= old_captured
		retained[i] += captured
		mature_retained[i] += old_captured
	sparse_skipped_exchange += skipped

func advance(edges: Array[Dictionary],dt: float,decay: float = DECAY,certified_topology: bool = false) -> void:
	if not is_finite(dt) or dt<=0.0 or not is_finite(decay) or decay<0.0:
		return
	# Simultaneous upwind transfer: each cell has at most four outgoing
	# faces, each limited to a quarter of its mass per substep.
	changes.fill(0.0)
	if aging_enabled:
		age_changes.fill(0.0)
	var skipped_faces := 0
	var indexed := _select_transport_faces(edges,certified_topology)
	var face_count := _adjacency_candidates.size() if indexed else edges.size()
	for i in range(face_count):
		var edge := edges[_adjacency_candidates[i] if indexed else i]
		var q := float(edge.q)
		if not is_finite(q) or q==0.0:
			continue
		var donor: int = edge.a if q>0.0 else edge.b
		var donor_mass := mass[donor]
		if sparse_transport_enabled and donor_mass==0.0 and (not aging_enabled or mature[donor]==0.0):
			skipped_faces += 1
			continue
		var receiver: int = edge.b if q>0.0 else edge.a
		var fraction := minf(MAX_FACE_FRACTION,absf(q)*dt/volumes[donor])
		var moved := donor_mass*fraction
		changes[donor] -= moved
		changes[receiver] += moved
		if aging_enabled:
			var old_moved := mature[donor]*fraction
			age_changes[donor] -= old_moved
			age_changes[receiver] += old_moved
	sparse_skipped_faces += skipped_faces
	var fade := exp(-decay*dt)
	var retained_fade := exp(-decay*dt*RETAINED_DECAY/DECAY)
	var aging_mix := 1.0-exp(-AGING_RATE*dt)
	var retained_aging_mix := 1.0-exp(-RETAINED_AGING_RATE*dt)
	total = 0.0
	var skipped_cells := 0
	for i in range(mass.size()):
		if sparse_transport_enabled and mass[i]==0.0 and changes[i]==0.0 and retained[i]==0.0 and mature[i]==0.0 and mature_retained[i]==0.0 and (not aging_enabled or age_changes[i]==0.0):
			skipped_cells += 1
			continue
		# A slower cosmetic decay retains foam near dry banks. The
		# transport itself remains conservative and unchanged.
		var local_fade := exp(-decay*dt*lerpf(1.0,BANK_DECAY/DECAY,bank[i])) if generation_enabled else fade
		mass[i] = maxf(0.0,mass[i]+changes[i])*local_fade
		retained[i] *= retained_fade
		if aging_enabled:
			var old_mobile := clampf((mature[i]+age_changes[i])*local_fade,0.0,mass[i])
			var old_retained := clampf(mature_retained[i]*retained_fade,0.0,retained[i])
			mature[i] = lerpf(old_mobile,mass[i],aging_mix)
			mature_retained[i] = lerpf(old_retained,retained[i],retained_aging_mix)
		else:
			mature[i] = 0.0
			mature_retained[i] = 0.0
		total += mass[i]+retained[i]
	sparse_skipped_cells += skipped_cells
