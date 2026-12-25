extends SceneTree
const Stream = preload("res://assets/3d/mapas/colecao_vila_ripple_irregular_stream.gd")
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Shore = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_shore.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	call_deferred("_run")
func run_mode(mode: int,world: Node3D) -> Dictionary:
	var stream := Stream.new()
	stream.ripple_irregular_gpu_surface_enabled = true
	stream.ripple_irregular_gpu_cell_field_enabled = true
	stream.ripple_irregular_gpu_temporal_enabled = true
	stream.ripple_irregular_stagger_enabled = mode!=0
	stream.ripple_irregular_stagger_cost_enabled = mode==2
	# Deliberately constrained: force the deadline escape path.
	stream.ripple_irregular_stagger_budget_us = 1.0
	for j in range(2):
		var m := Model.new()
		m.build(Rect2(0,0,.6,.6),Vector2i(12,12),func(_p: Vector2):return .03)
		m.impact(Vector2i(4+j,5),.001)
		var s := Shore.new()
		s.setup(m)
		var node := MeshInstance3D.new()
		node.material_override = Stream.Interference.make_material([])
		node.material_override.set_shader_parameter("compartment_active",true)
		world.add_child(node)
		node.position.x = float(j)*.65
		var job := {"model":m,"smooth":s,"node":node,"upload_age":0.0,"material_age":0.0,"published":PackedFloat32Array()}
		stream.ripple_irregular_jobs[str(j)] = job
		stream._publish_irregular(job)
	var peak := 0
	var max_pending := 0.0
	var counts := [0,0]
	var simulated := 0.0
	var costs: Array[float] = []
	var stalls := 0
	var state_before: Array = []
	for frame in range(240):
		var delta := [1.0/120.0,1.0/60.0,1.0/45.0,1.0/30.0][frame%4] as float
		if frame%60==59:
			delta = .27
			stalls += 1
		simulated += delta
		var due := {}
		for id in stream.ripple_irregular_jobs:
			var job: Dictionary = stream.ripple_irregular_jobs[id]
			job.model.advance(delta)
			job.smooth.advance_gpu_temporal(delta,job.node.material_override)
			job.upload_age += delta
			job.material_age += delta
			if job.upload_age+1e-8>=stream._job_visual_period(job):
				due[id] = true
		var before := stream.ripple_irregular_uploads
		var start := Time.get_ticks_usec()
		if mode==0:
			for id in due:
				stream._publish_irregular(stream.ripple_irregular_jobs[id])
		else:
			stream._dispatch_visual_publications(due)
		costs.append(float(Time.get_ticks_usec()-start))
		peak = maxi(peak,stream.ripple_irregular_uploads-before)
		for id in stream.ripple_irregular_jobs:
			var job: Dictionary = stream.ripple_irregular_jobs[id]
			max_pending = maxf(max_pending,job.upload_age)
			if job.upload_age==0.0:
				counts[int(id)] += 1
		if frame%20==0:
			await process_frame
	for id in stream.ripple_irregular_jobs:
		var job: Dictionary = stream.ripple_irregular_jobs[id]
		var heights := PackedFloat64Array()
		var flows := PackedFloat64Array()
		for cell in job.model.cells:
			heights.append(cell.h)
		for edge in job.model.edges:
			flows.append(edge.q)
		state_before.append([job.model.steps,job.model.debt,job.model.volume(),job.model.energy(),heights,flows])
		job.node.free()
	costs.sort()
	var result := {"state":state_before,"peak":peak,"pending":max_pending,"counts":counts,"misses":stream.ripple_irregular_stagger_deadline_misses,"bypasses":stream.ripple_irregular_stagger_urgent_bypasses,"p95":costs[227],"elapsed":simulated,"stalls":stalls}
	print("VARIABLE_MODE=",mode," PEAK=",peak," COUNTS=",counts," MAX_PENDING_MS=",max_pending*1000.0," MISSES=",result.misses," URGENT_BYPASSES=",result.bypasses," CPU_P95_US=",result.p95," STALLS=",stalls)
	stream.free()
	return result
func _run() -> void:
	var world := Node3D.new()
	root.add_child(world)
	var results := []
	for mode in range(3):
		results.append(await run_mode(mode,world))
	var baseline: Dictionary = results[0]
	var strict: Dictionary = results[1]
	var budget: Dictionary = results[2]
	check("all policies preserve complete hydraulic heights and fluxes",baseline.state==strict.state and strict.state==budget.state)
	check("variable cadence includes four long simulated stalls",baseline.stalls==4 and strict.elapsed==baseline.elapsed and budget.elapsed==baseline.elapsed)
	check("strict scheduling never dispatches more than one routine publication",strict.peak==1 and baseline.peak==2)
	check("strict policy reports overload-induced deadline misses",strict.misses>=4 and strict.pending>=.25)
	check("soft budget serves all expired deadlines during stalls",budget.misses==0 and budget.bypasses>=4 and budget.pending<.25)
	check("both jobs keep receiving publications under all policies",mini(strict.counts[0],strict.counts[1])>50 and mini(budget.counts[0],budget.counts[1])>50)
	check("soft budget permits emergency batch but never more than two jobs",budget.peak==2)
	world.queue_free()
	await process_frame
	print("STREAM_PREVIEW_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==7 and failures==0 else 1)
