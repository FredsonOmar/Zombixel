extends "res://assets/3d/mapas/colecao_vila_ripple_resonance_stream.gd"
## Closed basins from explicitly tagged resident hydraulic colliders.
## Optional; the older open-corridor mode is independent.
const Geometry = preload("res://assets/3d/mapas/colecao_vila_ripple_basin_geometry.gd")
const Walls = preload("res://assets/3d/mapas/colecao_vila_ripple_wall_geometry.gd")
const BasinState = preload("res://assets/3d/mapas/colecao_vila_ripple_resonance_2d.gd")
const BasinMaterial = preload("res://assets/3d/mapas/colecao_vila_ripple_resonance_2d_material.gd")
var ripple_basin_enabled := false
var ripple_basin_shapes_source: Callable
var ripple_basin_jobs: Dictionary = {}
var ripple_basin_builds := 0
var ripple_basin_impacts := 0
var ripple_basin_samples := 0

func _basin_spec(at: Vector3) -> Dictionary:
	if not ripple_basin_enabled or not spill_fx_enabled or not ripple_basin_shapes_source.is_valid() or not spill_water_depth_source.is_valid():
		return {}
	var p := Vector2(at.x,at.z)
	var owner: Node3D = chunks.get(cart_chunk(at))
	if not is_instance_valid(owner):
		return {}
	var ground := spill_terrain_height(p)
	var depth := spill_water_depth(Vector3(p.x,ground,p.y))
	if depth<.005:
		return {}
	var raw: Variant = ripple_basin_shapes_source.call(at)
	if not raw is Array:
		return {}
	# Only resident shapes owned by this chunk are eligible.
	var resident: Array = []
	for i in range(mini(raw.size(),Walls.MAX_SHAPES)):
		var shape: Variant = raw[i]
		if is_instance_valid(shape) and shape is CollisionShape3D and owner.is_ancestor_of(shape):
			resident.append(shape)
	var faces := Walls.nearby(resident,at,ground+depth)
	var g := Geometry.recognize(p,faces)
	if g.is_empty():
		return {}
	var signature := []
	for face in faces:
		signature.append([face.shape_id,face.a,face.b,face.material])
	signature.sort_custom(func(a,b):return a[0]<b[0])
	return {"g":g,"owner":owner,"depth":depth,"surface":ground+depth,"anchor":at,"key":[signature,owner.get_instance_id(),spill_water_depth_source]}

func _basin_certify(spec: Dictionary) -> Dictionary:
	var owner: Node3D = spec.owner
	var surface: float = spec.surface
	var g: Dictionary = spec.g
	var depth_at := func(p: Vector2) -> float:
		ripple_basin_samples += 1
		if not is_instance_valid(owner) or not _flow_wet(p,surface,owner):
			return 0.0
		var ground := spill_terrain_height(p)
		return spill_water_depth(Vector3(p.x,ground,p.y))
	return BasinState.certify(g.origin,g.axis,g.size,spec.depth,g.materials,depth_at)

func _drop_basin(id: String) -> void:
	var job: Dictionary = ripple_basin_jobs.get(id,{})
	if not job.is_empty() and is_instance_valid(job.node):
		job.node.free()
	ripple_basin_jobs.erase(id)

func _clear_basins() -> void:
	for id in ripple_basin_jobs.keys():
		_drop_basin(id)

static func _same_basin(a: Dictionary,b: Dictionary) -> bool:
	return not b.is_empty() and a.g.id==b.g.id and a.key==b.key and absf(float(a.depth)-float(b.depth))<=.005 and absf(float(a.surface)-float(b.surface))<=.005

func _emit_spill_mark(point: Vector3,direction: Vector3,energy: float,trail: bool) -> void:
	var before := spill_fx_marks.size()
	super._emit_spill_mark(point,direction,energy,trail)
	if trail or not is_finite(energy) or energy<=0.0 or spill_fx_marks.size()<=before or not spill_fx_marks[-1].ring:
		return
	var spec := _basin_spec(point)
	if spec.is_empty():
		return
	var id: String = spec.g.id
	var job: Dictionary = ripple_basin_jobs.get(id,{})
	if not job.is_empty() and not _same_basin(job.spec,spec):
		_drop_basin(id)
		job = {}
	var impulse := .012*sqrt(minf(energy,20.0)/20.0)
	var p := Vector2(point.x,point.z)
	if job.is_empty():
		if ripple_basin_jobs.size()>=MAX_BASINS:
			return
		var state := BasinState.new()
		if not state.reset(_basin_certify(spec)) or not state.impact(p,impulse):
			return
		var basin := state.basin
		var axis: Vector2 = basin.axis
		var tangent: Vector2 = basin.tangent
		var dimensions: Vector2 = basin.size
		var center := Vector2(basin.origin)+(axis*dimensions.x+tangent*dimensions.y)*.5
		var node := MeshInstance3D.new()
		node.name = "CargoClosedBasinWave"
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var plane := PlaneMesh.new()
		plane.size = axis.abs()*dimensions.x+tangent.abs()*dimensions.y
		node.mesh = plane
		node.material_override = Interference.make_material([])
		spec.owner.add_child(node)
		node.global_position = Vector3(center.x,float(spec.surface)+.0045,center.y)
		job = {"node":node,"state":state,"spec":spec,"age":0.0,"recheck":0.0}
		ripple_basin_jobs[id] = job
		ripple_basin_builds += 1
	else:
		if not job.state.impact(p,impulse):
			return
		job.age = 0.0
	ripple_basin_impacts += 1
	set_process(true)

func step_spill_fx(delta: float) -> void:
	super.step_spill_fx(delta)
	if not ripple_basin_enabled or not spill_fx_enabled:
		_clear_basins()
		return
	if not is_finite(delta) or delta<=0.0:
		return
	for id in ripple_basin_jobs.keys():
		var job: Dictionary = ripple_basin_jobs[id]
		if not is_instance_valid(job.node) or not is_instance_valid(job.spec.owner):
			_drop_basin(id)
			continue
		var spec := _basin_spec(job.spec.anchor)
		job.age += delta
		job.recheck += delta
		if not _same_basin(job.spec,spec) or job.age>=MAX_AGE:
			_drop_basin(id)
			continue
		if job.recheck>=RECHECK_INTERVAL:
			job.recheck = 0.0
			if _basin_certify(spec).is_empty():
				_drop_basin(id)
				continue
		job.state.advance(delta)
		if job.state.energy()<.00000000001:
			_drop_basin(id)
			continue
		var at: Vector3 = job.node.global_position
		BasinMaterial.update(job.node.material_override,job.state,Vector2(at.x,at.z))
	if not ripple_basin_jobs.is_empty():
		set_process(true)

func _refresh_positions(positions: Array[Vector3],force: bool) -> void:
	super._refresh_positions(positions,force)
	for id in ripple_basin_jobs.keys():
		var job: Dictionary = ripple_basin_jobs[id]
		if not is_instance_valid(job.node) or not is_instance_valid(job.spec.owner) or chunks.get(cart_chunk(job.spec.anchor))!=job.spec.owner:
			_drop_basin(id)

func clear_spill_fx() -> void:
	_clear_basins()
	super.clear_spill_fx()
