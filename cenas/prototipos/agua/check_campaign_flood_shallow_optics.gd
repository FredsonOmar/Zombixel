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
	grid.enable_soil_weather()
	grid.enable_sediments()
	var source_count:=0
	var sediment_count:=0
	# Tapered irregular basin, rather than a rectangular injection.
	for z in range(3,25):
		for x in range(3,25):
			var i:=z*32+x
			if grid.solid[i]!=0: continue
			var p:=Vector2(x-13.0,z-13.0)
			var r:=p.length()
			var angle:=p.angle()
			var edge:=8.0+1.2*sin(angle*3.0)+0.7*cos(angle*5.0)
			var depth:=maxf(0.0,0.11*(1.0-r/edge))
			if depth>0.0:
				grid.inject(i,depth*grid.AREA)
				source_count+=1
			elif r<edge+2.0:
				grid.add_sediment(i,0.035)
				sediment_count+=1
				if grid.soil_capacity[i]>0.0:
					var pore: float=grid.soil_capacity[i]*0.65
					grid.soil_water[i]=pore
					grid.infiltrated+=pore
					grid.input_total+=pore
					grid.wetness[i]=0.45
	check(source_count>50 and sediment_count>30,"irregular basin wet=%d dry deposits=%d"%[source_count,sediment_count])
	grid.advance_weather(0.1)
	var state: Dictionary=grid.export_state()
	adapter.refresh_field()
	check(grid.export_state()==state,"visual update preserves hydraulic and sediment state")
	check(adapter.tracer_image.get_format()==Image.FORMAT_RGBAF,"sediment texture stores suspended and settled channels")
	var correct:=true
	for i in grid.water.size():
		var v: Color=adapter.tracer_image.get_pixel(i%grid.size.x,i/grid.size.x)
		if absf(v.b-grid.settled[i]/grid.AREA)>0.000001: correct=false
	check(correct,"settled sediment channel matches model")
	check(absf(grid.diagnostics().error_m3)<0.000001 and absf(grid.sediment_budget().error_kg)<0.00000001,"water and sediment budgets conserved")
	if not args.is_empty():
		var env:=Environment.new()
		env.background_mode=Environment.BG_COLOR
		env.background_color=Color(0.35,0.4,0.45)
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
		var target:=Vector3(at.x+6.75,0,at.y+6.75)
		cam.position=target+Vector3(5,8,6)
		cam.look_at(target,Vector3.UP)
		cam.projection=Camera3D.PROJECTION_ORTHOGONAL
		cam.size=12
		cam.current=true
		adapter.set_process(false)
		var mat: ShaderMaterial=adapter.water_mat
		# V43 checks the original procedural caustic diagnostic. V90+ has a
		# separate projected-caustics suite with actual directional lighting.
		mat.set_shader_parameter("projected_caustics",false)
		mat.set_shader_parameter("shallow_optics",false)
		mat.set_shader_parameter("caustics_enabled",false)
		mat.set_shader_parameter("reflection_quality",1)
		await frames()
		var before:=root.get_texture().get_image()
		check(before.save_png(args[0].path_join("v43_shallow_before.png"))==OK,"baseline capture")
		mat.set_shader_parameter("shallow_optics",true)
		mat.set_shader_parameter("caustics_enabled",true)
		await frames()
		var after:=root.get_texture().get_image()
		check(after.save_png(args[0].path_join("v43_shallow_after.png"))==OK,"enhanced shallow capture")
		var changed:=0
		var bright_before:=0
		var bright_after:=0
		for y in before.get_height():
			for x in before.get_width():
				var a:=before.get_pixel(x,y)
				var b:=after.get_pixel(x,y)
				if absf(a.r-b.r)+absf(a.g-b.g)+absf(a.b-b.b)>0.035: changed+=1
				if minf(a.r,minf(a.g,a.b))>0.95: bright_before+=1
				if minf(b.r,minf(b.g,b.b))>0.95: bright_after+=1
		check(changed>100,"shallow optical pixels changed="+str(changed))
		check(bright_after<=bright_before+100,"near-white pixels before/after=%d/%d"%[bright_before,bright_after])
		mat.set_shader_parameter("optical_debug",8)
		await frames()
		var caustics:=diagnostic_pixels().w
		check(caustics>100,"caustic pixels="+str(caustics))
		check(root.get_texture().get_image().save_png(args[0].path_join("v43_caustics_debug.png"))==OK,"caustic diagnostic capture")
		mat.set_shader_parameter("caustics_enabled",false)
		await frames()
		check(diagnostic_pixels().w==0,"caustics disabled control")
		mat.set_shader_parameter("caustics_enabled",true)
		mat.set_shader_parameter("optical_debug",9)
		for quality in [1,2,3]:
			mat.set_shader_parameter("reflection_quality",quality)
			await frames()
			var counts:=diagnostic_pixels()
			check(counts[quality-1]>100 and counts[(quality)%3]==0 and counts[(quality+1)%3]==0,"forced LOD %d diagnostic %s"%[quality,str(counts)])
		mat.set_shader_parameter("reflection_quality",0)
		await frames()
		var near_counts:=diagnostic_pixels()
		check(near_counts.x>100,"automatic near selects 24 steps")
		cam.size=56
		await frames()
		var far_counts:=diagnostic_pixels()
		check(far_counts.y+far_counts.z>100,"automatic wide selects fewer steps "+str(far_counts))
		cam.size=12
		mat.set_shader_parameter("optical_debug",0)
		# Wall-clock frame interval, not GPU timestamp or full-game benchmark.
		mat.set_shader_parameter("reflection_quality",1)
		var high_ms:=await frame_cost(60)
		mat.set_shader_parameter("reflection_quality",3)
		var low_ms:=await frame_cost(60)
		print("FRAME WALL MS high=",high_ms," low=",low_ms)
		mat.set_shader_parameter("reflection_quality",0)

	check(grid.export_state()==state,"all optical toggles preserve state")
	stream.free()
	print("V43 RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 5: await RenderingServer.frame_post_draw
func count_magenta() -> int:
	var img:=root.get_texture().get_image()
	var n:=0
	for y in img.get_height():
		for x in img.get_width():
			var c:=img.get_pixel(x,y)
			if c.r>0.7 and c.b>0.7 and c.g<0.15: n+=1
	return n

func diagnostic_pixels() -> Vector4i:
	var img:=root.get_texture().get_image()
	var n:=Vector4i.ZERO
	for y in img.get_height():
		for x in img.get_width():
			var c:=img.get_pixel(x,y)
			if c.r>0.7 and c.g<0.15 and c.b<0.15: n.x+=1
			if c.g>0.7 and c.r<0.15 and c.b<0.15: n.y+=1
			if c.b>0.7 and c.r<0.15 and c.g<0.15: n.z+=1
			if c.g>0.7 and c.b>0.7 and c.r<0.15: n.w+=1
	return n
func frame_cost(n: int) -> float:
	for i in 10: await RenderingServer.frame_post_draw
	var start:=Time.get_ticks_usec()
	for i in n: await RenderingServer.frame_post_draw
	return float(Time.get_ticks_usec()-start)/float(n)/1000.0
