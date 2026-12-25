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
	for fixture in [[Vector2(-1432,-948),Vector2i(96,48)],[Vector2(-2891,-1990),Vector2i(128,128)]]:
		var at: Vector2=fixture[0]
		var dims: Vector2i=fixture[1]
		var center:=at+Vector2(dims)*0.25
		var focus:=Vector3(center.x,layout.height_at(center),center.y)
		var stream:=TestStream.new()
		stream.layout=layout
		root.add_child(stream)
		stream.refresh(focus)
		var label:=str(dims)
		check(stream.enable_local_flood(at,dims),"native streamed window "+label)
		var grid=stream.flood_grid
		var a=stream.flood_renderer
		a.set_process(false)
		grid.contact_enabled=true
		grid.enable_soil_weather()
		grid.enable_canopy_weather()
		grid.enable_sediments()
		var dry_state: Dictionary=grid.export_state()
		a.refresh_field()
		check(not a.chunks.is_empty(),"resident water "+label)
		var cam:=Camera3D.new()
		root.add_child(cam)
		cam.position=focus+Vector3(12,18,20)
		cam.look_at(focus)
		cam.projection=Camera3D.PROJECTION_ORTHOGONAL
		cam.size=24.0
		cam.current=true
		var env:=Environment.new()
		env.background_mode=Environment.BG_COLOR
		env.background_color=Color(0.28,0.34,0.4)
		env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_energy=0.8
		cam.environment=env
		root.use_taa=false
		a.profile_water=true
		a.profile_refresh_phases=true
		grid.profile_step_phases=true
		var exact:=true
		var balanced:=true
		for phase in ["dry","light","storm","clean_flood","inundated","recession"]:
			if phase=="light": grid.set_rainfall(12.0)
			if phase=="storm": grid.set_rainfall(500.0)
			if phase=="clean_flood":
				for i in grid.water.size():
					if grid.solid[i]==0: grid.inject(i,0.012+0.018*(i%7))
			if phase=="inundated":
				for i in grid.water.size():
					if grid.solid[i]!=0: continue
					if i%3==0:
						grid.add_sediment(i,0.004)
						grid.foam_mass[i]=grid.water[i]*0.15
					if i%113==0: grid.set_drain(i,0.01)
			if phase=="recession": grid.set_rainfall(0.0)
			var initial: Dictionary=grid.export_state()
			var initial_flow: PackedVector2Array=grid.flow.duplicate()
			var snapshots: Array=[]
			var end_states: Array=[]
			var total_fused: Array=[0,0]
			var total_uploads: Array=[0,0]
			var all_times: Array=[[],[]]
			var cycles: Array=[[],[]]
			var cold: Array=[[],[]]
			var peak: Array=[[],[]]
			for mode in [0,1,1,0,1,0,0,1]:
				check(grid.restore_state(initial),"restore phase "+label+" "+phase)
				grid.flow=initial_flow.duplicate()
				grid.fast_empty_entrainment=mode==1
				var first_start:=Time.get_ticks_usec()
				a.refresh_field()
				cold[mode].append(float(Time.get_ticks_usec()-first_start)/1000.0)
				var times: Array=[[],[],[],[],[],[],[],[],[],[]]
				var fused_before: int=a.fused_pack_calls
				var uploads:=0
				var bytes:=0
				for step in 12:
					var begin:=Time.get_ticks_usec()
					grid.advance_weather(0.1)
					var solver_us:=Time.get_ticks_usec()-begin
					a.refresh_field()
					cycles[mode].append(float(Time.get_ticks_usec()-begin)/1000.0)
					var values: Array=[a.field_us,a.refresh_pack_us,a.packed_upload_us,a.refresh_rain_us,a.refresh_canopy_us,a.refresh_tail_us,solver_us,grid.phase_rain_us,grid.phase_faces_us,grid.phase_cells_us]
					if peak[mode].is_empty() or cycles[mode][-1]>peak[mode][0]: peak[mode]=[cycles[mode][-1],solver_us/1000.0,a.field_us/1000.0,grid.phase_rain_us/1000.0,grid.phase_faces_us/1000.0,grid.phase_cells_us/1000.0]
					for j in values.size(): times[j].append(float(values[j])/1000.0)
					uploads+=a.packed_upload_calls
					bytes+=a.packed_upload_bytes
					var current:=snapshot(a)+[grid.export_state(),grid.flow.to_byte_array()]
					if snapshots.size()<=step: snapshots.append(current)
					else: exact=exact and current==snapshots[step]
					balanced=balanced and absf(grid.diagnostics().error_m3)<0.000001 and absf(grid.sediment_budget().error_kg)<0.00000001
					if DisplayServer.get_name()!="headless":
						await RenderingServer.frame_post_draw
				end_states.append(grid.export_state())
				total_fused[mode]+=a.fused_pack_calls-fused_before
				total_uploads[mode]+=uploads
				var stats: Array=[]
				for samples in times: stats.append(median(samples))
				all_times[mode].append(stats)
				print("BLOCK ",label," ",phase," mode=",mode," refresh/pack/upload/rain/canopy/tail/solver/rainreset/faces/cells ms=",stats," calls=",uploads," fused=",a.fused_pack_calls-fused_before," bytes=",bytes)
			for mode in 2:
				var samples: Array=cycles[mode]
				samples.sort()
				var over:=0
				for value in samples:
					if value>100.0: over+=1
				print("CYCLE ",label," ",phase," mode=",mode," n=",samples.size()," median=",median(samples)," p95=",samples[ceili(samples.size()*0.95)-1]," max=",samples[-1]," over100=",over," first_refresh=",cold[mode]," peak_cycle/solver/refresh/rain/faces/cells=",peak[mode])
			print("SUMMARY ",label," ",phase," old/new=",all_times," uploads=",total_uploads," fused=",total_fused)
			check(end_states.count(end_states[0])==end_states.size(),"end states equal "+label+" "+phase)
			check(total_uploads[0]==total_uploads[1] and total_fused[0]==total_fused[1],"same visual paths "+label+" "+phase)
		check(exact,"all resident fields and bounds exact "+label)
		check(balanced,"all resident refreshes preserve balances "+label)
		if DisplayServer.get_name()!="headless":
			check(a.texture.get_image().get_data()==a.field.get_data() and a.flow_texture.get_image().get_data()==a.flow_image.get_data() and a.tracer_texture.get_image().get_data()==a.tracer_image.get_data() and a.soil_texture.get_image().get_data()==a.soil_image.get_data(),"GPU fields exact "+label)
		stream.disable_local_flood()
		stream.free()
		cam.free()
	print("V126 EMPTY ENTRAINMENT PROFILE RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
