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
	var powers: Array[float]=[]
	for speed in [1.8,4.2]:
		fx._emit(point,Vector2.RIGHT,sample,true,speed,0.42)
		fx.sync_waves(mat)
		for item in fx.effects: item.node.visible=false
		if not args.is_empty():
			root.use_taa=false
			env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
			cam.position=point+Vector3(0,10,0)
			cam.look_at(point,Vector3.FORWARD)
			cam.size=6.0
			mat.set_shader_parameter("optical_debug",42)
			await frames()
			var img:=root.get_texture().get_image()
			var power:=foam_power(img)
			powers.append(power)
			print("FOAM speed ",speed," power ",power)
			check(img.save_png(args[0].path_join("v97_foam_"+str(int(speed*10))+".png"))==OK,"isolated foam capture")
			if speed>3.0:
				mat.set_shader_parameter("step_foam",false)
				await frames()
				check(foam_power(root.get_texture().get_image())==0.0,"no foam when disabled")
				mat.set_shader_parameter("step_foam",true)
				fx.advance(0.7,empty)
				fx.sync_waves(mat)
				await frames()
				var late:=foam_power(root.get_texture().get_image())
				print("FOAM late ",late)
				check(late<power*0.4,"foam dissipates")
		fx.advance(2.0,empty)
		fx.sync_waves(mat)
	if not args.is_empty():
		check(powers[0]>0 and powers[1]>powers[0]*1.4,"running creates stronger foam")
		await frames()
		check(foam_power(root.get_texture().get_image())==0.0,"expired foam disappears")
		mat.set_shader_parameter("optical_debug",0)
		actor.set_physics_process(true)
		for j in 12: await physics_frame
		actor.network_input={"move":Vector2(0.7071,0.7071),"sprint":true}
		var start: Vector3=actor.global_position
		for j in 65:
			await physics_frame
			stream.advance_grass(1.0/60.0,[{"id":"actor","foot":actor.global_position,"velocity":actor.velocity}])
			cam.position=actor.global_position+Vector3(8,8,10)
			cam.look_at(actor.global_position+Vector3.UP*0.3)
			cam.size=12.0
			mirror.update_view(cam,true)
		actor.set_physics_process(false)
		actor.sprite.pause()
		check(actor.global_position.distance_to(start)>1.0 and fx.effects.size()>1,"real sprint produces events")
		mat.set_shader_parameter("step_foam",false)
		await frames()
		var old:=root.get_texture().get_image()
		check(old.save_png(args[0].path_join("v97_run_before.png"))==OK,"run baseline")
		mat.set_shader_parameter("step_foam",true)
		await frames()
		var fresh:=root.get_texture().get_image()
		check(fresh.save_png(args[0].path_join("v97_run_after.png"))==OK,"run foam")
		var changed:=0
		for y in fresh.get_height():
			for x in fresh.get_width():
				var p:=old.get_pixel(x,y)
				var q:=fresh.get_pixel(x,y)
				if maxf(absf(p.r-q.r),maxf(absf(p.g-q.g),absf(p.b-q.b)))>0.015: changed+=1
		print("RUN changed pixels ",changed)
		check(changed>100,"foam visible at normal camera scale")
	check(grid.export_state()==state,"hydraulic state unchanged")
	actor.free()
	stream.free()
	ctx.free()
	print("V97 FOAM RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func foam_power(img: Image) -> float:
	var total:=0.0
	for y in range(0,img.get_height(),2):
		for x in range(0,img.get_width(),2):
			var c:=img.get_pixel(x,y)
			if c.r>0.02 and absf(c.r-c.g)<0.01 and c.b<0.01: total+=c.srgb_to_linear().g
	return total
func frames() -> void:
	for i in 4: await RenderingServer.frame_post_draw
