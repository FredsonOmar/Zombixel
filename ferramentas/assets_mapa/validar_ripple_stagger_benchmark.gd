extends SceneTree
# Exercise the actual dispatcher with two independent 15x15 wet fields.
# Jittered 20/30/60 Hz cadence; measured CPU time excludes hydraulic advance
# and viewport drawing. This is not a whole-game FPS benchmark.
const Stream = preload("res://assets/3d/mapas/colecao_vila_ripple_irregular_stream.gd")
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Shore = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_shore.gd")
const Wave = preload("res://assets/3d/mapas/colecao_vila_ripple_interference.gd")
const CADENCE := [1.0/30.0,1.0/20.0,1.0/60.0,1.0/30.0]
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	call_deferred("_run")
func _run() -> void:
	var stream := Stream.new()
	root.add_child(stream)
	stream.set_process(false)
	stream.set_physics_process(false)
	stream.ripple_irregular_gpu_surface_enabled = true
	stream.ripple_irregular_gpu_cell_field_enabled = true
	stream.ripple_irregular_gpu_temporal_enabled = true
	stream.ripple_irregular_gpu_cubic_enabled = true
	stream.ripple_irregular_gpu_conservative_enabled = true
	var results := {}
	var physical := []
	var correct := true
	for mode in [0,1,2,2,1,0]:
		stream.ripple_irregular_stagger_enabled = mode!=0
		stream.ripple_irregular_stagger_cost_enabled = mode==2
		stream.ripple_irregular_stagger_budget_us = 1000.0
		for index in range(2):
			var model := Model.new()
			model.build(Rect2(0,0,.6,.6),Vector2i(15,15),func(p: Vector2):return 0.0 if p.x>.4 and p.y>.4 else .025+.02*p.x)
			model.impact(Vector2i(6,7),.0015)
			var surface := Shore.new()
			surface.setup(model)
			var node := MeshInstance3D.new()
			root.add_child(node)
			node.position.x = index*.7
			node.material_override = Wave.make_material([])
			node.material_override.set_shader_parameter("compartment_active",true)
			node.material_override.set_shader_parameter("compartment_shore_active",true)
			var job := {"node":node,"model":model,"smooth":surface,"published":PackedFloat32Array(),"upload_age":0.0,"material_age":0.0}
			stream.ripple_irregular_jobs[str(index)] = job
			stream._publish_irregular(job)
		if not results.has(mode):
			results[mode] = {"times":[],"counts":[0,0],"peak_batch":0,"max_age":0.0,"overruns":0}
		var r: Dictionary = results[mode]
		var initial_overruns := stream.ripple_irregular_stagger_budget_overruns
		for frame in range(132):
			var dt: float = CADENCE[frame%CADENCE.size()]
			var due := {}
			for id in stream.ripple_irregular_jobs:
				var job: Dictionary = stream.ripple_irregular_jobs[id]
				job.model.advance(dt)
				job.smooth.advance_gpu_temporal(dt,job.node.material_override)
				job.upload_age += dt
				job.material_age += dt
				if job.upload_age+1e-8>=1.0/30.0:
					due[id] = true
			var before := stream.ripple_irregular_uploads
			var start := Time.get_ticks_usec()
			if mode==0:
				for id in due:
					stream._publish_irregular(stream.ripple_irregular_jobs[id])
			else:
				stream._dispatch_visual_publications(due)
			var elapsed := float(Time.get_ticks_usec()-start)
			if frame>=12:
				r.times.append(elapsed)
				r.peak_batch = maxi(r.peak_batch,stream.ripple_irregular_uploads-before)
				for id in stream.ripple_irregular_jobs:
					var age: float = stream.ripple_irregular_jobs[id].upload_age
					r.max_age = maxf(r.max_age,age)
					if age==0.0:
						r.counts[int(id)] += 1
			if frame%24==0:
				await process_frame
		r.overruns += stream.ripple_irregular_stagger_budget_overruns-initial_overruns
		var state := []
		for id in stream.ripple_irregular_jobs:
			var job: Dictionary = stream.ripple_irregular_jobs[id]
			state.append([job.model.steps,job.model.volume(),job.model.energy()])
			job.node.free()
		if physical.is_empty():
			physical = state
		else:
			correct = correct and physical==state
		stream.ripple_irregular_jobs.clear()
	check("all policies preserve identical hydraulic state",correct)
	for mode in range(3):
		var r: Dictionary = results[mode]
		var samples: Array = r.times
		samples.sort()
		print("STAGGER_BENCH_MODE=",mode," N=",samples.size()," MEDIAN_US=",samples[120]," P95_US=",samples[227]," MAX_US=",samples[-1]," BATCH=",r.peak_batch," COUNTS=",r.counts," MAX_AGE_MS=",r.max_age*1000.0," OVERRUNS=",r.overruns)
		check("mode %d completed all samples and serves both jobs"%mode,samples.size()==240 and r.counts[0]>=105 and r.counts[1]>=105 and absi(r.counts[0]-r.counts[1])<=4 and r.max_age<=.25)
	check("strict policy removes simultaneous routine dispatch",results[0].peak_batch==2 and results[1].peak_batch==1)
	check("saturated strict policy trades throughput for bounded latency",results[1].counts[0]+results[1].counts[1]<results[0].counts[0]+results[0].counts[1] and results[1].max_age<=.1)
	print("STREAM_PREVIEW_CHECKS=",checks," FAILURES=",failures)
	stream.free()
	quit(0 if checks==6 and failures==0 else 1)
