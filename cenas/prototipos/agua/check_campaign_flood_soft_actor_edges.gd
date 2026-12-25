extends SceneTree
const WORLD:=preload("res://codigo/mundo/world_layout.gd")
const ACTOR:=preload("res://codigo/jogador/campaign_actor.gd")
class TestStream extends "res://codigo/sistema/streamed_environment.gd":
	func _prefetch_landmarks(_centers: Dictionary) -> void:
		pass
	func _landmarks(_chunk: Node3D,_key: Vector2i) -> void:
		pass
	func _vegetation(_chunk: Node3D,_rect: Rect2,_key: Vector2i) -> void:
		pass
class Session extends RefCounted:
	var health:=100.0
	var stamina:=100.0
	func mobility_scale() -> float: return 1.0
	func has_weapon(_kind: String) -> bool: return false
	func has_skill(_kind: String) -> bool: return false
	func effort_cost(_kind: String) -> float: return 1.0
class Context extends Node3D:
	var session:=Session.new()
	var combat: Dictionary={"mode":"","dodge_remaining":0.0,"reload_remaining":0.0,"swing_remaining":0.0}
	var authoritative:=true
	var map_open:=false
	var stream: Node3D
	func simulation_paused() -> bool: return false
	func controls_blocked() -> bool: return false
	func emit_noise(_p: Vector3,_r: float) -> void: pass
	func flood_mobility(p: Vector3) -> float: return stream.flood_mobility(p)
