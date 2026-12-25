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
	if not args.is_empty():
		mat.set_shader_parameter("two_path_attenuation",false)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v51_depth_before.png"))==OK,"V50 optical baseline capture")
		mat.set_shader_parameter("two_path_attenuation",true)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v51_depth_after.png"))==OK,"V51 depth capture")
		mat.set_shader_parameter("optical_debug",14)
		await frames()
		var double_img:=root.get_texture().get_image()
		check(double_img.save_png(args[0].path_join("v51_transmission.png"))==OK,"transmission capture")
		mat.set_shader_parameter("two_path_attenuation",false)
		await frames()
		var single_img:=root.get_texture().get_image()
		var previous:=1.1
		for i in 4:
			var a:=sample(single_img,cam,points[i])
			var b:=sample(double_img,cam,points[i])
			print("DEPTH ",depths[i]," single=",a," double=",b)
			check(b.get_luminance()<a.get_luminance(),"two path attenuates "+str(depths[i]))
			check(b.get_luminance()<previous,"monotonic depth "+str(depths[i]))
			previous=b.get_luminance()
		mat.set_shader_parameter("two_path_attenuation",true)
		# Controlled tracer texture tests optical turbidity independently of the solver.
		var tracer:=Image.create_empty(32,32,false,Image.FORMAT_RGBAF)
		tracer.fill(Color(0.35,0,0,0))
		mat.set_shader_parameter("tracer_field",ImageTexture.create_from_image(tracer))
		mat.set_shader_parameter("tracer_enabled",true)
		await frames()
		var cloudy:=root.get_texture().get_image()
		for i in 4:
			check(sample(cloudy,cam,points[i]).get_luminance()<sample(double_img,cam,points[i]).get_luminance(),"sediment reduces transmission "+str(depths[i]))
		mat.set_shader_parameter("optical_debug",0)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v51_turbid.png"))==OK,"turbid water capture")
		mat.set_shader_parameter("tracer_enabled",false)
		mat.set_shader_parameter("tracer_field",adapter.tracer_texture)
	check(grid.export_state()==state,"optical changes leave hydraulic state unchanged")
	if not args.is_empty():
		# Separate visual fixture: smoothly varying depth and irregular shoreline.
		# This is a controlled initial volume, not a natural hydraulic equilibrium.
		grid.water.fill(0.0)
		for z in 32:
			for x in 32:
				var i:=z*32+x
				if grid.solid[i]!=0: continue
				var p:=Vector2((float(x)-15.5)/13.0,(float(z)-15.5)/10.0)
				var angle:=atan2(p.y,p.x)
				var edge:=1.0+0.11*sin(angle*3.0)+0.06*cos(angle*7.0)
				var depth:=1.2*pow(maxf(0.0,1.0-p.length()/edge),1.25)
				if depth>0.0005: grid.water[i]=depth*grid.AREA
		adapter.refresh_field()
		var shaped: PackedFloat64Array=grid.water.duplicate()
		cam.position=focus+Vector3(7,9,8)
		cam.look_at(focus+Vector3.UP*0.25)
		cam.size=12.0
		mat.set_shader_parameter("two_path_attenuation",false)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v51_basin_before.png"))==OK,"irregular basin baseline capture")
		mat.set_shader_parameter("two_path_attenuation",true)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v51_basin_after.png"))==OK,"irregular basin refined capture")
		check(grid.water==shaped,"irregular basin render preserves water")
	stream.free()
	print("V51 DEPTH RESULT checks=",checks," failures=",failures)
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
