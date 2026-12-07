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
func run() -> void:
	var args:=OS.get_cmdline_user_args()
	var layout=WORLD.new()
	layout.generate(812)
	var at:=Vector2(-1424,-944)
	var stream:=TestStream.new()
	stream.layout=layout
	root.add_child(stream)
	var focus:=Vector3(at.x+8,0,at.y+8)
	stream.refresh(focus)
	check(stream.enable_local_flood(at,Vector2i(32,32)),"window enabled")
	var grid=stream.flood_grid
	var adapter=stream.flood_renderer
	var depths: Array[float]=[0.05,0.20,0.60,1.20]
	var points: Array[Vector3]=[]
	for band in 4:
		for z in range(5,27):
			for x in range(2+band*7,8+band*7):
				var i:=z*32+x
				if grid.solid[i]==0: grid.inject(i,depths[band]*grid.AREA)
		var ix:=4+band*7
		var i:=15*32+ix
		var p: Vector2=grid.center_at(i)
		check(grid.solid[i]==0 and absf(grid.water[i]/grid.AREA-depths[band])<0.00001,"depth sample "+str(depths[band]))
		points.append(Vector3(p.x,grid.surface_bed(i)+depths[band]+0.004,p.y))
	adapter.refresh_field()
	var state: Dictionary=grid.export_state()
	var cam:=Camera3D.new()
	root.add_child(cam)
	cam.position=focus+Vector3(0,12,0)
	cam.look_at(focus,Vector3.FORWARD)
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=18
	cam.current=true
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color(0.2,0.25,0.3)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color.WHITE
	env.ambient_light_energy=0.8
	cam.environment=env
	var sun:=DirectionalLight3D.new()
	root.add_child(sun)
	sun.rotation_degrees=Vector3(-60,35,0)
	sun.light_energy=1.0
	adapter.set_process(false)
	var mat: ShaderMaterial=adapter.water_mat
	mat.set_shader_parameter("screen_reflections",false)
	mat.set_shader_parameter("clock",3.0)
	mat.set_shader_parameter("caustics_enabled",false)
	check(mat.shader.code.contains("uniform bool shore_stabilization"),"shore stabilization shader selected")
	check(mat.shader.code.contains("uniform bool reuse_optical_samples"),"sample reuse available")
	grid.enable_sediments()
	adapter.refresh_field()
	state=grid.export_state()
	if not args.is_empty():
		var flow:=Image.create_empty(32,32,false,Image.FORMAT_RGF)
		for y in 32:
			for x in 32:
				flow.set_pixel(x,y,Color(0.15+float(x%4)*0.12,0.04*float(y%3),0))
		mat.set_shader_parameter("flow_field",ImageTexture.create_from_image(flow))
		mat.set_shader_parameter("flow_enabled",true)
		var tracer:=Image.create_empty(32,32,false,Image.FORMAT_RGBAF)
		tracer.fill(Color(0.22,0.25,0,0))
		mat.set_shader_parameter("tracer_field",ImageTexture.create_from_image(tracer))
		mat.set_shader_parameter("rain_mm_h",60.0)
		mat.set_shader_parameter("caustics_enabled",true)
		mat.set_shader_parameter("screen_reflections",true)
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps=0
		for mode in [0,1,2]:
			mat.set_shader_parameter("tracer_enabled",mode==2)
			mat.set_shader_parameter("flow_enabled",mode!=0)
			mat.set_shader_parameter("reuse_optical_samples",false)
			await frames()
			var before:=root.get_texture().get_image()
			mat.set_shader_parameter("reuse_optical_samples",true)
			await frames()
			var after:=root.get_texture().get_image()
			var changed:=0
			var max_error:=0.0
			var total:=0.0
			for y in after.get_height():
				for x in after.get_width():
					var p:=before.get_pixel(x,y)
					var q:=after.get_pixel(x,y)
					var error:=maxf(absf(p.r-q.r),maxf(absf(p.g-q.g),absf(p.b-q.b)))
					if error>0.008: changed+=1
					max_error=maxf(max_error,error)
					total+=error
			print("COMPARE mode=",mode," changed=",changed," max=",max_error," mean=",total/float(after.get_width()*after.get_height()))
			check(changed<100 and max_error<0.025,"equivalent optical result mode "+str(mode))
			if mode==2:
				check(before.save_png(args[0].path_join("v55_before.png"))==OK,"baseline capture")
				check(after.save_png(args[0].path_join("v55_after.png"))==OK,"optimized capture")
		mat.set_shader_parameter("tracer_enabled",false)
		mat.set_shader_parameter("optical_debug",15)
		mat.set_shader_parameter("reuse_optical_samples",false)
		await frames()
		var before_mask:=root.get_texture().get_image()
		mat.set_shader_parameter("reuse_optical_samples",true)
		await frames()
		var after_mask:=root.get_texture().get_image()
		check(before_mask.get_data()==after_mask.get_data(),"shore risk mask identical")
		mat.set_shader_parameter("optical_debug",0)
		var timings: Array[float]=[]
		var gpu_timings: Array[float]=[]
		var vp:=root.get_viewport_rid()
		RenderingServer.viewport_set_measure_render_time(vp,true)
		for optimized in [false,true,false,true]:
			mat.set_shader_parameter("reuse_optical_samples",optimized)
			await frames()
			var begin:=Time.get_ticks_usec()
			var gpu_total:=0.0
			var gpu_count:=0
			for i in 120:
				await RenderingServer.frame_post_draw
				var gpu_ms:=RenderingServer.viewport_get_measured_render_time_gpu(vp)
				if gpu_ms>0.0:
					gpu_total+=gpu_ms
					gpu_count+=1
			var img:=root.get_texture().get_image()
			var ms:=float(Time.get_ticks_usec()-begin)/120000.0
			timings.append(ms)
			gpu_timings.append(gpu_total/maxi(gpu_count,1))
			print("BENCH optimized=",optimized," frame_ms=",ms," viewport_gpu_ms=",gpu_timings.back()," valid_gpu_samples=",gpu_count)
			check(not img.is_empty() and ms>0.0,"timing sample")
		print("BENCH mean legacy/optimized ",(timings[0]+timings[2])*0.5,"/",(timings[1]+timings[3])*0.5)
		print("BENCH viewport GPU mean legacy/optimized ",(gpu_timings[0]+gpu_timings[2])*0.5,"/",(gpu_timings[1]+gpu_timings[3])*0.5)
		RenderingServer.viewport_set_measure_render_time(vp,false)
		mat.set_shader_parameter("tracer_field",adapter.tracer_texture)
		mat.set_shader_parameter("flow_field",adapter.flow_texture)
	check(grid.export_state()==state,"hydraulic state unchanged")

	stream.free()
	print("V55 SAMPLES RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 6: await RenderingServer.frame_post_draw
func sample(img: Image,cam: Camera3D,p: Vector3) -> Color:
	var uv:=cam.unproject_position(p)
	var result:=Color(0,0,0,0)
	for y in range(-3,4):
		for x in range(-3,4):
			result+=img.get_pixel(clampi(roundi(uv.x)+x,0,img.get_width()-1),clampi(roundi(uv.y)+y,0,img.get_height()-1))
	return result/49.0
