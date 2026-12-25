extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Shore = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_shore.gd")
const Wave = preload("res://assets/3d/mapas/colecao_vila_ripple_interference.gd")
func _initialize() -> void:
	call_deferred("_run")
func _run() -> void:
	if DisplayServer.get_name()=="headless":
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
	for mode in [1,2,3,4,4,3,2,1]:
		var jobs := []
		for j in range(2):
			var m := Model.new()
			m.build(Rect2(0,0,.6,.6),Vector2i(15,15),func(p: Vector2):return 0.0 if p.x>.4 and p.y>.4 else .025+.02*p.x)
			var s := Shore.new()
			s.setup(m)
			s.gpu_cell_field_enabled = true
			s.gpu_temporal_enabled = true
			s.gpu_cubic_enabled = mode>=2
			s.gpu_conservative_enabled = mode>=3
			s.gpu_conservative_compact_enabled = mode==4
			var mat := Wave.make_material([])
			mat.set_shader_parameter("compartment_active",true)
			mat.set_shader_parameter("compartment_shore_active",true)
			var node := MeshInstance3D.new()
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			node.material_override = mat
			viewport.add_child(node)
			node.position.x = (j-.5)*.64
			for cell in m.cells:
				cell.h = .001*sin(float(cell.id.x)*.4)*cos(float(cell.id.y)*.3)
			node.mesh = s.update_gpu_mesh(mat)
			jobs.append({"model":m,"surface":s,"material":mat,"node":node})
		if not results.has(mode):
			results[mode] = {"cpu":[],"gpu":[],"bytes":0}
		for i in range(42):
			for job in jobs:
				job.model.advance(4.0*Model.STEP)
			var start := Time.get_ticks_usec()
			for job in jobs:
				job.node.mesh = job.surface.update_gpu_mesh(job.material)
				job.surface.advance_gpu_temporal(1.0/60.0,job.material)
			var elapsed := float(Time.get_ticks_usec()-start)/1000.0
			await process_frame
			await RenderingServer.frame_post_draw
			var measured := RenderingServer.viewport_get_measured_render_time_gpu(rid)
			if i>=10:
				ok = ok and is_finite(measured) and measured>0.0
				results[mode].gpu.append(measured)
				results[mode].cpu.append(elapsed)
			for job in jobs:
				job.surface.advance_gpu_temporal(1.0/60.0,job.material)
			await process_frame
			await RenderingServer.frame_post_draw
		for job in jobs:
			ok = ok and job.surface.gpu_temporal_blends==42 and (mode<2 or job.surface.gpu_cubic_blends==42) and (mode<3 or job.surface.gpu_conservative_blends==42)
			results[mode].bytes = job.surface.gpu_payload_bytes
			job.node.queue_free()
		await process_frame
	for mode in range(1,5):
		var cpu: Array = results[mode].cpu
		var gpu: Array = results[mode].gpu
		cpu.sort()
		gpu.sort()
		ok = ok and cpu.size()==64 and gpu.size()==64
		print("TEMPORAL_MODE=",mode," CPU_MS=",(cpu[31]+cpu[32])*.5," GPU_MS=",(gpu[31]+gpu[32])*.5," GPU_P95_MS=",gpu[60]," BYTES=",results[mode].bytes," SAMPLES=",gpu.size())
	print("TEMPORAL_BENCH_OK=",int(ok))
	quit(0 if ok else 1)