var checks:=0
var failures:=0
func _initialize() -> void:
	call_deferred("run")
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
	check(stream.enable_local_flood(at,Vector2i(32,32)),"stream flood")
	var grid=stream.flood_grid
	var adapter=stream.flood_renderer
	for z in range(4,28):
		for x in range(4,28):
			var i:=z*32+x
			if grid.solid[i]==0: grid.inject(i,maxf(0.0,0.65-grid.bed[i])*grid.AREA)
	adapter.refresh_field()
	var state: Dictionary=grid.export_state()
	var ctx:=Context.new()
	ctx.stream=stream
	root.add_child(ctx)
	var group:=Node3D.new()
	ctx.add_child(group)
	var actor:=ACTOR.new()
	actor.controlled_locally=false
	actor.position=focus+Vector3(0,0.02,0)
	group.add_child(actor)
	actor.set_physics_process(false)
	check(actor.sprite!=null and actor.sprite.sprite_frames!=null,"actual campaign actor atlas loaded")
	var cam:=Camera3D.new()
	root.add_child(cam)
	cam.position=focus+Vector3(5,5,6)
	cam.look_at(focus+Vector3.UP*0.3)
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=6
	cam.current=true
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color(0.4,0.5,0.6)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color.WHITE
	env.ambient_light_energy=0.8
	cam.environment=env
	adapter.set_process(false)
	var mat: ShaderMaterial=adapter.water_mat
	check(mat.shader.code.contains("uniform bool soft_object_edges"),"soft edge shader active")
	check(actor.sprite.alpha_cut==SpriteBase3D.ALPHA_CUT_DISCARD,"native atlas writes opaque depth")
	actor.sprite.pause()
	actor.sprite.animation="walk_south"
	actor.sprite.frame=0
	check(actor.sprite.sprite_frames.get_frame_count("walk_south")>1,"native animation frames available")
	mat.set_shader_parameter("clock",3.0)
	mat.set_shader_parameter("wave_wind_filtered",Vector2(6,2))
	mat.set_shader_parameter("screen_reflections",false)
	mat.set_shader_parameter("caustics_enabled",false)
	if not args.is_empty():
		root.use_taa=false
		env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
		env.tonemap_exposure=1.0
		cam.size=3.5
		var pose:=cam.global_transform
		var start:=actor.position
		mat.set_shader_parameter("soft_object_edges",false)
		await frames()
		var before:=root.get_texture().get_image()
		check(before.save_png(args[0].path_join("v93_before.png"))==OK,"baseline actor capture")
		mat.set_shader_parameter("soft_object_edges",true)
		await frames()
		var after:=root.get_texture().get_image()
		check(after.save_png(args[0].path_join("v93_after.png"))==OK,"soft actor capture")
		var head:=Vector2i(cam.unproject_position(actor.position+Vector3.UP*1.03))
		var head_errors:=0
		for y in range(-12,13):
			for x in range(-12,13):
				var p:=head+Vector2i(x,y)
				if before.get_pixelv(p)!=after.get_pixelv(p): head_errors+=1
		print("EXPOSED head region differing pixels ",head_errors)
		check(head_errors==0,"exposed head region unchanged")
		mat.set_shader_parameter("optical_debug",40)
		await frames()
		var mask:=root.get_texture().get_image()
		check(mask.save_png(args[0].path_join("v93_edge_debug.png"))==OK,"edge confidence diagnostic")
		mat.set_shader_parameter("optical_debug",27)
		mat.set_shader_parameter("soft_object_edges",false)
		await frames()
		var old:=root.get_texture().get_image()
		mat.set_shader_parameter("soft_object_edges",true)
		await frames()
		var fresh:=root.get_texture().get_image()
		var edge_count:=0
		var interior_count:=0
		var edge_sum:=Vector2.ZERO
		var interior_sum:=Vector2.ZERO
		var changed:=0
		for y in range(0,mask.get_height(),2):
			for x in range(0,mask.get_width(),2):
				var p:=mask.get_pixel(x,y)
				if p.b<0.9 or p.g>0.05: continue
				var a:=old.get_pixel(x,y)
				var b:=fresh.get_pixel(x,y)
				if p.r<0.85:
					edge_count+=1
					edge_sum+=Vector2(a.r,b.r)
				elif p.r>0.98:
					interior_count+=1
					interior_sum+=Vector2(a.r,b.r)
				var c:=before.get_pixel(x,y)
				var d:=after.get_pixel(x,y)
				if maxf(absf(c.r-d.r),maxf(absf(c.g-d.g),absf(c.b-d.b)))>0.015: changed+=1
		print("EDGE samples/old/new ",edge_count,"/",edge_sum," INTERIOR ",interior_count,"/",interior_sum," normal changed ",changed)
		check(edge_count>20 and interior_count>100,"edge and interior isolated on native actor")
		check(edge_sum.y<edge_sum.x*0.85,"edge displacement reduced")
		check(interior_sum.y>interior_sum.x*0.90 and interior_sum.y<interior_sum.x*1.1,"interior displacement retained")
		var after_hash:=hash(after.get_data())
		before=null
		after=null
		mask=null
		old=null
		fresh=null
		var stable:=0
		for i in 8:
			actor.sprite.frame=i%actor.sprite.sprite_frames.get_frame_count("walk_south")
			actor.position=start+Vector3(i*0.035,0,i*0.02)
			cam.position=pose.origin+Vector3(i*0.045,0,i*0.02)
			cam.look_at(focus+Vector3.UP*0.3)
			mat.set_shader_parameter("clock",3.0+float(i)/30.0)
			mat.set_shader_parameter("optical_debug",40)
			await frames()
			var img:=root.get_texture().get_image()
			var valid:=0
			for y in range(0,img.get_height(),4):
				for x in range(0,img.get_width(),4):
					var p:=img.get_pixel(x,y)
					if p.b>0.9 and p.g<0.05 and p.r>0.98: valid+=1
			print("ANIM frame ",i," interior samples ",valid)
			if valid>50: stable+=1
		check(stable==8,"eight moving atlas poses retain interior refraction")
		mat.set_shader_parameter("optical_debug",0)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v93_moving.png"))==OK,"moving capture")
		actor.position=start
		actor.sprite.frame=0
		cam.global_transform=pose
		mat.set_shader_parameter("clock",3.0)
		await frames()
		check(hash(root.get_texture().get_image().get_data())==after_hash,"frozen pose image hash reproduced")
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps=0
		var vp:=root.get_viewport_rid()
		RenderingServer.viewport_set_measure_render_time(vp,true)
		var times: Array[float]=[]
		for enabled in [false,true,false,true]:
			mat.set_shader_parameter("soft_object_edges",enabled)
			await frames()
			var total:=0.0
			var n:=0
			for i in 60:
				await RenderingServer.frame_post_draw
				var ms:=RenderingServer.viewport_get_measured_render_time_gpu(vp)
				if ms>0.0:
					total+=ms
					n+=1
			check(n>=50,"valid GPU samples")
			times.append(total/maxi(n,1))
		print("BENCH V92/V93 ",(times[0]+times[2])*0.5,"/",(times[1]+times[3])*0.5)
		RenderingServer.viewport_set_measure_render_time(vp,false)
	actor.free()
	check(grid.export_state()==state,"hydraulic state unchanged")
	stream.free()
	ctx.free()
	print("V93 ACTOR RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 4: await RenderingServer.frame_post_draw
