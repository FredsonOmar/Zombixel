extends SceneTree
const EXPERIMENT:=preload("res://cenas/prototipos/agua/campaign_rain_particles_v113.gdshader")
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
	var baseline: Shader=rain.shader
	check(baseline.code.contains("uniform bool low_light_rain") and not baseline.code.contains("fast_inactive_rain"),"V111 runtime unchanged")
	switch_shader(rain,EXPERIMENT)
	check(rain.shader.code.contains("uniform bool fast_inactive_rain"),"V113 experimental shader loaded")
	switch_shader(rain,baseline)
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
			var equal:=true
			var total:=0.0
			for i in 3:
				cam.position=start+Vector3(i*0.16,0.0,i*0.08)
				rain.set_shader_parameter("clock",3.0+i*0.09)
				switch_shader(rain,baseline)
				var old:=await capture(rain,rate,true)
				switch_shader(rain,EXPERIMENT)
				rain.set_shader_parameter("fast_inactive_rain",true)
				var current:=await capture(rain,rate,true)
				var delta:=measure(old,current)
				total+=delta.x
				equal=equal and delta.y==0
			print("IMAGE rate=",rate," delta=",total)
			check(equal and total<=0.1,"render unchanged at "+str(rate))
		Engine.max_fps=0
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		var vp:=root.get_viewport_rid()
		RenderingServer.viewport_set_measure_render_time(vp,true)
		var nodes: Array[MultiMeshInstance3D]=[]
		for holder in adapter.chunks.values():
			var node:=holder.get_node_or_null("RainVisual") as MultiMeshInstance3D
			if node!=null and node.visible: nodes.append(node)
		check(not nodes.is_empty(),"rain nodes available for hidden reference")
		for rate in rates:
			var sums: Array[float]=[0.0,0.0,0.0,0.0]
			for mode in [0,1,2,3,3,2,1,0]:
				for node in nodes: node.visible=mode!=0
				switch_shader(rain,EXPERIMENT if mode==3 else baseline)
				rain.set_shader_parameter("rain_mm_h",rate)
				rain.set_shader_parameter("low_light_rain",mode>=2)
				if mode==3: rain.set_shader_parameter("fast_inactive_rain",true)
				cam.position=start
				for i in 20: await RenderingServer.frame_post_draw
				var samples: Array[float]=[]
				for i in 60:
					cam.position=start+Vector3(i*0.02,0.0,i*0.01)
					rain.set_shader_parameter("clock",3.0+float(i)/60.0)
					await RenderingServer.frame_post_draw
					var ms:=RenderingServer.viewport_get_measured_render_time_gpu(vp)
					if is_finite(ms) and ms>0.0: samples.append(ms)
				check(samples.size()>=55,"valid GPU samples rate "+str(rate)+" mode "+str(mode))
				samples.sort()
				var median:=samples[samples.size()/2] if not samples.is_empty() else 0.0
				var p95:=samples[mini(samples.size()-1,int(samples.size()*0.95))] if not samples.is_empty() else 0.0
				sums[mode]+=median
				print("GPU rate=",rate," mode=",mode," n=",samples.size()," median=",median," p95=",p95)
			print("GPU SUMMARY rate=",rate," hidden=",sums[0]*0.5," V109=",sums[1]*0.5," V111=",sums[2]*0.5," V113=",sums[3]*0.5)
		RenderingServer.viewport_set_measure_render_time(vp,false)
		for node in nodes: node.visible=true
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
	print("V113 GPU RAIN RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
