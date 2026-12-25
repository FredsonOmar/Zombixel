extends "res://assets/3d/mapas/colecao_vila_ripple_echo_stream.gd"
## Optional persistent modal layer. A geometry adapter supplies explicit
## rigid walls and a revision; no guessing from dry shoreline.
const Modal = preload("res://assets/3d/mapas/colecao_vila_ripple_resonance.gd")
const ModalState = preload("res://assets/3d/mapas/colecao_vila_ripple_resonance_state.gd")
const ModalMaterial = preload("res://assets/3d/mapas/colecao_vila_ripple_resonance_material.gd")
const MAX_BASINS := 2
const RECHECK_INTERVAL := .10
const MAX_AGE := 12.0
var ripple_resonance_enabled := false
var ripple_resonance_source: Callable
var ripple_resonance_basins: Dictionary = {}
var ripple_resonance_impacts := 0
var ripple_resonance_builds := 0
var ripple_resonance_samples := 0

static func corridor(walls: Array) -> Dictionary:
	if walls.size()!=2 or not walls[0] is Dictionary or not walls[1] is Dictionary:
		return {}
	for wall in walls:
		if not wall.get("a") is Vector2 or not wall.get("b") is Vector2 or not wall.a.is_finite() or not wall.b.is_finite() or Vector2(wall.a).distance_to(wall.b)<.05:
			return {}
	var a: Vector2 = walls[0].a
	var tangent := (Vector2(walls[0].b)-a).normalized()
	var other := (Vector2(walls[1].b)-Vector2(walls[1].a)).normalized()
	if absf(tangent.cross(other))>.005:
		return {}
	var axis := Vector2(-tangent.y,tangent.x)
	var offset: Vector2 = walls[1].a-a
	var width := offset.dot(axis)
	if width<0.0:
		axis = -axis
		width = -width
	var p := offset.dot(tangent)
	var q := (Vector2(walls[1].b)-a).dot(tangent)
	var low := maxf(0.0,minf(p,q))
	var high := minf(a.distance_to(walls[0].b),maxf(p,q))
	if width<.10 or width>.60 or high-low<.05 or high-low>.60:
		return {}
	return {"origin":a+tangent*(low+high)*.5,"axis":axis,"width":width,"span":high-low,"left":String(walls[0].get("material","unknown")),"right":String(walls[1].get("material","unknown"))}

func _modal_spec(point: Vector3) -> Dictionary:
	if not ripple_resonance_enabled or not spill_fx_enabled or not ripple_resonance_source.is_valid() or not spill_water_depth_source.is_valid():
		return {}
	var raw: Variant = ripple_resonance_source.call(point)
	if not raw is Dictionary or not raw.get("walls") is Array or not raw.has("revision") or not raw.get("id") is String or String(raw.id).is_empty():
		return {}
	var geometry := corridor(raw.walls)
	if geometry.is_empty():
		return {}
	var at := Vector2(point.x,point.z)
	var ground := spill_terrain_height(at)
	var depth := spill_water_depth(Vector3(at.x,ground,at.y))
	var owner: Node3D = chunks.get(cart_chunk(point))
	if depth<.005 or not is_instance_valid(owner):
		return {}
	var surface := ground+depth
	var key := [raw.walls.duplicate(true),raw.revision,owner.get_instance_id(),spill_water_depth_source]
	return {"id":raw.id,"geometry":geometry,"owner":owner,"surface":surface,"depth":depth,"key":key,"anchor":point}

func _certify(spec: Dictionary) -> Dictionary:
	var g: Dictionary = spec.geometry
	var owner: Node3D = spec.owner
	var surface: float = spec.surface
	var depth: float = spec.depth
	var wet := func(p: Vector2) -> bool:
		ripple_resonance_samples += 1
		if not is_instance_valid(owner) or not _flow_wet(p,surface,owner):
			return false
		var ground := spill_terrain_height(p)
		return absf(spill_water_depth(Vector3(p.x,ground,p.y))-depth)<=.01
	return Modal.prepare(g.origin,g.axis,g.width,g.span,depth,g.left,g.right,wet)

func _remove_modal(id: String) -> void:
	var job: Dictionary = ripple_resonance_basins.get(id,{})
	if not job.is_empty() and is_instance_valid(job.node):
		job.node.free()
	ripple_resonance_basins.erase(id)

