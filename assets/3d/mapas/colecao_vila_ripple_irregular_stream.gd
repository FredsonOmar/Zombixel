extends "res://assets/3d/mapas/colecao_vila_ripple_basin_stream.gd"
## Optional irregular surface simulation. The adapter supplies a certified
## local rectangle, a topology revision and an optional face-open predicate.
## This layer is cosmetic; it does not write gameplay water or collision data.
const Irregular = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Smooth = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_smooth.gd")
const Shore = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_shore.gd")
var ripple_irregular_shore_enabled := false

func _make_irregular_surface() -> Smooth:
	var result: Smooth = Shore.new() if ripple_irregular_shore_enabled else Smooth.new()
	result.dynamic_upload_enabled = ripple_irregular_dynamic_upload_enabled
	return result
const Transfer = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_transfer.gd")
const CirculationVisual = preload("res://assets/3d/mapas/colecao_vila_ripple_circulation_material.gd")
const FoamVisual = preload("res://assets/3d/mapas/colecao_vila_ripple_foam_material.gd")
const IRREGULAR_MAX_JOBS := 2
const IRREGULAR_RECHECK := .20
const IRREGULAR_NEAR_PERIOD := 1.0/30.0
const IRREGULAR_FAR_PERIOD := 1.0/12.0
const IRREGULAR_EPSILON := .000025
var ripple_irregular_enabled := false
var ripple_irregular_transfer_enabled := false
var ripple_irregular_turbulence_enabled := false
var ripple_irregular_circulation_enabled := false
var ripple_irregular_circulation_visual_enabled := false
var ripple_irregular_foam_enabled := false
var ripple_irregular_foam_shear_enabled := false
var ripple_irregular_foam_retention_enabled := false
var ripple_irregular_foam_bubbles_enabled := false
var ripple_irregular_foam_film_enabled := false
var ripple_irregular_foam_curvature_enabled := false
var ripple_irregular_foam_deformation_enabled := false
var ripple_irregular_foam_packing_enabled := false
var ripple_irregular_foam_network_enabled := false
var ripple_irregular_foam_quality := 2
var ripple_irregular_foam_auto_quality_enabled := false
var ripple_irregular_foam_budget_ms := 1000.0/60.0
# Optional timing provider in milliseconds. Otherwise use the viewport's
# measured GPU time if available, or the frame interval as a proxy.
var ripple_irregular_foam_budget_source: Callable
var ripple_irregular_foam_budget := FoamVisual.QualityBudget.new()
var ripple_irregular_foam_budget_kind := ""
var ripple_irregular_foam_quality_switches := 0
var ripple_irregular_cpu_budget_enabled := false
var ripple_irregular_packed_sweep_enabled := false
var ripple_irregular_fused_foam_enabled := false
var ripple_irregular_sparse_foam_enabled := false
var ripple_irregular_foam_adjacency_enabled := false
var ripple_irregular_cpu_budget_us := 4000.0
var ripple_irregular_cpu_limited_frames := 0
var ripple_irregular_foam_aging_enabled := false
var ripple_irregular_particles_enabled := false
var ripple_irregular_transfers := 0
var ripple_irregular_source: Callable
var ripple_irregular_jobs: Dictionary = {}
var ripple_irregular_builds := 0
var ripple_irregular_uploads := 0
var ripple_irregular_material_uploads := 0
var ripple_irregular_steps := 0
var ripple_irregular_samples := 0
var ripple_irregular_topology_cache_enabled := true
var ripple_irregular_topology_hits := 0
var ripple_irregular_incremental_enabled := true
var ripple_irregular_incremental_updates := 0
var ripple_irregular_incremental_faces := 0
var ripple_irregular_surface_cache_enabled := true
var ripple_irregular_dynamic_upload_enabled := false
var ripple_irregular_gpu_surface_enabled := false
var ripple_irregular_gpu_gradients_enabled := false
var ripple_irregular_gpu_cell_field_enabled := false
var ripple_irregular_gpu_temporal_enabled := false
var ripple_irregular_gpu_cubic_enabled := false
var ripple_irregular_gpu_conservative_enabled := false
var ripple_irregular_gpu_conservative_compact_enabled := false
var ripple_irregular_temporal_auto_enabled := false
var ripple_irregular_temporal_auto_cap := 3
var ripple_irregular_temporal_cpu_budget_us := 1000.0
var ripple_irregular_temporal_gpu_budget_ms := 1000.0/60.0
var ripple_irregular_temporal_budget := Smooth.TemporalBudget.new()
var ripple_irregular_temporal_switches := 0
# Opt-in arbiter; respects each individual automatic/manual switch.
var ripple_irregular_coordinated_enabled := false
var ripple_irregular_predictive_enabled := false
# Opt-in visual allocation. Hydraulic substeps and their existing
# independent budget are unchanged.
var ripple_irregular_priority_enabled := false
var ripple_irregular_priority_far_temporal_cap := 1
var ripple_irregular_priority_far_foam_cap := 0
const IRREGULAR_PRIORITY_FAR_PERIOD := 1.0/8.0
var ripple_irregular_priority_switches := 0
var ripple_irregular_priority_cpu_us := 0.0
# Serialize routine visual publications, not impacts or topology changes.
var ripple_irregular_stagger_enabled := false
var ripple_irregular_stagger_publications := 0
var ripple_irregular_stagger_deferrals := 0
var ripple_irregular_stagger_peak_due := 0
var ripple_irregular_stagger_deadline_misses := 0
# Soft CPU budget for routine dispatch only. Urgent topology/impact
# publications remain synchronous and are not charged to this budget.
var ripple_irregular_stagger_cost_enabled := false
var ripple_irregular_stagger_budget_us := 1000.0
# Manual budget is the floor; the explicit ceiling bounds calibration.
var ripple_irregular_stagger_auto_budget_enabled := false
var ripple_irregular_stagger_auto_ceiling_us := 3000.0
var ripple_irregular_stagger_auto := PublicationBudget.new()
var ripple_irregular_stagger_effective_us := 0.0
var ripple_irregular_stagger_first_overruns := 0
var ripple_irregular_stagger_optional_overruns := 0
var _stagger_auto_key: Array = []
# Explicit opt-in: CPU process time and GPU viewport time are separate
# signals, not summed. Optional provider returns measured milliseconds:
# {"cpu_ms": full process cost, "gpu_ms": full viewport cost}.
# The previous process sample is conservative: it includes prior ripple
# work; do not subtract timings from a potentially different frame.
var ripple_irregular_frame_guard_enabled := false
var ripple_irregular_frame_guard_source: Callable
var ripple_irregular_frame_cpu_target_ms := 1000.0/60.0
var ripple_irregular_frame_gpu_target_ms := 1000.0/60.0
var ripple_irregular_frame_reserve_ms := 1.0
var ripple_irregular_frame_guard := FrameGuard.new()
var ripple_irregular_frame_guard_limited := 0
var ripple_irregular_frame_guard_kind := ""
var _frame_guard_key: Array = []

