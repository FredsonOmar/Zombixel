extends SceneTree
# Exercise the real V130 dispatcher at fixed and irregular render cadences.
# No map IO; independent wet grids. Measured frequencies refer to routine
# requests, not physics or achieved game FPS.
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
func exercise(label: String,intervals: Array,mode: int) -> Dictionary:
	var stream := Stream.new()
	stream.ripple_irregular_stagger_enabled = mode!=0
	stream.ripple_irregular_stagger_cost_enabled = mode==2
	stream.ripple_irregular_stagger_budget_us = 1.0
	var world := Node3D.new()
	root.add_child(world)
	for j in range(2):
		var m := Model.new()
		m.build(Rect2(0,0,.3,.3),Vector2i(6,6),func(_p: Vector2):return .04)
		m.impact(Vector2i(2,2),.001)
		var s := Shore.new()
		s.setup(m)
		var node := MeshInstance3D.new()
		world.add_child(node)
		node.position.x = j*.4
		var mat := Stream.Interference.make_material([])
		mat.set_shader_parameter("compartment_active",true)
		node.material_override = mat
		var job := {"node":node,"model":m,"smooth":s,"upload_age":0.0,"material_age":0.0,"published":PackedFloat32Array()}
		stream.ripple_irregular_jobs[str(j)] = job
		stream._publish_irregular(job)
	var counts := [0,0]
	var gaps := [0.0,0.0]
	var elapsed := 0.0
	var peak := 0
	var frames := 0
	while elapsed<6.0-1e-8:
		var dt := minf(float(intervals[frames%intervals.size()]),6.0-elapsed)
		elapsed += dt
		frames += 1
		var due := {}
		for id in stream.ripple_irregular_jobs:
			var job: Dictionary = stream.ripple_irregular_jobs[id]
			job.model.advance(dt)
			job.upload_age += dt
			job.material_age += dt
			if job.upload_age+1e-8>=stream._job_visual_period(job):
				due[id] = true
		var before := stream.ripple_irregular_uploads
		if mode==0:
			for id in due:
				stream._publish_irregular(stream.ripple_irregular_jobs[id])
		else:
			stream._dispatch_visual_publications(due)
		peak = maxi(peak,stream.ripple_irregular_uploads-before)
		for id in stream.ripple_irregular_jobs:
			var job: Dictionary = stream.ripple_irregular_jobs[id]
			var i := int(id)
			if job.upload_age==0.0:
				counts[i] += 1
			gaps[i] = maxf(gaps[i],job.upload_age)
	var physical := []
	for job in stream.ripple_irregular_jobs.values():
		physical.append([job.model.steps,job.model.volume(),job.model.energy()])
	var result := {"counts":counts,"gaps":gaps,"peak":peak,"physical":physical,"misses":stream.ripple_irregular_stagger_deadline_misses,"bypasses":stream.ripple_irregular_stagger_urgent_bypasses}
	print("CADENCE ",label," MODE=",mode," HZ=",float(counts[0])/elapsed,",",float(counts[1])/elapsed," PENDING_MS=",[gaps[0]*1000.0,gaps[1]*1000.0]," PEAK=",peak," MISSES=",result.misses," BYPASSES=",result.bypasses)
	stream.free()
	world.free()
	return result
func _run() -> void:
	for config in [{"name":"60hz","dt":[1.0/60.0]},{"name":"90hz","dt":[1.0/90.0]},{"name":"144hz","dt":[1.0/144.0]},{"name":"variable","dt":[.009,.022,.011,.028,.017,.014]},{"name":"20hz","dt":[.05]}]:
		var baseline := exercise(config.name,config.dt,0)
		var serial := exercise(config.name,config.dt,1)
		var budgeted := exercise(config.name,config.dt,2)
		check(config.name+" physics is identical with and without scheduling",baseline.physical==serial.physical and baseline.physical==budgeted.physical)
		check(config.name+" both jobs served fairly",absi(serial.counts[0]-serial.counts[1])<=1 and absi(budgeted.counts[0]-budgeted.counts[1])<=1 and mini(serial.counts[0],serial.counts[1])>0)
		check(config.name+" serial peak and pending deadlines bounded",serial.peak<=1 and serial.misses==0 and maxf(serial.gaps[0],serial.gaps[1])<.25)
		check(config.name+" budgeted deadline bounded",budgeted.misses==0 and maxf(budgeted.gaps[0],budgeted.gaps[1])<.25)
		await process_frame
	print("STREAM_PREVIEW_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==20 and failures==0 else 1)
