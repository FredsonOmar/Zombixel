extends SceneTree
const WORLD := preload("res://codigo/mundo/world_layout.gd")
const GRID := preload("res://cenas/prototipos/agua/campaign_flood_grid.gd")
class TestStream extends "res://codigo/sistema/streamed_environment.gd":
	func _prefetch_landmarks(_centers: Dictionary) -> void:
		pass
	func _landmarks(_chunk: Node3D, _key: Vector2i) -> void:
		pass
	func _vegetation(_chunk: Node3D, _rect: Rect2, _key: Vector2i) -> void:
		pass

var checks := 0
var failures := 0
func _initialize() -> void:
	call_deferred("run")
func check(ok: bool, label: String) -> void:
	checks+=1
	if not ok:
		failures+=1
	print("PASS " if ok else "FAIL ",label)
func run() -> void:
	var args := OS.get_cmdline_user_args()
	var layout = WORLD.new()
	layout.generate(812)
	var at := Vector2(-1432,-948)
	var dimensions := Vector2i(96,48)
	var grid = GRID.new(layout,at,dimensions)
	var control = GRID.new(layout,at,dimensions)
	var exposed := 0
	var sheltered := 0
	var road := 0
	var solid_cell := -1
	var drain := -1
	var lowest := INF
	for i in grid.water.size():
		if grid.solid[i]!=0:
			solid_cell=i
			continue
		if grid.rain_exposed[i]!=0:
			exposed+=1
			if grid.paved[i]!=0:
				road+=1
				if grid.bed[i]<lowest:
					lowest=grid.bed[i]
					drain=i
		else:
			sheltered+=1
	check(exposed>0 and sheltered>0 and road>0 and drain>=0,"campaign masks exposed=%d sheltered=%d paved=%d"%[exposed,sheltered,road])
	check(not grid.set_rainfall(-1) and not grid.set_rainfall(INF) and not grid.set_rainfall(501),"invalid precipitation rejected")
	check(not grid.set_drain(solid_cell,0.01) and not grid.set_drain(-1,0.01) and not grid.set_drain(drain,INF),"invalid drains rejected")
	check(grid.set_rainfall(200) and control.set_rainfall(200),"heavy rain configured")
	check(grid.set_drain(drain,0.005) and control.set_drain(drain,0.005),"drain registered")
	for i in 60:
		grid.advance_weather(1.0/60.0)
	for i in 10:
		control.advance_weather(0.1)
	check(grid.water==control.water and grid.wetness==control.wetness,"fixed steps identical 60 Hz vs 10 Hz")
	var roof_cells: int=grid.roof_unrouted_cells
	var routed := 0
	for target in grid.roof_weights:
		routed+=int(grid.roof_weights[target])
		check(grid.rain_exposed[target]!=0 and grid.solid[target]==0,"roof target outside building and solid")
	roof_cells+=routed
	check(routed>0 and roof_cells>0,"roof routing cells=%d routed=%d outside=%d"%[roof_cells,routed,grid.roof_unrouted_cells])
	check(absf(grid.rain_total-float(exposed+roof_cells)*GRID.AREA*200.0/1000.0/3600.0)<0.00000001,"total precipitation includes roof catchment")
	check(absf(grid.roof_rain_total-float(roof_cells)*GRID.AREA*200.0/1000.0/3600.0)<0.00000001,"roof input counted exactly once")
	check(absf(grid.roof_out_total-float(grid.roof_unrouted_cells)*GRID.AREA*200.0/1000.0/3600.0)<0.00000001,"unrouted roof input accounted as outlet")
	var low := INF
	var high := 0.0
	for i in grid.water.size():
		if grid.paved[i]!=0:
			var offset: float=grid.natural_bed[i]-grid.weather_bed[i]
			low=minf(low,offset)
			high=maxf(high,offset)
	check(high-low>0.001 and low>=0 and high<=0.00901,"bounded irregular asphalt microrelief range=%.5f m"%(high-low))
	check(grid.advance_weather(2.0)==-1 and grid.advance_weather(NAN)==-1,"oversized and nonfinite delta rejected")
	grid.advance_weather(0.037)
	var saved: Dictionary=grid.export_state()
	var fresh = GRID.new(layout,at,dimensions)
	check(fresh.restore_state(saved) and fresh.export_state()==saved,"weather settings, clock and counters restored")
	var bad: Dictionary=saved.duplicate(true)
	bad.drained_total=1.0
	check(not fresh.restore_state(bad) and fresh.export_state()==saved,"corrupt mass rejected without mutation")
	bad=saved.duplicate(true)
	bad.drains={solid_cell:0.005}
	check(not fresh.restore_state(bad),"solid drain rejected on restore")
	grid.advance_weather(0.063)
	fresh.advance_weather(0.063)
	check(fresh.export_state()==grid.export_state(),"continuation after partial-step restore")
	var legacy = GRID.new(layout,at,dimensions)
	var v1: Dictionary=legacy.export_state()
	v1.version=1
	for key in ["natural_weather","roof_rain","roof_out"]:
		v1.erase(key)
	for key in ["weather_surface","rain_total","drained_total","rain_rate","weather_remainder","drains"]:
		v1.erase(key)
	check(legacy.restore_state(v1),"v1 state remains readable")
	var v2: Dictionary=legacy.export_state()
	v2.version=2
	for key in ["natural_weather","roof_rain","roof_out"]:
		v2.erase(key)
	check(legacy.restore_state(v2) and not legacy.natural_weather,"v2 state retains old model")

	# Use actual streamed terrain, roads and walls. No injected initial puddle.
	var stream := TestStream.new()
	stream.layout=layout
	root.add_child(stream)
	var focus := Vector3(at.x+24.0,0,at.y+12.0)
	stream.refresh(focus)
	check(stream.enable_local_flood(at,dimensions),"stream opt-in")
	check(stream.advance_local_flood_weather(1.0)==0,"weather off by default")
	check(stream.configure_local_flood_weather(200.0),"stream rain enabled")
	var model=stream.flood_grid
	var adapter=stream.flood_renderer
	check(model.set_drain(drain,0.005),"stream drain configured")
	check(adapter.rain_instance_count()==0,"rain meshes absent before first hydraulic step")
	var env := Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color(0.36,0.41,0.45)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color(0.72,0.81,0.92)
	env.ambient_light_energy=0.65
	var sky := Sky.new()
	var sky_mat := ProceduralSkyMaterial.new()
	sky.sky_material=sky_mat
	env.sky=sky
	env.set("reflected_light_source",2)
	var world := WorldEnvironment.new()
	world.environment=env
	root.add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-55,-120,0)
	sun.light_energy=1.0
	sun.shadow_enabled=true
	root.add_child(sun)
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.position=focus+Vector3(20,22,25)
	camera.look_at(focus,Vector3.UP)
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.size=36
	camera.far=150
	camera.current=true
	if not args.is_empty():
		await capture(args[0],"v34_before_rain.png")
	for i in 60:
		stream.advance_local_flood_weather(1.0)
	var rain: Dictionary=model.diagnostics()
	check(rain.wet_cells>0 and rain.rain_m3>0 and rain.drained_m3>0 and absf(rain.error_m3)<0.000001 and rain.solid_m3==0.0,"rain forms puddles, drains, conserves mass")
	check(model.weather_surface and model.surface_bed(drain)>=0.012,"hydraulic bed follows raised road top")
	check(rain.roof_rain_m3>0 and rain.roof_rain_m3>=rain.roof_out_m3,"roof runoff budget")
	if not args.is_empty():
		check(model.diagnostic_image().save_png(args[0].path_join("v34_depth_map.png"))==OK,"depth diagnostic")
	print("RAIN ",rain)
	var instances: int=adapter.rain_instance_count()
	check(instances>0 and instances<=2656,"bounded GPU rain instances=%d"%instances)
	var selected_valid := true
	for index in adapter.rain_cells:
		selected_valid=selected_valid and model.rain_exposed[index]!=0 and model.solid[index]==0
	check(selected_valid and adapter.rain_cells.size()==1200,"CPU sample set valid")
	# Dummy headless renderer does not retain instance custom data/transforms.
	if DisplayServer.get_name()!="headless":
		var kinds: Array[int]=[0,0,0]
		var valid_anchors:=true
		for key in adapter.chunks:
			var holder: Node3D=adapter.chunks[key]
			var visual:=holder.get_node_or_null("RainVisual") as MultiMeshInstance3D
			if visual==null:
				continue
			for j in visual.multimesh.instance_count:
				var data:=visual.multimesh.get_instance_custom_data(j)
				var kind:=roundi(data.b*2.0)
				kinds[kind]+=1
				var pos:=visual.multimesh.get_instance_transform(j).origin
				var cell:=Vector2i((Vector2(pos.x,pos.z)/GRID.DX).floor())
				var index: int=cell.y*model.size.x+cell.x
				valid_anchors=valid_anchors and model.rain_exposed[index]!=0 and model.solid[index]==0
		check(valid_anchors and kinds[0]>0 and kinds[1]==kinds[0] and kinds[2]>0,"exposed anchors and three effect types="+str(kinds))
	var road_depth := 0.0
	var soil_depth := 0.0
	var soil_count := 0
	for i in model.water.size():
		if model.rain_exposed[i]==0:
			continue
		if model.paved[i]!=0:
			road_depth+=model.water[i]/GRID.AREA
		else:
			soil_count+=1
			soil_depth+=model.water[i]/GRID.AREA
	check(road_depth/road>soil_depth/soil_count,"paved surfaces retain more water on average")
	if not args.is_empty():
		await capture(args[0],"v34_heavy_rain.png")
		adapter.rain_material.set_shader_parameter("diagnostic",1)
		await capture(args[0],"v34_particle_debug.png")
		var hits:=particle_pixels()
		check(hits[0]>20 and hits[1]>20 and hits[2]>10,"GPU drops/splashes/eaves pixels="+str(hits))
		adapter.rain_visual_enabled=false
		adapter.refresh_field()
		for i in 5:
			await RenderingServer.frame_post_draw
		var disabled_hits:=particle_pixels()
		check(disabled_hits==[0,0,0] and adapter.rain_instance_count()==0,"GPU effect disabled control="+str(disabled_hits))
		adapter.rain_material.set_shader_parameter("diagnostic",0)
		var off_ms:=await frame_cost(30)
		adapter.rain_visual_enabled=true
		adapter.refresh_field()
		var on_ms:=await frame_cost(30)
		print("VISUAL FRAME WALL MS off=",off_ms," on=",on_ms," (not isolated GPU timing)")
		# Zoom on road to verify non-aliased impact waves and an off control.
		camera.size=8
		adapter.rain_visual_enabled=false
		adapter.refresh_field()
		adapter.water_mat.set_shader_parameter("optical_debug",3)
		await capture(args[0],"v34_ripple_hits.png")
		var active := count_ripple_pixels()
		adapter.water_mat.set_shader_parameter("rain_ripples",false)
		for i in 5:
			await RenderingServer.frame_post_draw
		var disabled := count_ripple_pixels()
		check(active>20 and disabled==0,"rain impact normals pixels=%d disabled=%d"%[active,disabled])
		adapter.water_mat.set_shader_parameter("rain_ripples",true)
		adapter.water_mat.set_shader_parameter("optical_debug",0)
		adapter.rain_visual_enabled=true
		adapter.refresh_field()
		await capture(args[0],"v34_rain_detail.png")
		camera.size=36
	stream.refresh(focus+Vector3(512,0,0))
	check(adapter.chunks.is_empty() and adapter.rain_instance_count()==0,"weather window and rain instances unloaded")
	var selection: Dictionary=adapter.rain_cells.duplicate()
	stream.refresh(focus)
	check(adapter.rain_instance_count()==instances and adapter.rain_cells==selection,"active rain rebuilds same sample set")
	stream.refresh(focus+Vector3(512,0,0))
	stream.configure_local_flood_weather(0.0)
	for i in 60:
		stream.advance_local_flood_weather(1.0)
	var after: Dictionary=model.diagnostics()
	check(after.stored_m3<rain.stored_m3 and after.rain_m3==rain.rain_m3 and after.drained_m3>=rain.drained_m3 and absf(after.error_m3)<0.000001,"dry period recedes offscreen")
	print("AFTER ",after)
	stream.refresh(focus)
	check(adapter.chunks.size()==2 and adapter.rain_instance_count()==0,"weather resumes rendering after stream reload without rain")
	if not args.is_empty():
		await capture(args[0],"v34_after_rain.png")
	long_storm(layout,at)
	stream.disable_local_flood()
	check(not stream.flood_weather_enabled and stream.advance_local_flood_weather(1.0)==0,"disable stops weather")
	print("V34 WEATHER RESULT checks=",checks," failures=",failures)
	stream.free()
	quit(0 if failures==0 else 1)

