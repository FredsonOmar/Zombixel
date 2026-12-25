extends RefCounted
## Conservative remap when gate connectivity changes on the same wet grid.
## Closing an edge dissipates its flux energy; new edges start at rest.
## Wet-cell changes require separate inundation handling and are rejected.
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")

static func transfer(previous: Model,next: Model) -> bool:
	if previous==null or next==null or previous==next or previous.cells.is_empty() or previous.bounds!=next.bounds or previous.grid!=next.grid or previous.cells.size()!=next.cells.size():
		return false
	for cell in next.cells:
		if not previous.indices.has(cell.id):
			return false
	var fluxes := {}
	for edge in previous.edges:
		var a: Vector2i = previous.cells[edge.a].id
		var b: Vector2i = previous.cells[edge.b].id
		fluxes[Vector4i(a.x,a.y,b.x,b.y)] = edge
	for cell in next.cells:
		cell.h = previous.height_at(cell.id)
	for edge in next.edges:
		var a: Vector2i = next.cells[edge.a].id
		var b: Vector2i = next.cells[edge.b].id
		var old: Dictionary = fluxes.get(Vector4i(a.x,a.y,b.x,b.y),{})
		edge.q = 0.0
		if not old.is_empty():
			# Preserve flux unless it would increase kinetic energy.
			edge.q = float(old.q)*minf(1.0,sqrt(float(old.inertance)/float(edge.inertance)))
	next.debt = previous.debt
	next.steps = previous.steps
	next.dropped_time = previous.dropped_time
	next.turbulence_enabled = previous.turbulence_enabled
	next.turbulence_loss = previous.turbulence_loss
	next.circulation_enabled = previous.circulation_enabled
	next.circulation_loss = previous.circulation_loss
	next.foam_enabled = previous.foam_enabled
	next.foam.generation_enabled = previous.foam.generation_enabled
	next.foam.retention_enabled = previous.foam.retention_enabled
	next.foam.aging_enabled = previous.foam.aging_enabled
	next.foam.deformation_enabled = previous.foam.deformation_enabled
	next.foam.packing_enabled = previous.foam.packing_enabled
	for cell in next.cells:
		next.foam.mass[next.indices[cell.id]] = previous.foam.mass[previous.indices[cell.id]]
		next.foam.retained[next.indices[cell.id]] = previous.foam.retained[previous.indices[cell.id]]
		next.foam.mature[next.indices[cell.id]] = previous.foam.mature[previous.indices[cell.id]]
		next.foam.mature_retained[next.indices[cell.id]] = previous.foam.mature_retained[previous.indices[cell.id]]
		next.foam.packing[next.indices[cell.id]] = previous.foam.packing[previous.indices[cell.id]]
		# Reset deformation across a changed boundary; no old flow direction
		# is imposed on a newly opened or closed face.
	next.foam.total = previous.foam.total
	next.particles_enabled = previous.particles_enabled
	next.tracers.inherit(previous.tracers)
	return true
