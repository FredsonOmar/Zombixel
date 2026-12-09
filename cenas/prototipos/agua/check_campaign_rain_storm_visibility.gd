extends SceneTree
const WORLD:=preload("res://codigo/mundo/world_layout.gd")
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
func capture(mat: ShaderMaterial,rate: float,enabled: bool,diagnostic: int=0) -> Image:
	mat.set_shader_parameter("rain_mm_h",rate)
	mat.set_shader_parameter("storm_visibility",enabled)
	mat.set_shader_parameter("diagnostic",diagnostic)
	for i in 5: await RenderingServer.frame_post_draw
	return root.get_texture().get_image()
func measure(img: Image,base: Image) -> Vector2:
	var sum:=0.0
	var count:=0
	for y in range(0,img.get_height(),2):
		for x in range(0,img.get_width(),2):
			var p:=img.get_pixel(x,y)
			var q:=base.get_pixel(x,y)
			var delta:=maxf(absf(p.r-q.r),maxf(absf(p.g-q.g),absf(p.b-q.b)))
			sum+=delta
			if delta>0.015: count+=1
	return Vector2(sum,count)
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	var stream:=TestStream.new()
	stream.layout=layout
	root.add_child(stream)
	var at:=Vector2(-1432,-948)
	var center:=at+Vector2(24,12)
	var focus:=Vector3(center.x,layout.height_at(center),center.y)
	stream.refresh(focus)
	check(stream.enable_local_flood(at,Vector2i(96,48)),"real terrain and flood window")
	var grid=stream.flood_grid
	var adapter=stream.flood_renderer
	adapter.set_process(false)
	check(stream.configure_local_flood_weather(500.0),"extreme rain configured")
	grid.enable_soil_weather()
	grid.enable_sediments()
	for z in range(12,36):
		for x in range(30,66):
			var i:=z*96+x
			if grid.solid[i]==0:
				var p:=Vector2((x-47.5)/18.0,(z-23.5)/12.0)
				var r:=p.length()
				if r<1.0: grid.inject(i,0.17*grid.AREA*smoothstep(1.0,0.72,r))
	for i in 8: stream.advance_local_flood_weather(0.1)
	adapter.refresh_field()
	var state: Dictionary=grid.export_state()
	var rain: ShaderMaterial=adapter.rain_material
	var count: int=adapter.rain_instance_count()
	check(count>0 and count<=2656,"bounded rain instances")
	check(rain.shader.code.contains("uniform bool storm_visibility"),"V109 storm shader active")
	check(absf(grid.diagnostics().error_m3)<0.000001,"water balance conserved")
	if DisplayServer.get_name()!="headless":
		var cam:=Camera3D.new()
		root.add_child(cam)
		cam.position=focus+Vector3(12,18,20)
		cam.look_at(focus)
		cam.projection=Camera3D.PROJECTION_ORTHOGONAL
		cam.size=19.0
		cam.current=true
		var env:=Environment.new()
		env.background_mode=Environment.BG_COLOR
		env.background_color=Color(0.28,0.34,0.4)
		env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color=Color(0.7,0.78,0.86)
		env.ambient_light_energy=0.75
		cam.environment=env
		var sun:=DirectionalLight3D.new()
		root.add_child(sun)
		sun.rotation_degrees=Vector3(-55,-120,0)
		root.use_taa=false
		adapter.water_mat.set_shader_parameter("clock",3.0)
		rain.set_shader_parameter("clock",3.0)
		rain.set_shader_parameter("wind_m_s",Vector2(4,-2))
		var args:=OS.get_cmdline_user_args()
		var dry:=await capture(rain,0.0,true)
		var normal:=await capture(rain,180.0,false)
		var normal_new:=await capture(rain,180.0,true)
		check(normal.get_data()==normal_new.get_data(),"180 mm/h unchanged byte for byte")
		normal_new=null
		var legacy:=await capture(rain,500.0,false)
		check(normal.get_data()==legacy.get_data(),"legacy saturates above 180 mm/h")
		normal=null
		var extreme:=await capture(rain,500.0,true)
		var medium:=await capture(rain,340.0,true)
		var a:=measure(legacy,dry)
		var b:=measure(extreme,dry)
		var m:=measure(medium,dry)
		print("VISIBILITY legacy=",a," medium=",m," extreme=",b)
		check(a.x>1.0 and m.x>a.x and b.x>m.x and b.x>a.x*1.15,"gradual visual response above legacy saturation")
		check(b.y>a.y,"more visibly changed samples during extreme rain")
		if not args.is_empty():
			check(legacy.save_png(args[0].path_join("v109_legacy.png"))==OK and extreme.save_png(args[0].path_join("v109_extreme.png"))==OK and medium.save_png(args[0].path_join("v109_medium.png"))==OK,"comparison captures saved")
		legacy=null
		extreme=null
		medium=null
		var old_mask:=await capture(rain,500.0,false,4)
		var new_mask:=await capture(rain,500.0,true,4)
		check(old_mask.get_data()==new_mask.get_data(),"falling streak geometry and phase unchanged")
		old_mask=null
		new_mask=null
		var no_rain:=await capture(rain,0.0,false)
		var dry_new:=await capture(rain,0.0,true)
		print("DRY initial/final delta=",measure(no_rain,dry)," toggle delta=",measure(no_rain,dry_new))
		check(no_rain.get_data()==dry_new.get_data(),"dry rendering unchanged by toggle")
		dry_new=null
		no_rain=null
		dry=null
		rain.set_shader_parameter("rain_mm_h",500.0)
		rain.set_shader_parameter("storm_visibility",true)
	check(adapter.rain_instance_count()==count,"same instance budget")
	check(grid.export_state()==state,"render leaves hydraulic state exact")
	stream.configure_local_flood_weather(0.0)
	stream.advance_local_flood_weather(0.1)
	check(adapter.rain_instance_count()==0,"rain nodes removed when storm ends")
	stream.free()
	print("V109 STORM RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
