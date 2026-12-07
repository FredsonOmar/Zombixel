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
	if not args.is_empty():
		cam.position=focus+Vector3(6,9,7)
		cam.look_at(focus+Vector3.UP*0.3)
		cam.size=15
		mat.set_shader_parameter("geometric_waves",false)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v62_surface_before.png"))==OK,"baseline capture")
		mat.set_shader_parameter("geometric_waves",true)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v62_surface_after.png"))==OK,"displaced surface capture")
		cam.position=focus+Vector3(0,12,0)
		cam.look_at(focus,Vector3.FORWARD)
		cam.size=18
		env.ambient_light_energy=0.0
		sun.visible=false
		root.use_taa=false
		mat.set_shader_parameter("optical_debug",22)
		mat.set_shader_parameter("geometric_waves",false)
		await frames()
		var off:=root.get_texture().get_image()
		mat.set_shader_parameter("geometric_waves",true)
		await frames()
		var on:=root.get_texture().get_image()
		var crests:=0
		var troughs:=0
		for y in on.get_height():
			for x in on.get_width():
				var p:=on.get_pixel(x,y)
				var q:=off.get_pixel(x,y)
				if p.r-q.r>0.04 and p.b-q.b<0.01: crests+=1
				if p.b-q.b>0.04 and p.r-q.r<0.01: troughs+=1
		print("GEOMETRY crest/trough pixels ",crests,"/",troughs)
		check(crests>100 and troughs>100,"positive and negative displacement")
		check(on.save_png(args[0].path_join("v62_displacement.png"))==OK,"displacement diagnostic")
		var shallow:=cam.unproject_position(points[0])
		var shallow_changes:=0
		for y in range(roundi(shallow.y)-10,roundi(shallow.y)+11):
			for x in range(roundi(shallow.x)-10,roundi(shallow.x)+11):
				if on.get_pixel(x,y)!=off.get_pixel(x,y): shallow_changes+=1
		check(shallow_changes==0,"shallow band remains unchanged")
		mat.set_shader_parameter("clock",3.6)
		await frames()
		check(root.get_texture().get_image().get_data()!=on.get_data(),"animated geometric offset")
		mat.set_shader_parameter("clock",3.0)
		mat.set_shader_parameter("optical_debug",23)
		await frames()
		var height_on:=root.get_texture().get_image()
		mat.set_shader_parameter("geometric_waves",false)
		await frames()
		var height_off:=root.get_texture().get_image()
		var world_changes:=0
		var agreement:=0
		for y in on.get_height():
			for x in on.get_width():
				var p:=on.get_pixel(x,y)
				var q:=off.get_pixel(x,y)
				var sign_value: float=(p.r-q.r)-(p.b-q.b)
				var h: float=height_on.get_pixel(x,y).r-height_off.get_pixel(x,y).r
				if absf(sign_value)>0.08 and absf(h)>0.01:
					world_changes+=1
					if h*sign_value>0.0: agreement+=1
		print("WORLD HEIGHT changed/agreement ",world_changes,"/",agreement)
		check(world_changes>100 and agreement>world_changes*0.95,"actual fragment world height follows displacement")
		mat.set_shader_parameter("geometric_waves",true)
		mat.set_shader_parameter("optical_debug",0)
	check(grid.export_state()==state,"geometric rendering preserves hydraulic state")
	stream.free()
	print("V62 GEOMETRY RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 6: await RenderingServer.frame_post_draw