class FrameGuard:
	var effective := -1.0

	func reset() -> void:
		effective = -1.0

	# Cut immediately; restore optional work gradually. Zero still allows
	# the first publication and overdue work through the soft scheduler.
	func limit(requested_us: float,cpu_ms: float,gpu_ms: float,delta: float,cpu_target: float,gpu_target: float,reserve: float) -> float:
		if not is_finite(requested_us) or requested_us<=0.0:
			reset()
			return 0.0
		if not is_finite(cpu_ms) or cpu_ms<=0.0 or not is_finite(gpu_ms) or gpu_ms<=0.0 or not is_finite(cpu_target) or cpu_target<=0.0 or not is_finite(gpu_target) or gpu_target<=0.0 or not is_finite(reserve) or reserve<0.0:
			effective = 0.0
			return 0.0
		var cpu_room := maxf(0.0,(cpu_target-reserve-cpu_ms)*1000.0)
		var gpu_factor := clampf((1.0-gpu_ms/gpu_target)/.15,0.0,1.0)
		var target := minf(requested_us,cpu_room)*gpu_factor
		if effective<0.0 or target<=effective:
			effective = target
		elif is_finite(delta) and delta>0.0 and delta<=.1:
			effective = lerpf(effective,target,1.0-exp(-minf(delta,.05)*4.0))
		return effective

class PublicationBudget:
	var frame_mean := 1.0/60.0
	var effective := 0.0

	func reset() -> void:
		frame_mean = 1.0/60.0
		effective = 0.0

	# Estimate demand in publications per frame from the requested rates.
	# A long stall is not evidence of a sustainable slower cadence.
	func observe(delta: float,floor_us: float,ceiling_us: float,rates: float,costs: Array[float],all_known: bool) -> float:
		if not is_finite(floor_us) or floor_us<=0.0 or not is_finite(ceiling_us) or ceiling_us<floor_us:
			reset()
			return floor_us
		var dt := minf(delta,.05) if is_finite(delta) and delta>0.0 else 0.0
		if dt>0.0 and delta<=.1:
			frame_mean = lerpf(frame_mean,delta,1.0-exp(-dt*6.0))
		var target := floor_us
		var highest := 0.0
		var total := 0.0
		for cost in costs:
			if is_finite(cost) and cost>0.0:
				highest = maxf(highest,cost)
				total += cost
		target = maxf(target,highest*1.15)
		if all_known and is_finite(rates) and rates*frame_mean>1.05:
			target = maxf(target,total*1.15)
		target = clampf(target,floor_us,ceiling_us)
		if effective<=0.0 or target>effective:
			effective = target
		else:
			effective = lerpf(effective,target,1.0-exp(-dt*2.0))
		effective = clampf(effective,floor_us,ceiling_us)
		return effective
var ripple_irregular_stagger_last_cost_us := 0.0
var ripple_irregular_stagger_peak_cost_us := 0.0
var ripple_irregular_stagger_budget_overruns := 0
var ripple_irregular_stagger_urgent_bypasses := 0
const IRREGULAR_VISUAL_DEADLINE := .25
var ripple_irregular_coordinated_cpu_us := 1000.0
var ripple_irregular_coordinated_gpu_ms := 1000.0/60.0
var ripple_irregular_coordinated_budget := Smooth.CoordinatedBudget.new()
var _coordinated_key: Array = []
var ripple_irregular_surface_auto_enabled := false
var ripple_irregular_surface_auto_cap := 3
var ripple_irregular_surface_cpu_budget_us := 1000.0
var ripple_irregular_surface_gpu_budget_ms := 1000.0/60.0
# Caller may supply measured GPU ms or enable viewport timing separately.
var ripple_irregular_surface_gpu_source: Callable
var ripple_irregular_surface_budget := Smooth.SurfaceBudget.new()
var ripple_irregular_surface_mode_switches := 0
var ripple_irregular_surface_reuses := 0
var ripple_irregular_corner_rebuilds := 0
var ripple_irregular_topology_misses := 0
var ripple_irregular_overlap_rejections := 0

# Explicit exclusive mode: don't excite both modal and grid models.
func _modal_spec(point: Vector3) -> Dictionary:
	return {} if ripple_irregular_enabled else super._modal_spec(point)

func _basin_spec(point: Vector3) -> Dictionary:
	return {} if ripple_irregular_enabled else super._basin_spec(point)

func _irregular_spec(point: Vector3) -> Dictionary:
	if not ripple_irregular_enabled or not spill_fx_enabled or not ripple_irregular_source.is_valid() or not spill_water_depth_source.is_valid():
		return {}
	var raw: Variant = ripple_irregular_source.call(point)
	if not raw is Dictionary or not raw.get("id") is String or String(raw.id).is_empty() or not raw.has("revision") or not raw.get("bounds") is Rect2 or not raw.get("grid") is Vector2i:
		return {}
	var area: Rect2 = raw.bounds
	var dimensions: Vector2i = raw.grid
	var p := Vector2(point.x,point.z)
	if not area.position.is_finite() or not area.size.is_finite() or area.size.x<=0.0 or area.size.y<=0.0 or area.size.length()>1.4 or not area.has_point(p) or dimensions.x<2 or dimensions.y<2 or dimensions.x>Irregular.MAX_SIDE or dimensions.y>Irregular.MAX_SIDE:
		return {}
	var owner: Node3D = chunks.get(cart_chunk(point))
	if not is_instance_valid(owner):
		return {}
	var ground := spill_terrain_height(p)
	var depth := spill_water_depth(Vector3(p.x,ground,p.y))
	if depth<.005:
		return {}
	var face: Variant = raw.get("face_open",Callable())
	if not face is Callable:
		return {}
	var surface := ground+depth
	return {"id":raw.id,"area":area,"grid":dimensions,"face":face,"surface":surface,"owner":owner,"anchor":point,"key":[area,dimensions,raw.revision,face,owner.get_instance_id(),spill_water_depth_source,ripple_irregular_shore_enabled]}

func _irregular_depth_reader(spec: Dictionary) -> Callable:
	var owner: Node3D = spec.owner
	var surface: float = spec.surface
	return func(p: Vector2)->float:
		if not is_instance_valid(owner) or chunks.get(cart_chunk(Vector3(p.x,surface,p.y)))!=owner:
			return 0.0
		var ground := spill_terrain_height(p)
		var depth := spill_water_depth(Vector3(p.x,ground,p.y))
		return depth if absf(ground+depth-surface)<=.005 else 0.0

