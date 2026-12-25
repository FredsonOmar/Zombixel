extends SceneTree
# Real publications and draw calls; fixed simulated dispatch cadence, not game FPS.
const Stream = preload("res://assets/3d/mapas/colecao_vila_ripple_irregular_stream.gd")
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Shore = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_shore.gd")
func _initialize() -> void:
	call_deferred("_run")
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
	var results := {}
	var ok := true
	var physical := []
	for automatic in [false,true,true,false]:
		var stream := Stream.new()
		stream.ripple_irregular_gpu_surface_enabled = true
		stream.ripple_irregular_gpu_cell_field_enabled = true
		stream.ripple_irregular_gpu_temporal_enabled = true
		stream.ripple_irregular_gpu_cubic_enabled = true
		stream.ripple_irregular_gpu_conservative_enabled = true
		stream.ripple_irregular_stagger_enabled = true
		stream.ripple_irregular_stagger_cost_enabled = true
		stream.ripple_irregular_stagger_budget_us = 800.0
		stream.ripple_irregular_stagger_auto_budget_enabled = automatic
		stream.ripple_irregular_stagger_auto_ceiling_us = 6000.0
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
		if not results.has(automatic):
			results[automatic] = {"cpu":[],"budgets":[],"count":0,"overruns":0,"first":0,"optional":0,"misses":0}
		var entry: Dictionary = results[automatic]
		for frame in range(150):
			var due := {}
			for id in stream.ripple_irregular_jobs:
				var job: Dictionary = stream.ripple_irregular_jobs[id]
				job.model.advance(4.0*Model.STEP)
				job.smooth.advance_gpu_temporal(1.0/30.0,job.node.material_override)
				job.upload_age += 1.0/30.0
				job.material_age += 1.0/30.0
				if job.upload_age+1e-8>=stream._job_visual_period(job):
					due[id] = true
			var before := stream.ripple_irregular_uploads
			var first := stream.ripple_irregular_stagger_first_overruns
			var optional := stream.ripple_irregular_stagger_optional_overruns
			var overruns := stream.ripple_irregular_stagger_budget_overruns
			var start := Time.get_ticks_usec()
			stream._dispatch_visual_publications(due,1.0/30.0)
			var cpu := float(Time.get_ticks_usec()-start)/1000.0
			await process_frame
			await RenderingServer.frame_post_draw
			if frame>=30:
				entry.cpu.append(cpu)
				entry.budgets.append(stream.ripple_irregular_stagger_effective_us)
				entry.count += stream.ripple_irregular_uploads-before
				entry.overruns += stream.ripple_irregular_stagger_budget_overruns-overruns
				entry.first += stream.ripple_irregular_stagger_first_overruns-first
				entry.optional += stream.ripple_irregular_stagger_optional_overruns-optional
				ok = ok and stream.ripple_irregular_stagger_effective_us>=800.0 and stream.ripple_irregular_stagger_effective_us<=6000.0
		var state := []
		for job in stream.ripple_irregular_jobs.values():
			state.append([job.model.steps,job.model.volume(),job.model.energy()])
			ok = ok and job.model.steps==600 and job.surface_mode==3
			job.node.queue_free()
		if physical.is_empty():
			physical = state
		else:
			ok = ok and state==physical
		entry.misses += stream.ripple_irregular_stagger_deadline_misses
		stream.free()
		await process_frame
	for automatic in [false,true]:
		var entry: Dictionary = results[automatic]
		entry.cpu.sort()
		entry.budgets.sort()
		print("AUTO=",automatic," FRAMES=",entry.cpu.size()," PUBLICATIONS=",entry.count," HZ_PER_JOB=",float(entry.count)/16.0," BUDGET_MEDIAN_US=",entry.budgets[119]," CPU_P95_MS=",entry.cpu[227]," OVERRUNS=",entry.overruns," FIRST=",entry.first," OPTIONAL=",entry.optional," DEADLINE_MISSES=",entry.misses)
		ok = ok and entry.cpu.size()==240 and entry.misses==0 and entry.count>=240 and entry.count<=480
	print("STAGGER_AUTO_BENCH_OK=",int(ok))
	quit(0 if ok else 1)
