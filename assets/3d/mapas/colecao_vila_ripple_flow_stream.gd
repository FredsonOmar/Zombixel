extends "res://assets/3d/mapas/colecao_vila_ripple_stream.gd"
## Opt-in review streamer: supplied water velocity moves cosmetic wave centres.
## The existing streamer still owns lifetimes, saves and group composition.
const Advection = preload("res://assets/3d/mapas/colecao_vila_ripple_advection.gd")
const FLOW_MOVE_STEP := .025
const FLOW_MOVE_MIN := .012
var ripple_flow_source: Callable
var ripple_flow_cursor := 0
var ripple_flow_moves := 0
var ripple_flow_bank_samples := 0

func _flow_wet(p: Vector2, surface: float, owner: Node3D) -> bool:
	if chunks.get(cart_chunk(Vector3(p.x,surface,p.y))) != owner:
		return false
	var ground := spill_terrain_height(p)
	var depth := spill_water_depth(Vector3(p.x,ground,p.y))
	return depth >= .005 and absf(ground+depth-surface) <= .025

func _step_ripple_flow(delta: float) -> bool:
	if not ripple_flow_source.is_valid() or not is_finite(delta) or delta <= 0.0 or not spill_fx_enabled:
		return false
	var candidates: Array[Dictionary] = []
	for mark in spill_fx_marks:
		if not mark.ring or not is_instance_valid(mark.node):
			continue
		var node: MeshInstance3D = mark.node
		var center := Vector2(node.global_position.x,node.global_position.z)
		var job: Advection = mark.get("flow_job")
		if job == null:
			job = Advection.new()
			job.reset(center)
			mark.flow_job = job
		var surface := float(mark.surface_y)
		var owner := node.get_parent() as Node3D
		var wet := func(p: Vector2) -> bool: return _flow_wet(p,surface,owner)
		var target := job.advance(delta,ripple_flow_source,wet)
		if center.distance_to(target) >= FLOW_MOVE_MIN:
			candidates.append({"mark":mark,"target":target,"center":center})
	if candidates.is_empty():
		return false
	# At most one full shoreline scan each update; rotate through due waves.
	var index := posmod(ripple_flow_cursor,candidates.size())
	ripple_flow_cursor += 1
	var selected := candidates[index]
	var mark: Dictionary = selected.mark
	var node: MeshInstance3D = mark.node
	var center: Vector2 = selected.center
	var next := center.move_toward(selected.target,FLOW_MOVE_STEP)
	var surface := float(mark.surface_y)
	var owner := node.get_parent() as Node3D
	if not _flow_wet(center.lerp(next,.5),surface,owner) or not _flow_wet(next,surface,owner):
		var job: Advection = mark.flow_job
		job.offset = center-job.origin
		job.velocity = Vector2.ZERO
		return false
	var ground := spill_terrain_height(next)
	var depth := spill_water_depth(Vector3(next.x,ground,next.y))
	var water_y := ground+depth
	var before := spill_ripple_bank_samples
	var caps := spill_ripple_sectors(Vector3(next.x,ground,next.y),water_y,float(mark.bank_limit))
	ripple_flow_bank_samples += spill_ripple_bank_samples-before
	var old_caps: PackedFloat32Array = mark.sectors
	var maximum := 0.0
	for i in range(caps.size()):
		caps[i] = minf(caps[i],old_caps[i])
		maximum = maxf(maximum,caps[i])
	if maximum < SPILL_RIPPLE_BANK_STEP:
		node.free()
		_prune_spill_fx()
		return true
	if caps != old_caps:
		node.mesh = spill_ripple_sector_mesh(caps)
		mark.sectors = caps
		mark.bank_limit = maximum
	# Existing bank scan was centred at the previous position.
	mark.erase("bank_recheck")
	mark.surface_y = water_y
	mark.ground_y = ground
	node.global_position = Vector3(next.x,water_y+.004,next.y)
	ripple_flow_moves += 1
	return true

func step_spill_fx(delta: float) -> void:
	super.step_spill_fx(delta)
	if _step_ripple_flow(delta):
		sync_ripple_groups()
