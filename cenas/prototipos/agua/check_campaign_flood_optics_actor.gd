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
	var layout= WORLD.new()
	layout.generate(812)
	var at:=Vector2(-1424,-944)
	var stream:=TestStream.new()
	stream.layout=layout
	root.add_child(stream)
	var focus:=Vector3(at.x+8,0,at.y+8)
	stream.refresh(focus)
	check(stream.enable_local_flood(at,Vector2i(32,32)),"stream flood")
	var grid=stream.flood_grid
	for z in range(2,10):
		for x in range(2,18):
			grid.inject(z*32+x,0.1)
	stream.flood_renderer.refresh_field()
	var ctx:=Context.new()
	ctx.stream=stream
	root.add_child(ctx)
	var group:=Node3D.new()
	ctx.add_child(group)
	var actor:=ACTOR.new()
	actor.controlled_locally=false
	actor.position=Vector3(at.x+2.25,0.05,at.y+2.25)
	group.add_child(actor)
	for i in 12: await physics_frame
	check(actor.is_on_floor() and actor.sprite!=null,"original actor collider and atlas loaded")
	actor.network_input={"move":Vector2(0.7071,0.7071)}
	var start: Vector3=actor.position
	for i in 25: await physics_frame
	var baseline: float=actor.position.distance_to(start)
	actor.network_input={}
	actor.position=start
	actor.velocity=Vector3.ZERO
	for i in 8: await physics_frame
	stream.enable_flood_contacts()
	actor.network_input={"move":Vector2(0.7071,0.7071)}
	start=actor.position
	for i in 45:
		await physics_frame
		stream.advance_grass(1.0/60.0,[{"id":"actor","foot":actor.global_position,"velocity":actor.velocity}])
		if i==24:
			var wet_distance: float=actor.position.distance_to(start)
			check(wet_distance>0.1 and wet_distance<baseline*0.8,"actual actor wet vs baseline distance="+str(wet_distance)+"/"+str(baseline))
	actor.network_input={}
	var fx=stream.flood_renderer.contact_fx
	check(fx.emitted>0,"actual physics movement emits contacts="+str(fx.emitted))
	check(absf(grid.diagnostics().error_m3)<0.000001,"no water lost")
	if not args.is_empty():
		var env:=Environment.new()
		env.background_mode=Environment.BG_COLOR
		env.background_color=Color(0.35,0.40,0.45)
		env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color=Color(0.8,0.85,0.9)
		env.ambient_light_energy=0.8
		var world:=WorldEnvironment.new()
		world.environment=env
		root.add_child(world)
		var sun:=DirectionalLight3D.new()
		sun.rotation_degrees=Vector3(-60,-120,0)
		sun.light_energy=1.0
		root.add_child(sun)
		var cam:=Camera3D.new()
		root.add_child(cam)
		var target: Vector3=actor.global_position
		cam.position=target+Vector3(5,8,6)
		cam.look_at(target,Vector3.UP)
		cam.projection=Camera3D.PROJECTION_ORTHOGONAL
		cam.size=5
		cam.current=true
		for i in 5: await RenderingServer.frame_post_draw
		var adapter: Node3D=stream.flood_renderer
		adapter.set_process(false)
		actor.set_physics_process(false)
		adapter.water_mat.set_shader_parameter("stabilized_optics",false)
		for i in 5: await RenderingServer.frame_post_draw
		var old:=root.get_texture().get_image()
		check(old.save_png(args[0].path_join("v38_optics_before.png"))==OK,"baseline capture")
		adapter.water_mat.set_shader_parameter("stabilized_optics",true)
		for i in 5: await RenderingServer.frame_post_draw
		var updated:=root.get_texture().get_image()
		check(updated.save_png(args[0].path_join("v38_optics_after.png"))==OK,"updated capture")
		var b:=bright_pixels(old)
		var a:=bright_pixels(updated)
		check(b>0 and a<b,"near-white pixels old/new=%d/%d"%[b,a])
	ctx.free()
	stream.free()
	print("V38 ACTOR RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)

func bright_pixels(img: Image) -> int:
	var count:=0
	for y in img.get_height():
		for x in img.get_width():
			var c:=img.get_pixel(x,y)
			if minf(c.r,minf(c.g,c.b))>0.95: count+=1
	return count
