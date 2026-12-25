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
	var depths: Array[float]=[0.05,0.20,0.60,1.20]
	var points: Array[Vector3]=[]
	for band in 4:
		for z in range(5,27):
			for x in range(2+band*7,8+band*7):
				var i:=z*32+x
				if grid.solid[i]==0: grid.inject(i,depths[band]*grid.AREA)
		var ix:=4+band*7
		var i:=15*32+ix
		var p: Vector2=grid.center_at(i)
		check(grid.solid[i]==0 and absf(grid.water[i]/grid.AREA-depths[band])<0.00001,"depth sample "+str(depths[band]))
		points.append(Vector3(p.x,grid.surface_bed(i)+depths[band]+0.004,p.y))
	adapter.refresh_field()
	var state: Dictionary=grid.export_state()
	var cam:=Camera3D.new()
	root.add_child(cam)
	cam.position=focus+Vector3(0,12,0)
	cam.look_at(focus,Vector3.FORWARD)
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=18
	cam.current=true
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color(0.2,0.25,0.3)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color.WHITE
	env.ambient_light_energy=0.8
	cam.environment=env
	var sun:=DirectionalLight3D.new()
	root.add_child(sun)
	sun.rotation_degrees=Vector3(-60,35,0)
	sun.light_energy=1.0
	adapter.set_process(false)
	var mat: ShaderMaterial=adapter.water_mat
	mat.set_shader_parameter("screen_reflections",false)
	mat.set_shader_parameter("clock",3.0)
	mat.set_shader_parameter("caustics_enabled",false)
	check(mat.shader.code.contains("uniform bool submerged_objects"),"submerged geometry shader")
	mat.set_shader_parameter("wave_wind_filtered",Vector2(6,2))
	mat.set_shader_parameter("caustics_enabled",false)
	var tops: Array[Vector3]=[]
	var markers: Array[MeshInstance3D]=[]
	for band in [2,3]:
		var top:=points[band]-Vector3.UP*0.16
		tops.append(top)
		# Alternating colored opaque blocks share one raised top layer.
		for stripe in 6:
			var box:=BoxMesh.new()
			box.size=Vector3(1.55,depths[band]-0.15,0.42)
			var marker:=MeshInstance3D.new()
			marker.mesh=box
			var material:=StandardMaterial3D.new()
			material.albedo_color=Color(0.85,0.63,0.19) if stripe%2==0 else Color(0.09,0.22,0.44)
			material.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
			marker.material_override=material
			root.add_child(marker)
			marker.position=top+Vector3(0,-box.size.y*0.5,(float(stripe)-2.5)*0.42)
			markers.append(marker)
	check(markers.size()==12,"raised contrast markers created")
	if not args.is_empty():
		root.use_taa=false
		env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
		env.tonemap_exposure=1.0
		cam.position=focus+Vector3(3,13,10)
		cam.look_at(focus+Vector3(2,0,0))
		cam.size=14.0
		mat.set_shader_parameter("submerged_objects",false)
		await frames()
		var old:=root.get_texture().get_image()
		check(old.save_png(args[0].path_join("v91_before.png"))==OK,"legacy normal capture")
		mat.set_shader_parameter("submerged_objects",true)
		await frames()
		var fresh:=root.get_texture().get_image()
		check(fresh.save_png(args[0].path_join("v91_after.png"))==OK,"raised object capture")
		mat.set_shader_parameter("optical_debug",38)
		await frames()
		var classification:=root.get_texture().get_image()
		check(classification.save_png(args[0].path_join("v91_layers_debug.png"))==OK,"layer classification capture")
		mat.set_shader_parameter("optical_debug",27)
		mat.set_shader_parameter("submerged_objects",false)
		await frames()
		var old_debug:=root.get_texture().get_image()
		mat.set_shader_parameter("submerged_objects",true)
		await frames()
		var new_debug:=root.get_texture().get_image()
		var old_count:=0
		var new_count:=0
		var raised_count:=0
		var fallback:=0
		var changed:=0
		for y in range(0,new_debug.get_height(),2):
			for x in range(0,new_debug.get_width(),2):
				var c:=classification.get_pixel(x,y)
				if c.r>0.9 and c.g<0.1 and c.b<0.1:
					raised_count+=1
				elif c.b>0.9 and c.r<0.1 and c.g<0.1:
					fallback+=1
				else: continue
				if old_debug.get_pixel(x,y).g>0.9: old_count+=1
				if new_debug.get_pixel(x,y).g>0.9: new_count+=1
				var p:=old.get_pixel(x,y)
				var q:=fresh.get_pixel(x,y)
				if maxf(absf(p.r-q.r),maxf(absf(p.g-q.g),absf(p.b-q.b)))>0.015: changed+=1
		print("RAISED accepted old/new ",old_count,"/",new_count," red/fallback ",raised_count,"/",fallback," normal changed ",changed)
		check(raised_count>100 and new_count>old_count*2,"raised geometry accepts more valid samples")
		check(changed>100,"object appearance changes")
		# Inspect the interior of both raised tops in world coordinates.
		for top in tops:
			var center:=Vector2i(cam.unproject_position(top))
			var hits:=0
			for y in range(-8,9):
				for x in range(-8,9):
					var c:=classification.get_pixelv(center+Vector2i(x,y))
					if c.r>0.9 and c.g<0.1 and c.b<0.1: hits+=1
			print("TOP interior accepted ",hits)
			check(hits>100,"raised top refraction accepted")
		cam.position=focus+Vector3(0,12,0)
		cam.look_at(focus,Vector3.FORWARD)
		cam.size=18.0
		mat.set_shader_parameter("optical_debug",38)
		await frames()
		var top_view:=root.get_texture().get_image()
		check(top_view.save_png(args[0].path_join("v91_top_debug.png"))==OK,"top view classification")
		# Raised classification must not appear beyond the projected marker bounds.
		var outside:=0
		var inside:=0
		var rects: Array[Rect2]=[]
		for top in tops:
			var p:=cam.unproject_position(top+Vector3(-0.775,0,-1.26))
			var q:=cam.unproject_position(top+Vector3(0.775,0,1.26))
			rects.append(Rect2(p.min(q),(p-q).abs()).grow(4.0))
		for y in range(0,top_view.get_height(),2):
			for x in range(0,top_view.get_width(),2):
				var c:=top_view.get_pixel(x,y)
				if c.r<0.9 or c.g>0.1 or c.b>0.1: continue
				var in_rect:=false
				for r in rects:
					if r.has_point(Vector2(x,y)): in_rect=true
				if in_rect: inside+=1
				else: outside+=1
		print("TOP accepted inside/outside ",inside,"/",outside)
		check(inside>100 and outside==0,"raised samples stay inside marker footprint in top view")
		var emerged:=MeshInstance3D.new()
		var raised_box:=BoxMesh.new()
		raised_box.size=Vector3(0.9,0.8,0.9)
		emerged.mesh=raised_box
		var gray:=StandardMaterial3D.new()
		gray.albedo_color=Color(0.55,0.55,0.55)
		gray.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
		emerged.material_override=gray
		root.add_child(emerged)
		emerged.position=points[2]-Vector3.UP*0.2
		await frames()
		var exposed:=root.get_texture().get_image()
		var screen:=Vector2i(cam.unproject_position(emerged.position+Vector3.UP*0.4))
		var exposed_errors:=0
		for y in range(-8,9):
			for x in range(-8,9):
				var c:=exposed.get_pixelv(screen+Vector2i(x,y))
				if maxf(c.r,maxf(c.g,c.b))-minf(c.r,minf(c.g,c.b))>0.03 or c.r<0.2: exposed_errors+=1
		print("EMERGED diagnostic errors ",exposed_errors)
		check(exposed_errors==0,"exposed top remains opaque and outside refraction")
		emerged.free()
		mat.set_shader_parameter("optical_debug",0)
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps=0
		var vp:=root.get_viewport_rid()
		RenderingServer.viewport_set_measure_render_time(vp,true)
		var times: Array[float]=[]
		for enabled in [false,true,false,true]:
			mat.set_shader_parameter("submerged_objects",enabled)
			await frames()
			var total:=0.0
			var n:=0
			for i in 60:
				await RenderingServer.frame_post_draw
				var ms:=RenderingServer.viewport_get_measured_render_time_gpu(vp)
				if ms>0.0:
					total+=ms
					n+=1
			check(n>=50,"valid GPU timings")
			times.append(total/maxi(n,1))
		print("BENCH legacy/raised ",(times[0]+times[2])*0.5,"/",(times[1]+times[3])*0.5)
		RenderingServer.viewport_set_measure_render_time(vp,false)
		for marker in markers: marker.free()
		await frames()
		mat.set_shader_parameter("submerged_objects",false)
		await frames()
		var control:=root.get_texture().get_image()
		mat.set_shader_parameter("submerged_objects",true)
		await frames()
		check(control.get_data()==root.get_texture().get_image().get_data(),"bare bed top view unchanged")
	else:
		for marker in markers: marker.free()
	check(grid.export_state()==state,"optical changes leave hydraulic state unchanged")

	stream.free()
	print("V91 OBJECT RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 6: await RenderingServer.frame_post_draw
func sample(img: Image,cam: Camera3D,p: Vector3) -> Color:
	var uv:=cam.unproject_position(p)
	var result:=Color(0,0,0,0)
	for y in range(-3,4):
		for x in range(-3,4):
			result+=img.get_pixel(clampi(roundi(uv.x)+x,0,img.get_width()-1),clampi(roundi(uv.y)+y,0,img.get_height()-1))
	return result/49.0