func _clear_modal() -> void:
	for id in ripple_resonance_basins.keys():
		_remove_modal(id)

func _emit_spill_mark(point: Vector3,direction: Vector3,energy: float,trail: bool) -> void:
	var before := spill_fx_marks.size()
	super._emit_spill_mark(point,direction,energy,trail)
	if trail or not is_finite(energy) or energy<=0.0 or spill_fx_marks.size()<=before or not spill_fx_marks[-1].ring:
		return
	var spec := _modal_spec(point)
	if spec.is_empty():
		return
	var id: String = spec.id
	var job: Dictionary = ripple_resonance_basins.get(id,{})
	if not job.is_empty() and (job.spec.key!=spec.key or absf(float(job.spec.surface)-float(spec.surface))>.005 or absf(float(job.spec.depth)-float(spec.depth))>.01):
		_remove_modal(id)
		job = {}
	if job.is_empty():
		if ripple_resonance_basins.size()>=MAX_BASINS:
			return
		var basin := _certify(spec)
		var state := ModalState.new()
		if not state.reset(basin):
			return
		var at := Vector2(point.x,point.z)
		if not state.impact(at,.012*sqrt(minf(energy,20.0)/20.0)):
			return
		var axis: Vector2 = basin.axis
		var tangent: Vector2 = basin.tangent
		var center := Vector2(basin.origin)+axis*float(basin.width)*.5
		var extent := axis.abs()*float(basin.width)+tangent.abs()*float(basin.span)
		var node := MeshInstance3D.new()
		node.name = "CargoStandingWave"
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var plane := PlaneMesh.new()
		plane.size = extent
		node.mesh = plane
		node.material_override = Interference.make_material([])
		spec.owner.add_child(node)
		node.global_position = Vector3(center.x,float(spec.surface)+.0045,center.y)
		job = {"node":node,"state":state,"spec":spec,"age":0.0,"recheck":0.0}
		ripple_resonance_basins[id] = job
		ripple_resonance_builds += 1
	else:
		if not job.state.impact(Vector2(point.x,point.z),.012*sqrt(minf(energy,20.0)/20.0)):
			return
		job.age = 0.0
	ripple_resonance_impacts += 1
	set_process(true)

func step_spill_fx(delta: float) -> void:
	super.step_spill_fx(delta)
	if not ripple_resonance_enabled or not spill_fx_enabled:
		_clear_modal()
		return
	if not is_finite(delta) or delta<=0.0:
		return
	for id in ripple_resonance_basins.keys():
		var job: Dictionary = ripple_resonance_basins[id]
		if not is_instance_valid(job.node) or not is_instance_valid(job.spec.owner):
			_remove_modal(id)
			continue
		var spec := _modal_spec(job.spec.anchor)
		job.age += delta
		job.recheck += delta
		if spec.is_empty() or spec.id!=id or spec.key!=job.spec.key or absf(float(spec.surface)-float(job.spec.surface))>.005 or absf(float(spec.depth)-float(job.spec.depth))>.005 or job.age>=MAX_AGE:
			_remove_modal(id)
			continue
		if job.recheck>=RECHECK_INTERVAL:
			job.recheck = 0.0
			if _certify(spec).is_empty():
				_remove_modal(id)
				continue
		job.state.advance(delta)
		# A damped state below the displacement AND velocity envelope
		# can release its visual resources before the hard age limit.
		if job.state.is_quiet():
			_remove_modal(id)
			continue
		var at: Vector3 = job.node.global_position
		ModalMaterial.update(job.node.material_override,job.state,Vector2(at.x,at.z))
	if not ripple_resonance_basins.is_empty():
		set_process(true)

func _refresh_positions(positions: Array[Vector3],force: bool) -> void:
	super._refresh_positions(positions,force)
	for id in ripple_resonance_basins.keys():
		var job: Dictionary = ripple_resonance_basins[id]
		if not is_instance_valid(job.node) or not is_instance_valid(job.spec.owner) or chunks.get(cart_chunk(job.spec.anchor))!=job.spec.owner:
			_remove_modal(id)

func clear_spill_fx() -> void:
	_clear_modal()
	super.clear_spill_fx()
