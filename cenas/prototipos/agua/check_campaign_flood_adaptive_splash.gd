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
	var contact: Dictionary=grid.sample_contact(initial)
	check(not contact.is_empty() and contact.depth>0.2,"deep contact fixture")
	var emitted: int=fx.emitted
	var counts: Array[int]=[]
	var depths: Array[float]=[0.025,0.3,0.3]
	var speeds: Array[float]=[1.8,1.8,4.2]
	cam.size=6.0
	for k in 3:
		var sample: Dictionary=contact.duplicate()
		sample.depth=depths[k]
		fx.emitted=emitted
		fx._emit(initial+Vector3(1,0,0),Vector2.RIGHT,sample,true,speeds[k],0.27)
		var e: Dictionary=fx.effects.back()
		var material: ShaderMaterial=e.node.material_override
		check(is_equal_approx(material.get_shader_parameter("impact_speed"),speeds[k]) and is_equal_approx(material.get_shader_parameter("impact_depth"),depths[k]),"impact inputs reach shader "+str(k))
		check(e.node.multimesh.instance_count==18,"bounded droplet count "+str(k))
		if not args.is_empty():
			root.use_taa=false
			material.set_shader_parameter("diagnostic",true)
			await frames()
			var img:=root.get_texture().get_image()
			var n:=color_count(img,2)
			print("SPRAY case ",k," samples ",n)
			counts.append(n)
			check(img.save_png(args[0].path_join("v95_spray_"+str(k)+".png"))==OK,"spray diagnostic "+str(k))
			material.set_shader_parameter("diagnostic",false)
			await frames()
			check(root.get_texture().get_image().save_png(args[0].path_join("v95_normal_"+str(k)+".png"))==OK,"normal spray "+str(k))
		fx.advance(2.0,empty)
		fx.sync_waves(mat)
	if not args.is_empty():
		check(counts[1]>counts[0] and counts[2]>counts[1],"deep and fast impacts increase visible spray at matched age")
		var thin: Dictionary=contact.duplicate()
		thin.depth=0.025
		fx.emitted=emitted
		fx._emit(initial+Vector3(1,0,0),Vector2.RIGHT,thin,true,1.8,0.12)
		fx.effects.back().node.material_override.set_shader_parameter("diagnostic",true)
		await frames()
		var early:=root.get_texture().get_image()
		var early_count:=color_count(early,2)
		print("THIN early samples ",early_count)
		check(early_count>0,"shallow spray visible early in flight")
		check(early.save_png(args[0].path_join("v95_thin_early.png"))==OK,"shallow early capture")
		fx.advance(2.0,empty)
		fx.sync_waves(mat)
	var run_speed:=Vector2.ZERO
	var impacts:=Vector2.ZERO
	for k in 2:
		actor.set_physics_process(false)
		actor.position=initial
		actor.velocity=Vector3.ZERO
		actor.network_input={}
		fx.advance(2.0,empty)
		fx.sync_waves(mat)
		actor.set_physics_process(true)
		for j in 12: await physics_frame
		actor.network_input={"move":Vector2(0.7071,0.7071),"sprint":k==1}
		var start_count: int=fx.emitted
		var speed_sum:=0.0
		var speed_n:=0
		var captured:=false
		for j in 65:
			await physics_frame
			stream.advance_grass(1.0/60.0,[{"id":"actor","foot":actor.global_position,"velocity":actor.velocity}])
			cam.position=actor.global_position+Vector3(8,8,10)
			cam.look_at(actor.global_position+Vector3.UP*0.3)
			cam.size=12.0
			mirror.update_view(cam,true)
			if j>10:
				speed_sum+=Vector2(actor.velocity.x,actor.velocity.z).length()
				speed_n+=1
			if not args.is_empty() and not captured and not fx.effects.is_empty() and fx.effects[0].age>0.16:
				captured=true
				actor.set_physics_process(false)
				await frames()
				check(root.get_texture().get_image().save_png(args[0].path_join("v95_"+("sprint" if k==1 else "walk")+".png"))==OK,"physical motion capture")
				actor.set_physics_process(true)
		run_speed[k]=speed_sum/maxi(speed_n,1)
		impacts[k]=fx.emitted-start_count
		actor.network_input={}
		actor.set_physics_process(false)
		if not args.is_empty(): check(captured,"motion checkpoint reached")
	print("PHYSICAL walk/run speed ",run_speed," impacts ",impacts)
	check(run_speed.y>run_speed.x*1.3 and impacts.y>=impacts.x,"actual sprint increases impact speed")
	check(grid.export_state()==state,"visual contacts preserve hydraulic state")
	actor.free()
	stream.free()
	ctx.free()
	print("V95 SPLASH RESULT checks=",checks," failures=",failures)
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
