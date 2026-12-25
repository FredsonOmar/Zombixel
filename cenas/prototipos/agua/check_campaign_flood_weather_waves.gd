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
	# V64 regression isolates the original instantaneous wind response.
	if mat.shader.code.contains("uniform bool gusty_waves"): mat.set_shader_parameter("gusty_waves",false)
	check(mat.shader.code.contains("uniform bool irregular_waves"),"irregular wave shader selected")
	check(grid.set_wind(Vector2(8,6)),"valid wind accepted")
	adapter.refresh_field()
	check(mat.get_shader_parameter("wave_wind_m_s")==Vector2(8,6),"model wind synchronized")
	check(not grid.set_wind(Vector2(21,0)),"invalid wind rejected")
	grid.set_wind(Vector2.ZERO)
	adapter.refresh_field()
	if not args.is_empty():
		mat.set_shader_parameter("weather_driven_waves",true)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v64_calm.png"))==OK,"calm water capture")
		grid.set_wind(Vector2(8,6))
		adapter.refresh_field()
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v64_wind.png"))==OK,"wind driven water capture")
		cam.position=focus+Vector3(0,20,0)
		cam.look_at(focus,Vector3.FORWARD)
		cam.size=24.0
		env.ambient_light_energy=0.0
		sun.visible=false
		root.use_taa=false
		mat.set_shader_parameter("optical_debug",22)
		mat.set_shader_parameter("weather_driven_waves",false)
		await frames()
		var legacy:=root.get_texture().get_image()
		grid.set_wind(Vector2.ZERO)
		adapter.refresh_field()
		mat.set_shader_parameter("weather_driven_waves",true)
		await frames()
		var calm:=root.get_texture().get_image()
		check(calm.get_data()==legacy.get_data(),"calm mode matches V63")
		grid.set_wind(Vector2(8,6))
		adapter.refresh_field()
		await frames()
		var east:=root.get_texture().get_image()
		grid.set_wind(Vector2(-6,8))
		adapter.refresh_field()
		await frames()
		var north:=root.get_texture().get_image()
		var ce:=wave_stats(calm,cam,focus)
		var ea:=wave_stats(east,cam,focus)
		var no:=wave_stats(north,cam,focus)
		print("WAVES mean magnitude/x gradient/y gradient calm=",ce," east=",ea," north=",no)
		check(ea.x>ce.x*1.2 and no.x>ce.x*1.2,"wind increases wave displacement")
		check(ea.y/ea.z>no.y/no.z*1.3,"wave directional gradient changes with wind")
		check(east.save_png(args[0].path_join("v64_wind_east_debug.png"))==OK and north.save_png(args[0].path_join("v64_wind_north_debug.png"))==OK,"wind diagnostics captured")
		# Controlled velocity texture: isolates directional response to flow from rain and wind.
		grid.set_wind(Vector2.ZERO)
		adapter.refresh_field()
		var flow:=Image.create_empty(96,48,false,Image.FORMAT_RGF)
		flow.fill(Color(0.45,0.3375,0))
		mat.set_shader_parameter("flow_field",ImageTexture.create_from_image(flow))
		mat.set_shader_parameter("flow_enabled",true)
		await frames()
		var current:=root.get_texture().get_image()
		var cs:=wave_stats(current,cam,focus)
		print("CURRENT magnitude and gradients ",cs)
		check(cs.x>ce.x*1.2 and cs.y/cs.z>no.y/no.z*1.15,"current drives geometric direction")
		check(current.save_png(args[0].path_join("v64_current_debug.png"))==OK,"current diagnostic")
		mat.set_shader_parameter("flow_field",adapter.flow_texture)
		mat.set_shader_parameter("flow_enabled",false)
		grid.set_wind(Vector2(8,6))
		adapter.refresh_field()
		await frames()
		var split:=root.get_texture().get_image()
		var unified:=MeshInstance3D.new()
		unified.mesh=adapter._mesh(Rect2(at,Vector2(48,24)),true)
		unified.material_override=mat
		unified.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		unified.custom_aabb=AABB(Vector3(0,-10,0),Vector3(48,30,24))
		adapter.add_child(unified)
		for patch in patches: patch.visible=false
		await frames()
		var single:=root.get_texture().get_image()
		var seam_x:=roundi(cam.unproject_position(focus).x)
		var errors:=0
		for y in single.get_height():
			for x in range(seam_x-8,seam_x+9):
				if split.get_pixel(x,y)!=single.get_pixel(x,y): errors+=1
		check(errors==0,"wind driven waves continuous across seam")
		unified.free()
		for patch in patches: patch.visible=true
		grid.set_wind(Vector2.ZERO)
		adapter.refresh_field()
		mat.set_shader_parameter("optical_debug",0)

	check(grid.export_state()==state,"wave rendering leaves hydraulic state unchanged")
	stream.free()
	print("V64 WEATHER RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 6: await RenderingServer.frame_post_draw

func wave_stats(img: Image,cam: Camera3D,focus: Vector3) -> Vector3:
	var p:=cam.unproject_position(focus)
	var acc:=Vector3.ZERO
	var n:=0
	for y in range(roundi(p.y)-180,roundi(p.y)+180,2):
		for x in range(roundi(p.x)-210,roundi(p.x)+210,2):
			var a:=img.get_pixel(x,y)
			var b:=img.get_pixel(x+2,y)
			var c:=img.get_pixel(x,y+2)
			var h:=a.r-a.b
			acc+=Vector3(absf(h),absf(h-(b.r-b.b)),absf(h-(c.r-c.b)))
			n+=1
	return acc/float(n)
