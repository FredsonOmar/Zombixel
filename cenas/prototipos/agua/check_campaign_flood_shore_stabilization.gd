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
	if not args.is_empty():
		mat.set_shader_parameter("shore_stabilization",false)
		await frames()
		var before:=root.get_texture().get_image()
		check(before.save_png(args[0].path_join("v52_shore_before.png"))==OK,"baseline capture")
		mat.set_shader_parameter("shore_stabilization",true)
		await frames()
		var after:=root.get_texture().get_image()
		check(after.save_png(args[0].path_join("v52_shore_after.png"))==OK,"refined capture")
		var bright_before:=0
		var bright_after:=0
		for y in before.get_height():
			for x in before.get_width():
				var a:=before.get_pixel(x,y)
				var b:=after.get_pixel(x,y)
				if minf(a.r,minf(a.g,a.b))>0.85: bright_before+=1
				if minf(b.r,minf(b.g,b.b))>0.85: bright_after+=1
		print("SHORE bright pixels ",bright_before," -> ",bright_after)
		check(bright_before>20 and bright_after<bright_before*0.5,"excess edge highlights reduced")
		mat.set_shader_parameter("optical_debug",15)
		await frames()
		var mask:=root.get_texture().get_image()
		check(mask.save_png(args[0].path_join("v52_shore_risk.png"))==OK,"shore risk capture")
		var inside:=sample(mask,cam,points[2])
		var edge:=sample(mask,cam,points[2]+Vector3(1.5,0,0))
		print("RISK inside/edge ",inside," / ",edge)
		check(inside.get_luminance()<0.15,"flat deep interior unchanged")
		check(edge.get_luminance()>inside.get_luminance()+0.1,"shore mask localized at depth discontinuity")
		mat.set_shader_parameter("optical_debug",0)
	check(grid.export_state()==state,"hydraulic state unchanged")

	stream.free()
	print("V52 SHORE RESULT checks=",checks," failures=",failures)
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
