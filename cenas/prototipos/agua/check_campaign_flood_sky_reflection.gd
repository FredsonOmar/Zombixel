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
const RIG:=preload("res://codigo/apresentacao/iluminacao/rig_iluminacao_3d.gd")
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
	check(stream.enable_local_flood(at,Vector2i(32,32)),"window enabled")
	var grid=stream.flood_grid
	var adapter=stream.flood_renderer
	for z in range(4,28):
		for x in range(4,28):
			var i:=z*32+x
			if grid.solid[i]==0: grid.inject(i,maxf(0.0,0.3-grid.bed[i])*grid.AREA)
	adapter.refresh_field()
	var state: Dictionary=grid.export_state()
	var owner:=Node3D.new()
	root.add_child(owner)
	var rig:=RIG.new()
	rig.setup(owner)
	var cam:=Camera3D.new()
	root.add_child(cam)
	cam.position=focus+Vector3(5,7,6)
	cam.look_at(focus+Vector3.UP*0.3)
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=10.0
	cam.current=true
	cam.environment=rig.environment
	adapter.set_process(false)
	stream.set_flood_sky_lights(rig.sun,rig.moon)
	var mat: ShaderMaterial=adapter.water_mat
	mat.set_shader_parameter("screen_reflections",false)
	mat.set_shader_parameter("clock",3.0)
	var images: Array[Image]=[]
	var surfaces: Array[Image]=[]
	for sample in [{"minute":380.0,"name":"dawn"},{"minute":720.0,"name":"noon"},{"minute":1060.0,"name":"dusk"},{"minute":0.0,"name":"night"}]:
		rig.set_time(sample.minute)
		adapter.sync_sky_reflection(cam)
		check(mat.get_shader_parameter("sky_reflection_enabled"),sample.name+" sky active")
		check(mat.get_shader_parameter("sky_top")==rig.sky_material.sky_top_color and mat.get_shader_parameter("sky_horizon")==rig.sky_material.sky_horizon_color,sample.name+" real sky colors synchronized")
		check(is_equal_approx(mat.get_shader_parameter("sky_sun_energy"),rig.sun.light_energy if rig.sun.visible else 0.0),sample.name+" sun energy synchronized")
		check(is_equal_approx(mat.get_shader_parameter("sky_moon_energy"),rig.moon.light_energy if rig.moon.visible else 0.0),sample.name+" moon energy synchronized")
		if not args.is_empty():
			mat.set_shader_parameter("optical_debug",0)
			await frames()
			var actual:=root.get_texture().get_image()
			surfaces.append(actual)
			check(actual.save_png(args[0].path_join("v50_"+sample.name+"_surface.png"))==OK,sample.name+" actual water captured")
			mat.set_shader_parameter("optical_debug",13)
			await frames()
			var diagnostic:=root.get_texture().get_image()
			check(diagnostic.save_png(args[0].path_join("v50_"+sample.name+"_sky.png"))==OK,sample.name+" sky contribution captured")
			images.append(diagnostic)
			mat.set_shader_parameter("optical_debug",0)
	if not args.is_empty():
		var day:=images[1]
		var night:=images[3]
		var total_day:=0.0
		var total_night:=0.0
		var n:=0
		for y in range(day.get_height()/3,day.get_height()*2/3):
			for x in range(day.get_width()/3,day.get_width()*2/3):
				var a:=day.get_pixel(x,y)
				var b:=night.get_pixel(x,y)
				total_day+=a.get_luminance()
				total_night+=b.get_luminance()
				n+=1
		print("SKY diagnostic region mean day/night ",total_day/n,"/",total_night/n)
		check(total_day>total_night,"day reflection brighter than night")
		var surface_day:=0.0
		var surface_night:=0.0
		for y in range(day.get_height()/3,day.get_height()*2/3):
			for x in range(day.get_width()/3,day.get_width()*2/3):
				surface_day+=surfaces[1].get_pixel(x,y).get_luminance()
				surface_night+=surfaces[3].get_pixel(x,y).get_luminance()
		print("SURFACE central mean day/night ",surface_day/n,"/",surface_night/n)
		check(surface_day>surface_night,"actual water brighter at noon than midnight")
	rig.set_time(720.0)
	adapter.sync_sky_reflection(cam)
	var original_top: Color=rig.sky_material.sky_top_color
	adapter.sky_reflection.enabled=false
	adapter.sync_sky_reflection(cam)
	check(not mat.get_shader_parameter("sky_reflection_enabled"),"explicit sky fallback disable")
	adapter.sky_reflection.enabled=true
	var no_sky:=Environment.new()
	no_sky.background_mode=Environment.BG_COLOR
	cam.environment=no_sky
	adapter.sync_sky_reflection(cam)
	check(not mat.get_shader_parameter("sky_reflection_enabled"),"unsupported environment falls back")
	cam.environment=rig.environment
	adapter.sync_sky_reflection(cam)
	check(mat.get_shader_parameter("sky_reflection_enabled"),"sky restored")
	check(rig.sky_material.sky_top_color==original_top,"original sky resource untouched")
	check(grid.export_state()==state,"hydraulic state unchanged")
	stream.free()
	owner.free()
	print("V50 SKY RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 8: await RenderingServer.frame_post_draw
