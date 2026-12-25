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
	check(mat.shader.code.contains("uniform bool adaptive_refraction"),"adaptive refraction shader active")
	if not args.is_empty():
		cam.position=focus+Vector3(3,13,10)
		cam.look_at(focus)
		cam.size=14.0
		root.use_taa=false
		mat.set_shader_parameter("adaptive_refraction",false)
		await frames()
		var old:=root.get_texture().get_image()
		check(old.save_png(args[0].path_join("v81_before.png"))==OK,"baseline normal capture")
		mat.set_shader_parameter("adaptive_refraction",true)
		await frames()
		var current:=root.get_texture().get_image()
		check(current.save_png(args[0].path_join("v81_after.png"))==OK,"adaptive normal capture")
		check(current.get_data()!=old.get_data(),"refraction changes normal render")
		env.ambient_light_energy=0.0
		env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
		sun.visible=false
		mat.set_shader_parameter("optical_debug",27)
		mat.set_shader_parameter("adaptive_refraction",false)
		await frames()
		var old_debug:=root.get_texture().get_image()
		mat.set_shader_parameter("adaptive_refraction",true)
		await frames()
		var new_debug:=root.get_texture().get_image()
		var prev:=stats(old_debug)
		var next:=stats(new_debug)
		print("REFRACTION hits/max red/mean red old=",prev," new=",next)
		check(prev.x>1000 and next.x>1000,"valid submerged samples")
		check(next.y>prev.y*1.5 and next.z>prev.z*1.2,"adaptive refraction increases valid displacement")
		check(old_debug.save_png(args[0].path_join("v81_debug_before.png"))==OK and new_debug.save_png(args[0].path_join("v81_debug_after.png"))==OK,"displacement diagnostics")
		var shallow:=sample(new_debug,cam,points[0])
		var deep:=sample(new_debug,cam,points[3])
		print("DEPTH debug shallow/deep ",shallow,"/",deep)
		check(deep.r>shallow.r and deep.g>0.5,"deeper water allows larger displacement")
		# Remove a strip of wet cells, and mark an intervening strip solid.
		# The diagnostic cannot report accepted samples on these cells.
		var original_solid: PackedByteArray=grid.solid.duplicate()
		for y in range(5,27):
			for x in [17,18]:
				var i: int=y*32+x
				grid.water[i+2]+=grid.water[i]
				grid.water[i]=0.0
				if x==17: grid.solid[i]=1
		adapter.refresh_field()
		cam.position=focus+Vector3(0,12,0)
		cam.look_at(focus,Vector3.FORWARD)
		cam.size=18.0
		await frames()
		var guard:=root.get_texture().get_image()
		var leaks:=0
		for z in range(7,25):
			for x in [17,18]:
				var i: int=z*32+x
				var p: Vector2=grid.center_at(i)
				var color:=sample(guard,cam,Vector3(p.x,grid.surface_bed(i),p.y))
				if color.g>0.7 and color.b<0.05: leaks+=1
		print("GUARD center cells with accepted refraction ",leaks)
		check(leaks==0,"solid and dry strip centers do not render refraction")
		check(guard.save_png(args[0].path_join("v81_guard_debug.png"))==OK,"guard diagnostic")
		grid.solid=original_solid
		check(grid.restore_state(state),"fixture restores state")
		adapter.refresh_field()
		mat.set_shader_parameter("optical_debug",0)
		env.ambient_light_energy=0.8
		sun.visible=true
		cam.position=focus+Vector3(3,13,10)
		cam.look_at(focus)
		cam.size=14.0
		mat.set_shader_parameter("screen_reflections",true)
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps=0
		var vp:=root.get_viewport_rid()
		RenderingServer.viewport_set_measure_render_time(vp,true)
		var times: Array[float]=[]
		for enabled in [false,true,false,true]:
			mat.set_shader_parameter("adaptive_refraction",enabled)
			await frames()
			var sum:=0.0
			var count:=0
			for i in 75:
				await RenderingServer.frame_post_draw
				var ms:=RenderingServer.viewport_get_measured_render_time_gpu(vp)
				if ms>0.0:
					sum+=ms
					count+=1
			check(count>=65,"valid GPU timings")
			times.append(sum/maxi(count,1))
		print("BENCH legacy/adaptive ms ",(times[0]+times[2])*0.5,"/",(times[1]+times[3])*0.5)
		RenderingServer.viewport_set_measure_render_time(vp,false)
	check(grid.export_state()==state,"optical rendering preserves state")
	stream.free()
	print("V81 REFRACTION RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 6: await RenderingServer.frame_post_draw
func stats(img: Image) -> Vector3:
	var result:=Vector3.ZERO
	for y in img.get_height():
		for x in img.get_width():
			var c:=img.get_pixel(x,y)
			if c.g>0.90 and c.b<0.02:
				result.x+=1.0
				result.y=maxf(result.y,c.r)
				result.z+=c.r
	result.z/=maxf(result.x,1.0)
	return result
func sample(img: Image,cam: Camera3D,p: Vector3) -> Color:
	var uv:=cam.unproject_position(p)
	var result:=Color(0,0,0,0)
	for y in range(-3,4):
		for x in range(-3,4):
			result+=img.get_pixel(clampi(roundi(uv.x)+x,0,img.get_width()-1),clampi(roundi(uv.y)+y,0,img.get_height()-1))
	return result/49.0
