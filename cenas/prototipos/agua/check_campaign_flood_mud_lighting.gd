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
	var wet_volume: float=grid.diagnostics().stored_m3
	if not args.is_empty():
		var env:=Environment.new()
		env.background_mode=Environment.BG_COLOR
		env.background_color=Color(0.35,0.4,0.45)
		env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color=Color(0.8,0.85,0.9)
		env.ambient_light_energy=0.8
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
		cam.environment=env
		adapter.set_process(false)
		adapter.wet_mat.set_shader_parameter("lit_mud",false)
		await frames()
		var before:=root.get_texture().get_image()
		check(before.save_png(args[0].path_join("v53_mud_before.png"))==OK,"legacy overlay capture")
		adapter.wet_mat.set_shader_parameter("lit_mud",true)
		await frames()
		var after:=root.get_texture().get_image()
		check(after.save_png(args[0].path_join("v53_mud_after.png"))==OK,"lit mud capture")
		var changed:=0
		for y in before.get_height():
			for x in before.get_width():
				var a:=before.get_pixel(x,y)
				var b:=after.get_pixel(x,y)
				if absf(a.r-b.r)+absf(a.g-b.g)+absf(a.b-b.b)>0.06: changed+=1
		check(changed>100,"material difference pixels="+str(changed))
		adapter.wet_mat.set_shader_parameter("shore_debug",2)
		await frames()
		var mask:=root.get_texture().get_image()
		var count:=0
		for y in mask.get_height():
			for x in mask.get_width():
				if green(mask.get_pixel(x,y)): count+=1
		check(count>100,"exposed saturated soil pixels="+str(count))
		check(mask.save_png(args[0].path_join("v53_mud_debug.png"))==OK,"mud mask capture")
		adapter.wet_mat.set_shader_parameter("shore_debug",0)
		sun.visible=false
		env.ambient_light_energy=0.0
		await frames()
		var dark:=root.get_texture().get_image()
		check(dark.save_png(args[0].path_join("v53_mud_dark.png"))==OK,"no light control capture")
		adapter.wet_mat.set_shader_parameter("lit_mud",false)
		await frames()
		var old_dark:=root.get_texture().get_image()
		var light_sum:=0.0
		var dark_sum:=0.0
		var old_sum:=0.0
		for y in mask.get_height():
			for x in mask.get_width():
				if green(mask.get_pixel(x,y)):
					light_sum+=after.get_pixel(x,y).get_luminance()
					dark_sum+=dark.get_pixel(x,y).get_luminance()
					old_sum+=old_dark.get_pixel(x,y).get_luminance()
		print("MUD masked mean lit/no light/legacy no light ",light_sum/maxi(count,1),"/",dark_sum/maxi(count,1),"/",old_sum/maxi(count,1))
		check(dark_sum<light_sum*0.35 and dark_sum<old_sum,"mud reacts to lighting instead of emitting")
		adapter.wet_mat.set_shader_parameter("lit_mud",true)
		sun.visible=true
		env.ambient_light_energy=0.8
	check(grid.export_state()==state,"optical comparison leaves state unchanged")
	# Use real solver drains to remove surface water while retaining pore storage.
	for i in grid.water.size():
		if grid.solid[i]==0: grid.set_drain(i,0.25)
	for j in 20: grid.advance_weather(0.1)
	adapter.refresh_field()
	var drained: Dictionary=grid.diagnostics()
	check(drained.stored_m3<wet_volume*0.3 and drained.soil_m3>0.0,"drained surface retains soil moisture")
	check(absf(drained.error_m3)<0.000001 and absf(grid.sediment_budget().error_kg)<0.00000001,"drain mass budgets conserved")
	print("DRAIN stored before/after ",wet_volume,"/",drained.stored_m3," soil ",drained.soil_m3)
	var drained_state: Dictionary=grid.export_state()
	if not args.is_empty():
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v53_after_drain.png"))==OK,"drained soil capture")
		adapter.wet_mat.set_shader_parameter("shore_debug",2)
		await frames()
		var img:=root.get_texture().get_image()
		var count:=0
		for y in img.get_height():
			for x in img.get_width():
				if green(img.get_pixel(x,y)): count+=1
		check(count>100,"residual mud after drainage pixels="+str(count))
		adapter.wet_mat.set_shader_parameter("shore_debug",0)
	check(grid.export_state()==drained_state,"render preserves drained state")
	stream.free()
	print("V53 MUD RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 6: await RenderingServer.frame_post_draw
func green(c: Color) -> bool:
	return c.g>0.7 and c.r<0.15 and c.b<0.15
