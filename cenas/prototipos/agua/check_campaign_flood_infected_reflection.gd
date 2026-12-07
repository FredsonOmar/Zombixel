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
			if grid.solid[i]==0: grid.inject(i,maxf(0.0,0.16-grid.bed[i])*grid.AREA)
	adapter.refresh_field()
	var state: Dictionary=grid.export_state()
	var ctx:=Context.new()
	ctx.stream=stream
	root.add_child(ctx)
	var group:=Node3D.new()
	ctx.add_child(group)
	var actor:=ACTOR.new()
	actor.controlled_locally=false
	actor.actor_kind="infected"
	actor.is_player=false
	actor.infected_type="walker"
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
	check(stream.configure_flood_reflections(true),"automatic reflection mode")
	stream.set_flood_reflection_actors([actor])
	adapter.refresh_automatic_planar()
	var sid: int=actor.sprite.get_instance_id()
	var ready: bool=is_instance_valid(adapter.planar) and adapter.planar.sources.has(sid)
	check(ready,"actor outside chunk hierarchy registered automatically")
	if not ready:
		quit(1)
		return
	adapter.set_process(false)
	var mirror=adapter.planar
	for id in mirror.sources.keys():
		if id!=sid: mirror.remove_source(id)
	var proxy: MeshInstance3D=mirror.sources[sid].proxy
	var mat: ShaderMaterial=proxy.material_override
	actor.sprite.pause()
	actor.sprite.animation="walk_south"
	actor.sprite.frame=0
	mirror.update_view(cam,true)
	check(proxy.visible,"sprite proxy visible")
	var uv0: Vector4=mat.get_shader_parameter("atlas_region")
	actor.sprite.frame=1
	mirror.update_view(cam,true)
	var uv1: Vector4=mat.get_shader_parameter("atlas_region")
	check(uv0!=uv1,"animation frame updates atlas region")
	check(mat.get_shader_parameter("water_level")==mirror.plane_y,"fragment clipping uses correct plane")
	var previous:=proxy.global_position
	actor.position.x+=0.5
	mirror.update_view(cam,true)
	check(absf(proxy.global_position.x-previous.x-0.5)<0.001,"proxy follows actor movement")
	actor.sprite.modulate=Color(0.7,0.8,0.9)
	mirror.update_view(cam,true)
	check(mat.get_shader_parameter("tint")==actor.sprite.modulate,"actor tint synchronized")
	actor.sprite.visible=false
	mirror.update_view(cam,true)
	check(not proxy.visible,"hidden actor excluded")
	actor.sprite.visible=true
	actor.sprite.modulate=Color.WHITE
	actor.sprite.frame=0
	mirror.update_view(cam,true)
	if not args.is_empty():
		await frames()
		var first: Image=mirror.view.get_texture().get_image()
		var n0:=opaque(first)
		check(n0>100,"actual actor reflection pixels="+str(n0))
		check(first.save_png(args[0].path_join("v48_infected_mirror_frame0.png"))==OK,"first reflected frame captured")
		actor.sprite.frame=1
		mirror.update_view(cam,true)
		await frames()
		var second: Image=mirror.view.get_texture().get_image()
		var diff:=0
		for y in first.get_height():
			for x in first.get_width():
				var a:=first.get_pixel(x,y)
				var b:=second.get_pixel(x,y)
				if absf(a.a-b.a)+absf(a.r-b.r)+absf(a.g-b.g)+absf(a.b-b.b)>0.08: diff+=1
		check(diff>20,"animated reflection pixel changes="+str(diff))
		check(second.save_png(args[0].path_join("v48_infected_mirror_frame1.png"))==OK,"second reflected frame captured")
		adapter.water_mat.set_shader_parameter("screen_reflections",false)
		adapter.water_mat.set_shader_parameter("optical_debug",10)
		await frames()
		var diagnostic:=root.get_texture().get_image()
		var n:=0
		for y in diagnostic.get_height():
			for x in diagnostic.get_width():
				var c:=diagnostic.get_pixel(x,y)
				if c.r>0.7 and c.b>0.7 and c.g<0.15: n+=1
		check(n>20,"actor reflected on water surface pixels="+str(n))
		diagnostic.save_png(args[0].path_join("v48_infected_surface_debug.png"))
		adapter.water_mat.set_shader_parameter("optical_debug",0)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v48_infected_surface.png"))==OK,"actor water capture")
		actor.position.y-=4.0
		mirror.update_view(cam,true)
		await frames()
		check(opaque(mirror.view.get_texture().get_image())==0,"fully submerged sprite clipped")
		actor.position.y+=4.0
	actor.free()
	mirror.update_view(cam,true)
	check(not mirror.sources.has(sid),"destroyed sprite proxy removed")
	check(grid.export_state()==state,"hydraulic state unchanged")
	stream.free()
	ctx.free()
	print("V48 INFECTED RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 6: await RenderingServer.frame_post_draw
func opaque(img: Image) -> int:
	var n:=0
	for y in img.get_height():
		for x in img.get_width():
			if img.get_pixel(x,y).a>0.8: n+=1
	return n
