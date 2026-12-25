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

var checks:=0
var failures:=0
func _initialize() -> void:
	call_deferred("run")
func check(ok: bool,label: String) -> void:
	checks+=1
	if not ok: failures+=1
	print("PASS " if ok else "FAIL ",label)

func run() -> void:
	var args:=OS.get_cmdline_user_args()
	var layout= WORLD.new()
	layout.generate(812)
	var at:=Vector2(-1424,-944)
	var dims:=Vector2i(32,32)
	var grid=GRID.new(layout,at,dims)
	var legacy=GRID.new(layout,at,dims)
	check(grid.enable_soil_weather(),"soil mode enabled")
	check(grid.distributed_drains.size()>0,"distributed roadside drains="+str(grid.distributed_drains.size()))
	var valid:=true
	for i in grid.distributed_drains:
		valid=valid and grid.paved[i]!=0 and grid.rain_exposed[i]!=0
	check(valid,"drains on exposed pavement")
	check(not grid.set_wind(Vector2(INF,0)) and not grid.set_wind(Vector2(21,0)),"invalid wind rejected")
	check(not grid.start_storm(501,60,Vector2.ZERO),"invalid storm rejected")
	check(grid.start_storm(200,60,Vector2(3,2)),"storm configured")
	var first:=0.0
	var middle:=0.0
	for i in 60:
		grid.advance_weather(1.0)
		if i==0: first=grid.rain_rate
		if i==29: middle=grid.rain_rate
	check(first<middle and middle>0.0 and grid.rain_rate==0.0 and not grid.storm_enabled,"storm ramps up and stops")
	check(grid.distributed_out>0.0,"distributed outlets remove water")
	var budget: Dictionary=grid.diagnostics()
	check(absf(budget.error_m3)<0.000001 and budget.soil_m3>0.0 and budget.soil_m3<=budget.infiltrated_m3,"storm budget with pore storage")
	print("STORM ",budget)
	var copy=GRID.new(layout,at,dims)
	grid.start_storm(110,50,Vector2(-2,1))
	grid.advance_weather(0.37)
	var state: Dictionary=grid.export_state()
	check(copy.restore_state(state) and copy.export_state()==state,"v4 restore complete")
	for i in 60: grid.advance_weather(1.0/60.0)
	for i in 10: copy.advance_weather(0.1)
	check(grid.water==copy.water and grid.soil_water==copy.soil_water and grid.rain_rate==copy.rain_rate,"fixed steps after restore")
	var bad: Dictionary=state.duplicate(true)
	var pores: PackedFloat64Array=bad.soil_water
	pores[0]=100.0
	bad.soil_water=pores
	check(not copy.restore_state(bad),"invalid pore state rejected")
	var old: Dictionary=legacy.export_state()
	old.version=3
	check(copy.restore_state(old) and not copy.soil_weather,"legacy v3 migration")
	# A tiny controlled uniform soil patch; no drains or roof required.
	var small=GRID.new(layout,at,Vector2i(8,8))
	var plain=GRID.new(layout,at,Vector2i(8,8))
	small.enable_soil_weather()
	var soil_count:=0
	for i in small.water.size():
		if small.soil_capacity[i]>0.0:
			soil_count+=1
		if small.solid[i]==0:
			small.inject(i,0.025)
			plain.inject(i,0.025)
	check(soil_count>0,"soil sample cells="+str(soil_count))
	for i in 1800:
		small.advance_weather(1.0)
		plain.advance_weather(1.0)
	var saturated: Dictionary=small.diagnostics()
	var control: Dictionary=plain.diagnostics()
	check(saturated.soil_m3>0 and saturated.saturated_cells>0 and saturated.infiltrated_m3<control.infiltrated_m3,"saturation slows infiltration vs V34")
	check(absf(saturated.error_m3)<0.000001 and saturated.minimum_m3>=-0.000000001,"saturated water conserved")
	print("SATURATED ",saturated," CONTROL ",control)
	var stream:=TestStream.new()
	stream.layout=layout
	root.add_child(stream)
	var focus:=Vector3(at.x+8.0,0,at.y+8.0)
	stream.refresh(focus)
	check(stream.enable_local_flood(at,dims),"stream window enabled")
	check(stream.start_local_storm(200,120,Vector2(4,-2)),"stream storm start")
	var model=stream.flood_grid
	var adapter=stream.flood_renderer
	for i in 60: stream.advance_local_flood_weather(1.0)
	check(adapter.rain_instance_count()>0 and model.soil_weather and model.storm_elapsed>59.9,"stream weather and effects active")
	check(adapter.rain_material.get_shader_parameter("wind_m_s")==Vector2(4,-2),"wind reaches shader")
	if not args.is_empty():
		var env:=Environment.new()
		env.background_mode=Environment.BG_COLOR
		env.background_color=Color(0.35,0.39,0.44)
		env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color=Color(0.72,0.81,0.92)
		env.ambient_light_energy=0.65
		var world:=WorldEnvironment.new()
		world.environment=env
		root.add_child(world)
		var sun:=DirectionalLight3D.new()
		sun.rotation_degrees=Vector3(-55,-120,0)
		sun.light_energy=0.9
		root.add_child(sun)
		var camera:=Camera3D.new()
		root.add_child(camera)
		camera.position=focus+Vector3(20,22,25)
		camera.look_at(focus,Vector3.UP)
		camera.projection=Camera3D.PROJECTION_ORTHOGONAL
		camera.size=14
		camera.current=true
		await capture(args[0],"v35_wind_rain.png")
		check(adapter.soil_texture.get_image()!=null,"soil texture uploaded")
		var img:=Image.create_empty(small.size.x,small.size.y,false,Image.FORMAT_RGB8)
		for i in small.water.size():
			img.set_pixel(i%small.size.x,i/small.size.x,Color(0.18,0.12,0.07).lerp(Color(0.12,0.53,0.9),small.saturation(i)))
		img.resize(640,640,Image.INTERPOLATE_NEAREST)
		check(img.save_png(args[0].path_join("v35_soil_saturation.png"))==OK,"soil saturation diagnostic")
	stream.refresh(focus+Vector3(512,0,0))
	for i in 60: stream.advance_local_flood_weather(1.0)
	check(not model.storm_enabled and model.rain_rate==0 and adapter.chunks.is_empty(),"storm ends while unloaded")
	stream.refresh(focus)
	check(adapter.rain_instance_count()==0 and absf(model.diagnostics().error_m3)<0.000001,"reload retains soil and dry weather")
	stream.free()
	print("V35 RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)

func capture(directory: String,name: String) -> void:
	for i in 5: await RenderingServer.frame_post_draw
	check(root.get_texture().get_image().save_png(directory.path_join(name))==OK,"capture "+name)
