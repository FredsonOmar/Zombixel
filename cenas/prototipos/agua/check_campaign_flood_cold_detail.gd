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
	for fixture in [[Vector2(-1432,-948),Vector2i(96,48)],[Vector2(-2891,-1990),Vector2i(128,128)]]:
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
		a.profile_water=true
		a.profile_refresh_phases=true
		for i in g.water.size():
			if g.solid[i]==0: g.inject(i,0.025+0.01*(i%7))
		g.advance_weather(0.1)
		a.refresh_field()
		var state: Dictionary=g.export_state()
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
		var exact:=true
		var tested:=0
		for r in [Rect2i(0,0,32,32),Rect2i(80,32,32,32),Rect2i(95,20,16,32),Rect2i(dims*2-Vector2i(32,32),Vector2i(32,32)),Rect2i(0,0,dims.x*2,dims.y*2)]:
			var times: Array=[[],[]]
			for j in range(4 if r.size.x>32 else 12):
				for key in a.chunks:
					var water: MeshInstance3D=a.chunks[key].get_node("FloodSurface")
					var base: ArrayMesh=water.get_meta("base_mesh")
					var patch: Rect2=a.patch_rect(key)
					var results: Array=[null,null]
					for mode in ([0,1] if j%2==0 else [1,0]):
						var start:=Time.get_ticks_usec()
						results[mode]=a.CONTACT_MESH.build(base,patch,at,Vector2(dims)*0.5,r,true,mode==1)
						if results[mode]!=base: times[mode].append(float(Time.get_ticks_usec()-start)/1000.0)
					exact=exact and results[0].surface_get_arrays(0)==results[1].surface_get_arrays(0)
					tested+=1
			if not times[0].is_empty(): print("BUILD ",label," region=",r," n=",times[0].size()," old/new=",median(times[0]) if times[0].size()%2==0 else times[0][0],"/",median(times[1]) if times[1].size()%2==0 else times[1][0])
		check(exact,"mesh arrays exact "+label+" pairs="+str(tested))
		g.set_rainfall(12.0)
		a.refresh_field()
		var rain_builds: int=a.rain_builds
		var reference: Array=[]
		var full_times: Array=[[],[]]
		var mesh_times: Array=[[],[]]
		var repeat_exact:=true
		for j in 24:
			g.set_rainfall(0.0)
			a.refresh_field()
			for holder in a.chunks.values(): holder.get_node("FloodSurface").set_meta("detail_cache",{})
			var mode:=j%2 if j%4<2 else 1-j%2
			a.fast_dense_detail_points=mode==1
			var old_builds: int=a.detail_builds
			var old_us: int=a.detail_mesh_us
			g.set_rainfall(500.0)
			a.refresh_field()
			full_times[mode].append(float(a.field_us)/1000.0)
			mesh_times[mode].append(float(a.detail_mesh_us-old_us)/1000.0)
			var now: Array=[]
			for holder in a.chunks.values(): now.append(holder.get_node("FloodSurface").mesh.surface_get_arrays(0))
			if j==0: reference=now
			else: repeat_exact=repeat_exact and now==reference
			check(a.detail_builds>old_builds and a.rain_builds==rain_builds,"cold detail warm rain "+label+" "+str(j))
			if DisplayServer.get_name()!="headless": await RenderingServer.frame_post_draw
		print("COLD ",label," refresh old/new=",median(full_times[0]),"/",median(full_times[1])," mesh old/new=",median(mesh_times[0]),"/",median(mesh_times[1]))
		check(repeat_exact,"all cold transitions identical "+label)
		g.set_rainfall(0.0)
		a.refresh_field()
		check(g.export_state()==state,"hydraulic state unchanged "+label)
		if DisplayServer.get_name()!="headless":
			await RenderingServer.frame_post_draw
			check(a.texture.get_image().get_data()==a.field.get_data(),"GPU field exact "+label)
		stream.disable_local_flood()
		stream.free()
		cam.free()
	print("V128 COLD DETAIL RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
