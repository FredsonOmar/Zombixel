extends SceneTree
# V164 reload phase breakdown, all current solver paths active. Streaming test double omits
# landmarks and shrubs; terrain, water, chunk residency and GPU fields are real.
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
	var mid:=samples.size()/2
	return (float(samples[mid-1])+float(samples[mid]))*0.5 if samples.size()%2==0 else float(samples[mid])
func summarize(data: Array) -> Array:
	var values: Array=[]
	for i in data[0].size():
		var series: Array=[]
		for sample in data: series.append(sample[i])
		values.append(median(series))
	return values
func record(data: Dictionary,tag: String,row: Array) -> void:
	if not data.has(tag): data[tag]=[]
	data[tag].append(row)
func snapshot(a,g) -> Array:
	var bounds: Array=[]
	var keys: Array=a.chunks.keys()
	keys.sort()
	for key in keys: bounds.append(a.chunks[key].get_node("FloodSurface").custom_aabb)
	return [g.export_state(),g.flow.to_byte_array(),g.delta.to_byte_array(),g.face_power.to_byte_array(),g.sediment_delta.to_byte_array(),g.foam_delta.to_byte_array(),a.field.get_data(),a.flow_image.get_data(),a.tracer_image.get_data(),a.soil_image.get_data(),keys,bounds,a.rain_instance_count(),a.residual_drip_instance_count()]
