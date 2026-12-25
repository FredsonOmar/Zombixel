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
	var fx=adapter.contact_fx
	check(stream.enable_flood_contacts(),"contact system enabled")
	check(stream.configure_flood_reflections(true),"planar reflection enabled")
	stream.set_flood_reflection_actors([actor])
	adapter.refresh_automatic_planar()
	var sid: int=actor.sprite.get_instance_id()
	check(is_instance_valid(adapter.planar) and adapter.planar.sources.has(sid),"native actor registered in planar pass")
	if not is_instance_valid(adapter.planar): quit(1); return
	var mirror=adapter.planar
	var initial: Vector3=actor.position
	var empty: Array[Dictionary]=[]
	var point: Vector3=initial
	var sample: Dictionary=grid.sample_contact(point)
	check(not sample.is_empty() and sample.depth>0.1,"wet source")
	check(mat.shader.code.contains("uniform bool step_foam"),"foam shader active")
	check(mat.shader.code.contains("uniform bool advected_step_foam"),"transport shader active")
	var original_flow: PackedVector2Array=grid.flow.duplicate()
	var idx: int=sample.index
	grid.flow[idx]=Vector2(0,1.0)
	sample=grid.sample_contact(point)
	check(sample.flow==Vector2(0,1.0),"current sampled from hydraulic grid")
	fx._emit(point,Vector2.RIGHT,sample,true,4.2,0.65)
	fx.sync_waves(mat)
	var values: PackedVector4Array=mat.get_shader_parameter("contact_flow")
	check(values[0]==Vector4(0,1,0,0) and mat.get_shader_parameter("contact_flow_active"),"captured current reaches water shader")
	for item in fx.effects: item.node.visible=false
	if not args.is_empty():
		root.use_taa=false
		env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
		cam.position=point+Vector3(0,10,0)
		cam.look_at(point,Vector3.FORWARD)
		cam.size=6.0
		mat.set_shader_parameter("clock",3.0)
		mat.set_shader_parameter("optical_debug",42)
		mat.set_shader_parameter("advected_step_foam",false)
		await frames()
		var old:=root.get_texture().get_image()
		check(old.save_png(args[0].path_join("v98_before.png"))==OK,"stationary foam capture")
		mat.set_shader_parameter("advected_step_foam",true)
		await frames()
		var fresh:=root.get_texture().get_image()
		check(fresh.save_png(args[0].path_join("v98_after.png"))==OK,"transported foam capture")
		var before:=foam_stats(old)
		var after:=foam_stats(fresh)
		var direction: Vector2=(cam.unproject_position(point+Vector3.BACK)-cam.unproject_position(point)).normalized()
		var pixels_per_m:=cam.unproject_position(point+Vector3.BACK).distance_to(cam.unproject_position(point))
		var delta:=Vector2(after.x-before.x,after.y-before.y)
		print("TRANSPORT centroid displacement m ",delta.dot(direction)/pixels_per_m," expected 0.52; power ",before.z,"/",after.z)
		check(before.z>10 and after.z>10 and delta.dot(direction)/pixels_per_m>0.32 and delta.dot(direction)/pixels_per_m<0.72,"foam follows current at matched age")
		check(after.z>before.z*0.35 and after.z<before.z*1.6,"dispersion bounded")
		mat.set_shader_parameter("optical_debug",41)
		mat.set_shader_parameter("advected_step_foam",false)
		await frames()
		var wave_hash:=hash(root.get_texture().get_image().get_data())
		mat.set_shader_parameter("advected_step_foam",true)
		await frames()
		check(hash(root.get_texture().get_image().get_data())==wave_hash,"mechanical wake unaffected by foam transport")
		mat.set_shader_parameter("optical_debug",0)
		cam.position=point+Vector3(8,8,10)
		cam.look_at(point+Vector3.UP*0.3)
		cam.size=12.0
		mirror.update_view(cam,true)
		mat.set_shader_parameter("advected_step_foam",false)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v98_normal_before.png"))==OK,"normal legacy capture")
		mat.set_shader_parameter("advected_step_foam",true)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v98_normal_after.png"))==OK,"normal transported capture")
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps=0
		var vp:=root.get_viewport_rid()
		RenderingServer.viewport_set_measure_render_time(vp,true)
		var times: Array[float]=[]
		for enabled in [false,true,false,true]:
			mat.set_shader_parameter("advected_step_foam",enabled)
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
		print("BENCH V97/V98 ",(times[0]+times[2])*0.5,"/",(times[1]+times[3])*0.5)
		RenderingServer.viewport_set_measure_render_time(vp,false)
	fx.advance(2.0,empty)
	fx.sync_waves(mat)
	check(not mat.get_shader_parameter("contact_flow_active"),"expired current cleared")
	grid.flow=original_flow
	sample=grid.sample_contact(point)
	sample.flow=Vector2.ZERO
	fx._emit(point,Vector2.RIGHT,sample,true,4.2,0.65)
	fx.sync_waves(mat)
	check(not mat.get_shader_parameter("contact_flow_active"),"no-current fast path")
	if not args.is_empty():
		for item in fx.effects: item.node.visible=false
		mat.set_shader_parameter("optical_debug",42)
		mat.set_shader_parameter("advected_step_foam",false)
		await frames()
		var control:=hash(root.get_texture().get_image().get_data())
		mat.set_shader_parameter("advected_step_foam",true)
		await frames()
		check(hash(root.get_texture().get_image().get_data())==control,"still water identical to V97")
	check(grid.export_state()==state,"hydraulic state unchanged after restoring controlled current")
	actor.free()
	stream.free()
	ctx.free()
	print("V98 TRANSPORT RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func foam_stats(img: Image) -> Vector3:
	var total:=0.0
	var weighted:=Vector2.ZERO
	for y in range(0,img.get_height(),2):
		for x in range(0,img.get_width(),2):
			var c:=img.get_pixel(x,y)
			if c.r>0.02 and absf(c.r-c.g)<0.01 and c.b<0.01:
				var w:=c.srgb_to_linear().g
				total+=w
				weighted+=Vector2(x,y)*w
	return Vector3(weighted.x/maxf(total,0.00001),weighted.y/maxf(total,0.00001),total)
func frames() -> void:
	for i in 4: await RenderingServer.frame_post_draw
