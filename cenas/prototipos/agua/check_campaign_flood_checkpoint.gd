extends SceneTree
const WORLD:=preload("res://codigo/mundo/world_layout.gd")
const CODEC:=preload("res://cenas/prototipos/agua/campaign_flood_checkpoint.gd")
class TestStream extends "res://codigo/sistema/streamed_environment.gd":
	func _prefetch_landmarks(_centers: Dictionary) -> void: pass
	func _landmarks(_chunk: Node3D,_key: Vector2i) -> void: pass
	func _vegetation(_chunk: Node3D,_rect: Rect2,_key: Vector2i) -> void: pass
var checks:=0
var failures:=0
func _initialize() -> void: call_deferred("run")
func check(ok: bool,label: String) -> void:
	checks+=1
	if not ok: failures+=1
	print("PASS " if ok else "FAIL ",label)
func run() -> void:
	var args:=OS.get_cmdline_user_args()
	var layout= WORLD.new()
	layout.generate(812)
	var at:=Vector2(-1424,-944)
	var stream:=TestStream.new()
	stream.layout=layout
	root.add_child(stream)
	var focus:=Vector3(at.x+8,0,at.y+8)
	stream.refresh(focus)
	check(stream.export_flood_checkpoint().is_empty(),"disabled checkpoint absent")
	check(stream.enable_local_flood(at,Vector2i(32,32)),"bounded window")
	check(stream.start_local_storm(180.0,120.0,Vector2(3,-2)),"storm started")
	stream.enable_flood_contacts()
	var grid=stream.flood_grid
	for i in 30: stream.advance_local_flood_weather(1.0)
	stream.advance_local_flood_weather(0.037)
	var saved: Dictionary=grid.export_state()
	var document: Dictionary=JSON.parse_string(JSON.stringify(stream.export_flood_checkpoint(),"",true,true))
	var result:=CODEC.decode(layout,document)
	check(not result.is_empty(),"JSON roundtrip validated")
	if result.is_empty(): quit(1); return
	check(result.grid.export_state()==saved and result.grid.contact_enabled and result.weather,"all hydraulic state and mode restored")
	print("CHECKPOINT bytes=",JSON.stringify(document).length()," storm_elapsed=",grid.storm_elapsed)
	var invalid: Dictionary=document.duplicate(true)
	invalid.payload="invalid"
	check(CODEC.decode(layout,invalid).is_empty(),"malformed payload rejected")
	invalid=document.duplicate(true)
	invalid.weather=false
	check(CODEC.decode(layout,invalid).is_empty(),"active storm cannot restore with clock disabled")
	var corrupted:=saved.duplicate(true)
	corrupted.input=-1.0
	invalid=document.duplicate(true)
	invalid.payload=Marshalls.raw_to_base64(var_to_bytes(corrupted))
	check(CODEC.decode(layout,invalid).is_empty(),"invalid budget rejected")
	corrupted=saved.duplicate(true)
	corrupted.size=Vector2i(32768,32768)
	invalid.payload=Marshalls.raw_to_base64(var_to_bytes(corrupted))
	check(CODEC.decode(layout,invalid).is_empty(),"oversized window rejected before construction")
	var other= WORLD.new()
	other.generate(813)
	check(CODEC.decode(other,document).is_empty(),"different seed rejected")
	check(grid.export_state()==saved,"validation does not mutate live grid")
	var expected=grid
	expected.advance_weather(0.963)
	stream.install_flood_checkpoint(result)
	stream.advance_local_flood_weather(0.963)
	check(stream.flood_grid.export_state()==expected.export_state(),"resumed storm identical after fractional step")
	check(stream.flood_weather_enabled and stream.flood_grid.contact_enabled,"stream modes restored")
	stream.refresh(focus+Vector3(512,0,0))
	var remote:=CODEC.decode(layout,stream.export_flood_checkpoint())
	check(not remote.is_empty() and remote.grid.export_state()==stream.flood_grid.export_state(),"unloaded state saved")
	stream.refresh(focus)
	stream.install_flood_checkpoint(remote)
	check(not stream.flood_renderer.chunks.is_empty(),"restored geometry on resident chunks")
	var model=stream.flood_grid
	var adapter=stream.flood_renderer
	# Controlled wet slope and saturated soil to stress optical detail.
	for z in range(3,13):
		for x in range(3,15):
			var i:=z*32+x
			if model.solid[i]!=0: continue
			model.inject(i,0.025+0.009*(15-x))
			if model.soil_capacity[i]>0:
				var pore: float=maxf(0.0,model.soil_capacity[i]*0.95-model.soil_water[i])
				model.soil_water[i]+=pore
				model.infiltrated+=pore
				model.input_total+=pore
	model.advance_weather(0.1)
	adapter.refresh_field()
	check(absf(model.diagnostics().error_m3)<0.000001,"mass balance after resumed simulation")
	if not args.is_empty():
		var env:=Environment.new()
		env.background_mode=Environment.BG_COLOR
		env.background_color=Color(0.35,0.4,0.45)
		env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color=Color(0.8,0.85,0.9)
		env.ambient_light_energy=0.8
		var world:=WorldEnvironment.new()
		world.environment=env
		root.add_child(world)
		var sun:=DirectionalLight3D.new()
		sun.rotation_degrees=Vector3(-60,-120,0)
		root.add_child(sun)
		var cam:=Camera3D.new()
		root.add_child(cam)
		var target:=Vector3(at.x+4.5,0,at.y+4)
		cam.position=target+Vector3(5,8,6)
		cam.look_at(target,Vector3.UP)
		cam.projection=Camera3D.PROJECTION_ORTHOGONAL
		cam.size=9
		cam.current=true
		adapter.rain_visual_enabled=false
		adapter.refresh_field()
		adapter.set_process(false)
		await capture(args[0],"v39_surface.png")
		adapter.water_mat.set_shader_parameter("optical_debug",5)
		await capture(args[0],"v39_foam_debug.png")
		var foam:=pixels(5)
		adapter.water_mat.set_shader_parameter("optical_debug",6)
		await capture(args[0],"v39_sediment_debug.png")
		var sediment:=pixels(6)
		check(foam>20 and sediment>20,"GPU foam and sediment pixels=%d/%d"%[foam,sediment])
		adapter.water_mat.set_shader_parameter("surface_detail",false)
		for i in 5: await RenderingServer.frame_post_draw
		check(pixels(6)==0,"sediment disabled control")
		adapter.water_mat.set_shader_parameter("optical_debug",5)
		for i in 5: await RenderingServer.frame_post_draw
		check(pixels(5)==0,"foam disabled control")
	stream.install_flood_checkpoint({})
	check(stream.flood_grid==null and stream.export_flood_checkpoint().is_empty(),"legacy checkpoint clears experiment")
	stream.free()
	print("V39 RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func capture(dir: String,name: String) -> void:
	for i in 5: await RenderingServer.frame_post_draw
	check(root.get_texture().get_image().save_png(dir.path_join(name))==OK,"capture "+name)
func pixels(kind: int) -> int:
	var img:=root.get_texture().get_image()
	var n:=0
	for y in img.get_height():
		for x in img.get_width():
			var c:=img.get_pixel(x,y)
			if kind==5 and c.r>0.7 and c.g>0.3 and c.g<0.85 and c.b<0.15: n+=1
			if kind==6 and c.b>0.7 and c.r<0.15 and c.g<0.15: n+=1
	return n