func gpu_equal(a) -> bool:
	return a.texture.get_image().get_data()==a.field.get_data() and a.flow_texture.get_image().get_data()==a.flow_image.get_data() and a.tracer_texture.get_image().get_data()==a.tracer_image.get_data() and a.soil_texture.get_image().get_data()==a.soil_image.get_data()
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	var args:=OS.get_cmdline_user_args()
	for fixture in [[Vector2(-1432,-948),Vector2i(96,48)],[Vector2(-2891,-1990),Vector2i(128,128)]]:
		var dims: Vector2i=fixture[1]
		var label:=str(dims)
		if not args.is_empty() and args[0]!=label: continue
		var at: Vector2=fixture[0]
		var center:=at+Vector2(dims)*0.25
		var key: Vector2i=layout.chunk_key(center)
		var boundary: float=(floorf(at.x/layout.CHUNK)+1.0)*layout.CHUNK
		var left:=Vector3(boundary-0.5,layout.height_at(Vector2(boundary-0.5,center.y)),center.y)
		var right:=Vector3(boundary+0.5,layout.height_at(Vector2(boundary+0.5,center.y)),center.y)
		var far:=left+Vector3(512,0,0)
		check(layout.chunk_key(Vector2(left.x,left.z))!=layout.chunk_key(Vector2(right.x,right.z)),"actual adjacent chunk keys "+label)
		print("GEOMETRY ",label," crossing_inside=",boundary>at.x and boundary<at.x+dims.x*0.5," boundary=",boundary)
		var stats: Dictionary={}
		var sync_stats: Dictionary={}
		var reference: Array=[]
		var exact:=true
		var balances:=true
		var gpu:=true
		var pairs:=0
		for mode in [1,1,1,1]:
			var stream:=TestStream.new()
			stream.layout=layout
			root.add_child(stream)
			stream.refresh(left)
			check(stream.enable_local_flood(at,dims),"native terrain resident "+label)
			var g=stream.flood_grid
			var a=stream.flood_renderer
			a.set_process(false)
			g.contact_enabled=true
			g.enable_soil_weather()
			g.enable_canopy_weather()
			g.enable_sediments()
			g.fast_specialized_faces=mode==1
			g.fast_clear_faces=mode==1
			g.fast_specialized_cells=mode==1
			g.profile_step_phases=true
			a.profile_water=true
			a.profile_refresh_phases=true
			a.profile_sync=true
			var camera:=Camera3D.new()
			root.add_child(camera)
			camera.position=left+Vector3(12,18,20)
			camera.look_at(left)
			camera.projection=Camera3D.PROJECTION_ORTHOGONAL
			camera.size=24.0
			camera.current=true
			var env:=Environment.new()
			env.background_mode=Environment.BG_COLOR
			env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
			env.ambient_light_energy=0.8
			camera.environment=env
			root.use_taa=false
			var graphics:=DisplayServer.get_name()!="headless"
			var resident: int=a.chunks.size()
			check(resident>0,"local flood intersects residency "+label)
			var base_builds: int=a.base_builds
			var known: Dictionary={}
			for k in a.chunks: known[k]=a.chunks[k].get_node("FloodSurface").get_meta("base_mesh")
			var block_exact:=true
			for step in 16:
				var phase: String="rain" if step<4 else ("dense" if step<12 else "recession")
				if step==4:
					for i in g.water.size():
						if g.solid[i]!=0: continue
						g.inject(i,0.025+0.01*(i%7))
						if i%3==0: g.add_sediment(i,0.004)
				g.set_rainfall(0.0 if step>=12 else 500.0)
				if step in [2,6,10,14]:
					var target:=right if step in [2,10] else left
					camera.position=target+Vector3(12,18,20)
					camera.look_at(target)
					var state: Dictionary=g.export_state()
					var calls: int=a.sync_calls
					var start:=Time.get_ticks_usec()
					stream.refresh(target)
					var elapsed:=Time.get_ticks_usec()-start
					record(sync_stats,"cross_"+str(mode),[elapsed/1000.0,a.sync_total_us/1000.0,a.sync_resident_us/1000.0,a.sync_contact_us/1000.0,a.sync_overlay_us/1000.0,a.sync_field_us/1000.0,a.refresh_pack_us/1000.0,a.packed_upload_us/1000.0,a.refresh_rain_sync_us/1000.0,a.refresh_rain_detail_us/1000.0,a.refresh_canopy_us/1000.0,a.refresh_tail_us/1000.0])
					var wanted: Array=[]
					for k in g.chunk_cells:
						if stream.chunks.has(k): wanted.append(k)
					var actual: Array=a.chunks.keys()
					actual.sort()
					wanted.sort()
					var same_state: bool=g.export_state()==state
					block_exact=block_exact and a.sync_calls==calls+1 and same_state and actual==wanted
					for k in actual:
						var base: ArrayMesh=a.chunks[k].get_node("FloodSurface").get_meta("base_mesh")
						if known.has(k): block_exact=block_exact and known[k]==base
						else: known[k]=base
					print("CROSS_DETAIL ",label," mode=",mode," step=",step," resident=",actual.size()," expected=",wanted.size()," sync=",a.sync_calls-calls," state=",same_state," builds=",a.base_builds-base_builds)
				var start:=Time.get_ticks_usec()
				g.advance_weather(0.1)
				var solver:=Time.get_ticks_usec()-start
				a.refresh_field()
				record(stats,phase+"_"+str(mode),[(Time.get_ticks_usec()-start)/1000.0,solver/1000.0,g.phase_rain_us/1000.0,g.phase_faces_us/1000.0,g.phase_cells_us/1000.0,a.field_us/1000.0,a.refresh_pack_us/1000.0,a.packed_upload_us/1000.0,a.refresh_rain_sync_us/1000.0,a.refresh_rain_detail_us/1000.0,a.refresh_canopy_us/1000.0,a.packed_upload_bytes])
				var current:=snapshot(a,g)
				if reference.size()<=step: reference.append(current)
				else:
					exact=exact and reference[step]==current
					pairs+=1
				balances=balances and absf(g.diagnostics().error_m3)<0.000001 and absf(g.sediment_budget().error_kg)<0.00000001
				if graphics:
					await RenderingServer.frame_post_draw
					if step in [0,2,4,6,10,15]: gpu=gpu and gpu_equal(a)
			check(block_exact and a.base_builds==known.size(),"adjacent crossings preserve state and reuse known water meshes "+label+" "+str(mode))
			var state: Dictionary=g.export_state()
			var before_reload: int=a.base_builds
			var cached: Dictionary={}
			for target in [far,left]:
				camera.position=target+Vector3(12,18,20)
				camera.look_at(target)
				var start:=Time.get_ticks_usec()
				stream.refresh(target)
				var elapsed:=Time.get_ticks_usec()-start
				var tag: String="unload" if target==far else "reload"
				print("RELOAD_PHASE ",label," ",tag," canopy_entries=",a.canopy_wetness.entries.size()," material_writes=",a.canopy_wetness.override_writes," drip_builds=",a.drip_field_builds," drip_instances=",a.residual_drip_instance_count()," detail_builds=",a.detail_builds," rain_builds=",a.rain_builds," rain_reuses=",a.rain_reuses)
				record(sync_stats,tag+"_"+str(mode),[elapsed/1000.0,a.sync_total_us/1000.0,a.sync_resident_us/1000.0,a.sync_contact_us/1000.0,a.sync_overlay_us/1000.0,a.sync_field_us/1000.0,a.refresh_pack_us/1000.0,a.packed_upload_us/1000.0,a.refresh_rain_sync_us/1000.0,a.refresh_rain_detail_us/1000.0,a.refresh_canopy_us/1000.0,a.refresh_tail_us/1000.0])
				check(g.export_state()==state and a.chunks.size()==(0 if target==far else resident),"far residency "+label+" "+tag)
				if target==far:
					for k in a.dormant: cached[k]=a.dormant[k].base
				if graphics:
					await RenderingServer.frame_post_draw
					gpu=gpu and gpu_equal(a)
			var expected_builds:=0
			var reuse_exact:=true
			for k in a.chunks:
				var base: ArrayMesh=a.chunks[k].get_node("FloodSurface").get_meta("base_mesh")
				if cached.has(k): reuse_exact=reuse_exact and cached[k]==base
				else: expected_builds+=1
			print("CACHE ",label," mode=",mode," cached=",cached.size()," expected rebuilds=",expected_builds," actual=",a.base_builds-before_reload)
			check(reuse_exact and a.base_builds-before_reload==expected_builds,"dormant cache policy respected "+label)
			stream.disable_local_flood()
			stream.free()
			camera.free()
			if graphics: await RenderingServer.frame_post_draw
		for tag in stats:
			var data: Array=stats[tag]
			var cycles: Array=[]
			for sample in data: cycles.append(sample[0])
			cycles.sort()
			print("PROFILE ",label," ",tag," n=",data.size()," cycle/solver/rain/faces/cells/refresh/pack/upload/rain_sync/detail/canopy/bytes=",summarize(data)," max=",cycles[-1])
		for tag in sync_stats:
			print("SYNC ",label," ",tag," n=",sync_stats[tag].size()," stream/adapter/resident/contact/overlay/field/pack/upload/rain_sync/detail/canopy/tail=",summarize(sync_stats[tag]))
		check(exact and pairs==48,"paired states and fields exact "+label)
		check(balances,"hydraulic and sediment budgets "+label)
		check(gpu,"GPU field readback "+label)
	print("V164 RELOAD PHASE RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
