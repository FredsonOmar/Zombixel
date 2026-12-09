extends SceneTree
const EXPERIMENT:=preload("res://cenas/prototipos/agua/campaign_rain_particles_v114.gdshader")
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
func switch_shader(mat: ShaderMaterial,target: Shader) -> void:
	if mat.shader==target: return
	var values: Dictionary={}
	for item in mat.shader.get_shader_uniform_list():
		var key: String=item["name"]
		values[key]=mat.get_shader_parameter(key)
	mat.shader=target
	for item in target.get_shader_uniform_list():
		var key: String=item["name"]
		if values.has(key) and values[key]!=null:
			mat.set_shader_parameter(key,values[key])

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
	for z in range(4,44):
		for x in range(4,92):
			var i:=z*96+x
			if grid.solid[i]==0:
				grid.inject(i,0.17*grid.AREA)
	for i in 8: stream.advance_local_flood_weather(0.1)
	adapter.refresh_field()
	var wet:=0
	for i in grid.water.size():
		if grid.solid[i]==0 and grid.water[i]/grid.AREA>0.025: wet+=1
	print("WET cells= ",wet)
	check(wet>100,"dense wet cells present")
	var state: Dictionary=grid.export_state()
	var rain: ShaderMaterial=adapter.rain_material
	var count: int=adapter.rain_instance_count()
	check(count>0 and count<=2656,"bounded rain instances")
	var baseline: Shader=rain.shader
	check(baseline.code.contains("uniform bool low_light_rain") and not baseline.code.contains("fast_crown_fragments"),"V111 runtime unchanged")
	switch_shader(rain,EXPERIMENT)
	check(rain.shader.code.contains("uniform bool fast_crown_fragments"),"V114 experimental shader loaded")
	switch_shader(rain,baseline)
	check(absf(grid.diagnostics().error_m3)<0.000001,"water balance conserved")
	if DisplayServer.get_name()!="headless":
		var cam:=Camera3D.new()
		root.add_child(cam)
		cam.position=focus+Vector3(12,18,20)
		cam.look_at(focus+Vector3.UP*0.2)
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
		var start:=cam.position
		var vp:=root.get_viewport_rid()
		var sizes: Array[float]=[19.0,7.0]
		for zoom in sizes:
			cam.size=zoom
			var delta_total:=0.0
			var max_pixels:=0.0
			var masks_equal:=true
			var hits:=0
			for i in 4:
				cam.position=start+Vector3(i*0.12,0.0,i*0.06)
				rain.set_shader_parameter("clock",3.0+i*0.13)
				switch_shader(rain,baseline)
				var old:=await capture(rain,500.0,true)
				var off:=await capture(rain,0.0,true,2)
				var mask:=await capture(rain,500.0,true,2)
				switch_shader(rain,EXPERIMENT)
				rain.set_shader_parameter("fast_crown_fragments",true)
				var current:=await capture(rain,500.0,true)
				var new_mask:=await capture(rain,500.0,true,2)
				var delta:=measure(old,current)
				delta_total+=delta.x
				max_pixels=maxf(max_pixels,delta.y)
				masks_equal=masks_equal and mask.get_data()==new_mask.get_data()
				for y in range(mask.get_height()):
					for x in range(mask.get_width()):
						var c:=mask.get_pixel(x,y)
						var b:=off.get_pixel(x,y)
						if minf(c.r-c.g,c.b-c.g)>0.2 and minf(c.r-b.r,c.b-b.b)>0.1: hits+=1
			print("IMAGE zoom=",zoom," delta=",delta_total," max_pixels=",max_pixels," crown_mask_hits=",hits)
			check(delta_total<=0.1 and max_pixels==0,"optical render unchanged at zoom "+str(zoom))
			check(masks_equal and hits>0,"nonempty droplet diagnostic unchanged at zoom "+str(zoom))
		Engine.max_fps=0
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		RenderingServer.viewport_set_measure_render_time(vp,true)
		for zoom in sizes:
			cam.size=zoom
			var sums: Array[float]=[0.0,0.0]
			for mode in [0,1,1,0,1,0,0,1]:
				switch_shader(rain,EXPERIMENT if mode==1 else baseline)
				rain.set_shader_parameter("diagnostic",0)
				rain.set_shader_parameter("rain_mm_h",500.0)
				rain.set_shader_parameter("low_light_rain",true)
				if mode==1: rain.set_shader_parameter("fast_crown_fragments",true)
				cam.position=start
				for i in 24: await RenderingServer.frame_post_draw
				var samples: Array[float]=[]
				for i in 90:
					cam.position=start+Vector3(i*0.015,0.0,i*0.0075)
					rain.set_shader_parameter("clock",3.0+float(i)/60.0)
					await RenderingServer.frame_post_draw
					var ms:=RenderingServer.viewport_get_measured_render_time_gpu(vp)
					if is_finite(ms) and ms>0.0: samples.append(ms)
				check(samples.size()>=85,"valid GPU samples zoom "+str(zoom)+" mode "+str(mode))
				samples.sort()
				var median:=samples[samples.size()/2] if not samples.is_empty() else 0.0
				var p95:=samples[mini(samples.size()-1,int(samples.size()*0.95))] if not samples.is_empty() else 0.0
				sums[mode]+=median
				print("GPU zoom=",zoom," mode=",mode," n=",samples.size()," median=",median," p95=",p95)
			print("GPU SUMMARY zoom=",zoom," V111=",sums[0]*0.25," V114=",sums[1]*0.25)
		RenderingServer.viewport_set_measure_render_time(vp,false)
		switch_shader(rain,baseline)
		rain.set_shader_parameter("rain_mm_h",500.0)
		rain.set_shader_parameter("low_light_rain",true)
		owner.free()

	check(adapter.rain_instance_count()==count,"same instance budget")
	check(grid.export_state()==state,"render leaves hydraulic state exact")
	stream.configure_local_flood_weather(0.0)
	stream.advance_local_flood_weather(0.1)
	check(adapter.rain_instance_count()==0,"rain nodes removed when storm ends")
	stream.free()
	print("V114 CROWN GPU RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
