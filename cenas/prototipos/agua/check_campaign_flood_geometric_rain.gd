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
	check(mat.shader.code.contains("uniform bool two_path_attenuation"),"two-path optical shader selected")
	check(mat.shader.code.contains("VERTEX.y+=geometric_offset"),"vertex displacement active")
	check(mat.shader.code.contains("uniform bool geometric_rain"),"rain geometry available")
	check(stream.start_local_storm(180,20,Vector2(4,-2)),"storm starts")
	for i in 10: stream.advance_local_flood_weather(1.0)
	check(grid.rain_rate>100.0 and adapter.rain_instance_count()>0,"storm intensity and visible rain active")
	check(absf(grid.diagnostics().error_m3)<0.000001,"storm conserves water")
	state=grid.export_state()
	if not args.is_empty():
		mat.set_shader_parameter("geometric_waves",false)
		mat.set_shader_parameter("geometric_contacts",false)
		mat.set_shader_parameter("clock",3.0)
		cam.position=focus+Vector3(6,9,7)
		cam.look_at(focus)
		cam.size=15.0
		mat.set_shader_parameter("geometric_rain",false)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v68_storm_before.png"))==OK,"storm baseline")
		mat.set_shader_parameter("geometric_rain",true)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v68_storm_after.png"))==OK,"storm geometry capture")
		for holder in adapter.chunks.values():
			var node: Node=holder.get_node_or_null("RainVisual")
			if node!=null: node.visible=false
		cam.position=focus+Vector3(0,12,0)
		cam.look_at(focus,Vector3.FORWARD)
		cam.size=18.0
		env.ambient_light_energy=0.0
		sun.visible=false
		root.use_taa=false
		mat.set_shader_parameter("optical_debug",25)
		await frames()
		var active:=root.get_texture().get_image()
		var counts:=signed_count(active)
		print("RAIN crest/trough ",counts)
		check(counts.x>100 and counts.y>100,"rain produces positive and negative displacements")
		check(active.save_png(args[0].path_join("v68_rain_debug.png"))==OK,"rain geometry diagnostic")
		mat.set_shader_parameter("geometric_rain",false)
		await frames()
		check(signed_count(root.get_texture().get_image())==Vector2i.ZERO,"rain geometry disabled control")
		mat.set_shader_parameter("geometric_rain",true)
		mat.set_shader_parameter("optical_debug",23)
		await frames()
		var raised:=root.get_texture().get_image()
		mat.set_shader_parameter("geometric_rain",false)
		await frames()
		var flat:=root.get_texture().get_image()
		var changed:=0
		var agree:=0
		for y in raised.get_height():
			for x in raised.get_width():
				var p:=active.get_pixel(x,y)
				var dh:=raised.get_pixel(x,y).r-flat.get_pixel(x,y).r
				var sign_value:=p.r-p.b
				if absf(sign_value)>0.12 and absf(dh)>0.008:
					changed+=1
					if dh*sign_value>0: agree+=1
		print("RAIN actual world height changed/agreement ",changed,"/",agree)
		check(changed>100 and agree>changed*0.98,"world height follows rain displacement")
		mat.set_shader_parameter("geometric_rain",true)
		mat.set_shader_parameter("optical_debug",25)
		mat.set_shader_parameter("clock",3.4)
		await frames()
		check(root.get_texture().get_image().get_data()!=active.get_data(),"rain impacts animate")
		var roof:=Image.create_empty(32,32,false,Image.FORMAT_RG8)
		roof.fill(Color(0,0,0))
		mat.set_shader_parameter("exposure_field",ImageTexture.create_from_image(roof))
		await frames()
		check(signed_count(root.get_texture().get_image())==Vector2i.ZERO,"fully sheltered water has no rain displacement")
		mat.set_shader_parameter("exposure_field",adapter.exposure_texture)
		mat.set_shader_parameter("rain_mm_h",0.0)
		await frames()
		check(signed_count(root.get_texture().get_image())==Vector2i.ZERO,"dry weather no impact geometry")
		adapter.refresh_field()
		for i in grid.water.size():
			if grid.solid[i]==0: grid.water[i]=0.02*grid.AREA
		adapter.refresh_field()
		await frames()
		check(signed_count(root.get_texture().get_image())==Vector2i.ZERO,"thin film no rain geometry")
		check(grid.restore_state(state),"restore thin film fixture")
		adapter.refresh_field()
		mat.set_shader_parameter("optical_debug",0)
		cam.position=focus+Vector3(6,9,7)
		cam.look_at(focus)
		cam.size=15.0
		env.ambient_light_energy=0.8
		sun.visible=true
		mat.set_shader_parameter("geometric_waves",true)
		mat.set_shader_parameter("screen_reflections",true)
		for holder in adapter.chunks.values():
			var node: Node=holder.get_node_or_null("RainVisual")
			if node!=null: node.visible=true
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps=0
		var vp:=root.get_viewport_rid()
		RenderingServer.viewport_set_measure_render_time(vp,true)
		var timings: Array[float]=[]
		for enabled in [false,true,false,true]:
			mat.set_shader_parameter("geometric_rain",enabled)
			await frames()
			var sum:=0.0
			var n:=0
			for i in 90:
				await RenderingServer.frame_post_draw
				var ms:=RenderingServer.viewport_get_measured_render_time_gpu(vp)
				if ms>0.0:
					sum+=ms
					n+=1
			check(n>=80,"valid GPU samples")
			timings.append(sum/maxi(n,1))
			print("BENCH rain geometry=",enabled," gpu ms=",timings.back())
		print("BENCH off/on ",(timings[0]+timings[2])*0.5,"/",(timings[1]+timings[3])*0.5)
		RenderingServer.viewport_set_measure_render_time(vp,false)
		mat.set_shader_parameter("geometric_rain",true)
	check(grid.export_state()==state,"rain rendering preserves model state")
	for i in 10: stream.advance_local_flood_weather(1.0)
	check(not grid.storm_enabled and grid.rain_rate==0 and adapter.rain_instance_count()==0,"storm ends and rain visual stops")
	check(absf(grid.diagnostics().error_m3)<0.000001,"final storm mass conserved")
	stream.free()
	print("V68 RAIN RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 8: await RenderingServer.frame_post_draw
func signed_count(img: Image) -> Vector2i:
	var n:=Vector2i.ZERO
	for y in img.get_height():
		for x in img.get_width():
			var c:=img.get_pixel(x,y)
			if c.r-maxf(c.g,c.b)>0.08: n.x+=1
			if c.b-maxf(c.r,c.g)>0.08: n.y+=1
	return n
