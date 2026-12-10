extends SceneTree
const WORLD:=preload("res://codigo/mundo/world_layout.gd")
class TestStream extends "res://codigo/sistema/streamed_environment.gd":
	func _prefetch_landmarks(_centers: Dictionary) -> void: pass
	func _landmarks(_chunk: Node3D,_key: Vector2i) -> void: pass
	func _shrubs(_chunk: Node3D,_key: Vector2i) -> void: pass
var checks:=0
var failures:=0
func _initialize() -> void: call_deferred("run")
func check(ok: bool,label: String) -> void:
	checks+=1
	if not ok: failures+=1
	print("PASS " if ok else "FAIL ",label)
func median(samples: Array) -> float:
	samples.sort()
	return (float(samples[samples.size()/2-1])+float(samples[samples.size()/2]))*0.5
func snapshot(a: Node3D) -> Array:
	var bounds: Array=[]
	for key in a.chunks: bounds.append(a.chunks[key].get_node("FloodSurface").custom_aabb)
	return [a.field.get_data(),a.flow_image.get_data(),a.tracer_image.get_data(),a.soil_image.get_data(),bounds,a.rain_instance_count(),a.residual_drip_instance_count()]
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	for fixture in [[Vector2(-1432,-948),Vector2i(96,48)],[Vector2(-2891,-1990),Vector2i(128,128)],[Vector2(-1424,-944),Vector2i(1,32)]]:
		if not OS.get_cmdline_user_args().is_empty() and str(fixture[1])!=OS.get_cmdline_user_args()[0]: continue
		var at: Vector2=fixture[0]
		var dims: Vector2i=fixture[1]
		var label:=str(dims)
		var center:=at+Vector2(dims)*0.25
		var focus:=Vector3(center.x,layout.height_at(center),center.y)
		var stream:=TestStream.new()
		stream.layout=layout
		root.add_child(stream)
		stream.refresh(focus)
		check(stream.enable_local_flood(at,dims),"resident window "+label)
		var g=stream.flood_grid
		var a=stream.flood_renderer
		a.set_process(false)
		g.contact_enabled=true
		g.enable_soil_weather()
		g.enable_canopy_weather()
		g.enable_sediments()
		g.advance_weather(0.1)
		a.refresh_field()
		var dry: Dictionary=g.export_state()
		var dry_flow: PackedVector2Array=g.flow.duplicate()
		var cell: int=g.solid.find(0)
		var cam:=Camera3D.new()
		root.add_child(cam)
		cam.position=focus+Vector3(12,18,20)
		cam.look_at(focus)
		cam.projection=Camera3D.PROJECTION_ORTHOGONAL
		cam.size=24.0
		cam.current=true
		var env:=Environment.new()
		env.background_mode=Environment.BG_COLOR
		env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_energy=0.8
		cam.environment=env
		root.use_taa=false
		a.profile_water=true
		a.profile_refresh_phases=true
		var graphics:=DisplayServer.get_name()!="headless"
		g.profile_step_phases=true
		var other: int=g.solid.find(0,cell+1)
		for phase in ["clean_dense","empty","manual","automatic","overlap","storm","recession"]:
			if phase!="recession":
				check(g.restore_state(dry),"dry restore "+label+" "+phase)
				g.flow=dry_flow.duplicate()
				g.drains.clear()
				g.distributed_drains.clear()
				if phase in ["manual","overlap"]: g.set_drain(cell,0.008)
				if phase in ["automatic","overlap"]:
					g.distributed_drains[cell]=0.004
					if other>=0: g.distributed_drains[other]=0.002
				if phase!="storm":
					for i in g.water.size():
						if g.solid[i]!=0: continue
						g.inject(i,0.025+0.01*(i%7))
						if i%3==0 and phase!="clean_dense": g.add_sediment(i,0.004)
			g.set_rainfall(500.0 if phase=="storm" else 0.0)
			# Synthetic outlets may lie outside the saved-state paving rules.
			# Restore a valid physical checkpoint, then reapply the same outlets.
			var automatic: Dictionary=g.distributed_drains.duplicate()
			g.distributed_drains.clear()
			var initial: Dictionary=g.export_state()
			g.distributed_drains=automatic.duplicate()
			var initial_flow: PackedVector2Array=g.flow.duplicate()
			var cycles: Array=[[],[]]
			var packs: Array=[[],[]]
			var uploads: Array=[0,0]
			var empty_steps: Array=[0,0]
			var special_steps: Array=[0,0]
			var reference: Array=[]
			var exact:=true
			var balanced:=true
			var cold: Array=[]
			var cell_times: Array=[[],[]]
			var gpu_exact:=true
			var face_times: Array=[[],[]]
			for mode in [0,1,1,0]:
				check(g.restore_state(initial),"restore "+label+" "+phase)
				g.distributed_drains=automatic.duplicate()
				g.flow=initial_flow.duplicate()
				g.fast_specialized_faces=mode==1
				a.refresh_field()
				var sent: int=a.soil_uploads
				var empty_before: int=g.empty_mobile_steps
				var special_before: int=g.specialized_face_steps
				for j in 16:
					var start:=Time.get_ticks_usec()
					g.advance_weather(0.1)
					a.refresh_field()
					cycles[mode].append(float(Time.get_ticks_usec()-start)/1000.0)
					packs[mode].append(a.refresh_pack_us/1000.0)
					face_times[mode].append(g.phase_faces_us/1000.0)
					cell_times[mode].append(g.phase_cells_us/1000.0)
					if j==0: cold.append([mode,cycles[mode][-1],face_times[mode][-1]])
					var current:=snapshot(a)+[g.export_state(),g.flow.to_byte_array(),g.suspended.to_byte_array(),g.settled.to_byte_array(),g.foam_mass.to_byte_array(),g.sediment_delta.to_byte_array(),g.foam_delta.to_byte_array()]
					if reference.size()<=j: reference.append(current)
					else: exact=exact and current==reference[j]
					balanced=balanced and absf(g.diagnostics().error_m3)<0.000001 and absf(g.sediment_budget().error_kg)<0.00000001
					if graphics:
						await RenderingServer.frame_post_draw
						if j==0 or j==15:
							gpu_exact=gpu_exact and a.texture.get_image().get_data()==current[0] and a.flow_texture.get_image().get_data()==current[1] and a.tracer_texture.get_image().get_data()==current[2] and a.soil_texture.get_image().get_data()==current[3]
				uploads[mode]+=a.soil_uploads-sent
				empty_steps[mode]+=g.empty_mobile_steps-empty_before
				special_steps[mode]+=g.specialized_face_steps-special_before
			check(exact and gpu_exact,"paired fields/state and GPU exact "+label+" "+phase)
			check(uploads[0]==uploads[1],"soil publications preserved "+label+" "+phase)
			if phase in ["storm","recession"]: check(empty_steps==[32,32],"empty mobile guard exercised "+label+" "+phase)
			check(special_steps==[0,30 if dims.x>1 and phase not in ["storm","recession"] else 0],"specialized path eligibility "+label+" "+phase)
			check(balanced,"water and sediment conserved "+label+" "+phase)
			print("BENCH ",label," ",phase," cycle=",median(cycles[0]),"/",median(cycles[1])," pack=",median(packs[0]),"/",median(packs[1])," soil uploads=",uploads," faces=",median(face_times[0]),"/",median(face_times[1])," cold=",cold," cells=",median(cell_times[0]),"/",median(cell_times[1])," empty_steps=",empty_steps," specialized=",special_steps)
		stream.disable_local_flood()
		stream.free()
		cam.free()
	print("V158 SPECIALIZED FACES RESIDENT RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
