extends SceneTree
# Real CPU work and measured GPU viewport rendering. The dispatch clock
# is deliberately fixed at 30 Hz, independent of wall-clock FPS.
const Stream = preload("res://assets/3d/mapas/colecao_vila_ripple_irregular_stream.gd")
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Shore = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_shore.gd")
const DT := 1.0/30.0
var checks := 0
var failures := 0
var checksum := 0.0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	call_deferred("_run")
func cpu_work(duration_us: int) -> float:
	var start := Time.get_ticks_usec()
	while Time.get_ticks_usec()-start<duration_us:
		for i in range(64):
			checksum += sin(float(i)+checksum*.001)*.001
	return float(Time.get_ticks_usec()-start)/1000.0
func _run() -> void:
	if DisplayServer.get_name()=="headless":
		print("Requires Forward+")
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
	var heavy := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2(2,2)
	heavy.mesh = quad
	heavy.extra_cull_margin = 100
	var shader := Shader.new()
	shader.code = """shader_type spatial;
render_mode unshaded, cull_disabled, depth_test_disabled, depth_draw_never;
void vertex(){ POSITION=vec4(VERTEX.xy,0.0,1.0); }
void fragment(){
	float s=0.0;
	vec2 p=UV;
	for(int i=0;i<96;i++){p=fract(p*1.31+vec2(sin(p.y*6.1),cos(p.x*4.7)));s+=sin(p.x*17.0+p.y*13.0);}
	ALBEDO=vec3(.12,.15,.2)+s*.001;
}"""
	var material := ShaderMaterial.new()
	material.shader = shader
	heavy.material_override = material
	viewport.add_child(heavy)
	heavy.visible = false
	var rid := viewport.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid,true)
	var sample := {"cpu_ms":1.0,"gpu_ms":1.0}
	var stream := Stream.new()
	stream.ripple_irregular_gpu_surface_enabled = true
	stream.ripple_irregular_gpu_cell_field_enabled = true
	stream.ripple_irregular_gpu_temporal_enabled = true
	stream.ripple_irregular_gpu_cubic_enabled = true
	stream.ripple_irregular_gpu_conservative_enabled = true
	stream.ripple_irregular_stagger_enabled = true
	stream.ripple_irregular_stagger_cost_enabled = true
	stream.ripple_irregular_stagger_budget_us = 800
	stream.ripple_irregular_stagger_auto_budget_enabled = true
	stream.ripple_irregular_stagger_auto_ceiling_us = 6000
	stream.ripple_irregular_frame_guard_enabled = true
	# Match the 30 Hz diagnostic cadence; the 16 ms experiment had
	# insufficient idle CPU headroom on this machine.
	stream.ripple_irregular_frame_cpu_target_ms = 1000.0/30.0
	stream.ripple_irregular_frame_reserve_ms = 1.0
	stream.ripple_irregular_frame_guard_source = func():return sample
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
	# Measure both GPU workloads before choosing a diagnostic threshold.
	# Not a claim that the campaign has this exact GPU budget.
	var gpu_levels := []
	for enabled in [false,true]:
		heavy.visible = enabled
		var times := []
		for i in range(20):
			await process_frame
			await RenderingServer.frame_post_draw
			if i>=8:
				times.append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
		times.sort()
		gpu_levels.append(times[6])
	var low_gpu: float = gpu_levels[0]
	var high_gpu: float = gpu_levels[1]
	check("real GPU workload is measurably heavier",low_gpu>0 and high_gpu>low_gpu*1.25)
	if failures>0:
		print("GPU_PROBE_MS=",gpu_levels)
		stream.free()
		viewport.queue_free()
		await process_frame
		quit(1)
		return
	stream.ripple_irregular_frame_gpu_target_ms = (low_gpu+high_gpu)*.5
	print("GPU_PROBE_MS=",gpu_levels," GPU_TARGET_MS=",stream.ripple_irregular_frame_gpu_target_ms)
	var stats := {}
	for phase in ["warm","cpu","recover_cpu","gpu","recover_gpu"]:
		heavy.visible = phase=="gpu"
		var counts := [0,0]
		var budget_sum := 0.0
		var cpu_sum := 0.0
		var gpu_sum := 0.0
		var zero := 0
		var max_pending := 0.0
		for frame in range(96):
			await process_frame
			await RenderingServer.frame_post_draw
			sample.gpu_ms = RenderingServer.viewport_get_measured_render_time_gpu(rid)
			var start := Time.get_ticks_usec()
			cpu_work(35000 if phase=="cpu" else 300)
			var due := {}
			for id in stream.ripple_irregular_jobs:
				var job: Dictionary = stream.ripple_irregular_jobs[id]
				job.model.advance(4.0*Model.STEP)
				job.smooth.advance_gpu_temporal(DT,job.node.material_override)
				job.upload_age += DT
				job.material_age += DT
				if job.upload_age+1e-8>=stream._job_visual_period(job):
					due[id] = true
			# Current measured CPU workload + hydraulic updates, excluding dispatch.
			sample.cpu_ms = float(Time.get_ticks_usec()-start)/1000.0
			stream._dispatch_visual_publications(due,DT)
			if frame>=36:
				budget_sum += stream.ripple_irregular_stagger_effective_us
				cpu_sum += sample.cpu_ms
				gpu_sum += sample.gpu_ms
				zero += int(stream.ripple_irregular_stagger_effective_us==0.0)
				for id in stream.ripple_irregular_jobs:
					var job: Dictionary = stream.ripple_irregular_jobs[id]
					if job.upload_age==0.0:
						counts[int(id)] += 1
					max_pending = maxf(max_pending,job.upload_age)
		stats[phase] = {"counts":counts,"budget":budget_sum/60.0,"cpu":cpu_sum/60.0,"gpu":gpu_sum/60.0,"zero":zero,"pending":max_pending}
		print("LOAD_PHASE=",phase," ",stats[phase])
	check("CPU pressure suppresses optional publications",stats.cpu.zero==60 and stats.cpu.counts==[30,30])
	check("GPU pressure suppresses optional publications",stats.gpu.zero>=54 and stats.gpu.counts[0]+stats.gpu.counts[1]<=66)
	check("CPU recovery restores publication cadence",stats.recover_cpu.counts[0]+stats.recover_cpu.counts[1]>=108)
	check("GPU recovery restores publication cadence",stats.recover_gpu.counts[0]+stats.recover_gpu.counts[1]>=108)
	check("no missed deadlines under sustained pressure",stream.ripple_irregular_stagger_deadline_misses==0)
	var physics_ok := true
	for job in stream.ripple_irregular_jobs.values():
		physics_ok = physics_ok and job.model.steps==1920 and job.surface_mode==3 and is_finite(job.model.energy()) and is_finite(job.model.volume())
	check("hydraulic cadence preserved",physics_ok)
	stream.free()
	viewport.queue_free()
	await process_frame
	print("FRAME_GUARD_LOAD_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==7 and failures==0 else 1)
