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
const BUDGET:=preload("res://cenas/prototipos/agua/campaign_flood_render_budget.gd")
func run() -> void:
	var budget:=BUDGET.new()
	for i in 18: budget.observe(1.0/30.0,true)
	check(budget.tier==0,"short slowdown does not change tier")
	for i in 100: budget.observe(1.0/30.0,true)
	check(budget.tier==2,"sustained slowdown reaches low tier")
	check(is_equal_approx(budget.scale(0.5),0.325),"single pass low scale")
	for i in 400: budget.observe(1.0/60.0,true)
	check(budget.tier==2,"neutral band prevents oscillation")
	for i in 720: budget.observe(1.0/120.0,true)
	check(budget.tier==0,"sustained recovery restores full quality")
	var saved_samples:=budget.samples
	budget.observe(5.0,true)
	check(budget.tier==0 and budget.samples==saved_samples,"debugger pause ignored")
	budget.tier=2
	budget.observe(0.016,false)
	check(budget.tier==0,"inactive budget reset")
	budget.enabled=false
	for i in 100: budget.observe(0.033,true)
	check(budget.tier==0 and budget.scale(0.5)==0.5,"fixed quality override")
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
	for z in range(8,24):
		for x in range(4,28):
			var i:=z*32+x
			if grid.solid[i]==0:
				var h:=0.16 if x<16 else 0.36
				grid.inject(i,maxf(0.0,h-grid.bed[i])*grid.AREA)
	adapter.refresh_field()
	var state: Dictionary=grid.export_state()
	var cam:=Camera3D.new()
	root.add_child(cam)
	cam.position=focus+Vector3(5,8,6)
	cam.look_at(focus+Vector3.UP*0.26)
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=12
	cam.current=true
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color(0.4,0.5,0.6)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color(0.8,0.9,1.0)
	env.ambient_light_energy=0.7
	cam.environment=env
	var forward: Vector3=-cam.global_basis.z
	forward.y=-forward.y
	var holder: Node3D=stream.chunks[layout.chunk_key(Vector2(focus.x,focus.z))]
	for slot in 2:
		var marker:=MeshInstance3D.new()
		var box:=BoxMesh.new()
		box.size=Vector3(2.0,2.4,2.0)
		marker.mesh=box
		var mat:=StandardMaterial3D.new()
		mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.albedo_color=Color(0.95,0.05,0.02) if slot==0 else Color(0.03,0.85,0.12)
		marker.material_override=mat
		holder.add_child(marker)
		marker.global_position=focus+Vector3(-3.0 if slot==0 else 3.0,0.16 if slot==0 else 0.36,0)+forward*8.0
	stream.configure_flood_reflections(true)
	adapter.refresh_automatic_planar()
	var ready: bool=is_instance_valid(adapter.planar) and is_instance_valid(adapter.secondary_planar)
	check(ready,"automatic selection of two levels")
	if not ready:
		quit(1)
		return
	adapter.set_process(false)
	adapter.planar.update_view(cam,true)
	adapter.secondary_planar.update_view(cam,true)
	check(adapter.planar.sources.size()+adapter.secondary_planar.sources.size()<=64,"combined mesh budget")
	check(absf(adapter.planar.plane_y-adapter.secondary_planar.plane_y)>0.15,"separated levels")
	var full_size: Vector2i=adapter.planar.view.size
	var full_pixels: int=full_size.x*full_size.y+adapter.secondary_planar.view.size.x*adapter.secondary_planar.view.size.y
	var old_pos:=cam.position
	adapter.automatic_timer=1000.0
	for i in 120: adapter._process(1.0/30.0)
	var low_size: Vector2i=adapter.planar.view.size
	var low_pixels: int=low_size.x*low_size.y+adapter.secondary_planar.view.size.x*adapter.secondary_planar.view.size.y
	print("BUFFER high/low ",full_size," / ",low_size," combined pixels ",full_pixels," / ",low_pixels)
	var expected:=Vector2i((cam.get_viewport().get_visible_rect().size*0.35*0.65).round())
	check(adapter.render_budget.tier==2 and low_size==expected and adapter.secondary_planar.view.size==expected and low_pixels<full_pixels,"adapter reduces both buffers")
	if not args.is_empty(): check(low_pixels<full_pixels*0.44,"pixel budget reduced by at least 56 percent")
	check(adapter.planar.view.render_target_update_mode==SubViewport.UPDATE_ALWAYS,"no stale camera reuse")
	cam.position.x+=0.7
	adapter._process(1.0/30.0)
	check(absf(adapter.planar.mirror.global_position.x-cam.global_position.x)<0.0001,"camera updates at low tier")
	var p:=Vector3(focus.x,adapter.planar.plane_y,focus.z)
	var a:=cam.unproject_position(p)/cam.get_viewport().get_visible_rect().size
	var b: Vector2=adapter.planar.mirror.unproject_position(p)/Vector2(low_size)
	check(Vector2(1.0-a.x,a.y).distance_to(b)<0.003,"reduced buffer projection aligned")
	cam.position=old_pos
	adapter._process(1.0/30.0)
	if not args.is_empty():
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps=0
		var mat: ShaderMaterial=adapter.water_mat
		mat.set_shader_parameter("screen_reflections",false)
		mat.set_shader_parameter("clock",3.0)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v54_low.png"))==OK,"low capture")
		mat.set_shader_parameter("optical_debug",10)
		await frames()
		var low:=root.get_texture().get_image()
		adapter.render_budget.tier=0
		adapter._process(0.016)
		await frames()
		var high:=root.get_texture().get_image()
		var n_low:=0
		var n_high:=0
		var mismatch:=0
		for y in high.get_height():
			for x in high.get_width():
				var l:=magenta(low.get_pixel(x,y))
				var h:=magenta(high.get_pixel(x,y))
				if l: n_low+=1
				if h: n_high+=1
				if l!=h: mismatch+=1
		print("MASK high/low/mismatch ",n_high,"/",n_low,"/",mismatch)
		check(n_high>100 and n_low>100 and mismatch<float(n_high)*0.10,"low tier retains reflection coverage")
		mat.set_shader_parameter("optical_debug",0)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v54_high.png"))==OK,"high capture")
		var timings: Array[float]=[]
		for tier in [0,2,0,2]:
			adapter.render_budget.tier=tier
			adapter._process(0.016)
			await frames()
			var begin:=Time.get_ticks_usec()
			for i in 90: await RenderingServer.frame_post_draw
			# Readback synchronizes the last frame; includes CPU and GPU wall time.
			var img:=root.get_texture().get_image()
			var ms:=float(Time.get_ticks_usec()-begin)/90000.0
			timings.append(ms)
			print("BENCH tier=",tier," frame_ms=",ms," size=",adapter.planar.view.size)
			check(not img.is_empty() and ms>0.0,"timing sample tier "+str(tier))
		print("BENCH mean high/low ",(timings[0]+timings[2])*0.5,"/",(timings[1]+timings[3])*0.5)

	check(grid.export_state()==state,"render does not change hydraulic state")
	stream.free()
	print("V54 BUDGET RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 6: await RenderingServer.frame_post_draw
func magenta(c: Color) -> bool:
	return c.r>0.7 and c.b>0.7 and c.g<0.15
