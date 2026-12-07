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
	check(mat.shader.code.contains("uniform bool irregular_waves"),"irregular wave shader selected")
	if not args.is_empty():
		mat.set_shader_parameter("irregular_waves",false)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v63_surface_before.png"))==OK,"baseline capture")
		mat.set_shader_parameter("irregular_waves",true)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v63_surface_after.png"))==OK,"irregular surface capture")
		cam.position=focus+Vector3(0,20,0)
		cam.look_at(focus,Vector3.FORWARD)
		cam.size=24.0
		env.ambient_light_energy=0.0
		sun.visible=false
		root.use_taa=false
		mat.set_shader_parameter("optical_debug",22)
		mat.set_shader_parameter("irregular_waves",false)
		await frames()
		var old:=root.get_texture().get_image()
		mat.set_shader_parameter("irregular_waves",true)
		await frames()
		var fresh:=root.get_texture().get_image()
		check(old.save_png(args[0].path_join("v63_waves_before.png"))==OK and fresh.save_png(args[0].path_join("v63_waves_after.png"))==OK,"diagnostic captures")
		var changes:=0
		var signed_positive:=0
		var signed_negative:=0
		for y in fresh.get_height():
			for x in fresh.get_width():
				var p:=fresh.get_pixel(x,y)
				var q:=old.get_pixel(x,y)
				if absf(p.r-q.r)+absf(p.b-q.b)>0.04: changes+=1
				if p.r-p.b>0.04: signed_positive+=1
				if p.b-p.r>0.04: signed_negative+=1
		print("IRREGULAR changed/positive/negative ",changes,"/",signed_positive,"/",signed_negative)
		check(changes>1000 and signed_positive>100 and signed_negative>100,"wave pattern varies in both directions")
		# Compare actual two-patch rendering with a single uninterrupted mesh.
		# Identical tessellation, shared material, global coordinates and clock.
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
		var max_error:=0.0
		var sampled:=0
		for y in range(0,single.get_height()):
			for x in range(seam_x-8,seam_x+9):
				var p:=fresh.get_pixel(x,y)
				var q:=single.get_pixel(x,y)
				var err:=maxf(absf(p.r-q.r),absf(p.b-q.b))
				if maxf(p.r,p.b)>0.04: sampled+=1
				max_error=maxf(max_error,err)
				if err>0.015: errors+=1
		print("SEAM pixels active/errors/max ",sampled,"/",errors,"/",max_error)
		check(sampled>100 and errors==0,"split mesh agrees with uninterrupted seam")
		unified.free()
		for patch in patches: patch.visible=true
		await frames()
		check(root.get_texture().get_image().get_data()==fresh.get_data(),"split surface restored")
		mat.set_shader_parameter("clock",3.8)
		await frames()
		check(root.get_texture().get_image().get_data()!=fresh.get_data(),"wave packets animate")
		mat.set_shader_parameter("optical_debug",0)
	check(grid.export_state()==state,"wave rendering leaves hydraulic state unchanged")
	stream.free()
	print("V63 IRREGULAR RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 6: await RenderingServer.frame_post_draw
