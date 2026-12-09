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
		rig.set_time(0.0)
		adapter.sync_sky_reflection(cam)
		for i in 80: await RenderingServer.frame_post_draw
		var start:=cam.position
		var rates: Array[float]=[12.0,500.0]
		for rate in rates:
			var old_sum:=0.0
			var new_sum:=0.0
			var old_pixels:=0.0
			var new_pixels:=0.0
			var wins:=0
			var min_ratio:=100.0
			for i in 8:
				# Fixed simulated timestamps and a translating camera; no hydraulic tick.
				cam.position=start+Vector3(i*0.16,0.0,i*0.08)
				rain.set_shader_parameter("clock",3.0+i*0.09)
				var dry:=await capture(rain,0.0,true)
				var old: Image
				var current: Image
				if i%2==0:
					old=await capture(rain,rate,false)
					current=await capture(rain,rate,true)
				else:
					current=await capture(rain,rate,true)
					old=await capture(rain,rate,false)
				var a:=measure(old,dry)
				var b:=measure(current,dry)
				old_sum+=a.x
				new_sum+=b.x
				old_pixels+=a.y
				new_pixels+=b.y
				if b.x>a.x: wins+=1
				min_ratio=minf(min_ratio,b.x/maxf(a.x,0.001))
				print("FRAME rate=",rate," index=",i," old=",a," new=",b)
			print("TEMPORAL rate=",rate," sum=",old_sum," / ",new_sum," pixels=",old_pixels," / ",new_pixels," wins=",wins," min_ratio=",min_ratio)
			check(old_sum>1.0 and new_sum>old_sum*1.03 and new_sum<old_sum*1.55,"bounded aggregate contrast gain at "+str(rate))
			check(wins>=7 and min_ratio>=0.97,"contrast retained through moving samples at "+str(rate))
			check(new_pixels>=old_pixels,"aggregate visible samples retained at "+str(rate))
		rain.set_shader_parameter("rain_mm_h",500.0)
		rain.set_shader_parameter("low_light_rain",true)
		owner.free()

	check(adapter.rain_instance_count()==count,"same instance budget")
	check(grid.export_state()==state,"render leaves hydraulic state exact")
	stream.configure_local_flood_weather(0.0)
	stream.advance_local_flood_weather(0.1)
	check(adapter.rain_instance_count()==0,"rain nodes removed when storm ends")
	stream.free()
	print("V112 TEMPORAL RAIN RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