func _build_irregular(spec: Dictionary) -> Irregular:
	var model := Irregular.new()
	model.turbulence_enabled = ripple_irregular_turbulence_enabled
	model.circulation_enabled = ripple_irregular_circulation_enabled
	model.foam_enabled = ripple_irregular_foam_enabled
	model.foam.generation_enabled = ripple_irregular_foam_shear_enabled
	model.foam.retention_enabled = ripple_irregular_foam_retention_enabled
	model.foam.aging_enabled = ripple_irregular_foam_aging_enabled
	model.foam.deformation_enabled = ripple_irregular_foam_deformation_enabled
	model.foam.packing_enabled = ripple_irregular_foam_packing_enabled
	model.particles_enabled = ripple_irregular_particles_enabled
	var ok := model.build(spec.area,spec.grid,_irregular_depth_reader(spec),spec.face)
	ripple_irregular_samples += model.samples
	return model if ok else null

static func _same_topology(a: Irregular,b: Irregular) -> bool:
	if b==null or a.cells.size()!=b.cells.size() or a.edges.size()!=b.edges.size():
		return false
	for i in range(a.cells.size()):
		if a.cells[i].id!=b.cells[i].id or absf(float(a.cells[i].depth)-float(b.cells[i].depth))>.001:
			return false
	for i in range(a.edges.size()):
		if a.edges[i].a!=b.edges[i].a or a.edges[i].b!=b.edges[i].b or absf(float(a.edges[i].aperture)-float(b.edges[i].aperture))>.001 or absf(float(a.edges[i].inertance)-float(b.edges[i].inertance))>float(a.edges[i].inertance)*.05:
			return false
	return true

func _drop_irregular(id: String) -> void:
	var job: Dictionary = ripple_irregular_jobs.get(id,{})
	if not job.is_empty() and is_instance_valid(job.node):
		job.node.free()
	ripple_irregular_jobs.erase(id)

func _clear_irregular() -> void:
	for id in ripple_irregular_jobs.keys():
		_drop_irregular(id)
	_stagger_auto_key.clear()
	ripple_irregular_stagger_auto.reset()
	ripple_irregular_stagger_effective_us = 0.0
	_reset_frame_guard()

static func _heights(model: Irregular) -> PackedFloat32Array:
	var values := PackedFloat32Array()
	for cell in model.cells:
		values.append(float(cell.h))
	return values

func _effective_foam_quality() -> int:
	var cap := clampi(ripple_irregular_foam_quality,0,2)
	return mini(cap,ripple_irregular_foam_budget.quality) if ripple_irregular_foam_auto_quality_enabled else cap

func _update_foam_budget(delta: float) -> void:
	var cap := clampi(ripple_irregular_foam_quality,0,2)
	if not ripple_irregular_foam_auto_quality_enabled or not ripple_irregular_foam_bubbles_enabled or ripple_irregular_jobs.is_empty() or not (ripple_irregular_foam_enabled or ripple_irregular_particles_enabled):
		ripple_irregular_foam_budget.reset(cap)
		ripple_irregular_foam_budget_kind = ""
		return
	var sample := NAN
	var kind := "provided"
	if ripple_irregular_foam_budget_source.is_valid():
		var raw: Variant = ripple_irregular_foam_budget_source.call()
		if raw is float or raw is int:
			sample = float(raw)
	else:
		kind = "gpu"
		var viewport := get_viewport()
		if is_instance_valid(viewport):
			sample = RenderingServer.viewport_get_measured_render_time_gpu(viewport.get_viewport_rid())
		if not is_finite(sample) or sample<=0.0:
			kind = "frame"
			sample = delta*1000.0
	if kind!=ripple_irregular_foam_budget_kind:
		ripple_irregular_foam_budget.reset(_effective_foam_quality())
		ripple_irregular_foam_budget_kind = kind
	var before := ripple_irregular_foam_budget.quality
	ripple_irregular_foam_budget.observe(sample,delta,ripple_irregular_foam_budget_ms,cap)
	if before!=ripple_irregular_foam_budget.quality:
		ripple_irregular_foam_quality_switches += 1

func _publish_irregular_material(job: Dictionary) -> void:
	if ripple_irregular_circulation_visual_enabled:
		var at: Vector3 = job.node.global_position
		CirculationVisual.update(job.node.material_override,job.model,Vector2(at.x,at.z))
	else:
		CirculationVisual.clear(job.node.material_override)
	if ripple_irregular_foam_enabled or ripple_irregular_particles_enabled:
		var at: Vector3 = job.node.global_position
		FoamVisual.update(job.node.material_override,job.model,Vector2(at.x,at.z))
		FoamVisual.update_bubbles(job.node.material_override,job.model,ripple_irregular_foam_bubbles_enabled)
		FoamVisual.update_film(job.node.material_override,ripple_irregular_foam_bubbles_enabled and ripple_irregular_foam_film_enabled)
		FoamVisual.update_curvature(job.node.material_override,ripple_irregular_foam_bubbles_enabled and ripple_irregular_foam_curvature_enabled)
		FoamVisual.update_network(job.node.material_override,ripple_irregular_foam_bubbles_enabled and ripple_irregular_foam_packing_enabled and ripple_irregular_foam_network_enabled)
		FoamVisual.update_quality(job.node.material_override,_job_foam_quality(job))
	else:
		FoamVisual.clear(job.node.material_override)
	job.material_age = 0.0
	ripple_irregular_material_uploads += 1

func _surface_mode() -> int:
	if ripple_irregular_surface_auto_enabled:
		return 0 if DisplayServer.get_name()=="headless" else ripple_irregular_surface_budget.mode
	if not ripple_irregular_gpu_surface_enabled:
		return 0
	return 3 if ripple_irregular_gpu_cell_field_enabled else (2 if ripple_irregular_gpu_gradients_enabled else 1)

func _update_surface_budget(delta: float) -> void:
	if not ripple_irregular_surface_auto_enabled or ripple_irregular_jobs.is_empty() or DisplayServer.get_name()=="headless":
		ripple_irregular_surface_budget.reset()
		return
	var cpu := 0.0
	var cap := clampi(ripple_irregular_surface_auto_cap,0,3)
	for job in ripple_irregular_jobs.values():
		cap = mini(cap,int(job.get("surface_cap",3)))
		if float(job.get("upload_age",INF))<=.5 and int(job.get("surface_mode",-1))==ripple_irregular_surface_budget.mode:
			cpu = maxf(cpu,float(job.get("surface_cpu_us",0.0)))
	var gpu := NAN
	if ripple_irregular_surface_gpu_source.is_valid():
		var value: Variant = ripple_irregular_surface_gpu_source.call()
		if value is float or value is int:
			gpu = float(value)
	elif is_instance_valid(get_viewport()):
		gpu = RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
	var before := ripple_irregular_surface_budget.mode
	ripple_irregular_surface_budget.observe(cpu,gpu,delta,ripple_irregular_surface_cpu_budget_us,ripple_irregular_surface_gpu_budget_ms,cap)
	if before!=ripple_irregular_surface_budget.mode:
		ripple_irregular_surface_mode_switches += 1

