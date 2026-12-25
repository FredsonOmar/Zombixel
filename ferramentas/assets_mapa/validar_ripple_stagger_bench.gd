extends SceneTree
# Saturated 30 Hz publication scheduler with two 30 Hz demands.
# Compare the fixed single-slot policy with tight and generous soft
# budgets. Real render frames; simulation delta is controlled.
const Stream = preload("res://assets/3d/mapas/colecao_vila_ripple_irregular_stream.gd")
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Shore = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_shore.gd")
const Wave = preload("res://assets/3d/mapas/colecao_vila_ripple_interference.gd")
func _initialize() -> void:
	call_deferred("_run")
func _run() -> void:
	var world := Node3D.new()
	root.add_child(world)
	var stream := Stream.new()
	world.add_child(stream)
	stream.set_process(false)
	stream.ripple_irregular_gpu_surface_enabled = true
	stream.ripple_irregular_gpu_cell_field_enabled = true
	stream.ripple_irregular_gpu_temporal_enabled = true
	stream.ripple_irregular_gpu_cubic_enabled = true
	stream.ripple_irregular_gpu_conservative_enabled = true
	var camera := Camera3D.new()
	world.add_child(camera)
	camera.position = Vector3(0,1.4,1.25)
	camera.look_at(Vector3.ZERO)
	camera.make_current()
	var light := DirectionalLight3D.new()
	world.add_child(light)
	light.rotation_degrees = Vector3(-50,-30,0)
	var results := {}
	var ok := true
	for mode in [0,1,2,3,3,2,1,0]:
		stream.ripple_irregular_stagger_enabled = mode!=0
		stream.ripple_irregular_stagger_cost_enabled = mode>=2
		stream.ripple_irregular_stagger_budget_us = 1500.0 if mode==2 else 10000.0
		var counts := {"A":0,"B":0}
		for id in ["A","B"]:
			var m := Model.new()
			m.build(Rect2(0,0,.6,.6),Vector2i(15,15),func(p: Vector2):return 0.0 if p.x>.4 and p.y>.4 else .025+.02*p.x)
			for cell in m.cells:
				cell.h = .001*sin(float(cell.id.x)*.7)*cos(float(cell.id.y)*.4)
			var s := Shore.new()
			s.setup(m)
			var node := MeshInstance3D.new()
			node.material_override = Wave.make_material([])
			node.material_override.set_shader_parameter("compartment_active",true)
			node.material_override.set_shader_parameter("compartment_shore_active",true)
			world.add_child(node)
			node.position.x = -.32 if id=="A" else .32
			var job := {"model":m,"smooth":s,"node":node,"upload_age":0.0,"material_age":0.0}
			stream.ripple_irregular_jobs[id] = job
			stream._publish_irregular(job)
		if not results.has(mode):
			results[mode] = {"cost":[],"gap":0.0,"count":0,"peak":0,"miss":0,"overruns":0,"imbalance":0}
		var missed := stream.ripple_irregular_stagger_deadline_misses
		var overrun_before := stream.ripple_irregular_stagger_budget_overruns
		for frame in range(144):
			var due := {}
			for id in ["A","B"]:
				var job: Dictionary = stream.ripple_irregular_jobs[id]
				job.model.advance(1.0/30.0)
				job.smooth.advance_gpu_temporal(1.0/30.0,job.node.material_override)
				job.upload_age += 1.0/30.0
				job.material_age += 1.0/30.0
				if job.upload_age+1e-8>=stream._job_visual_period(job):
					due[id] = true
			var prior := stream.ripple_irregular_uploads
			var start := Time.get_ticks_usec()
			if mode==0:
				for id in due:
					stream._publish_irregular(stream.ripple_irregular_jobs[id])
			else:
				stream._dispatch_visual_publications(due)
			var elapsed := float(Time.get_ticks_usec()-start)
			var count := stream.ripple_irregular_uploads-prior
			if frame>=24:
				results[mode].cost.append(elapsed)
				results[mode].count += count
				results[mode].peak = maxi(results[mode].peak,count)
				for id in ["A","B"]:
					var age: float = stream.ripple_irregular_jobs[id].upload_age
					results[mode].gap = maxf(results[mode].gap,age)
					if age==0.0:
						counts[id] += 1
			await process_frame
			if DisplayServer.get_name()!="headless":
				await RenderingServer.frame_post_draw
		results[mode].miss += stream.ripple_irregular_stagger_deadline_misses-missed
		results[mode].overruns += stream.ripple_irregular_stagger_budget_overruns-overrun_before
		results[mode].imbalance = maxi(results[mode].imbalance,absi(counts.A-counts.B))
		ok = ok and counts.A>=59 and counts.B>=59 and absi(counts.A-counts.B)<=2
		for id in ["A","B"]:
			var job: Dictionary = stream.ripple_irregular_jobs[id]
			ok = ok and job.model.steps==576
			stream._drop_irregular(id)
	for mode in range(4):
		var r: Dictionary = results[mode]
		var samples: Array = r.cost
		samples.sort()
		ok = ok and samples.size()==240 and r.miss==0 and r.count>=236
		print("STAGGER_BENCH_MODE=",mode," MEDIAN_US=",(samples[119]+samples[120])*.5," P95_US=",samples[227]," MAX_US=",samples[-1]," PEAK_PUBLICATIONS=",r.peak," TOTAL_PUBLICATIONS=",r.count," MAX_PENDING_AGE=",r.gap," DEADLINE_MISSES=",r.miss," OVERRUNS=",r.overruns," MAX_COUNT_IMBALANCE=",r.imbalance)
	ok = ok and results[0].peak==2 and results[1].peak==1 and results[0].count==480 and results[1].count==240 and results[3].count>=476 and results[3].peak==2
	print("STREAM_PREVIEW_CHECKS=4 FAILURES=",0 if ok else 1)
	world.queue_free()
	await process_frame
	quit(0 if ok else 1)
