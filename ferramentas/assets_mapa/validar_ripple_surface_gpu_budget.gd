extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Shore = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_shore.gd")
const Interference = preload("res://assets/3d/mapas/colecao_vila_ripple_interference.gd")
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
	var camera := Camera3D.new()
	viewport.add_child(camera)
	camera.position = Vector3(0,1.4,1.25)
	camera.look_at(Vector3.ZERO)
	camera.make_current()
	var light := DirectionalLight3D.new()
	viewport.add_child(light)
	light.rotation_degrees = Vector3(-45,-30,0)
	var surfaces := []
	# Two disjoint jobs, matching the streamer's upper limit.
	for j in range(2):
		var m := Model.new()
		m.build(Rect2(0,0,.6,.6),Vector2i(15,15),func(p: Vector2):return 0.0 if p.x>.4 and p.y>.4 else .025+.02*p.x)
		var s := Shore.new()
		s.setup(m)
		var mat := Interference.make_material([])
		mat.set_shader_parameter("compartment_active",true)
		mat.set_shader_parameter("compartment_shore_active",true)
		var node := MeshInstance3D.new()
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.material_override = mat
		viewport.add_child(node)
		node.position.x = (j-.5)*.64
		surfaces.append({"model":m,"surface":s,"material":mat,"node":node})
	RenderingServer.viewport_set_measure_render_time(viewport.get_viewport_rid(),true)
	var results := {}
	for mode in [0,1,2,3,3,2,1,0]:
		var gpu := []
		var cpu := []
		for i in range(65):
			for job in surfaces:
				for cell in job.model.cells:
					cell.h = .001*sin(float(i)*.2+float(cell.id.x)*.4)*cos(float(cell.id.y)*.3)
			var start := Time.get_ticks_usec()
			for job in surfaces:
				var s: Shore = job.surface
				s.gpu_gradients_enabled = mode==2
				s.gpu_cell_field_enabled = mode==3
				if mode==0:
					job.material.set_shader_parameter("compartment_gpu_active",false)
					job.node.mesh = s.update_mesh()
				else:
					job.node.mesh = s.update_gpu_mesh(job.material)
			var elapsed := (Time.get_ticks_usec()-start)/1000.0
			await process_frame
			await RenderingServer.frame_post_draw
			var measured := RenderingServer.viewport_get_measured_render_time_gpu(viewport.get_viewport_rid())
			if i>=15 and is_finite(measured) and measured>0.0:
				gpu.append(measured)
				cpu.append(elapsed)
		if not results.has(mode):
			results[mode] = {"gpu":[],"cpu":[]}
		results[mode].gpu.append_array(gpu)
		results[mode].cpu.append_array(cpu)
	var ok := true
	for mode in range(4):
		var gpu: Array = results[mode].gpu
		var cpu: Array = results[mode].cpu
		gpu.sort()
		cpu.sort()
		if gpu.size()<80:
			ok = false
			print("MODE=",mode," INVALID_SAMPLES=",gpu.size())
			continue
		print("MODE=",mode," GPU_MEDIAN_MS=",gpu[gpu.size()/2]," GPU_P95_MS=",gpu[ceili(gpu.size()*.95)-1]," CPU_MEDIAN_MS=",cpu[cpu.size()/2]," SAMPLES=",gpu.size())
	print("RIPPLE_GPU_BUDGET_OK=",int(ok))
	quit(0 if ok else 1)