func _temporal_mode(surface_mode: int) -> int:
	if surface_mode!=3 or DisplayServer.get_name()=="headless":
		return 0
	if ripple_irregular_temporal_auto_enabled:
		return ripple_irregular_temporal_budget.mode
	if not ripple_irregular_gpu_temporal_enabled:
		return 0
	if not ripple_irregular_gpu_cubic_enabled:
		return 1
	return 3 if ripple_irregular_gpu_conservative_enabled else 2

func _update_temporal_budget(delta: float) -> void:
	if not ripple_irregular_temporal_auto_enabled or _surface_mode()!=3 or ripple_irregular_jobs.is_empty() or DisplayServer.get_name()=="headless":
		ripple_irregular_temporal_budget.reset()
		return
	var cpu := 0.0
	for job in ripple_irregular_jobs.values():
		if float(job.get("upload_age",INF))<=.5 and int(job.get("surface_mode",-1))==3 and int(job.get("temporal_mode",-1))==ripple_irregular_temporal_budget.mode:
			cpu = maxf(cpu,float(job.get("temporal_cpu_us",0.0)))
	var gpu := NAN
	if ripple_irregular_surface_gpu_source.is_valid():
		var value: Variant = ripple_irregular_surface_gpu_source.call()
		if value is float or value is int:
			gpu = float(value)
	elif is_instance_valid(get_viewport()):
		gpu = RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
	var before := ripple_irregular_temporal_budget.mode
	ripple_irregular_temporal_budget.observe(cpu,gpu,delta,ripple_irregular_temporal_cpu_budget_us,ripple_irregular_temporal_gpu_budget_ms,ripple_irregular_temporal_auto_cap)
	if before!=ripple_irregular_temporal_budget.mode:
		ripple_irregular_temporal_switches += 1

# Hysteresis around the existing 20 m LOD boundary. Throttle only
# when near and far surfaces compete; a lone distant job retains 12 Hz.
func _refresh_visual_priorities() -> void:
	var has_near := false
	for job in ripple_irregular_jobs.values():
		var far := false
		if ripple_irregular_priority_enabled and is_instance_valid(job.node):
			var distance := _focus_distance(job.node.global_position)
			if not spill_lod_focuses.is_empty():
				far = distance>18.0 if bool(job.get("distance_far",false)) else distance>22.0
			has_near = has_near or not far
		job.distance_far = far
	for job in ripple_irregular_jobs.values():
		var reduced := ripple_irregular_priority_enabled and has_near and bool(job.distance_far)
		if reduced!=bool(job.get("priority_reduced",false)):
			job.coordinated_cpu_us = 0.0
			ripple_irregular_priority_switches += 1
		job.priority_reduced = reduced

func _job_temporal_mode(job: Dictionary,surface_mode: int) -> int:
	var mode := _temporal_mode(surface_mode)
	if ripple_irregular_priority_enabled and ripple_irregular_temporal_auto_enabled and bool(job.get("priority_reduced",false)):
		return mini(mode,clampi(ripple_irregular_priority_far_temporal_cap,0,3))
	return mode

func _job_foam_quality(job: Dictionary) -> int:
	var quality := _effective_foam_quality()
	if ripple_irregular_priority_enabled and ripple_irregular_foam_auto_quality_enabled and bool(job.get("priority_reduced",false)):
		return mini(quality,clampi(ripple_irregular_priority_far_foam_cap,0,2))
	return quality

func _job_visual_period(job: Dictionary) -> float:
	if ripple_irregular_priority_enabled and bool(job.get("priority_reduced",false)):
		return IRREGULAR_PRIORITY_FAR_PERIOD
	if ripple_irregular_priority_enabled and not spill_lod_focuses.is_empty():
		return IRREGULAR_FAR_PERIOD if bool(job.get("distance_far",false)) else IRREGULAR_NEAR_PERIOD
	return _visual_period(job.node.global_position)

# Equivalent CPU microseconds per 30 Hz publication window, summed
# over jobs. This is an estimate, not a hard frame-time guarantee.
func _priority_cpu_sample(surface_mode: int) -> float:
	var total := 0.0
	for job in ripple_irregular_jobs.values():
		if not is_instance_valid(job.node) or float(job.get("upload_age",INF))>.5 or int(job.get("surface_mode",-1))!=surface_mode or int(job.get("temporal_mode",-1))!=_job_temporal_mode(job,surface_mode):
			return 0.0
		var cost := float(job.get("coordinated_cpu_us",0.0))
		if not is_finite(cost) or cost<=0.0:
			return 0.0
		total += cost*IRREGULAR_NEAR_PERIOD/_job_visual_period(job)
	return total

