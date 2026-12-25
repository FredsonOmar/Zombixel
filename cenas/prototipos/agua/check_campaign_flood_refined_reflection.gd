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
	for z in range(8,24):
		for x in range(4,28):
			var i:=z*32+x
			if grid.solid[i]==0:
				var h:=0.16 if x<16 else 0.36
				grid.inject(i,maxf(0.0,h-grid.bed[i])*grid.AREA)
	adapter.refresh_field()
	var state: Dictionary=grid.export_state()
	var cam:=Camera3D.new()
	root.add_child(cam)
	cam.position=focus+Vector3(5,8,6)
	cam.look_at(focus+Vector3.UP*0.26)
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=12
	cam.current=true
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color(0.4,0.5,0.6)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color(0.8,0.9,1.0)
	env.ambient_light_energy=0.7
	cam.environment=env
	var forward: Vector3=-cam.global_basis.z
	forward.y=-forward.y
	var holder: Node3D=stream.chunks[layout.chunk_key(Vector2(focus.x,focus.z))]
	for slot in 2:
		var marker:=MeshInstance3D.new()
		var box:=BoxMesh.new()
		box.size=Vector3(2.0,2.4,2.0)
		marker.mesh=box
		var mat:=StandardMaterial3D.new()
		mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.albedo_color=Color(0.95,0.05,0.02) if slot==0 else Color(0.03,0.85,0.12)
		marker.material_override=mat
		holder.add_child(marker)
		marker.global_position=focus+Vector3(-3.0 if slot==0 else 3.0,0.16 if slot==0 else 0.36,0)+forward*8.0
	var sun:=DirectionalLight3D.new()
	root.add_child(sun)
	sun.rotation_degrees=Vector3(-55,35,0)
	sun.light_energy=0.8
	sun.light_specular=0.6
	sun.light_angular_distance=0.75
	stream.configure_flood_reflections(true,sun)
	adapter.refresh_automatic_planar()
	var ready: bool=is_instance_valid(adapter.planar) and is_instance_valid(adapter.secondary_planar)
	check(ready,"automatic selection of two levels")
	if not ready:
		quit(1)
		return
	adapter.set_process(false)
	adapter.planar.update_view(cam,true)
	adapter.secondary_planar.update_view(cam,true)
	check(adapter.planar.sources.size()+adapter.secondary_planar.sources.size()<=64,"combined mesh budget")
	check(absf(adapter.planar.plane_y-adapter.secondary_planar.plane_y)>0.15,"separated levels")
	check(adapter.planar.proxy_sun.light_specular==sun.light_specular and adapter.planar.proxy_sun.light_angular_distance==sun.light_angular_distance,"light parameters synchronized")
	sun.light_energy=0.22
	sun.light_color=Color(0.6,0.7,0.9)
	env.ambient_light_energy=0.3
	adapter.planar.update_view(cam,true)
	check(adapter.planar.proxy_sun.light_energy==sun.light_energy and adapter.planar.proxy_sun.light_color==sun.light_color and adapter.planar.mirror.environment.ambient_light_energy==env.ambient_light_energy,"changed lighting synchronized")
	sun.light_energy=0.8
	sun.light_color=Color.WHITE
	env.ambient_light_energy=0.7
	adapter.planar.update_view(cam,true)
	adapter.secondary_planar.update_view(cam,true)
	if not args.is_empty():
		var mat: ShaderMaterial=adapter.water_mat
		mat.set_shader_parameter("screen_reflections",false)
		mat.set_shader_parameter("clock",3.0)
		mat.set_shader_parameter("optical_debug",10)
		await frames()
		var mask:=root.get_texture().get_image()
		mat.set_shader_parameter("optical_debug",0)
		for rain in [0.0,90.0]:
			var tag: String="calm" if rain==0.0 else "rain"
			mat.set_shader_parameter("rain_mm_h",rain)
			mat.set_shader_parameter("refined_reflection",false)
			await frames()
			var before:=root.get_texture().get_image()
			check(before.save_png(args[0].path_join("v49_"+tag+"_before.png"))==OK,tag+" baseline capture")
			mat.set_shader_parameter("planar_enabled",false)
			mat.set_shader_parameter("planar_enabled_secondary",false)
			await frames()
			var old_off:=root.get_texture().get_image()
			mat.set_shader_parameter("planar_enabled",true)
			mat.set_shader_parameter("planar_enabled_secondary",true)
			mat.set_shader_parameter("refined_reflection",true)
			await frames()
			var after:=root.get_texture().get_image()
			check(after.save_png(args[0].path_join("v49_"+tag+"_after.png"))==OK,tag+" refined capture")
			mat.set_shader_parameter("planar_enabled",false)
			mat.set_shader_parameter("planar_enabled_secondary",false)
			await frames()
			var off:=root.get_texture().get_image()
			var changes:=0
			var near_white:=0
			var before_diff:=0.0
			var after_diff:=0.0
			var samples:=0
			for y in after.get_height():
				for x in after.get_width():
					var a:=before.get_pixel(x,y)
					var b:=after.get_pixel(x,y)
					if absf(a.r-b.r)+absf(a.g-b.g)+absf(a.b-b.b)>0.015: changes+=1
					if minf(b.r,minf(b.g,b.b))>0.95: near_white+=1
					if magenta(mask.get_pixel(x,y)):
						var c:=off.get_pixel(x,y)
						var old_c:=old_off.get_pixel(x,y)
						before_diff+=absf(a.r-old_c.r)+absf(a.g-old_c.g)+absf(a.b-old_c.b)
						after_diff+=absf(b.r-c.r)+absf(b.g-c.g)+absf(b.b-c.b)
						samples+=1
			check(changes>100,tag+" changed pixels="+str(changes))
			print("OPTICS ",tag," mean RGB difference to respective off old/new=",before_diff/maxi(samples,1),"/",after_diff/maxi(samples,1)," white=",near_white)
			check(near_white==0,tag+" no nearly white pixels")
			check(after_diff>before_diff,tag+" stronger measured planar contrast")
			mat.set_shader_parameter("planar_enabled",true)
			mat.set_shader_parameter("planar_enabled_secondary",true)
		mat.set_shader_parameter("optical_debug",12)
		mat.set_shader_parameter("rain_mm_h",0.0)
		await frames()
		var dry:=root.get_texture().get_image()
		mat.set_shader_parameter("rain_mm_h",90.0)
		await frames()
		var wet:=root.get_texture().get_image()
		var changes:=0
		for y in wet.get_height():
			for x in wet.get_width():
				if wet.get_pixel(x,y).r-dry.get_pixel(x,y).r>0.2: changes+=1
		check(changes>1000,"rain increases roughness driver pixels="+str(changes))
		mat.set_shader_parameter("optical_debug",0)
		mat.set_shader_parameter("rain_mm_h",0.0)

	check(grid.export_state()==state,"render does not change hydraulic state")
	stream.free()
	print("V49 OPTICS RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 6: await RenderingServer.frame_post_draw
func magenta(c: Color) -> bool:
	return c.r>0.7 and c.b>0.7 and c.g<0.15
