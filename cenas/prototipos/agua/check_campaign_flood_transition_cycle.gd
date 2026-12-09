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
func median(a: Array) -> float:
	a.sort()
	var mid:=a.size()/2
	return (float(a[mid-1])+float(a[mid]))*0.5 if a.size()%2==0 else float(a[mid])
func snapshot(a: Node3D, g: RefCounted, geometry: bool) -> Array:
	var out: Array=[g.export_state(),g.flow.to_byte_array(),a.field.get_data(),a.flow_image.get_data(),a.tracer_image.get_data(),a.soil_image.get_data(),a.rain_detail_region,a.rain_instance_count(),a.residual_drip_instance_count()]
	for key in a.chunks:
		var holder: Node3D=a.chunks[key]
		var water: MeshInstance3D=holder.get_node("FloodSurface")
		out.append(water.custom_aabb)
		if geometry:
			out.append(water.mesh.surface_get_arrays(0))
			var rain: MultiMeshInstance3D=holder.get_node_or_null("RainVisual")
			if rain!=null:
				out.append([rain.visible,rain.multimesh.instance_count,rain.multimesh.mesh.surface_get_arrays(0),rain.multimesh.buffer if DisplayServer.get_name()!="headless" else PackedFloat32Array(),rain.custom_aabb if DisplayServer.get_name()!="headless" else AABB()])
	return out
func reset_rain(a: Node3D,g: RefCounted,initial: Dictionary,flow: PackedVector2Array,bounds: Array,cold: bool) -> bool:
	if not g.restore_state(initial): return false
	g.flow=flow.duplicate()
	g.set_rainfall(0.0)
	a.refresh_field()
	var k:=0
	for holder in a.chunks.values():
		var water: MeshInstance3D=holder.get_node("FloodSurface")
		water.custom_aabb=bounds[k]
		k+=1
		if cold:
			var rain: Node=holder.get_node_or_null("RainVisual")
			if rain!=null: rain.free()
			water.set_meta("detail_cache",{})
	if cold:
		a.rain_cells.clear()
		a.shared_rain_quad=null
	return not a.rain_detail_active and a.rain_instance_count()==0
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	var args:=OS.get_cmdline_user_args()
	for fixture in [[Vector2(-1432,-948),Vector2i(96,48),"urban"],[Vector2(-2891,-1990),Vector2i(128,128),"forest"]]:
		if not args.is_empty() and args[0]!=fixture[2]: continue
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
		for i in g.water.size():
			if g.solid[i]!=0: continue
			g.inject(i,0.025+0.01*(i%7))
			if i%3==0:
				g.add_sediment(i,0.004)
				g.foam_mass[i]=g.water[i]*0.15
		g.advance_weather(0.1)
		a.refresh_field()
		var initial: Dictionary=g.export_state()
		var flow: PackedVector2Array=g.flow.duplicate()
		var bounds: Array=[]
		for holder in a.chunks.values(): bounds.append(holder.get_node("FloodSurface").custom_aabb)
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
		g.profile_step_phases=true
		var times: Dictionary={}
		var peaks: Dictionary={}
		var exact:=true
		var balanced:=true
		var pairs:=0
		for trial in 12:
			var reference: Array=[]
			for mode in ([0,1] if trial%2==0 else [1,0]):
				a.fast_detail_selection=mode==1
				a.fast_dense_detail_points=mode==1
				a.fast_cold_rain=mode==1
				a.fast_direct_rain_pack=mode==1
				a.share_rain_quad=mode==1
				check(reset_rain(a,g,initial,flow,bounds,true),"cold reset "+label)
				var before_builds: int=a.rain_builds
				var before_detail: int=a.detail_builds
				for step in 7:
					var phase: String="cold" if step==0 else ("warm" if step==1 else ("stop" if step==6 else "steady"))
					if step==1:
						check(reset_rain(a,g,initial,flow,bounds,false),"warm reset "+label)
						before_builds=a.rain_builds
						before_detail=a.detail_builds
					g.set_rainfall(0.0 if phase=="stop" else 500.0)
					var start:=Time.get_ticks_usec()
					g.advance_weather(0.1)
					var solver_us:=Time.get_ticks_usec()-start
					a.refresh_field()
					var cycle:=float(Time.get_ticks_usec()-start)/1000.0
					var values: Array=[cycle,solver_us/1000.0,a.field_us/1000.0,a.refresh_pack_us/1000.0,a.refresh_rain_sync_us/1000.0,a.refresh_rain_detail_us/1000.0,a.refresh_canopy_us/1000.0,g.phase_faces_us/1000.0,g.phase_cells_us/1000.0]
					var tag:=phase+"_"+str(mode)
					if not times.has(tag): times[tag]=[[],[],[],[],[],[],[],[],[]]
					for k in values.size(): times[tag][k].append(values[k])
					if not peaks.has(tag) or cycle>peaks[tag][0]: peaks[tag]=values
					if step==0: check(a.rain_builds-before_builds==a.chunks.size() and a.detail_builds>before_detail and a.rain_detail_active,"cold resources built "+label)
					if step==1: check(a.rain_builds==before_builds and a.detail_builds==before_detail and a.rain_detail_active,"warm resources reused "+label)
					var snap:=snapshot(a,g,step==0 or step==1 or step==6)
					if reference.size()<=step: reference.append(snap)
					else:
						exact=exact and reference[step]==snap
						pairs+=1
					balanced=balanced and absf(g.diagnostics().error_m3)<0.000001 and absf(g.sediment_budget().error_kg)<0.00000001
					if DisplayServer.get_name()!="headless": await RenderingServer.frame_post_draw
				check(a.rain_instance_count()==0 and not a.rain_detail_active,"stop clears visual rain "+label)
		for phase in ["cold","warm","steady","stop"]:
			for mode in 2:
				var tag: String=phase+"_"+str(mode)
				var data: Array=times[tag]
				var stats: Array=[]
				for series in data: stats.append(median(series))
				var samples: Array=data[0]
				var over:=0
				for value in samples:
					if value>100.0: over+=1
				print("CYCLE ",label," ",phase," mode=",mode," n=",samples.size()," median cycle/solver/refresh/pack/sync/detail/canopy/faces/cells=",stats," p95=",samples[ceili(samples.size()*0.95)-1]," max=",samples[-1]," over100=",over," peak=",peaks[tag])
		check(exact and pairs==84,"paired state/fields/geometry exact "+label+" pairs="+str(pairs))
		check(balanced,"all balances conserved "+label)
		if DisplayServer.get_name()!="headless":
			check(a.texture.get_image().get_data()==a.field.get_data() and a.flow_texture.get_image().get_data()==a.flow_image.get_data() and a.tracer_texture.get_image().get_data()==a.tracer_image.get_data() and a.soil_texture.get_image().get_data()==a.soil_image.get_data(),"GPU fields exact "+label)
		stream.disable_local_flood()
		stream.free()
		cam.free()
	print("V131 TRANSITION CYCLE RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
