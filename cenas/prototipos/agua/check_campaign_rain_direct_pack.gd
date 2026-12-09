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
	return (float(a[a.size()/2-1])+float(a[a.size()/2]))*0.5
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	for fixture in [[Vector2(-1432,-948),Vector2i(96,48)],[Vector2(-2891,-1990),Vector2i(128,128)],[Vector2(-1424,-944),Vector2i(1,32)]]:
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
		g.enable_soil_weather()
		g.enable_canopy_weather()
		g.enable_sediments()
		for i in g.water.size():
			if g.solid[i]==0: g.inject(i,0.025+0.01*(i%7))
		g.advance_weather(0.1)
		a.refresh_field()
		a.profile_water=true
		a.profile_refresh_phases=true
		var cam:=Camera3D.new()
		root.add_child(cam)
		cam.position=focus+Vector3(12,18,20)
		cam.look_at(focus)
		cam.current=true
		var env:=Environment.new()
		env.background_mode=Environment.BG_COLOR
		env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_energy=0.8
		cam.environment=env
		root.use_taa=false
		var state: Dictionary=g.export_state()
		var selection: Array=[[],[]]
		var exact:=true
		for j in 40:
			var result: Array=[{},{}]
			for mode in ([0,1] if j%2==0 else [1,0]):
				var start:=Time.get_ticks_usec()
				result[mode]=a.RAIN.select_cells(g,mode==1)
				selection[mode].append(float(Time.get_ticks_usec()-start)/1000.0)
			exact=exact and result[0]==result[1] and result[0].keys()==result[1].keys()
		check(exact,"40 ordered selections exact "+label)
		print("SELECT ",label," old/new=",median(selection[0]),"/",median(selection[1])," eaves=",g.roof_weights.size())
		# Isolated build, four modes, same selection and no resident refresh.
		var chosen: Dictionary=a.RAIN.select_cells(g,true)
		var quad: ArrayMesh=a.RAIN.make_quad()
		var isolated: Array=[[],[],[],[]]
		var build_exact:=true
		var keys: Array=a.chunks.keys()
		for j in 12:
			for key in keys:
				var baseline: Array=[]
				for mode in ([0,1,2,3] if j%2==0 else [3,2,1,0]):
					var start:=Time.get_ticks_usec()
					var rain: MultiMeshInstance3D=a.RAIN.build(g,key,a.rain_material,chosen,true,true,(mode&1)!=0,quad if (mode&2)!=0 else null)
					isolated[mode].append(float(Time.get_ticks_usec()-start)/1000.0)
					var actual: Array=[rain.multimesh.instance_count,rain.multimesh.mesh.surface_get_arrays(0),rain.multimesh.buffer if DisplayServer.get_name()!="headless" else PackedFloat32Array(),rain.custom_aabb if DisplayServer.get_name()!="headless" else AABB()]
					if baseline.is_empty(): baseline=actual
					else: build_exact=build_exact and actual==baseline
					if (mode&2)!=0: build_exact=build_exact and rain.multimesh.mesh==quad
					rain.free()
		check(build_exact,"four isolated build modes exact "+label)
		print("ISOLATED ",label," base/direct/shared/both ms=", [median(isolated[0]),median(isolated[1]),median(isolated[2]),median(isolated[3])])
		var times: Array=[[],[]]
		var sync: Array=[[],[]]
		var detail: Array=[[],[]]
		var reference: Array=[]
		var quads: Array=[0,0]
		var graphics:=DisplayServer.get_name()!="headless"
		for j in 24:
			g.set_rainfall(0.0)
			a.refresh_field()
			for holder in a.chunks.values():
				var rain: Node=holder.get_node_or_null("RainVisual")
				if rain!=null: rain.free()
				holder.get_node("FloodSurface").set_meta("detail_cache",{})
			a.rain_cells.clear()
			var mode:=j%2 if j%4<2 else 1-j%2
			a.fast_direct_rain_pack=mode==1
			a.share_rain_quad=mode==1
			var before: int=a.rain_builds
			var quad_before: int=a.rain_quad_builds
			g.set_rainfall(500.0)
			a.refresh_field()
			quads[mode]+=a.rain_quad_builds-quad_before
			times[mode].append(float(a.field_us)/1000.0)
			sync[mode].append(float(a.refresh_rain_sync_us)/1000.0)
			detail[mode].append(float(a.refresh_rain_detail_us)/1000.0)
			var current: Array=[]
			for holder in a.chunks.values():
				var rain: MultiMeshInstance3D=holder.get_node("RainVisual")
				current.append([rain.multimesh.instance_count,rain.multimesh.mesh.surface_get_arrays(0),rain.multimesh.buffer if graphics else PackedFloat32Array(),rain.custom_aabb if graphics else AABB(),holder.get_node("FloodSurface").mesh.surface_get_arrays(0)])
			if j==0: reference=current
			else: exact=exact and current==reference
			check(a.rain_builds-before==a.chunks.size() and a.rain_instance_count()>0 and a.rain_instance_count()<=2656,"cold rain builds bounded "+label+" "+str(j))
			if graphics: await RenderingServer.frame_post_draw
		print("COLD ",label," refresh old/new=",median(times[0]),"/",median(times[1])," rain sync old/new=",median(sync[0]),"/",median(sync[1])," detail old/new=",median(detail[0]),"/",median(detail[1]))
		print("QUADS ",label," old/new=",quads)
		check(quads[0]==12*a.chunks.size() and quads[1]==1,"shared quad allocation bounded "+label)
		check(exact,"cold instances and geometry exact "+label)
		g.set_rainfall(0.0)
		a.refresh_field()
		check(a.rain_instance_count()==0 and g.export_state()==state,"stop and hydraulic state exact "+label)
		stream.disable_local_flood()
		stream.free()
		cam.free()
	print("V130 DIRECT RAIN RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