func _update_visual_budgets(delta: float) -> void:
	_refresh_visual_priorities()
	if not ripple_irregular_coordinated_enabled:
		ripple_irregular_priority_cpu_us = 0.0
		if not _coordinated_key.is_empty():
			_coordinated_key.clear()
			ripple_irregular_coordinated_budget.reset_history()
			# Discard the independent controllers' stale pressure history.
			var surface := ripple_irregular_surface_budget.mode
			var temporal := ripple_irregular_temporal_budget.mode
			var foam := ripple_irregular_foam_budget.quality
			ripple_irregular_surface_budget.reset()
			ripple_irregular_surface_budget.mode = surface
			ripple_irregular_temporal_budget.reset()
			ripple_irregular_temporal_budget.mode = temporal
			ripple_irregular_foam_budget.reset(foam)
		_update_foam_budget(delta)
		_update_surface_budget(delta)
		_update_temporal_budget(delta)
		return
	if ripple_irregular_jobs.is_empty() or DisplayServer.get_name()=="headless":
		ripple_irregular_coordinated_budget.reset_history()
		ripple_irregular_priority_cpu_us = 0.0
		_coordinated_key.clear()
		ripple_irregular_surface_budget.reset()
		ripple_irregular_temporal_budget.reset()
		ripple_irregular_foam_budget.reset(clampi(ripple_irregular_foam_quality,0,2))
		return
	var allowed := Vector3i(int(ripple_irregular_surface_auto_enabled),int(ripple_irregular_temporal_auto_enabled),int(ripple_irregular_foam_auto_quality_enabled and ripple_irregular_foam_bubbles_enabled and (ripple_irregular_foam_enabled or ripple_irregular_particles_enabled)))
	var caps := Vector3i(clampi(ripple_irregular_surface_auto_cap,0,3),clampi(ripple_irregular_temporal_auto_cap,0,3),clampi(ripple_irregular_foam_quality,0,2))
	for job in ripple_irregular_jobs.values():
		caps.x = mini(caps.x,int(job.get("surface_cap",3)))
	if allowed.x==0:
		ripple_irregular_surface_budget.reset()
	if allowed.y==0:
		ripple_irregular_temporal_budget.reset()
	if allowed.z==0:
		ripple_irregular_foam_budget.reset(caps.z)
	var current := Vector3i(_surface_mode(),_temporal_mode(_surface_mode()),ripple_irregular_foam_budget.quality if allowed.z!=0 else _effective_foam_quality())
	# Single GPU reading. The explicit surface provider takes precedence;
	# otherwise use the explicit foam provider or measured viewport GPU.
	var provider := ripple_irregular_surface_gpu_source if ripple_irregular_surface_gpu_source.is_valid() else ripple_irregular_foam_budget_source
	var key: Array = [allowed,caps,provider,ripple_irregular_coordinated_cpu_us,ripple_irregular_coordinated_gpu_ms,current.x if allowed.x==0 else -1,current.y if allowed.y==0 else -1,current.z if allowed.z==0 else -1,ripple_irregular_gpu_conservative_compact_enabled,ripple_irregular_predictive_enabled]
	key.append_array([ripple_irregular_priority_enabled,ripple_irregular_priority_far_temporal_cap,ripple_irregular_priority_far_foam_cap])
	if ripple_irregular_predictive_enabled or ripple_irregular_priority_enabled:
		var ids := ripple_irregular_jobs.keys()
		ids.sort()
		for id in ids:
			var job: Dictionary = ripple_irregular_jobs[id]
			key.append([id,job.model.get_instance_id(),job.model.cells.size(),job.model.edges.size(),bool(job.get("priority_reduced",false)),bool(job.get("distance_far",false))])
	ripple_irregular_coordinated_budget.predictive_enabled = ripple_irregular_predictive_enabled
	if key!=_coordinated_key:
		_coordinated_key = key
		ripple_irregular_coordinated_budget.reset_history()
		for job in ripple_irregular_jobs.values():
			job.coordinated_cpu_us = 0.0
	var gpu := NAN
	if provider.is_valid():
		var raw: Variant = provider.call()
		if raw is float or raw is int:
			gpu = float(raw)
	elif is_instance_valid(get_viewport()):
		gpu = RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
	var cpu := 0.0
	for job in ripple_irregular_jobs.values():
		if float(job.get("upload_age",INF))<=.5 and int(job.get("surface_mode",-1))==current.x and int(job.get("temporal_mode",-1))==current.y:
			cpu = maxf(cpu,float(job.get("coordinated_cpu_us",0.0)))
	if ripple_irregular_priority_enabled:
		cpu = _priority_cpu_sample(current.x)
	ripple_irregular_priority_cpu_us = cpu if ripple_irregular_priority_enabled else 0.0
	var next := ripple_irregular_coordinated_budget.observe(current,allowed,caps,cpu,gpu,delta,ripple_irregular_coordinated_cpu_us,ripple_irregular_coordinated_gpu_ms)
	if next.x!=current.x and allowed.x!=0:
		ripple_irregular_surface_budget.mode = next.x
		ripple_irregular_surface_mode_switches += 1
	if allowed.y!=0:
		if next.y!=ripple_irregular_temporal_budget.mode:
			ripple_irregular_temporal_budget.mode = next.y
			ripple_irregular_temporal_switches += 1
	if next.z!=current.z and allowed.z!=0:
		ripple_irregular_foam_budget.quality = next.z
		ripple_irregular_foam_quality_switches += 1
	if next!=current:
		for job in ripple_irregular_jobs.values():
			job.coordinated_cpu_us = 0.0

func _publish_irregular(job: Dictionary) -> void:
	var mode := _surface_mode()
	var temporal_mode := _job_temporal_mode(job,mode)
	var prior_temporal: int = job.get("temporal_mode",-1)
	var prior_mode: int = job.get("surface_mode",-1)
	var prior_builds: int = job.smooth.gpu_geometry_builds
	var start := Time.get_ticks_usec()
	job.smooth.dynamic_upload_enabled = ripple_irregular_dynamic_upload_enabled and not ripple_irregular_surface_auto_enabled
	var material: ShaderMaterial = job.node.material_override
	job.smooth.gpu_gradients_enabled = mode==2
	job.smooth.gpu_cell_field_enabled = mode==3
	job.smooth.gpu_temporal_enabled = temporal_mode>=1
	job.smooth.gpu_cubic_enabled = temporal_mode>=2
	job.smooth.gpu_conservative_enabled = temporal_mode>=3
	job.smooth.gpu_conservative_compact_enabled = ripple_irregular_gpu_conservative_compact_enabled
	job.smooth.gpu_temporal_period = _job_visual_period(job)
	var gpu: ArrayMesh = job.smooth.update_gpu_mesh(material) if mode>0 else null
	if gpu!=null:
		job.node.mesh = gpu
	else:
		material.set_shader_parameter("compartment_gpu_active",false)
		material.set_shader_parameter("compartment_gpu_gradients",false)
		material.set_shader_parameter("compartment_gpu_cells",false)
		job.smooth.reset_gpu_temporal(material)
		job.node.mesh = job.smooth.update_mesh()
		if ripple_irregular_surface_auto_enabled and mode>0:
			job.surface_cap = mode-1
	var actual := mode if gpu!=null else 0
	job.surface_mode = actual
	job.temporal_mode = temporal_mode if actual==3 else 0
	job.coordinated_cpu_us = float(Time.get_ticks_usec()-start) if ripple_irregular_coordinated_enabled and prior_mode==actual and prior_temporal==job.temporal_mode and prior_builds==job.smooth.gpu_geometry_builds else 0.0
	if ripple_irregular_temporal_auto_enabled and actual==3 and prior_mode==3 and prior_temporal==temporal_mode and prior_builds==job.smooth.gpu_geometry_builds:
		job.temporal_cpu_us = float(Time.get_ticks_usec()-start)
	else:
		job.temporal_cpu_us = 0.0
	if ripple_irregular_surface_auto_enabled and prior_mode==actual and actual==mode and prior_builds==job.smooth.gpu_geometry_builds:
		job.surface_cpu_us = float(Time.get_ticks_usec()-start)
	else:
		job.surface_cpu_us = 0.0
	_publish_irregular_material(job)
	job.published = _heights(job.model)
	job.upload_age = 0.0
	ripple_irregular_uploads += 1

func _focus_distance(at: Vector3) -> float:
	var nearest := INF
	for focus in spill_lod_focuses:
		nearest = minf(nearest,Vector2(at.x-focus.x,at.z-focus.z).length())
	return nearest

func _visual_period(at: Vector3) -> float:
	return IRREGULAR_FAR_PERIOD if not spill_lod_focuses.is_empty() and _focus_distance(at)>20.0 else IRREGULAR_NEAR_PERIOD

