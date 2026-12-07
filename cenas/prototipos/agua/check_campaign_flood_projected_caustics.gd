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
	check(mat.shader.code.contains("uniform bool projected_caustics"),"projected caustic shader")
	mat.set_shader_parameter("caustics_enabled",true)
	mat.set_shader_parameter("wave_wind_filtered",Vector2(6,2))
	if not args.is_empty():
		root.use_taa=false
		env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
		env.tonemap_exposure=1.0
		sun.rotation_degrees=Vector3(-80,35,0)
		sun.shadow_enabled=true
		sun.directional_shadow_max_distance=40.0
		mat.set_shader_parameter("sky_reflection_enabled",true)
		mat.set_shader_parameter("sky_sun_direction",sun.global_transform.basis.z.normalized())
		mat.set_shader_parameter("sky_sun_energy",1.0)
		mat.set_shader_parameter("projected_caustics",false)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v90_before.png"))==OK,"baseline capture")
		mat.set_shader_parameter("projected_caustics",true)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v90_after.png"))==OK,"projected capture")
		env.ambient_light_energy=0.0
		mat.set_shader_parameter("optical_debug",36)
		mat.set_shader_parameter("caustics_enabled",false)
		await frames()
		var dark:=root.get_texture().get_image()
		mat.set_shader_parameter("caustics_enabled",true)
		await frames()
		var lit:=root.get_texture().get_image()
		check(lit.save_png(args[0].path_join("v90_caustics_debug.png"))==OK,"caustic diagnostic")
		var counts:=0
		var power:=0.0
		for y in range(0,lit.get_height(),2):
			for x in range(0,lit.get_width(),2):
				var v:=maxf(0.0,lit.get_pixel(x,y).get_luminance()-dark.get_pixel(x,y).get_luminance())
				if v>0.04: counts+=1
				power+=v
		print("FOCUS samples/power ",counts,"/",power)
		check(counts>100,"direct caustic focusing visible")
		var blocker:=MeshInstance3D.new()
		var mesh:=BoxMesh.new()
		mesh.size=Vector3(4.0,0.2,7.0)
		blocker.mesh=mesh
		blocker.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		root.add_child(blocker)
		blocker.position=points[1]+sun.global_transform.basis.z.normalized()*3.0
		await frames()
		var shaded:=root.get_texture().get_image()
		check(shaded.save_png(args[0].path_join("v90_shadow_debug.png"))==OK,"shadow diagnostic")
		mat.set_shader_parameter("caustics_enabled",false)
		await frames()
		var shadow_base:=root.get_texture().get_image()
		mat.set_shader_parameter("caustics_enabled",true)
		var suppressed:=0
		var unchanged:=0
		for y in range(0,lit.get_height(),2):
			for x in range(0,lit.get_width(),2):
				var base:=dark.get_pixel(x,y).get_luminance()
				var l:=lit.get_pixel(x,y).get_luminance()-base
				var s:=shaded.get_pixel(x,y).get_luminance()-shadow_base.get_pixel(x,y).get_luminance()
				if l>0.04:
					if s<l*0.2: suppressed+=1
					elif absf(l-s)<0.01: unchanged+=1
		print("FOCUS shadowed/unaffected ",suppressed,"/",unchanged)
		check(suppressed>100 and unchanged>100,"surface shadows suppress focusing locally")
		blocker.free()
		var tracer:=Image.create_empty(32,32,false,Image.FORMAT_RGBAF)
		tracer.fill(Color(0.35,0,0,0))
		mat.set_shader_parameter("tracer_field",ImageTexture.create_from_image(tracer))
		mat.set_shader_parameter("tracer_enabled",true)
		await frames()
		var turbid:=root.get_texture().get_image()
		var turbid_power:=0.0
		for y in range(0,lit.get_height(),2):
			for x in range(0,lit.get_width(),2):
				turbid_power+=maxf(0.0,turbid.get_pixel(x,y).get_luminance()-dark.get_pixel(x,y).get_luminance())
		print("FOCUS clear/turbid ",power,"/",turbid_power)
		check(turbid_power<power*0.7,"sediment attenuates focusing")
		mat.set_shader_parameter("tracer_enabled",false)
		mat.set_shader_parameter("tracer_field",adapter.tracer_texture)
		mat.set_shader_parameter("clock",3.4)
		await frames()
		check(root.get_texture().get_image().get_data()!=lit.get_data(),"caustic pattern animates")
		mat.set_shader_parameter("caustics_enabled",false)
		await frames()
		var off:=root.get_texture().get_image()
		mat.set_shader_parameter("clock",3.0)
		await frames()
		off=root.get_texture().get_image()
		check(off.get_data()==dark.get_data(),"disabled caustics disappear")
		sun.visible=false
		await frames()
		var no_light:=root.get_texture().get_image()
		mat.set_shader_parameter("caustics_enabled",true)
		await frames()
		check(root.get_texture().get_image().get_data()==no_light.get_data(),"caustics absent without direct light")
		sun.visible=true
		mat.set_shader_parameter("caustics_enabled",true)
		mat.set_shader_parameter("optical_debug",0)
		env.ambient_light_energy=0.8
	check(grid.export_state()==state,"optical changes leave hydraulic state unchanged")

	stream.free()
	print("V90 CAUSTICS RESULT checks=",checks," failures=",failures)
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
