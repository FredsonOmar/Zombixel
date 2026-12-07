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
	check(mat.shader.code.contains("uniform bool integrated_scattering"),"integrated water column shader")
	if not args.is_empty():
		root.use_taa=false
		env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
		env.tonemap_exposure=1.0
		mat.set_shader_parameter("integrated_scattering",false)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v89_depth_before.png"))==OK,"baseline depth capture")
		mat.set_shader_parameter("integrated_scattering",true)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v89_depth_after.png"))==OK,"integrated depth capture")
		env.ambient_light_energy=0.0
		sun.visible=false
		mat.set_shader_parameter("optical_debug",14)
		mat.set_shader_parameter("integrated_scattering",false)
		await frames()
		var old_trans:=root.get_texture().get_image()
		mat.set_shader_parameter("integrated_scattering",true)
		await frames()
		check(root.get_texture().get_image().get_data()==old_trans.get_data(),"bed transmission unchanged")
		mat.set_shader_parameter("optical_debug",34)
		mat.set_shader_parameter("integrated_scattering",false)
		await frames()
		var legacy:=root.get_texture().get_image()
		mat.set_shader_parameter("integrated_scattering",true)
		await frames()
		var integrated:=root.get_texture().get_image()
		check(integrated.save_png(args[0].path_join("v89_scatter_debug.png"))==OK,"integrated scattering diagnostic")
		var previous:=0.0
		var ratios: Array[float]=[]
		for i in 4:
			var old:=sample(legacy,cam,points[i]).srgb_to_linear()
			var next:=sample(integrated,cam,points[i]).srgb_to_linear()
			var l:=next.get_luminance()
			print("SCATTER depth=",depths[i]," old=",old," new=",next," ratio=",l/maxf(old.get_luminance(),0.000001))
			check(l>previous and l<old.get_luminance(),"bounded monotonic scattering "+str(depths[i]))
			ratios.append(l/maxf(old.get_luminance(),0.000001))
			previous=l
		check(ratios[3]<ratios[0]*0.8,"deep water has stronger incident attenuation")
		var tracer:=Image.create_empty(32,32,false,Image.FORMAT_RGBAF)
		tracer.fill(Color(0.35,0,0,0))
		mat.set_shader_parameter("tracer_field",ImageTexture.create_from_image(tracer))
		mat.set_shader_parameter("tracer_enabled",true)
		await frames()
		var turbid:=root.get_texture().get_image()
		var clear:=sample(integrated,cam,points[3]).srgb_to_linear()
		var cloudy:=sample(turbid,cam,points[3]).srgb_to_linear()
		print("SCATTER clear/turbid deep ",clear,"/",cloudy)
		check(cloudy.r/maxf(cloudy.b,0.000001)>clear.r/maxf(clear.b,0.000001),"sediment shifts scattered light toward brown")
		mat.set_shader_parameter("optical_debug",0)
		env.ambient_light_energy=0.8
		sun.visible=true
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v89_turbid.png"))==OK,"turbid normal capture")
		mat.set_shader_parameter("tracer_enabled",false)
		mat.set_shader_parameter("tracer_field",adapter.tracer_texture)
	check(grid.export_state()==state,"optical changes leave hydraulic state unchanged")

	stream.free()
	print("V89 SCATTER RESULT checks=",checks," failures=",failures)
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
