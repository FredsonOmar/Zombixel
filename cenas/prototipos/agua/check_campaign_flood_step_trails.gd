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
	var cell:=Vector2i(16,16)
	var idx: int=cell.y*grid.size.x+cell.x
	var local: Vector2=Vector2(cell)*grid.DX+Vector2.ONE*grid.DX*0.5
	var point:=Vector3(grid.origin.x+local.x,grid.surface_bed(idx),grid.origin.y+local.y)
	var contact: Dictionary=grid.sample_contact(point)
	check(not contact.is_empty(),"wet impact source")
	var original_solid: PackedByteArray=grid.solid.duplicate()
	# Wall immediately ahead of the source, one hydraulic cell wide.
	for y in range(12,21):
		grid.solid[y*grid.size.x+17]=1
	var expected: float=(grid.DX*0.5-0.04)/2.0
	check(absf(fx.splash_stop(local,Vector2(2,0))-expected)<0.0001,"analytic swept column entry")
	check(is_equal_approx(fx.splash_stop(local,Vector2(-2,0)),0.63),"opposite direction remains clear")
	check(is_equal_approx(fx.splash_stop(local,Vector2.ZERO),0.63),"stationary drop clear")
	var emitted: int=fx.emitted
	fx._emit(point,Vector2.RIGHT,contact,true,5.0,0.31)
	var e: Dictionary=fx.effects.back()
	var material: ShaderMaterial=e.node.material_override
	var stops: PackedFloat32Array=material.get_shader_parameter("stop_times")
	var clipped:=0
	for t in stops:
		if t<0.629: clipped+=1
	print("STOP guarded droplets ",clipped," / ",stops.size())
	check(stops.size()==18 and clipped>0 and clipped<18,"per-drop obstacle clipping bounded")
	if not args.is_empty():
		root.use_taa=false
		env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
		cam.position=point+Vector3(0,10,0)
		cam.look_at(point,Vector3.FORWARD)
		cam.size=4.0
		material.set_shader_parameter("diagnostic",true)
		material.set_shader_parameter("guard_splash",false)
		await frames()
		var old:=root.get_texture().get_image()
		check(old.save_png(args[0].path_join("v96_wall_before.png"))==OK,"unguarded spray capture")
		material.set_shader_parameter("guard_splash",true)
		await frames()
		var fresh:=root.get_texture().get_image()
		check(fresh.save_png(args[0].path_join("v96_wall_after.png"))==OK,"guarded spray capture")
		var boundary:=cam.unproject_position(point+Vector3(grid.DX*0.5,0,0)).x
		var crossed:=Vector2i.ZERO
		for y in old.get_height():
			for x in range(ceili(boundary)+2,old.get_width()):
				var p:=old.get_pixel(x,y)
				var q:=fresh.get_pixel(x,y)
				if p.r>0.6 and p.b>0.7 and p.g<0.15: crossed.x+=1
				if q.r>0.6 and q.b>0.7 and q.g<0.15: crossed.y+=1
		print("WALL beyond boundary unguarded/guarded ",crossed)
		check(crossed.x>10 and crossed.y==0,"no visible spray beyond tested solid boundary")
	fx.advance(2.0,empty)
	grid.solid=original_solid.duplicate()
	adapter.refresh_field()
	var strengths: Array[float]=[]
	for speed in [1.8,4.2]:
		fx.emitted=emitted
		fx._emit(point,Vector2.RIGHT,contact,true,speed,0.42)
		fx.sync_waves(mat)
		for item in fx.effects: item.node.visible=false
		if not args.is_empty():
			cam.position=point+Vector3(0,10,0)
			cam.look_at(point,Vector3.FORWARD)
			cam.size=5.0
			mat.set_shader_parameter("optical_debug",41)
			await frames()
			var img:=root.get_texture().get_image()
			var power:=trail_power(img)
			print("TRAIL speed ",speed," power ",power)
			strengths.append(power)
			check(img.save_png(args[0].path_join("v96_trail_"+str(int(speed*10))+".png"))==OK,"trail diagnostic")
			if speed>3.0:
				mat.set_shader_parameter("dynamic_step_wakes",false)
				await frames()
				check(trail_power(root.get_texture().get_image())==0.0,"trail disabled control")
				mat.set_shader_parameter("dynamic_step_wakes",true)
				fx.advance(0.7,empty)
				fx.sync_waves(mat)
				await frames()
				var late:=trail_power(root.get_texture().get_image())
				print("TRAIL late power ",late)
				check(late<power*0.3,"trail dissipates")
		fx.advance(2.0,empty)
		fx.sync_waves(mat)
	if not args.is_empty():
		check(strengths[0]>0 and strengths[1]>strengths[0]*1.4,"running produces stronger optical trail")
		mat.set_shader_parameter("optical_debug",0)
		actor.set_physics_process(true)
		for j in 12: await physics_frame
		actor.network_input={"move":Vector2(0.7071,0.7071),"sprint":true}
		var start:=actor.global_position
		for j in 65:
			await physics_frame
			stream.advance_grass(1.0/60.0,[{"id":"actor","foot":actor.global_position,"velocity":actor.velocity}])
			cam.position=actor.global_position+Vector3(8,8,10)
			cam.look_at(actor.global_position+Vector3.UP*0.3)
			cam.size=12.0
			mirror.update_view(cam,true)
		actor.set_physics_process(false)
		actor.sprite.pause()
		await frames()
		check(actor.global_position.distance_to(start)>1.0 and fx.effects.size()>1,"real sprint creates trail events")
		check(root.get_texture().get_image().save_png(args[0].path_join("v96_run.png"))==OK,"normal gameplay scale capture")
	check(grid.export_state()==state,"hydraulic state unchanged")
	actor.free()
	stream.free()
	ctx.free()
	print("V96 TRAIL RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func trail_power(img: Image) -> float:
	var total:=0.0
	for y in range(0,img.get_height(),2):
		for x in range(0,img.get_width(),2):
			var c:=img.get_pixel(x,y)
			if c.g>0.015 and c.r<0.01 and c.b<0.01: total+=c.srgb_to_linear().g
	return total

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
