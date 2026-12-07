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
	check(mat.shader.code.contains("uniform bool coherent_object_refraction"),"coherent refraction shader")
	mat.set_shader_parameter("wave_wind_filtered",Vector2(6,2))
	var ramp:=Node3D.new()
	root.add_child(ramp)
	ramp.position=points[3]-Vector3.UP*0.48
	ramp.rotation_degrees=Vector3(42,0,0)
	for stripe in 8:
		var mesh:=BoxMesh.new()
		mesh.size=Vector3(1.6,0.09,0.23)
		var part:=MeshInstance3D.new()
		part.mesh=mesh
		var material:=StandardMaterial3D.new()
		material.albedo_color=Color(0.85,0.63,0.19) if stripe%2==0 else Color(0.09,0.22,0.44)
		material.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
		part.material_override=material
		ramp.add_child(part)
		part.position=Vector3(0,0,(float(stripe)-3.5)*0.23)
	var doc:=GLTFDocument.new()
	var gltf:=GLTFState.new()
	var err:=doc.append_from_file("res://assets/3d/mapas/environment_3d/nature_rocks/rock_rounded.glb",gltf)
	check(err==OK,"native rock GLB loaded")
	if err!=OK: quit(1); return
	var rock:=doc.generate_scene(gltf) as Node3D
	check(rock!=null,"native model instantiated")
	if rock==null: quit(1); return
	root.add_child(rock)
	var bounds:=mesh_bounds(rock)
	check(bounds.size.length()>0.1,"native model has detailed geometry")
	var factor:=1.1/maxf(bounds.size.y,0.01)
	factor=minf(factor,2.4/maxf(bounds.size.x,bounds.size.z))
	rock.scale=Vector3.ONE*factor
	rock.position=points[2]-Vector3.UP*0.18-bounds.get_center()*factor
	if not args.is_empty():
		root.use_taa=false
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps=0
		env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
		cam.position=focus+Vector3(2,6,12)
		cam.look_at(focus+Vector3(3,0,0))
		cam.size=9.0
		var pose:=cam.global_transform
		var rock_pose:=rock.position
		var ramp_pose:=ramp.position
		mat.set_shader_parameter("coherent_object_refraction",false)
		await frames()
		var old:=root.get_texture().get_image()
		check(old.save_png(args[0].path_join("v92_before.png"))==OK,"baseline capture")
		mat.set_shader_parameter("coherent_object_refraction",true)
		await frames()
		var fresh:=root.get_texture().get_image()
		check(fresh.save_png(args[0].path_join("v92_after.png"))==OK,"coherent normal capture")
		var changed:=0
		for y in range(0,fresh.get_height(),2):
			for x in range(0,fresh.get_width(),2):
				var p:=old.get_pixel(x,y)
				var q:=fresh.get_pixel(x,y)
				if maxf(absf(p.r-q.r),maxf(absf(p.g-q.g),absf(p.b-q.b)))>0.015: changed+=1
		print("NORMAL changed samples ",changed)
		check(changed>50,"new refraction changes rendered objects")
		mat.set_shader_parameter("optical_debug",27)
		mat.set_shader_parameter("coherent_object_refraction",false)
		await frames()
		var old_debug:=root.get_texture().get_image()
		mat.set_shader_parameter("coherent_object_refraction",true)
		await frames()
		var new_debug:=root.get_texture().get_image()
		mat.set_shader_parameter("optical_debug",39)
		await frames()
		var layers:=root.get_texture().get_image()
		check(layers.save_png(args[0].path_join("v92_coherence_debug.png"))==OK,"coherence diagnostic")
		var accepted:=0
		var rock_accepted:=0
		var rock_center:=cam.unproject_position(rock.position+bounds.get_center()*factor)
		var displacement:=Vector2.ZERO
		var ramp_count:=0
		var improved:=0
		var reduced:=0
		var ramp_center:=cam.unproject_position(ramp.position)
		for y in range(0,layers.get_height(),2):
			for x in range(0,layers.get_width(),2):
				var p:=layers.get_pixel(x,y)
				if p.b<0.9 or p.g>0.1: continue
				if p.r>0.5:
					accepted+=1
					if Vector2(x,y).distance_to(rock_center)<150: rock_accepted+=1
				if Vector2(x,y).distance_to(ramp_center)>100: continue
				ramp_count+=1
				var before_r:=old_debug.get_pixel(x,y).r
				var after_r:=new_debug.get_pixel(x,y).r
				displacement+=Vector2(before_r,after_r)
				if after_r-before_r>0.025: improved+=1
				if before_r-after_r>0.025: reduced+=1
		print("COHERENCE accepted ",accepted," ramp samples ",ramp_count," ramp displacement red old/new ",displacement/float(maxi(ramp_count,1)))
		print("ROCK accepted samples ",rock_accepted)
		check(accepted>500 and ramp_count>100 and rock_accepted>100,"tangent refraction on detailed objects")
		print("RAMP improved/reduced samples ",improved,"/",reduced)
		check(displacement.y>displacement.x*1.03,"inclined layer permits larger displacement")
		var frames_ok:=0
		for i in 6:
			cam.position=pose.origin+Vector3(0.08*i,0,0.05*i)
			cam.look_at(focus+Vector3(3,0,0))
			rock.position=rock_pose+Vector3(0,0,0.07*i)
			rock.rotation.y=0.12*i
			ramp.position=ramp_pose+Vector3(0,0,-0.035*i)
			mat.set_shader_parameter("clock",3.0+float(i)/30.0)
			await frames()
			var img:=root.get_texture().get_image()
			var valid:=0
			for y in range(0,img.get_height(),4):
				for x in range(0,img.get_width(),4):
					var c:=img.get_pixel(x,y)
					if c.b>0.9 and c.g<0.1 and c.r>0.5: valid+=1
			print("MOVING pose ",i," accepted ",valid)
			if valid>100: frames_ok+=1
		check(frames_ok==6,"coherent samples persist during object and camera movement")
		mat.set_shader_parameter("optical_debug",0)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v92_moving.png"))==OK,"moving scene capture")
		cam.global_transform=pose
		rock.position=rock_pose
		rock.rotation.y=0
		ramp.position=ramp_pose
		mat.set_shader_parameter("clock",3.0)
		await frames()
		check(root.get_texture().get_image().get_data()==fresh.get_data(),"return to frozen pose reproduces normal image")
	ramp.free()
	rock.free()
	check(grid.export_state()==state,"optical changes leave hydraulic state unchanged")

	stream.free()
	print("V92 COHERENCE RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 4: await RenderingServer.frame_post_draw
func mesh_bounds(node: Node3D) -> AABB:
	var bounds:=AABB()
	var first:=true
	for child in node.find_children("*","MeshInstance3D",true,false):
		var mesh:=child as MeshInstance3D
		if mesh.mesh==null: continue
		var box: AABB=node.global_transform.affine_inverse()*mesh.global_transform*mesh.get_aabb()
		if first: bounds=box; first=false
		else: bounds=bounds.merge(box)
	return bounds
