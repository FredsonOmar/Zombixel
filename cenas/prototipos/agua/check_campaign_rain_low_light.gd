extends SceneTree
const RIG:=preload("res://codigo/apresentacao/iluminacao/rig_iluminacao_3d.gd")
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
	mat.set_shader_parameter("low_light_rain",enabled)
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
	check(rain.shader.code.contains("uniform bool low_light_rain"),"V111 low light shader active")
	check(absf(grid.diagnostics().error_m3)<0.000001,"water balance conserved")
	if DisplayServer.get_name()!="headless":
		var cam:=Camera3D.new()
		root.add_child(cam)
		cam.position=focus+Vector3(12,18,20)
		cam.look_at(focus)
		cam.projection=Camera3D.PROJECTION_ORTHOGONAL
		cam.size=19.0
		cam.current=true
		var owner:=Node3D.new()
		root.add_child(owner)
		var rig:=RIG.new()
		rig.setup(owner)
		cam.environment=rig.environment
		# Disable temporal screen-space lighting for repeatable A/B captures.
		rig.environment.ssil_enabled=false
		rig.environment.ssao_enabled=false
		rig.environment.sdfgi_enabled=false
		stream.set_flood_sky_lights(rig.sun,rig.moon)
		root.use_taa=false
		adapter.water_mat.set_shader_parameter("clock",3.0)
		rain.set_shader_parameter("clock",3.0)
		rain.set_shader_parameter("wind_m_s",Vector2(12,-6))
		rig.set_time(720.0)
		adapter.sync_sky_reflection(cam)
		for i in 80: await RenderingServer.frame_post_draw
		var day:=await capture(rain,500.0,false)
		var day_new:=await capture(rain,500.0,true)
		var day_repeat:=await capture(rain,500.0,false)
		var day_delta:=measure(day_new,day)
		var day_noise:=measure(day_repeat,day)
		print("DAY direct=",rain.get_shader_parameter("splash_light_color")," ambient=",rain.get_shader_parameter("splash_ambient")," toggle=",day_delta," repeat=",day_noise)
		check(day_delta.x<=0.1 and day_delta.y==0,"daytime rendering unchanged within quantization")
		day_repeat=null
		day=null
		day_new=null
		rig.set_time(0.0)
		adapter.sync_sky_reflection(cam)
		for i in 80: await RenderingServer.frame_post_draw
		print("NIGHT direct=",rain.get_shader_parameter("splash_light_color")," ambient=",rain.get_shader_parameter("splash_ambient"))
		var dry:=await capture(rain,0.0,true)
		var old:=await capture(rain,500.0,false)
		var current:=await capture(rain,500.0,true)
		var a:=measure(old,dry)
		var b:=measure(current,dry)
		print("WIND NIGHT old/new ",a," / ",b)
		check(a.x>1.0 and b.x>a.x*1.08 and b.x<a.x*1.55,"bounded improvement in windy moonlight")
		check(b.y>=a.y,"windy moonlight visible samples retained")
		var args:=OS.get_cmdline_user_args()
		if not args.is_empty():
			check(old.save_png(args[0].path_join("v111_night_before.png"))==OK and current.save_png(args[0].path_join("v111_night_after.png"))==OK,"night comparison captures")
		old=null
		current=null
		rain.set_shader_parameter("wind_m_s",Vector2.ZERO)
		var calm_old:=await capture(rain,500.0,false)
		var calm_new:=await capture(rain,500.0,true)
		var c:=measure(calm_old,dry)
		var d:=measure(calm_new,dry)
		print("CALM NIGHT old/new ",c," / ",d)
		check(c.x>1.0 and d.x>c.x and b.x/a.x>d.x/c.x,"wind contrast gain exceeds calm gain")
		calm_old=null
		calm_new=null
		rain.set_shader_parameter("wind_m_s",Vector2(12,-6))
		var old_mask:=await capture(rain,500.0,false,4)
		var new_mask:=await capture(rain,500.0,true,4)
		check(old_mask.get_data()==new_mask.get_data(),"streak geometry and shelter unchanged")
		old_mask=null
		new_mask=null
		# Controlled zero incident-light uniforms, with the scene held fixed.
		rain.set_shader_parameter("splash_light_color",Vector3.ZERO)
		rain.set_shader_parameter("splash_ambient",Vector3.ZERO)
		var dark_dry:=await capture(rain,0.0,true)
		var dark_old:=await capture(rain,500.0,false)
		var dark_new:=await capture(rain,500.0,true)
		print("ZERO LIGHT old/new ",measure(dark_old,dark_dry)," / ",measure(dark_new,dark_dry))
		check(measure(dark_old,dark_dry).x>1.0 and dark_new.get_data()==dark_dry.get_data(),"zero incident light has no self-lit rain")
		adapter.sync_sky_reflection(cam)
		var dry_old:=await capture(rain,0.0,false)
		var dry_new:=await capture(rain,0.0,true)
		check(dry_old.get_data()==dry_new.get_data(),"dry rendering unchanged")
		rain.set_shader_parameter("rain_mm_h",500.0)
		rain.set_shader_parameter("low_light_rain",true)
		owner.free()
	check(adapter.rain_instance_count()==count,"same instance budget")
	check(grid.export_state()==state,"render leaves hydraulic state exact")
	stream.configure_local_flood_weather(0.0)
	stream.advance_local_flood_weather(0.1)
	check(adapter.rain_instance_count()==0,"rain nodes removed when storm ends")
	stream.free()
	print("V111 NIGHT RAIN RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
