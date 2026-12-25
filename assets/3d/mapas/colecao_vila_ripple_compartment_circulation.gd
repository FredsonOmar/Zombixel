extends RefCounted
## Local four-face circulation diagnostic and dissipative cycle projection.
## Only complete wet loops are eligible; not a Navier-Stokes vortex solver.
var loops: Array[Dictionary] = []
const SIGNS := [1.0,1.0,-1.0,-1.0]
const MAX_DAMPING := 3.0

func setup(cells: Array[Dictionary],edges: Array[Dictionary],spacing: Vector2) -> void:
	loops.clear()
	if not spacing.is_finite() or spacing.x<=0.0 or spacing.y<=0.0:
		return
	var by_pair := {}
	var indices := {}
	for i in range(cells.size()):
		indices[cells[i].id] = i
	for i in range(edges.size()):
		by_pair[Vector2i(edges[i].a,edges[i].b)] = i
	for cell in cells:
		var loop := _make_loop(cell,indices,by_pair,edges,spacing)
		if not loop.is_empty():
			loops.append(loop)

func _make_loop(cell: Dictionary,indices: Dictionary,by_pair: Dictionary,edges: Array[Dictionary],spacing: Vector2) -> Dictionary:
	var a: Vector2i = cell.id
	var b: int = indices.get(a+Vector2i.RIGHT,-1)
	var c: int = indices.get(a+Vector2i.ONE,-1)
	var d: int = indices.get(a+Vector2i.DOWN,-1)
	if b<0 or c<0 or d<0:
		return {}
	var ai: int = indices[a]
	var refs := PackedInt32Array()
	var inertia := 0.0
	var opening := 1.0
	for key in [Vector2i(ai,b),Vector2i(b,c),Vector2i(d,c),Vector2i(ai,d)]:
		var i: int = by_pair.get(key,-1)
		if i<0:
			return {}
		refs.append(i)
		inertia += float(edges[i].inertance)
		opening = minf(opening,float(edges[i].aperture))
	if inertia<=0.0:
		return {}
	return {"id":a,"center":Vector2(cell.point)+spacing*.5,"refs":refs,"inertia":inertia,"area":spacing.x*spacing.y,"damping":MAX_DAMPING*(1.0-opening)}

# Only the at-most-two squares bordering each changed face need new
# coefficients. Other loops retain identity and merely remap shifted refs.
func refresh_local(cells: Array[Dictionary],edges: Array[Dictionary],spacing: Vector2,indices: Dictionary,by_pair: Dictionary,changed: Array[Vector2i],remap: PackedInt32Array) -> int:
	var affected := {}
	for pair in changed:
		var a: Vector2i = cells[pair.x].id
		var b: Vector2i = cells[pair.y].id
		affected[a] = true
		affected[a-Vector2i.DOWN if a.y==b.y else a-Vector2i.RIGHT] = true
	var previous := {}
	for loop in loops:
		previous[loop.id] = loop
	var updated: Array[Dictionary] = []
	var recalculated := 0
	for cell in cells:
		var id: Vector2i = cell.id
		if affected.has(id):
			recalculated += 1
			var loop := _make_loop(cell,indices,by_pair,edges,spacing)
			if not loop.is_empty():
				updated.append(loop)
		elif previous.has(id):
			var loop: Dictionary = previous[id]
			var refs: PackedInt32Array = loop.refs
			var shifted := false
			for j in range(4):
				var next_index := remap[refs[j]]
				if next_index!=refs[j]:
					refs[j] = next_index
					shifted = true
			if shifted:
				loop.refs = refs
			updated.append(loop)
	loops.assign(updated)
	return recalculated

static func circulation(loop: Dictionary,edges: Array[Dictionary]) -> float:
	var total := 0.0
	for i in range(4):
		var e := edges[int(loop.refs[i])]
		total += SIGNS[i]*float(e.inertance)*float(e.q)
	return total

func peak_vorticity(edges: Array[Dictionary]) -> float:
	var peak := 0.0
	for loop in loops:
		peak = maxf(peak,absf(circulation(loop,edges))/float(loop.area))
	return peak

# Weighted orthogonal projection along a divergence-free loop. Each
# cell sees one equal incoming and outgoing correction. The decrease
# in kinetic energy is exact, even for unequal edge inertances.
func dissipate(edges: Array[Dictionary],dt: float) -> float:
	if not is_finite(dt) or dt<=0.0:
		return 0.0
	var lost := 0.0
	for loop in loops:
		if float(loop.damping)<=0.0:
			continue
		var q := circulation(loop,edges)/float(loop.inertia)
		var scale := exp(-float(loop.damping)*dt)
		var correction := q*(1.0-scale)
		for i in range(4):
			edges[int(loop.refs[i])].q -= SIGNS[i]*correction
		lost += .5*float(loop.inertia)*q*q*(1.0-scale*scale)
	return lost
