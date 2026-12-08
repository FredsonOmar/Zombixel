extends SceneTree
const WORLD:=preload("res://codigo/mundo/world_layout.gd")
const GRID:=preload("res://cenas/prototipos/agua/campaign_flood_grid.gd")
const CODEC:=preload("res://cenas/prototipos/agua/campaign_flood_checkpoint.gd")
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
	var layout= WORLD.new()
	layout.generate(812)
	var at:=Vector2(-1424,-944)
	var dims:=Vector2i(32,32)
	var stream:=TestStream.new()
	stream.layout=layout
	root.add_child(stream)
	var focus:=Vector3(at.x+8,0,at.y+8)
	stream.refresh(focus)
	check(stream.enable_local_flood(at,dims),"window enabled")
	var grid=stream.flood_grid
	var control=GRID.new(layout,at,dims)
	grid.enable_sediments()
	check(not grid.add_sediment(-1,1.0) and not grid.add_sediment(0,NAN) and not grid.add_sediment(0,-1.0),"invalid sediment rejected")
	var sources:=0
	for z in range(4,12):
		for x in range(4,12):
			var i:=z*32+x
			if grid.solid[i]!=0: continue
			grid.inject(i,0.055+0.025*(12-x))
			control.inject(i,0.055+0.025*(12-x))
			if x<8:
				grid.add_sediment(i,0.025)
				sources+=1
	var outlet:=8*32+12
	check(grid.set_drain(outlet,0.005) and control.set_drain(outlet,0.005),"outlet configured")
	var kg: float=sources*0.025
	for i in 20:
		grid.advance_weather(0.1)
		control.advance_weather(0.1)
	var peak: Dictionary=grid.sediment_budget()
	print("PEAK ",peak)
	check(peak.suspended_kg>0.001 and peak.foam_volume_index>0.001,"entrainment and foam production")
	check(grid.water==control.water and grid.wetness==control.wetness,"tracers leave hydraulic state identical")
	check(absf(peak.error_kg)<0.00000001 and absf(peak.input_kg-kg)<0.00000001,"conserved sediment mass")
	var transported:=0.0
	for z in range(0,32):
		for x in range(8,32):
			transported+=grid.suspended[z*32+x]+grid.settled[z*32+x]
	check(transported>0.00001,"sediment transported beyond source="+str(transported))
	var saved: Dictionary=grid.export_state()
	var restored:=CODEC.decode(layout,JSON.parse_string(JSON.stringify(CODEC.encode(grid,true))))
	check(not restored.is_empty() and restored.grid.export_state()==saved,"v5 checkpoint exact")
	var bad: Dictionary=saved.duplicate(true)
	bad.sediment_input+=1.0
	check(not grid.restore_state(bad) and grid.export_state()==saved,"corrupt sediment budget rejected atomically")
	bad=saved.duplicate(true)
	bad.foam_mass[0]=100.0
	check(not grid.restore_state(bad),"invalid foam fraction rejected")
	var old: Dictionary=control.export_state()
	old.version=4
	# V4 predates both sediment (V5) and canopy (V6) fields.
	for key in ["sediment_enabled","suspended","settled","foam_mass","sediment_input","sediment_out","canopy_enabled","canopy_water"]: old.erase(key)
	var migrated=GRID.new(layout,at,dims)
	check(migrated.restore_state(old) and not migrated.sediment_enabled,"v4 migration")
	var envelope: Dictionary=CODEC.encode(control,true)
	envelope.payload=Marshalls.raw_to_base64(var_to_bytes(old))
	var legacy:=CODEC.decode(layout,envelope)
	check(not legacy.is_empty() and legacy.grid.export_state()==migrated.export_state(),"old checkpoint envelope readable")
	var mixed:=old.duplicate(true)
	mixed.canopy_enabled=false
	envelope.payload=Marshalls.raw_to_base64(var_to_bytes(mixed))
	check(CODEC.decode(layout,envelope).is_empty(),"mixed-version envelope rejected")
	var resumed: RefCounted=restored.grid
	for i in 30: grid.advance_weather(1.0/60.0)
	for i in 5: resumed.advance_weather(0.1)
	check(grid.export_state()==resumed.export_state(),"fixed-step sediment continuation")
	var adapter=stream.flood_renderer
	adapter.refresh_field()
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
		var target:=Vector3(at.x+4,0,at.y+4)
		cam.position=target+Vector3(5,8,6)
		cam.look_at(target,Vector3.UP)
		cam.projection=Camera3D.PROJECTION_ORTHOGONAL
		cam.size=9
		cam.current=true
		await capture(args[0],"v40_surface.png")
		adapter.water_mat.set_shader_parameter("optical_debug",5)
		await capture(args[0],"v40_foam.png")
		var foam:=pixels(5)
		adapter.water_mat.set_shader_parameter("optical_debug",6)
		await capture(args[0],"v40_sediment.png")
		var sediment:=pixels(6)
		check(foam>20 and sediment>20,"GPU foam/sediment pixels=%d/%d"%[foam,sediment])
		adapter.water_mat.set_shader_parameter("surface_detail",false)
		for i in 5: await RenderingServer.frame_post_draw
		check(pixels(6)==0,"GPU disabled control")
		adapter.water_mat.set_shader_parameter("optical_debug",0)
		adapter.water_mat.set_shader_parameter("surface_detail",true)
	stream.refresh(focus+Vector3(512,0,0))
	for i in 120: grid.advance_weather(1.0)
	var final: Dictionary=grid.sediment_budget()
	print("FINAL ",final)
	check(final.out_kg>0.0,"sediment exported through drainage")
	check(final.suspended_kg<peak.suspended_kg and final.settled_kg>0.0,"settling during recession")
	check(final.foam_volume_index<peak.foam_volume_index,"foam dissipates")
	check(absf(final.error_kg)<0.00000001 and absf(grid.diagnostics().error_m3)<0.000001,"both mass budgets conserved")
	stream.refresh(focus)
	check(not adapter.chunks.is_empty(),"reload after sediment simulation")
	stream.free()
	print("V40 RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func capture(dir: String,name: String) -> void:
	for i in 5: await RenderingServer.frame_post_draw
	check(root.get_texture().get_image().save_png(dir.path_join(name))==OK,"capture "+name)
func pixels(kind: int) -> int:
	var img:=root.get_texture().get_image()
	var n:=0
	for y in img.get_height():
		for x in img.get_width():
			var c:=img.get_pixel(x,y)
			if kind==5 and c.r>0.7 and c.g>0.3 and c.g<0.85 and c.b<0.15: n+=1
			if kind==6 and c.b>0.7 and c.r<0.15 and c.g<0.15: n+=1
	return n
