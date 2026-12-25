extends SceneTree
const Stream = preload("res://assets/3d/mapas/colecao_vila_ripple_irregular_stream.gd")
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Shore = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_shore.gd")
func _initialize() -> void:
	call_deferred("_run")
func percentile(values: Array,p: float) -> float:
	return float(values[clampi(ceili(p*values.size())-1,0,values.size()-1)])
func _run() -> void:
	if DisplayServer.get_name()=="headless":
		print("Requires graphical renderer")
		quit(1)
		return
	var viewport := SubViewport.new()
	viewport.size = Vector2i(960,720)
	viewport.own_world_3d = true
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	var cam := Camera3D.new()
	viewport.add_child(cam)
	cam.position = Vector3(0,1.4,1.25)
	cam.look_at(Vector3.ZERO)
	cam.make_current()
	var light := DirectionalLight3D.new()
	viewport.add_child(light)
	light.rotation_degrees = Vector3(-45,-30,0)
	var rid := viewport.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid,true)
	var results := {}
	var ok := true
	for mode in [0,1,2,2,1,0]:
		# Do not attach the streamer: only exercise the real publication
		# dispatcher with two isolated wet grids, no campaign/terrain IO.
		var stream := Stream.new()
		stream.ripple_irregular_gpu_surface_enabled = true
		stream.ripple_irregular_gpu_cell_field_enabled = true
		stream.ripple_irregular_gpu_temporal_enabled = true
		stream.ripple_irregular_gpu_cubic_enabled = true
		stream.ripple_irregular_gpu_conservative_enabled = true
		stream.ripple_irregular_stagger_enabled = mode!=0
		stream.ripple_irregular_stagger_cost_enabled = mode==2
		stream.ripple_irregular_stagger_budget_us = 800.0
		for j in range(2):
			var m := Model.new()
			m.build(Rect2(0,0,.6,.6),Vector2i(15,15),func(p: Vector2):return 0.0 if p.x>.4 and p.y>.4 else .025+.02*p.x)
			var s := Shore.new()
			s.setup(m)
			var node := MeshInstance3D.new()
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var mat := Stream.Interference.make_material([])
			mat.set_shader_parameter("compartment_active",true)
			mat.set_shader_parameter("compartment_shore_active",true)
			node.material_override = mat
			viewport.add_child(node)
			node.position.x = (j-.5)*.64
			for cell in m.cells:
				cell.h = .001*sin(float(cell.id.x)*.4)*cos(float(cell.id.y)*.3)
			var job := {"model":m,"smooth":s,"node":node,"upload_age":0.0,"material_age":0.0,"published":PackedFloat32Array()}
			stream.ripple_irregular_jobs[str(j)] = job
			stream._publish_irregular(job)
		if not results.has(mode):
			results[mode] = {"cpu":[],"gpu":[],"count":0,"max_count":0,"max_gap":0.0,"misses":0,"overruns":0}
		var entry: Dictionary = results[mode]
		var counts := [0,0]
		for frame in range(144):
			var due := {}
			for id in stream.ripple_irregular_jobs:
				var job: Dictionary = stream.ripple_irregular_jobs[id]
				job.model.advance(2.0*Model.STEP)
				job.smooth.advance_gpu_temporal(1.0/60.0,job.node.material_override)
				job.upload_age += 1.0/60.0
				job.material_age += 1.0/60.0
				if job.upload_age+1e-8>=stream._job_visual_period(job):
					due[id] = true
			var prior := stream.ripple_irregular_uploads
			var start := Time.get_ticks_usec()
			if mode==0:
				for id in due:
					stream._publish_irregular(stream.ripple_irregular_jobs[id])
			else:
				stream._dispatch_visual_publications(due)
			var cpu := float(Time.get_ticks_usec()-start)/1000.0
			var n := stream.ripple_irregular_uploads-prior
			await process_frame
			await RenderingServer.frame_post_draw
			var gpu := RenderingServer.viewport_get_measured_render_time_gpu(rid)
			if frame>=24:
				ok = ok and is_finite(gpu) and gpu>0.0
				entry.cpu.append(cpu)
				entry.gpu.append(gpu)
				entry.count += n
				entry.max_count = maxi(entry.max_count,n)
				for id in stream.ripple_irregular_jobs:
					var job: Dictionary = stream.ripple_irregular_jobs[id]
					entry.max_gap = maxf(entry.max_gap,job.upload_age)
					if job.upload_age==0.0:
						counts[int(id)] += 1
		ok = ok and counts[0]>=59 and counts[1]>=59
		ok = ok and stream.ripple_irregular_stagger_deadline_misses==0
		for job in stream.ripple_irregular_jobs.values():
			ok = ok and job.model.steps==288 and job.surface_mode==3 and job.temporal_mode==3
			job.node.queue_free()
		entry.misses += stream.ripple_irregular_stagger_deadline_misses
		entry.overruns += stream.ripple_irregular_stagger_budget_overruns
		stream.free()
		await process_frame
	for mode in range(3):
		var entry: Dictionary = results[mode]
		var cpu: Array = entry.cpu
		var gpu: Array = entry.gpu
		cpu.sort()
		gpu.sort()
		ok = ok and cpu.size()==240 and gpu.size()==240 and entry.count>=236
		ok = ok and (entry.max_count<=1 if mode==1 else entry.max_count<=2)
		print("STAGGER_MODE=",mode," CPU_MEDIAN_MS=",percentile(cpu,.5)," CPU_P95_MS=",percentile(cpu,.95)," CPU_P99_MS=",percentile(cpu,.99)," CPU_MAX_MS=",cpu[-1]," GPU_P95_MS=",percentile(gpu,.95)," PUBLICATIONS=",entry.count," MAX_PER_FRAME=",entry.max_count," MAX_PENDING_MS=",entry.max_gap*1000.0," DEADLINE_MISSES=",entry.misses," SOFT_OVERRUNS=",entry.overruns)
	print("STAGGER_FRAME_BENCH_OK=",int(ok))
	quit(0 if ok else 1)