func _emit_spill_mark(point: Vector3,direction: Vector3,energy: float,trail: bool) -> void:
	var before := spill_fx_marks.size()
	super._emit_spill_mark(point,direction,energy,trail)
	if trail or not is_finite(energy) or energy<=0.0 or spill_fx_marks.size()<=before or not spill_fx_marks[-1].ring:
		return
	var spec := _irregular_spec(point)
	if spec.is_empty():
		return
	var id: String = spec.id
	var job: Dictionary = ripple_irregular_jobs.get(id,{})
	if not job.is_empty() and (job.spec.key!=spec.key or absf(float(job.spec.surface)-float(spec.surface))>.005):
		_drop_irregular(id)
		job = {}
	var p := Vector2(point.x,point.z)
	var coordinate: Vector2 = (p-spec.area.position)/spec.area.size*Vector2(spec.grid)
	var cell := Vector2i(floori(coordinate.x),floori(coordinate.y))
	var amplitude := Irregular.MAX_HEIGHT*sqrt(minf(energy,20.0)/20.0)
	if job.is_empty():
		# A certified rectangle is exclusive even if some cells are dry.
		# Distinct adapter IDs must not double-simulate overlapping water.
		for existing in ripple_irregular_jobs.values():
			var prior: Rect2 = existing.spec.area
			var candidate: Rect2 = spec.area
			if is_instance_valid(existing.node) and absf(float(existing.spec.surface)-float(spec.surface))<=.005 and prior.intersects(candidate):
				ripple_irregular_overlap_rejections += 1
				return
		if ripple_irregular_jobs.size()>=IRREGULAR_MAX_JOBS:
			return
		var model := _build_irregular(spec)
		if model==null or not model.impact(cell,amplitude):
			return
		var smooth := _make_irregular_surface()
		if not smooth.setup(model):
			return
		var node := MeshInstance3D.new()
		node.name = "CargoIrregularWater"
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var material := Interference.make_material([])
		material.set_shader_parameter("compartment_active",true)
		material.set_shader_parameter("compartment_shore_active",ripple_irregular_shore_enabled)
		node.material_override = material
		spec.owner.add_child(node)
		var center: Vector2 = spec.area.get_center()
		node.global_position = Vector3(center.x,float(spec.surface)+.0045,center.y)
		job = {"node":node,"model":model,"smooth":smooth,"spec":spec,"published":PackedFloat32Array(),"upload_age":0.0,"material_age":0.0,"recheck":0.0,"age":0.0}
		ripple_irregular_jobs[id] = job
		ripple_irregular_builds += 1
	else:
		job.model.foam_enabled = ripple_irregular_foam_enabled
		job.model.particles_enabled = ripple_irregular_particles_enabled
		if not job.model.impact(cell,amplitude):
			return
		job.age = 0.0
		job.smooth.reset_gpu_temporal(job.node.material_override)
	_refresh_visual_priorities()
	_publish_irregular(job)
	set_process(true)

# Candidates are rebuilt after all hydraulic advances; no stale
# pointers or queued snapshots survive. Oldest overdue wins, followed
# by geometry, near surfaces and stable IDs.
func _next_visual_candidate(due: Dictionary) -> String:
	var best := ""
	var best_age := -INF
	var best_urgent := false
	var best_geometry := false
	var best_near := false
	var ids := due.keys()
	ids.sort()
	for id in ids:
		var job: Dictionary = ripple_irregular_jobs.get(id,{})
		if job.is_empty() or not is_instance_valid(job.node):
			continue
		var geometry := bool(due[id])
		var age := float(job.upload_age if geometry else job.material_age)
		var urgent := age>=IRREGULAR_VISUAL_DEADLINE
		var overdue := age-_job_visual_period(job)
		var near := not bool(job.get("distance_far",false))
		if best.is_empty() or (urgent and not best_urgent) or (urgent==best_urgent and (overdue>best_age+1e-8 or (absf(overdue-best_age)<=1e-8 and ((geometry and not best_geometry) or (geometry==best_geometry and near and not best_near))))):
			best = id
			best_age = overdue
			best_urgent = urgent
			best_geometry = geometry
			best_near = near
	return best

func _visual_cost_key(job: Dictionary,geometry: bool) -> Array:
	var mode := _surface_mode()
	return [job.model.get_instance_id(),job.model.cells.size(),job.model.edges.size(),job.smooth.get_instance_id(),geometry,mode,_job_temporal_mode(job,mode),_job_foam_quality(job),ripple_irregular_gpu_conservative_compact_enabled,ripple_irregular_foam_enabled,ripple_irregular_particles_enabled,ripple_irregular_circulation_visual_enabled,ripple_irregular_foam_bubbles_enabled,ripple_irregular_foam_film_enabled,ripple_irregular_foam_curvature_enabled,ripple_irregular_foam_network_enabled,ripple_irregular_dynamic_upload_enabled]

func _visual_cost_estimate(job: Dictionary,geometry: bool) -> float:
	var history: Dictionary = job.get("stagger_geometry_cost" if geometry else "stagger_material_cost",{})
	if history.is_empty() or history.key!=_visual_cost_key(job,geometry):
		return INF
	return float(history.estimate)

func _record_visual_cost(job: Dictionary,geometry: bool,elapsed: float) -> void:
	var name := "stagger_geometry_cost" if geometry else "stagger_material_cost"
	var prior: Dictionary = job.get(name,{})
	var key := _visual_cost_key(job,geometry)
	var mean := elapsed
	if not prior.is_empty() and prior.key==key:
		mean = lerpf(float(prior.mean),elapsed,.25)
	# Retain the most recent spike as well as the smoothed estimate.
	job[name] = {"key":key,"mean":mean,"estimate":maxf(mean,elapsed)}

func _calibrated_visual_budget(delta: float) -> float:
	if not ripple_irregular_stagger_auto_budget_enabled or not ripple_irregular_stagger_cost_enabled or ripple_irregular_jobs.is_empty():
		_stagger_auto_key.clear()
		ripple_irregular_stagger_auto.reset()
		return ripple_irregular_stagger_budget_us
	var key: Array = [ripple_irregular_stagger_budget_us,ripple_irregular_stagger_auto_ceiling_us]
	var ids := ripple_irregular_jobs.keys()
	ids.sort()
	var costs: Array[float] = []
	var rates := 0.0
	var all_known := true
	for id in ids:
		var job: Dictionary = ripple_irregular_jobs[id]
		if not is_instance_valid(job.node):
			continue
		key.append([id,_visual_cost_key(job,true),_job_visual_period(job)])
		rates += 1.0/_job_visual_period(job)
		var cost := _visual_cost_estimate(job,true)
		if not is_finite(cost) or cost<=0.0:
			all_known = false
		else:
			costs.append(cost)
	# Never reuse cadence or budget from incompatible configurations.
	if key!=_stagger_auto_key:
		_stagger_auto_key = key
		ripple_irregular_stagger_auto.reset()
	return ripple_irregular_stagger_auto.observe(delta,ripple_irregular_stagger_budget_us,ripple_irregular_stagger_auto_ceiling_us,rates,costs,all_known)

func _reset_frame_guard() -> void:
	_frame_guard_key.clear()
	ripple_irregular_frame_guard.reset()
	ripple_irregular_frame_guard_kind = ""

