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
	var at:=Vector2(-1432,-948)
	var stream:=TestStream.new()
	stream.layout=layout
	root.add_child(stream)
	var focus:=Vector3(at.x+24,0,at.y+12)
	stream.refresh(focus)
	check(stream.enable_local_flood(at,Vector2i(96,48)),"cross-chunk flood window")
	var grid=stream.flood_grid
	var adapter=stream.flood_renderer
	check(adapter.chunks.size()==2,"two real resident patches")
	for z in range(8,40):
		for x in range(28,68):
			var i:=z*96+x
			if grid.solid[i]==0: grid.inject(i,0.42*grid.AREA)
	adapter.refresh_field()
	var state: Dictionary=grid.export_state()
	var patches: Array[MeshInstance3D]=[]
	for holder in adapter.chunks.values():
		patches.append(holder.get_node("FloodSurface"))
	check(patches.size()==2 and patches[0].material_override==patches[1].material_override,"shared material and clock")
	var seam: Array[Dictionary]=[]
	for patch in patches:
		var arrays:=patch.mesh.surface_get_arrays(0)
		var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
		var uvs: PackedVector2Array=arrays[Mesh.ARRAY_TEX_UV]
		var border: Dictionary={}
		for i in vertices.size():
			if absf(vertices[i].x-24.0)<0.00001: border[vertices[i]]=uvs[i]
		seam.append(border)
	check(seam.size()==2 and seam[0].size()>10 and seam[0]==seam[1],"identical positions and UVs at shared seam")
	var cam:=Camera3D.new()
	root.add_child(cam)
	cam.position=focus+Vector3(9,13,10)
	cam.look_at(focus)
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=24.0
	cam.current=true
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color(0.25,0.3,0.35)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color.WHITE
	env.ambient_light_energy=0.8
	cam.environment=env
	var sun:=DirectionalLight3D.new()
	root.add_child(sun)
	sun.rotation_degrees=Vector3(-50,35,0)
	adapter.set_process(false)
	var mat: ShaderMaterial=adapter.water_mat
	mat.set_shader_parameter("clock",3.0)
	check(mat.shader.code.contains("uniform bool shadowed_glints"),"shadow-aware optics active")
	if not args.is_empty():
		root.use_taa=false
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps=0
		cam.size=17.0
		var direction:=Vector3(-9,13,-10).normalized()
		sun.look_at_from_position(focus+direction*20.0,focus,Vector3.UP)
		sun.light_energy=1.5
		sun.shadow_enabled=true
		sun.directional_shadow_max_distance=50.0
		sun.directional_shadow_mode=DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
		mat.set_shader_parameter("sky_reflection_enabled",true)
		mat.set_shader_parameter("sky_sun_direction",direction)
		mat.set_shader_parameter("sky_sun_energy",1.5)
		mat.set_shader_parameter("sky_moon_energy",0.0)
		mat.set_shader_parameter("wave_wind_filtered",Vector2(3,1))
		mat.set_shader_parameter("screen_reflections",false)
		mat.set_shader_parameter("planar_enabled",false)
		mat.set_shader_parameter("planar_enabled_secondary",false)
		var blocker:=MeshInstance3D.new()
		var box:=BoxMesh.new()
		box.size=Vector3(5.0,0.25,5.0)
		blocker.mesh=box
		root.add_child(blocker)
		blocker.position=focus+direction*4.0+Vector3.UP*0.42
		blocker.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		mat.set_shader_parameter("shadowed_glints",false)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v86_before.png"))==OK,"legacy shadow capture")
		mat.set_shader_parameter("shadowed_glints",true)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v86_after.png"))==OK,"shadow-aware capture")
		env.ambient_light_energy=0.0
		env.background_color=Color.BLACK
		mat.set_shader_parameter("optical_debug",33)
		blocker.visible=false
		await frames()
		var lit:=root.get_texture().get_image()
		check(lit.save_png(args[0].path_join("v86_lit_debug.png"))==OK,"unblocked direct glint diagnostic")
		blocker.visible=true
		await frames()
		var shaded:=root.get_texture().get_image()
		check(shaded.save_png(args[0].path_join("v86_shadow_debug.png"))==OK,"shadowed direct glint diagnostic")
		sun.visible=false
		await frames()
		var dark:=root.get_texture().get_image()
		var shadow_pixels:=0
		var unchanged:=0
		var total_lit:=0.0
		var total_shadow:=0.0
		for y in range(0,lit.get_height(),2):
			for x in range(0,lit.get_width(),2):
				var a:=lit.get_pixel(x,y).get_luminance()-dark.get_pixel(x,y).get_luminance()
				var b:=shaded.get_pixel(x,y).get_luminance()-dark.get_pixel(x,y).get_luminance()
				if a<0.025: continue
				if b<a*0.2:
					shadow_pixels+=1
					total_lit+=a
					total_shadow+=maxf(0.0,b)
				elif absf(a-b)<0.01: unchanged+=1
		print("GLINT shadowed/unaffected samples ",shadow_pixels,"/",unchanged," luminance ",total_lit,"/",total_shadow)
		check(shadow_pixels>100 and unchanged>100,"real shadow suppresses glints while exposed water retains them")
		check(total_shadow<total_lit*0.2,"shadow suppression on selected pixels")
		mat.set_shader_parameter("shadowed_glints",false)
		await frames()
		check(root.get_texture().get_image().get_data()==dark.get_data(),"direct glint diagnostic absent when disabled and light off")
		sun.visible=true
		blocker.visible=false
		mat.set_shader_parameter("shadowed_glints",true)
		mat.set_shader_parameter("clock",3.15)
		await frames()
		var animated:=root.get_texture().get_image()
		check(animated.get_data()!=lit.get_data(),"specular response animates with waves")
		mat.set_shader_parameter("optical_debug",0)
		env.ambient_light_energy=0.8
		blocker.visible=true
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v86_surface.png"))==OK,"final surface capture")
		blocker.free()

	check(grid.export_state()==state,"wave rendering leaves hydraulic state unchanged")
	stream.free()
	print("V86 GLINT RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 3: await RenderingServer.frame_post_draw
