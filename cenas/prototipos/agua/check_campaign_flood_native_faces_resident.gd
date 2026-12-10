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
		for phase in ["single","clustered","dispersed","wet"]:
			check(g.restore_state(dry),"dry restore "+label+" "+phase)
			g.set_rainfall(0.0)
			g.flow=dry_flow.duplicate()
			if phase=="single": g.inject(cell,0.025)
			else:
				for i in g.water.size():
					if g.solid[i]!=0: continue
					if phase=="clustered" and (i%g.size.x>=4 or i/g.size.x>=4): continue
					if phase=="dispersed" and i%257!=0: continue
					g.inject(i,0.025+0.01*(i%7))
					if i%3==0: g.add_sediment(i,0.004)
			if phase=="wet": g.set_rainfall(500.0)
			var initial: Dictionary=g.export_state()
			var initial_flow: PackedVector2Array=g.flow.duplicate()
			var cycles: Array=[[],[],[]]
			var packs: Array=[[],[],[]]
			var uploads: Array=[0,0,0]
			var skips: Array=[0,0,0]
			var reference: Array=[]
			var exact:=true
			var balanced:=true
			var cold: Array=[]
			var fallback_total:=0
			var rejects: Array=[0,0,0]
			var builds: Array=[0,0,0]
			var proofs: Array=[0,0,0]
			var cell_times: Array=[[],[],[]]
			var gpu_exact:=true
			var face_times: Array=[[],[],[]]
			for mode in [0,1,2,2,1,0]:
				check(g.restore_state(initial),"restore "+label+" "+phase)
				g.flow=initial_flow.duplicate()
				g.fast_sparse_faces=false
				g.fast_block_faces=false
				g.fast_block_preflight=false
				g.fast_ordered_faces=mode!=0
				g.fast_native_face_proof=mode==2
				if mode!=0:
					g.ordered_face_key.clear()
					g.ordered_face_valid=false
				if mode==1:
					g.block_face_key.clear()
					g.block_face_bounds.clear()
				if mode==1:
					g.sparse_face_key.clear()
					g.sparse_face_slots.clear()
				a.refresh_field()
				var before: int=g.ordered_face_steps+g.block_face_steps
				var sent: int=a.soil_uploads
				var fallback_before: int=g.block_face_fallbacks
				var rejects_before: int=g.block_preflight_rejects+g.ordered_face_rejects
				var builds_before: int=g.block_face_builds+g.ordered_face_checks
				var proof_before: int=g.native_face_proof_steps
				for j in 16:
					var start:=Time.get_ticks_usec()
					g.advance_weather(0.1)
					a.refresh_field()
					cycles[mode].append(float(Time.get_ticks_usec()-start)/1000.0)
					packs[mode].append(a.refresh_pack_us/1000.0)
					face_times[mode].append(g.phase_faces_us/1000.0)
					cell_times[mode].append(g.phase_cells_us/1000.0)
					if j==0: cold.append([mode,cycles[mode][-1],face_times[mode][-1]])
					var current:=snapshot(a)+[g.export_state(),g.flow.to_byte_array()]
					if reference.size()<=j: reference.append(current)
					else: exact=exact and current==reference[j]
					balanced=balanced and absf(g.diagnostics().error_m3)<0.000001 and absf(g.sediment_budget().error_kg)<0.00000001
					if graphics:
						await RenderingServer.frame_post_draw
						if j==0 or j==15:
							gpu_exact=gpu_exact and a.texture.get_image().get_data()==current[0] and a.flow_texture.get_image().get_data()==current[1] and a.tracer_texture.get_image().get_data()==current[2] and a.soil_texture.get_image().get_data()==current[3]
				uploads[mode]+=a.soil_uploads-sent
				fallback_total+=g.block_face_fallbacks-fallback_before
				rejects[mode]+=g.block_preflight_rejects+g.ordered_face_rejects-rejects_before
				builds[mode]+=g.block_face_builds+g.ordered_face_checks-builds_before
				proofs[mode]+=g.native_face_proof_steps-proof_before
				skips[mode]+=g.ordered_face_steps+g.block_face_steps-before
			check(exact and gpu_exact,"paired fields/state and GPU exact "+label+" "+phase)
			check(uploads[0]==uploads[1] and uploads[0]==uploads[2],"soil publications preserved "+label+" "+phase)
			if phase=="single" and g.water.size()>=1024: check(skips==[0,32,32] and builds==[0,2,0] and proofs==[0,0,32],"native proof avoids cold validation "+label)
			if phase=="wet": check(skips==[0,0,0],"wet path retained "+label)
			if phase=="dispersed" and g.water.size()>=1024: check(builds==[0,0,0] and rejects[1]>0 and rejects[2]>0,"scattered cold build avoided "+label)
			check(balanced,"water and sediment conserved "+label+" "+phase)
			print("BENCH ",label," ",phase," cycle=",median(cycles[0]),"/",median(cycles[1]),"/",median(cycles[2])," pack=",median(packs[0]),"/",median(packs[1]),"/",median(packs[2])," soil uploads=",uploads," sparse face steps=",skips," faces=",median(face_times[0]),"/",median(face_times[1]),"/",median(face_times[2])," cold=",cold," fallback=",fallback_total," rejects=",rejects," builds=",builds," proofs=",proofs," cells=",median(cell_times[0]),"/",median(cell_times[1]),"/",median(cell_times[2]))
		stream.disable_local_flood()
		stream.free()
		cam.free()
	print("V149 NATIVE FACES RESIDENT RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
