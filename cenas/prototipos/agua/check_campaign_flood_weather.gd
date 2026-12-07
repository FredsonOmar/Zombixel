extends SceneTree
const WORLD := preload("res://codigo/mundo/world_layout.gd")
const GRID := preload("res://cenas/prototipos/agua/campaign_flood_grid.gd")
class TestStream extends "res://codigo/sistema/streamed_environment.gd":
	func _prefetch_landmarks(_centers: Dictionary) -> void:
		pass
	func _landmarks(_chunk: Node3D, _key: Vector2i) -> void:
		pass
	func _vegetation(_chunk: Node3D, _rect: Rect2, _key: Vector2i) -> void:
		pass

var checks := 0
var failures := 0
func _initialize() -> void:
	call_deferred("run")
func check(ok: bool, label: String) -> void:
	checks+=1
	if not ok:
		failures+=1
	print("PASS " if ok else "FAIL ",label)
func run() -> void:
	var args := OS.get_cmdline_user_args()
	var layout = WORLD.new()
	layout.generate(812)
	var at := Vector2(-1432,-948)
	var dimensions := Vector2i(96,48)
	var grid = GRID.new(layout,at,dimensions)
	var control = GRID.new(layout,at,dimensions)
	grid.natural_weather=false
	control.natural_weather=false
	var exposed := 0
	var sheltered := 0
	var road := 0
	var solid_cell := -1
	var drain := -1
	var lowest := INF
	for i in grid.water.size():
		if grid.solid[i]!=0:
			solid_cell=i
			continue
		if grid.rain_exposed[i]!=0:
			exposed+=1
			if grid.paved[i]!=0:
				road+=1
				if grid.bed[i]<lowest:
					lowest=grid.bed[i]
					drain=i
		else:
			sheltered+=1
	check(exposed>0 and sheltered>0 and road>0 and drain>=0,"campaign masks exposed=%d sheltered=%d paved=%d"%[exposed,sheltered,road])
	check(not grid.set_rainfall(-1) and not grid.set_rainfall(INF) and not grid.set_rainfall(501),"invalid precipitation rejected")
	check(not grid.set_drain(solid_cell,0.01) and not grid.set_drain(-1,0.01) and not grid.set_drain(drain,INF),"invalid drains rejected")
	check(grid.set_rainfall(200) and control.set_rainfall(200),"heavy rain configured")
	check(grid.set_drain(drain,0.005) and control.set_drain(drain,0.005),"drain registered")
	for i in 60:
		grid.advance_weather(1.0/60.0)
	for i in 10:
		control.advance_weather(0.1)
	check(grid.water==control.water and grid.wetness==control.wetness,"fixed steps identical 60 Hz vs 10 Hz")
	check(absf(grid.rain_total-float(exposed)*GRID.AREA*200.0/1000.0/3600.0)<0.00000001,"precipitation matches exposed area and SI units")
	check(grid.advance_weather(2.0)==-1 and grid.advance_weather(NAN)==-1,"oversized and nonfinite delta rejected")
	grid.advance_weather(0.037)
	var saved: Dictionary=grid.export_state()
	var fresh = GRID.new(layout,at,dimensions)
	check(fresh.restore_state(saved) and fresh.export_state()==saved,"weather settings, clock and counters restored")
	var bad: Dictionary=saved.duplicate(true)
	bad.drained_total=1.0
	check(not fresh.restore_state(bad) and fresh.export_state()==saved,"corrupt mass rejected without mutation")
	bad=saved.duplicate(true)
	bad.drains={solid_cell:0.005}
	check(not fresh.restore_state(bad),"solid drain rejected on restore")
	grid.advance_weather(0.063)
	fresh.advance_weather(0.063)
	check(fresh.export_state()==grid.export_state(),"continuation after partial-step restore")
	var legacy = GRID.new(layout,at,dimensions)
	var v1: Dictionary=legacy.export_state()
	v1.version=1
	for key in ["natural_weather","roof_rain","roof_out"]:
		v1.erase(key)
	for key in ["weather_surface","rain_total","drained_total","rain_rate","weather_remainder","drains"]:
		v1.erase(key)
	check(legacy.restore_state(v1),"v1 state remains readable")

	# Use actual streamed terrain, roads and walls. No injected initial puddle.
	var stream := TestStream.new()
	stream.layout=layout
	root.add_child(stream)
	var focus := Vector3(at.x+24.0,0,at.y+12.0)
	stream.refresh(focus)
	check(stream.enable_local_flood(at,dimensions),"stream opt-in")
	check(stream.advance_local_flood_weather(1.0)==0,"weather off by default")
	check(stream.configure_local_flood_weather(200.0),"stream rain enabled")
	var model=stream.flood_grid
	model.natural_weather=false
	var adapter=stream.flood_renderer
	check(model.set_drain(drain,0.005),"stream drain configured")
	var env := Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color(0.36,0.41,0.45)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color(0.72,0.81,0.92)
	env.ambient_light_energy=0.65
	var sky := Sky.new()
	var sky_mat := ProceduralSkyMaterial.new()
	sky.sky_material=sky_mat
	env.sky=sky
	env.set("reflected_light_source",2)
	var world := WorldEnvironment.new()
	world.environment=env
	root.add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-55,-120,0)
	sun.light_energy=1.0
	sun.shadow_enabled=true
	root.add_child(sun)
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.position=focus+Vector3(20,22,25)
	camera.look_at(focus,Vector3.UP)
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.size=36
	camera.far=150
	camera.current=true
	if not args.is_empty():
		await capture(args[0],"v32_before_rain.png")
	for i in 60:
		stream.advance_local_flood_weather(1.0)
	var rain: Dictionary=model.diagnostics()
	check(rain.wet_cells>0 and rain.rain_m3>0 and rain.drained_m3>0 and absf(rain.error_m3)<0.000001 and rain.solid_m3==0.0,"rain forms puddles, drains, conserves mass")
	check(model.weather_surface and model.surface_bed(drain)>=0.012,"hydraulic bed follows raised road top")
	print("RAIN ",rain)
	var road_depth := 0.0
	var soil_depth := 0.0
	var soil_count := 0
	for i in model.water.size():
		if model.rain_exposed[i]==0:
			continue
		if model.paved[i]!=0:
			road_depth+=model.water[i]/GRID.AREA
		else:
			soil_count+=1
			soil_depth+=model.water[i]/GRID.AREA
	check(road_depth/road>soil_depth/soil_count,"paved surfaces retain more water on average")
	if not args.is_empty():
		await capture(args[0],"v32_heavy_rain.png")
	stream.refresh(focus+Vector3(512,0,0))
	check(adapter.chunks.is_empty(),"weather window unloaded")
	stream.configure_local_flood_weather(0.0)
	for i in 60:
		stream.advance_local_flood_weather(1.0)
	var after: Dictionary=model.diagnostics()
	check(after.stored_m3<rain.stored_m3 and after.rain_m3==rain.rain_m3 and after.drained_m3>=rain.drained_m3 and absf(after.error_m3)<0.000001,"dry period recedes offscreen")
	print("AFTER ",after)
	stream.refresh(focus)
	check(adapter.chunks.size()==2,"weather resumes rendering after stream reload")
	if not args.is_empty():
		await capture(args[0],"v32_after_rain.png")
	stream.disable_local_flood()
	check(not stream.flood_weather_enabled and stream.advance_local_flood_weather(1.0)==0,"disable stops weather")
	print("V32 WEATHER RESULT checks=",checks," failures=",failures)
	stream.free()
	quit(0 if failures==0 else 1)

func capture(directory: String, name: String) -> void:
	for i in 5:
		await RenderingServer.frame_post_draw
	check(root.get_texture().get_image().save_png(directory.path_join(name))==OK,"capture "+name)