func capture(directory: String, name: String) -> void:
	for i in 5:
		await RenderingServer.frame_post_draw
	check(root.get_texture().get_image().save_png(directory.path_join(name))==OK,"capture "+name)

func count_ripple_pixels() -> int:
	var img := root.get_texture().get_image()
	var count := 0
	for y in img.get_height():
		for x in img.get_width():
			var c := img.get_pixel(x,y)
			if c.r>0.6 and c.g>0.6 and c.b<0.15:
				count+=1
	return count

func particle_pixels() -> Array[int]:
	var img:=root.get_texture().get_image()
	var hits: Array[int]=[0,0,0]
	for y in img.get_height():
		for x in img.get_width():
			var c:=img.get_pixel(x,y)
			if c.r>0.7 and c.b>0.7 and c.g<0.15: hits[0]+=1
			elif c.g>0.7 and c.b>0.7 and c.r<0.15: hits[1]+=1
			elif c.r>0.7 and c.g>0.7 and c.b<0.15: hits[2]+=1
	return hits

func frame_cost(frames: int) -> float:
	for i in 6:
		await RenderingServer.frame_post_draw
	var t:=Time.get_ticks_usec()
	for i in frames:
		await RenderingServer.frame_post_draw
	return float(Time.get_ticks_usec()-t)/1000.0/frames

func long_storm(layout: RefCounted,at: Vector2) -> void:
	var model=GRID.new(layout,at+Vector2(16,4),Vector2i(32,32))
	model.set_rainfall(120.0)
	var begin:=Time.get_ticks_usec()
	for i in 600:
		model.advance_weather(1.0)
	var peak: Dictionary=model.diagnostics()
	model.set_rainfall(0.0)
	for i in 300:
		model.advance_weather(1.0)
	var final: Dictionary=model.diagnostics()
	var elapsed:=float(Time.get_ticks_usec()-begin)/1000000.0
	check(peak.input_m3>0 and final.stored_m3<peak.stored_m3 and absf(final.error_m3)<0.000001 and final.minimum_m3>=-0.000000001 and final.solid_m3==0,"900-second storm mass balance and recession")
	print("LONG STORM 600s rain + 300s dry peak=",peak," final=",final," elapsed_cpu_wall_s=",elapsed)