func _guarded_visual_budget(requested: float,delta: float) -> float:
	if not ripple_irregular_frame_guard_enabled or not ripple_irregular_stagger_cost_enabled or ripple_irregular_jobs.is_empty():
		_reset_frame_guard()
		return requested
	var key: Array = [ripple_irregular_frame_guard_source,ripple_irregular_frame_cpu_target_ms,ripple_irregular_frame_gpu_target_ms,ripple_irregular_frame_reserve_ms]
	if key!=_frame_guard_key:
		_reset_frame_guard()
		_frame_guard_key = key
	var cpu := NAN
	var gpu := NAN
	if ripple_irregular_frame_guard_source.is_valid():
		ripple_irregular_frame_guard_kind = "provider"
		var sample: Variant = ripple_irregular_frame_guard_source.call()
		if sample is Dictionary:
			var c: Variant = sample.get("cpu_ms")
			var g: Variant = sample.get("gpu_ms")
			if c is int or c is float:
				cpu = float(c)
			if g is int or g is float:
				gpu = float(g)
	else:
		ripple_irregular_frame_guard_kind = "engine"
		cpu = Performance.get_monitor(Performance.TIME_PROCESS)*1000.0
		if is_instance_valid(get_viewport()) and DisplayServer.get_name()!="headless":
			gpu = RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
	var limit := ripple_irregular_frame_guard.limit(requested,cpu,gpu,delta,ripple_irregular_frame_cpu_target_ms,ripple_irregular_frame_gpu_target_ms,ripple_irregular_frame_reserve_ms)
	if limit<requested:
		ripple_irregular_frame_guard_limited += 1
	return limit

func _dispatch_visual_publications(due: Dictionary,delta: float=1.0/60.0) -> void:
	ripple_irregular_stagger_last_cost_us = 0.0
	var requested := _calibrated_visual_budget(delta)
	var limit := _guarded_visual_budget(requested,delta)
	ripple_irregular_stagger_effective_us = limit
	if due.is_empty():
		return
	var pending := {}
	for id in due:
		var job: Dictionary = ripple_irregular_jobs.get(id,{})
		if not job.is_empty() and is_instance_valid(job.node):
			pending[id] = due[id]
	ripple_irregular_stagger_peak_due = maxi(ripple_irregular_stagger_peak_due,pending.size())
	# A guard cap of zero is a valid soft budget, not a disable flag.
	var budgeted := ripple_irregular_stagger_cost_enabled and is_finite(requested) and requested>0.0 and is_finite(limit) and limit>=0.0
	var count := 0
	var spent := 0.0
	while not pending.is_empty():
		var best := _next_visual_candidate(pending)
		if best.is_empty():
			break
		var job: Dictionary = ripple_irregular_jobs[best]
		var geometry := bool(pending[best])
		var urgent := float(job.upload_age if geometry else job.material_age)>=IRREGULAR_VISUAL_DEADLINE
		var forced := false
		if count>0:
			if not budgeted:
				break
			var fits := spent+_visual_cost_estimate(job,geometry)<=limit
			if not fits and not urgent:
				break
			if not fits:
				forced = true
				ripple_irregular_stagger_urgent_bypasses += 1
		var start := Time.get_ticks_usec()
		if geometry:
			_publish_irregular(job)
		else:
			_publish_irregular_material(job)
		var elapsed := maxf(1.0,float(Time.get_ticks_usec()-start))
		var before_spent := spent
		spent += elapsed
		if budgeted:
			if spent>limit and before_spent<=limit:
				if count==0:
					ripple_irregular_stagger_first_overruns += 1
				elif not forced:
					ripple_irregular_stagger_optional_overruns += 1
			_record_visual_cost(job,geometry,elapsed)
		pending.erase(best)
		count += 1
		ripple_irregular_stagger_publications += 1
	ripple_irregular_stagger_deferrals += pending.size()
	for id in pending:
		var job: Dictionary = ripple_irregular_jobs[id]
		if float(job.upload_age if bool(pending[id]) else job.material_age)>=IRREGULAR_VISUAL_DEADLINE:
			ripple_irregular_stagger_deadline_misses += 1
	ripple_irregular_stagger_last_cost_us = spent
	ripple_irregular_stagger_peak_cost_us = maxf(ripple_irregular_stagger_peak_cost_us,spent)
	if budgeted and spent>limit:
		ripple_irregular_stagger_budget_overruns += 1

