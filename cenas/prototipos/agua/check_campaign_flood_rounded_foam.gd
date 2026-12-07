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
	check(mat.shader.code.contains("uniform bool rounded_step_foam"),"rounded foam shader active")
	var original_flow: PackedVector2Array=grid.flow.duplicate()
	fill_current(grid,Vector2.ZERO)
	sample=grid.sample_contact(point)
	fx._emit(point,Vector2.RIGHT,sample,true,4.2,0.42)
	fx.sync_waves(mat)
	for item in fx.effects: item.node.visible=false
	if not args.is_empty():
		root.use_taa=false
		env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
		cam.position=point+Vector3(0,10,0)
		cam.look_at(point,Vector3.FORWARD)
		cam.size=4.0
		mat.set_shader_parameter("clock",3.0)
		mat.set_shader_parameter("optical_debug",42)
		mat.set_shader_parameter("rounded_step_foam",false)
		await frames()
		var old:=root.get_texture().get_image()
		check(old.save_png(args[0].path_join("v100_rails.png"))==OK,"legacy foam diagnostic")
		mat.set_shader_parameter("rounded_step_foam",true)
		await frames()
		var fresh:=root.get_texture().get_image()
		check(fresh.save_png(args[0].path_join("v100_patches.png"))==OK,"rounded foam diagnostic")
		var before:=shape_stats(old,cam,point)
		var after:=shape_stats(fresh,cam,point)
		print("SHAPE total/central/outer old=",before," new=",after)
		check(before.x>10 and after.x>before.x*0.5 and after.x<before.x*1.5,"foam coverage remains bounded")
		check(after.y/after.x>before.y/before.x+0.12,"central patches break paired rails")
		check(after.z/after.x<before.z/before.x*0.8,"outer rail contribution decreases")
		mat.set_shader_parameter("optical_debug",41)
		mat.set_shader_parameter("rounded_step_foam",false)
		await frames()
		var old_hash:=hash(root.get_texture().get_image().get_data())
		mat.set_shader_parameter("rounded_step_foam",true)
		await frames()
		check(hash(root.get_texture().get_image().get_data())==old_hash,"mechanical wake unchanged")
		mat.set_shader_parameter("optical_debug",0)
	fx.advance(2.0,empty)
	fx.sync_waves(mat)

	# Four native actors, actual physics, independent track IDs.
	var actors: Array=[actor]
	for i in 3:
		var other:=ACTOR.new()
		other.controlled_locally=false
		other.position=initial+Vector3(-1.4*(i+1),0,0)
		group.add_child(other)
		other.set_physics_process(false)
		actors.append(other)
	for item in actors: item.set_physics_process(true)
	for i in 12: await physics_frame
	fill_current(grid,Vector2(0.45,0.60))
	stream.set_flood_reflection_actors(actors)
	var starts: Array[Vector3]=[]
	for item in actors:
		starts.append(item.global_position)
		item.network_input={"move":Vector2(0.7071,0.7071),"sprint":true}
	var peak:=0
	var emitted: int=fx.emitted
	for i in 75:
		await physics_frame
		var samples: Array[Dictionary]=[]
		for j in actors.size():
			var item=actors[j]
			samples.append({"id":str(j),"foot":item.global_position,"velocity":item.velocity})
		stream.advance_grass(1.0/60.0,samples)
		peak=maxi(peak,int(mat.get_shader_parameter("contact_count")))
	for item in actors:
		item.network_input={}
		item.set_physics_process(false)
		item.sprite.pause()
	var moved:=0
	for j in actors.size():
		if actors[j].global_position.distance_to(starts[j])>1.0: moved+=1
	print("MULTI actors moved ",moved," emitted ",fx.emitted-emitted," peak ",peak," active ",fx.effects.size())
	check(moved==4 and fx.tracks.size()==4,"four native actors with separate tracks")
	check(peak==16 and fx.effects.size()<=64,"bounded active event budget reached")
	if not args.is_empty():
		mat.set_shader_parameter("optical_debug",0)
		cam.position=focus+Vector3(8,8,10)
		cam.look_at(focus+Vector3.UP*0.3)
		cam.size=12.0
		mirror.update_view(cam,true)
		mat.set_shader_parameter("rounded_step_foam",false)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v100_multi_before.png"))==OK,"multi actor baseline")
		mat.set_shader_parameter("rounded_step_foam",true)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v100_multi_after.png"))==OK,"multi actor integrated")
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps=0
		var vp:=root.get_viewport_rid()
		RenderingServer.viewport_set_measure_render_time(vp,true)
		var times: Array[float]=[]
		for enabled in [false,true,false,true]:
			mat.set_shader_parameter("rounded_step_foam",enabled)
			await frames()
			var total:=0.0
			var n:=0
			for i in 60:
				await RenderingServer.frame_post_draw
				var ms:=RenderingServer.viewport_get_measured_render_time_gpu(vp)
				if ms>0.0: total+=ms; n+=1
			check(n>=50,"valid GPU samples")
			times.append(total/maxi(n,1))
		print("BENCH 16 events V99/V100 ",(times[0]+times[2])*0.5,"/",(times[1]+times[3])*0.5)
		RenderingServer.viewport_set_measure_render_time(vp,false)
	fx.advance(2.0,empty)
	fx.sync_waves(mat)
	grid.flow=original_flow
	check(grid.export_state()==state,"hydraulic state unchanged after restoring fixture")
	for item in actors: item.free()
	stream.free()
	ctx.free()
	print("V100 PATCH RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func fill_current(grid,v: Vector2) -> void:
	for i in grid.flow.size():
		grid.flow[i]=v if grid.solid[i]==0 and grid.water[i]/grid.AREA>=0.002 else Vector2.ZERO

func shape_stats(img: Image,cam: Camera3D,point: Vector3) -> Vector3:
	var origin:=cam.unproject_position(point)
	var side_px:=cam.unproject_position(point+Vector3.BACK)-origin
	var axis:=side_px.normalized()
	var total:=Vector3.ZERO
	for y in range(0,img.get_height(),2):
		for x in range(0,img.get_width(),2):
			var c:=img.get_pixel(x,y)
			if c.r<0.02 or absf(c.r-c.g)>0.01 or c.b>0.01: continue
			var w:=c.srgb_to_linear().g
			var side:=absf((Vector2(x,y)-origin).dot(axis))/side_px.length()
			total.x+=w
			if side<0.14: total.y+=w
			if side>0.26: total.z+=w
	return total
func frames() -> void:
	for i in 4: await RenderingServer.frame_post_draw
