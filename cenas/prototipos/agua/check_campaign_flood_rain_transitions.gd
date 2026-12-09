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
		for phase in ["dry","sparse","dense","recession"]:
			if phase=="sparse":
				for i in range(0,g.water.size(),31):
					if g.solid[i]==0: g.inject(i,0.025)
			if phase=="dense":
				for i in g.water.size():
					if g.solid[i]==0: g.inject(i,0.012+0.018*(i%7))
			if phase=="recession":
				for j in 6: g.advance_weather(0.1)
			var state: Dictionary=g.export_state()
			var timings: Array=[[],[]]
			for k in 40:
				var regions: Array=[Rect2i(),Rect2i()]
				for mode in ([0,1] if k%2==0 else [1,0]):
					a.fast_detail_selection=mode==1
					var start:=Time.get_ticks_usec()
					regions[mode]=a.choose_rain_detail()
					timings[mode].append(float(Time.get_ticks_usec()-start)/1000.0)
				exact=exact and regions[0]==regions[1]
			check(g.export_state()==state,"selection preserves state "+label+" "+phase)
			print("SELECT ",label," ",phase," old/new=",median(timings[0]),"/",median(timings[1]))
		check(exact,"160 paired regions exact "+label)
		var state: Dictionary=g.export_state()
		g.set_rainfall(12.0)
		var before: int=a.rain_builds
		a.refresh_field()
		print("TRANSITION ",label," first light refresh/pack/sync/detail/canopy=", [a.field_us,a.refresh_pack_us,a.refresh_rain_sync_us,a.refresh_rain_detail_us,a.refresh_canopy_us]," rain builds=",a.rain_builds-before)
		check(a.rain_instance_count()>0 and a.rain_builds>before,"first light constructs rain "+label)
		var count: int=a.rain_instance_count()
		g.set_rainfall(500.0)
		a.refresh_field()
		print("TRANSITION ",label," first storm refresh/pack/sync/detail/canopy=", [a.field_us,a.refresh_pack_us,a.refresh_rain_sync_us,a.refresh_rain_detail_us,a.refresh_canopy_us]," detail builds=",a.detail_builds)
		check(a.rain_detail_active and a.detail_builds>0,"first storm builds refinement "+label)
		var region: Rect2i=a.rain_detail_region
		var meshes: Array=[]
		for holder in a.chunks.values(): meshes.append(holder.get_node("FloodSurface").mesh)
		var builds: int=a.detail_builds
		var rain_builds: int=a.rain_builds
		var warm: Array=[[],[]]
		for j in 24:
			g.set_rainfall(0.0)
			a.refresh_field()
			check(a.rain_instance_count()==0 and not a.rain_detail_active,"stop hides rain "+label+" "+str(j))
			var mode:=j%2 if j%4<2 else 1-j%2
			a.fast_detail_selection=mode==1
			g.set_rainfall(500.0)
			a.refresh_field()
			warm[mode].append(float(a.field_us)/1000.0)
			var same:=true
			var index:=0
			for holder in a.chunks.values():
				same=same and holder.get_node("FloodSurface").mesh==meshes[index]
				index+=1
			check(same and a.rain_detail_region==region and a.rain_instance_count()==count and a.detail_builds==builds and a.rain_builds==rain_builds,"warm storm reuses meshes "+label+" "+str(j))
			print("WARM ",label," mode=",mode," refresh/pack/sync/detail/canopy=", [a.field_us,a.refresh_pack_us,a.refresh_rain_sync_us,a.refresh_rain_detail_us,a.refresh_canopy_us])
			if DisplayServer.get_name()!="headless": await RenderingServer.frame_post_draw
		print("WARM MEDIAN ",label," old/new=",median(warm[0]),"/",median(warm[1]))
		g.set_rainfall(0.0)
		a.refresh_field()
		check(g.export_state()==state,"transitions preserve hydraulic state "+label)
		if DisplayServer.get_name()!="headless":
			await RenderingServer.frame_post_draw
			check(a.texture.get_image().get_data()==a.field.get_data(),"GPU field exact "+label)
		stream.disable_local_flood()
		stream.free()
		cam.free()
	print("V127 RAIN TRANSITION RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
