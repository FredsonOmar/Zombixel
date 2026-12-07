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
	# Verify sample-rate independence with the same linear capsule trajectory.
	var traces: Array=[]
	var empty: Array[Dictionary]=[]
	for steps in [2,4,40]:
		fx.advance(0.01,empty)
		for e in fx.effects: e.node.free()
		fx.effects.clear()
		for i in range(steps+1):
			var p:=initial+Vector3(1.93*float(i)/steps,0,0)
			stream.advance_grass(0.8/steps,[{"id":"stride","foot":p,"velocity":Vector3(2.4125,0,0)}])
		var trace: Array=[]
		for e in fx.effects: trace.append(Vector4(e.node.position.x,e.node.position.z,e.age,e.strength))
		traces.append(trace)
	print("STRIDE coarse/mid/fine ",traces[0],"/",traces[1],"/",traces[2])
	check(traces[0].size()==4 and traces[1].size()==4 and traces[2].size()==4,"four impacts at all three sampling rates including two strides per sample")
	var position_error:=0.0
	var age_error:=0.0
	for trace in [traces[0],traces[1]]:
		if trace.size()!=traces[2].size():
			position_error=INF
			age_error=INF
			continue
		for i in trace.size():
			var p: Vector4=trace[i]
			var q: Vector4=traces[2][i]
			position_error=maxf(position_error,Vector2(p.x-q.x,p.y-q.y).length())
			age_error=maxf(age_error,absf(p.z-q.z))
	print("STRIDE max position m/time s difference ",position_error,"/",age_error)
	check(position_error<0.002 and age_error<0.002,"substep impact positions and ages stable")
	fx.advance(2.0,empty)
	fx.sync_waves(mat)
	check(fx.effects.is_empty(),"controlled impacts expire")
	# Real CharacterBody3D motion, not manually translated actor poses.
	actor.set_physics_process(true)
	actor.sprite.play("walk_south")
	for i in 12: await physics_frame
	check(actor.is_on_floor(),"native actor grounded")
	var start: Vector3=actor.global_position
	var first_count: int=fx.emitted
	var synced:=0
	var peak:=0
	var atlas_regions: Dictionary={}
	var proxy: MeshInstance3D=mirror.sources[sid].proxy
	var proxy_mat: ShaderMaterial=proxy.material_override
	actor.network_input={"move":Vector2(0.7071,0.7071)}
	cam.size=5.0
	var frozen:=false
	for i in 100:
		await physics_frame
		stream.advance_grass(1.0/60.0,[{"id":"actor","foot":actor.global_position,"velocity":actor.velocity}])
		var p: Vector3=actor.global_position
		cam.position=p+Vector3(5,5,6)
		cam.look_at(p+Vector3.UP*0.3)
		mirror.update_view(cam,true)
		atlas_regions[str(proxy_mat.get_shader_parameter("atlas_region"))]=true
		var n: int=mat.get_shader_parameter("contact_count")
		peak=maxi(peak,n)
		if proxy.global_position.distance_to(actor.sprite.global_position)<0.01 and n==mini(fx.effects.size(),16): synced+=1
		if not args.is_empty() and not frozen and n>=2 and fx.effects.back().age>0.12:
			frozen=true
			actor.set_physics_process(false)
			actor.sprite.pause()
			root.use_taa=false
			env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
			mat.set_shader_parameter("clock",3.0)
			await frames()
			check(root.get_texture().get_image().save_png(args[0].path_join("v94_walk.png"))==OK,"integrated walking capture")
			mat.set_shader_parameter("optical_debug",4)
			await frames()
			var wave:=root.get_texture().get_image()
			check(wave.save_png(args[0].path_join("v94_wave_debug.png"))==OK,"contact wave capture")
			var wave_hits:=color_count(wave,1)
			print("WAVE samples ",wave_hits)
			check(wave_hits>100,"contact wave pixels visible")
			wave=null
			mat.set_shader_parameter("optical_debug",39)
			await frames()
			var refracted:=root.get_texture().get_image()
			var refraction_hits:=color_count(refracted,2)
			print("REFRACTION samples ",refraction_hits)
			check(refraction_hits>100,"submerged actor refraction visible")
			refracted=null
			mat.set_shader_parameter("optical_debug",10)
			await frames()
			var reflected:=root.get_texture().get_image()
			var reflection_hits:=color_count(reflected,2)
			print("REFLECTION samples ",reflection_hits)
			check(reflection_hits>100,"planar reflection pixels visible")
			reflected=null
			mat.set_shader_parameter("optical_debug",0)
			for e in fx.effects: e.node.material_override.set_shader_parameter("diagnostic",true)
			await frames()
			var drops:=root.get_texture().get_image()
			check(drops.save_png(args[0].path_join("v94_drops_debug.png"))==OK,"splash capture")
			var drop_hits:=color_count(drops,2)
			print("DROPS samples ",drop_hits)
			check(drop_hits>10,"ballistic splash pixels visible")
			drops=null
			for e in fx.effects: e.node.material_override.set_shader_parameter("diagnostic",false)
			actor.set_physics_process(true)
			actor.sprite.play()
	actor.network_input={}
	print("WALK distance ",actor.global_position.distance_to(start)," events ",fx.emitted-first_count," peak ",peak," synced ",synced," atlas regions ",atlas_regions.size())
	check(actor.global_position.distance_to(start)>0.6,"actual capsule traverses water")
	check(fx.emitted-first_count>=2 and peak>=2,"physical footsteps produce bounded events")
	check(synced>=95,"reflection and wave state synchronized per sample")
	check(atlas_regions.size()>1,"real walk animation advances")
	if not args.is_empty(): check(frozen,"integrated visual checkpoint reached")
	actor.set_physics_process(false)
	actor.sprite.pause()
	var emitted: int=fx.emitted
	for i in 100:
		stream.advance_grass(1.0/60.0,[{"id":"actor","foot":actor.global_position,"velocity":Vector3.ZERO}])
	check(fx.emitted==emitted and fx.effects.is_empty() and mat.get_shader_parameter("contact_count")==0,"stationary actor stops emission and waves expire")
	check(grid.export_state()==state,"hydraulic state unchanged")
	actor.free()
	stream.free()
	ctx.free()
	print("V94 WALK RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func color_count(img: Image,kind: int) -> int:
	var n:=0
	for y in range(0,img.get_height(),2):
		for x in range(0,img.get_width(),2):
			var c:=img.get_pixel(x,y)
			if kind==1 and c.g>0.7 and c.r<0.15 and c.b<0.15: n+=1
			elif kind==2 and c.r>0.6 and c.b>0.7 and c.g<0.15: n+=1
	return n
func frames() -> void:
	for i in 4: await RenderingServer.frame_post_draw