func step_spill_fx(delta: float) -> void:
	super.step_spill_fx(delta)
	if not ripple_irregular_enabled or not spill_fx_enabled:
		_clear_irregular()
		return
	if not is_finite(delta) or delta<=0.0:
		return
	_update_visual_budgets(delta)
	var due: Dictionary = {}
	for id in ripple_irregular_jobs.keys():
		var job: Dictionary = ripple_irregular_jobs[id]
		if not is_instance_valid(job.node) or not is_instance_valid(job.spec.owner):
			_drop_irregular(id)
			continue
		var spec := _irregular_spec(job.spec.anchor)
		job.age += delta
		job.recheck += delta
		job.upload_age += delta
		job.material_age += delta
		if spec.is_empty() or spec.id!=id or spec.key!=job.spec.key or absf(float(spec.surface)-float(job.spec.surface))>.005 or job.age>=MAX_AGE:
			_drop_irregular(id)
			continue
		var temporal_mode := _job_temporal_mode(job,int(job.get("surface_mode",0)))
		job.smooth.gpu_temporal_enabled = temporal_mode>=1
		job.smooth.gpu_cubic_enabled = temporal_mode>=2
		job.smooth.gpu_conservative_enabled = temporal_mode>=3
		job.smooth.gpu_conservative_compact_enabled = ripple_irregular_gpu_conservative_compact_enabled
		job.smooth.advance_gpu_temporal(delta,job.node.material_override)
		if job.recheck>=IRREGULAR_RECHECK:
			job.recheck = 0.0
			var unchanged := false
			if ripple_irregular_topology_cache_enabled:
				var before: int = job.model.samples
				var revised := -1
				if ripple_irregular_transfer_enabled and ripple_irregular_incremental_enabled:
					revised = job.model.refresh_faces(_irregular_depth_reader(spec),spec.face)
					unchanged = revised==0
				else:
					unchanged = job.model.topology_matches(_irregular_depth_reader(spec),spec.face)
				ripple_irregular_samples += job.model.samples-before
				if unchanged:
					ripple_irregular_topology_hits += 1
				else:
					ripple_irregular_topology_misses += 1
				if revised>0:
					job.erase("stagger_geometry_cost")
					job.erase("stagger_material_cost")
					job.smooth.reset_gpu_temporal(job.node.material_override)
					if ripple_irregular_surface_cache_enabled and job.smooth.refresh_topology(job.model):
						ripple_irregular_surface_reuses += 1
						ripple_irregular_corner_rebuilds += job.smooth.last_corner_rebuilds
					else:
						var updated_surface := _make_irregular_surface()
						if not updated_surface.setup(job.model):
							_drop_irregular(id)
							continue
						job.smooth = updated_surface
					job.spec = spec
					_publish_irregular(job)
					ripple_irregular_transfers += 1
					ripple_irregular_incremental_updates += 1
					ripple_irregular_incremental_faces += revised
					unchanged = true
			var fresh: Irregular = null
			if not unchanged:
				fresh = _build_irregular(spec)
				unchanged = _same_topology(job.model,fresh)
			if not unchanged:
				if not ripple_irregular_transfer_enabled or not Transfer.transfer(job.model,fresh):
					_drop_irregular(id)
					continue
				var smooth := _make_irregular_surface()
				if not smooth.setup(fresh):
					_drop_irregular(id)
					continue
				job.model = fresh
				job.smooth = smooth
				job.spec = spec
				_publish_irregular(job)
				ripple_irregular_transfers += 1
		job.model.packed_sweep_enabled = ripple_irregular_packed_sweep_enabled
		job.model.foam.fused_faces_enabled = ripple_irregular_fused_foam_enabled
		job.model.foam.sparse_transport_enabled = ripple_irregular_sparse_foam_enabled
		job.model.foam.adjacency_transport_enabled = ripple_irregular_foam_adjacency_enabled
		job.model.turbulence_enabled = ripple_irregular_turbulence_enabled
		job.model.circulation_enabled = ripple_irregular_circulation_enabled
		job.model.foam_enabled = ripple_irregular_foam_enabled
		job.model.foam.generation_enabled = ripple_irregular_foam_shear_enabled
		job.model.foam.retention_enabled = ripple_irregular_foam_retention_enabled
		job.model.foam.aging_enabled = ripple_irregular_foam_aging_enabled
		var packing_changed: bool = job.model.foam.packing_enabled!=ripple_irregular_foam_packing_enabled
		job.model.foam.packing_enabled = ripple_irregular_foam_packing_enabled
		if packing_changed and not ripple_irregular_foam_packing_enabled:
			job.model.foam.packing.fill(0.0)
			_publish_irregular_material(job)
		var deformation_changed: bool = job.model.foam.deformation_enabled!=ripple_irregular_foam_deformation_enabled
		job.model.foam.deformation_enabled = ripple_irregular_foam_deformation_enabled
		if deformation_changed and not ripple_irregular_foam_deformation_enabled:
			job.model.foam.deformation.fill(Vector2.ZERO)
			var empty_strains := PackedVector2Array()
			empty_strains.resize(FoamVisual.MAX_PATCHES)
			job.node.material_override.set_shader_parameter("foam_strains",empty_strains)
		if not ripple_irregular_foam_enabled and job.model.foam.total>0.0:
			job.model.foam.setup(job.model.cells,job.model.spacing)
		var particle_mode_changed: bool = job.model.particles_enabled!=ripple_irregular_particles_enabled
		job.model.particles_enabled = ripple_irregular_particles_enabled
		if not ripple_irregular_particles_enabled:
			job.model.tracers.particles.clear()
		if ripple_irregular_cpu_budget_enabled:
			var share := ripple_irregular_cpu_budget_us/float(maxi(1,ripple_irregular_jobs.size()))
			var cap: int = job.model.budget_cap(share)
			var advanced: int = job.model.advance(delta,cap,true)
			ripple_irregular_steps += advanced
			if advanced==cap and job.model.debt>=Irregular.STEP-.000000001:
				ripple_irregular_cpu_limited_frames += 1
		else:
			ripple_irregular_steps += job.model.advance(delta)
		if job.model.energy()<1e-13:
			_drop_irregular(id)
			continue
		if particle_mode_changed:
			var at: Vector3 = job.node.global_position
			if ripple_irregular_foam_enabled or ripple_irregular_particles_enabled:
				FoamVisual.update(job.node.material_override,job.model,Vector2(at.x,at.z))
			else:
				FoamVisual.clear(job.node.material_override)
		if not ripple_irregular_foam_enabled and not ripple_irregular_particles_enabled:
			FoamVisual.clear(job.node.material_override)
		elif not ripple_irregular_foam_bubbles_enabled:
			FoamVisual.update_bubbles(job.node.material_override,job.model,false)
		if not ripple_irregular_foam_film_enabled or not ripple_irregular_foam_bubbles_enabled:
			FoamVisual.update_film(job.node.material_override,false)
		if not ripple_irregular_foam_curvature_enabled or not ripple_irregular_foam_bubbles_enabled:
			FoamVisual.update_curvature(job.node.material_override,false)
		if not ripple_irregular_foam_network_enabled or not ripple_irregular_foam_bubbles_enabled or not ripple_irregular_foam_packing_enabled:
			FoamVisual.update_network(job.node.material_override,false)
		if not ripple_irregular_circulation_visual_enabled:
			CirculationVisual.clear(job.node.material_override)
		# A quality-only transition does not upload geometry or foam arrays.
		if ripple_irregular_foam_enabled or ripple_irregular_particles_enabled:
			var material: ShaderMaterial = job.node.material_override
			if material.get_shader_parameter("foam_quality")!=_job_foam_quality(job):
				FoamVisual.update_quality(material,_job_foam_quality(job))
		var period := _job_visual_period(job)
		if job.upload_age<period:
			continue
		var heights := _heights(job.model)
		var change := 0.0
		for i in range(heights.size()):
			change = maxf(change,absf(heights[i]-job.published[i]))
		if change>=IRREGULAR_EPSILON or job.upload_age>=IRREGULAR_VISUAL_DEADLINE or (ripple_irregular_surface_auto_enabled and int(job.get("surface_mode",-1))!=_surface_mode()) or (ripple_irregular_temporal_auto_enabled and int(job.get("temporal_mode",0))!=_job_temporal_mode(job,_surface_mode())):
			if ripple_irregular_stagger_enabled:
				due[id] = true
			else:
				_publish_irregular(job)
		elif job.material_age>=period and (ripple_irregular_particles_enabled or ripple_irregular_foam_enabled or ripple_irregular_circulation_visual_enabled):
			if ripple_irregular_stagger_enabled:
				due[id] = false
			else:
				_publish_irregular_material(job)
	if ripple_irregular_stagger_enabled:
		_dispatch_visual_publications(due,delta)
	else:
		_stagger_auto_key.clear()
		ripple_irregular_stagger_auto.reset()
		ripple_irregular_stagger_effective_us = 0.0
		_reset_frame_guard()

	if not ripple_irregular_jobs.is_empty():
		set_process(true)

func _refresh_positions(positions: Array[Vector3],force: bool) -> void:
	super._refresh_positions(positions,force)
	for id in ripple_irregular_jobs.keys():
		var job: Dictionary = ripple_irregular_jobs[id]
		if not is_instance_valid(job.node) or not is_instance_valid(job.spec.owner) or chunks.get(cart_chunk(job.spec.anchor))!=job.spec.owner:
			_drop_irregular(id)

func clear_spill_fx() -> void:
	_clear_irregular()
	super.clear_spill_fx()
