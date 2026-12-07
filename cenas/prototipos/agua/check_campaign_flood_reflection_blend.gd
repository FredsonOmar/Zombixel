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
	stream.configure_flood_reflections(true)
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
	if not args.is_empty():
		var mat: ShaderMaterial=adapter.water_mat
		mat.set_shader_parameter("screen_reflections",false)
		mat.set_shader_parameter("optical_debug",30)
		mat.set_shader_parameter("natural_reflection",false)
		root.use_taa=false
		await frames()
		var old_radiance:=root.get_texture().get_image()
		mat.set_shader_parameter("natural_reflection",true)
		await frames()
		var new_radiance:=root.get_texture().get_image()
		check(old_radiance.save_png(args[0].path_join("v82_planar_old.png"))==OK and new_radiance.save_png(args[0].path_join("v82_planar_new.png"))==OK,"controlled reflection radiance captures")
		var changed:=0
		for y in old_radiance.get_height():
			for x in old_radiance.get_width():
				var a:=old_radiance.get_pixel(x,y)
				var b:=new_radiance.get_pixel(x,y)
				if maxf(absf(a.r-b.r),maxf(absf(a.g-b.g),absf(a.b-b.b)))>0.025: changed+=1
		print("PLANAR RADIANCE changed pixels ",changed)
		check(changed>100,"reflection radiance differs on contrasting markers")
		mat.set_shader_parameter("screen_reflections",false)
		mat.set_shader_parameter("optical_debug",10)
		await frames()
		var both:=root.get_texture().get_image()
		check(both.save_png(args[0].path_join("v82_dual_both_debug.png"))==OK,"both planes diagnostic capture")
		mat.set_shader_parameter("planar_enabled_secondary",false)
		await frames()
		var first:=root.get_texture().get_image()
		mat.set_shader_parameter("planar_enabled",false)
		mat.set_shader_parameter("planar_enabled_secondary",true)
		await frames()
		var second:=root.get_texture().get_image()
		mat.set_shader_parameter("planar_enabled_secondary",false)
		await frames()
		var off:=root.get_texture().get_image()
		var counts:=Vector4i.ZERO
		var overlap:=0
		var mismatch:=0
		for y in both.get_height():
			for x in both.get_width():
				var a:=magenta(first.get_pixel(x,y))
				var b:=magenta(second.get_pixel(x,y))
				var c:=magenta(both.get_pixel(x,y))
				if a: counts.x+=1
				if b: counts.y+=1
				if c: counts.z+=1
				if magenta(off.get_pixel(x,y)): counts.w+=1
				if a and b: overlap+=1
				if c!=(a or b): mismatch+=1
		check(counts.x>100 and counts.y>100,"both slots visible independently "+str(counts))
		check(overlap==0,"no cross-level pixel overlap="+str(overlap))
		check(mismatch==0,"combined coverage equals union="+str(mismatch))
		check(counts.w==0,"both disabled control")
		mat.set_shader_parameter("planar_enabled",true)
		mat.set_shader_parameter("planar_enabled_secondary",true)
		mat.set_shader_parameter("optical_debug",0)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v82_dual_both_surface.png"))==OK,"actual water capture")
		mat.set_shader_parameter("planar_enabled",false)
		mat.set_shader_parameter("planar_enabled_secondary",false)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v82_dual_both_off.png"))==OK,"disabled water capture")
	check(grid.export_state()==state,"render does not change hydraulic state")
	stream.free()
	print("V82 DUAL RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 6: await RenderingServer.frame_post_draw
func magenta(c: Color) -> bool:
	return c.r>0.7 and c.b>0.7 and c.g<0.15
