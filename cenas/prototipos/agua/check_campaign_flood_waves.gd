extends SceneTree
const WORLD := preload("res://codigo/mundo/world_layout.gd")
const GRID := preload("res://cenas/prototipos/agua/campaign_flood_grid.gd")
class TestStream extends "res://codigo/sistema/streamed_environment.gd":
	func _prefetch_landmarks(_centers: Dictionary) -> void:
		pass
	func _landmarks(_chunk: Node3D,_key: Vector2i) -> void:
		pass
	func _vegetation(_chunk: Node3D,_rect: Rect2,_key: Vector2i) -> void:
		pass
var checks:=0
var failures:=0
func _initialize() -> void:
	call_deferred("run")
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
	var adapter=stream.flood_renderer
	var fx=adapter.contact_fx
	check(grid.enable_soil_weather(),"soil enabled")
	var start:=Vector3(at.x+2,0,at.y+2)
	check(stream.flood_mobility(start)==1.0,"default mobility unchanged")
	check(stream.enable_flood_contacts(),"contacts opt-in")
	var control=GRID.new(layout,at,dims)
	control.enable_soil_weather()
	var idx: int=4*32+4
	grid.inject(idx,0.16)
	control.inject(idx,0.16)
	for j in 6:
		grid.advance_weather(0.1)
		control.advance_weather(0.1)
	check(grid.water==control.water and grid.soil_water==control.soil_water,"flow tracking does not change hydraulics")
	var max_flow:=0.0
	for v in grid.flow: max_flow=maxf(max_flow,v.length())
	check(max_flow>0.01 and max_flow<=2.000001,"bounded nonzero flow max="+str(max_flow))
	check(absf(grid.diagnostics().error_m3)<0.000001,"mass balance")
	# Controlled flooded strip and saturated soil strip; soil volume seeded
	# through infiltration ledger to keep test accounting explicit.
	for z in range(3,7):
		for x in range(2,14):
			var i:=z*32+x
			grid.inject(i,0.11)
	for z in range(10,14):
		for x in range(2,14):
			var i:=z*32+x
			if grid.soil_capacity[i]>0:
				grid.soil_water[i]=grid.soil_capacity[i]*0.9
				grid.infiltrated+=grid.soil_water[i]
				grid.input_total+=grid.soil_water[i]
				grid.wetness[i]=0.9
	var wet:=Vector3(at.x+2.25,0,at.y+2.25)
	var mud:=Vector3(at.x+2.25,0,at.y+5.75)
	check(stream.flood_mobility(wet)<0.8 and stream.flood_mobility(wet)>=0.45,"deep water slows movement")
	check(stream.flood_mobility(mud)<0.9 and stream.flood_mobility(mud)>0.8,"mud slows movement")
	check(grid.sample_contact(wet+Vector3.UP*3.0).is_empty() and stream.flood_mobility(wet+Vector3.UP*3.0)==1.0,"upper floor rejected")
	check(grid.sample_contact(Vector3(INF,0,0)).is_empty() and grid.sample_contact(Vector3.ZERO).is_empty(),"invalid/outside samples rejected")
	var state: Dictionary=grid.export_state()
	for j in 12:
		stream.advance_grass(0.025,[{"id":"wet","foot":wet+Vector3(j*0.18,0,0),"velocity":Vector3(2,0,0)},{"id":"mud","foot":mud+Vector3(j*0.18,0,0),"velocity":Vector3(2,0,0)}])
	var splashes:=0
	var prints:=0
	for e in fx.effects:
		if e.splash: splashes+=1
		else: prints+=1
	check(splashes>0 and prints>0,"alternating contacts splashes=%d prints=%d"%[splashes,prints])
	check(grid.export_state()==state,"contacts do not inject or remove water")
	check(adapter.water_mat.get_shader_parameter("contact_count")==splashes,"wave events uploaded to shared water shader")
	var drops:=0
	for e in fx.effects:
		if e.splash:
			var n:=e.node as MultiMeshInstance3D
			if n!=null: drops+=n.multimesh.instance_count
	check(drops==splashes*18,"3D ballistic drops="+str(drops))
	var emitted: int=fx.emitted
	stream.advance_grass(0.1,[{"id":"wet","foot":wet+Vector3(30,0,0),"velocity":Vector3(3,0,0)}])
	check(fx.emitted==emitted,"teleport does not emit")
	adapter.refresh_field()
	if not args.is_empty():
		var env:=Environment.new()
		env.background_mode=Environment.BG_COLOR
		env.background_color=Color(0.35,0.40,0.45)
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
		var target:=Vector3(at.x+3.3,0,at.y+4)
		cam.position=target+Vector3(5,8,6)
		cam.look_at(target,Vector3.UP)
		cam.projection=Camera3D.PROJECTION_ORTHOGONAL
		cam.size=8
		cam.current=true
		for j in 5: await RenderingServer.frame_post_draw
		check(root.get_texture().get_image().save_png(args[0].path_join("v37_contacts.png"))==OK,"capture contacts")
		for e in fx.effects:
			if e.splash:
				e.node.material_override.set_shader_parameter("diagnostic",true)
		adapter.water_mat.set_shader_parameter("optical_debug",4)
		for j in 5: await RenderingServer.frame_post_draw
		var hits:=count_hits()
		check(hits.x>20 and hits.y>5,"GPU wave pixels=%d drop pixels=%d"%[hits.x,hits.y])
		check(root.get_texture().get_image().save_png(args[0].path_join("v37_wave_diagnostic.png"))==OK,"capture GPU diagnosis")
		adapter.water_mat.set_shader_parameter("contact_waves",false)
		for e in fx.effects:
			if e.splash: e.node.visible=false
		for j in 5: await RenderingServer.frame_post_draw
		check(count_hits()==Vector2i.ZERO,"GPU disabled control")
		adapter.water_mat.set_shader_parameter("contact_waves",true)
		adapter.water_mat.set_shader_parameter("optical_debug",0)
		for e in fx.effects:
			if e.splash:
				e.node.visible=true
				e.node.material_override.set_shader_parameter("diagnostic",false)
		check(adapter.flow_texture.get_image()!=null,"flow texture uploaded")
	# Lifetime and bounded memory; repeatedly create prints via controlled track.
	for j in 160:
		var x:=float(j%12)*0.18
		stream.advance_grass(0.025,[{"id":"mud","foot":mud+Vector3(x,0,0),"velocity":Vector3(2,0,0)}])
	check(fx.effects.size()<=64,"bounded effect pool")
	stream.advance_grass(46.0,[])
	check(fx.effects.is_empty() and adapter.water_mat.get_shader_parameter("contact_count")==0,"expired marks and waves removed")
	for j in 8:
		stream.advance_grass(0.025,[{"id":"mud","foot":mud+Vector3(j*0.18,0,0),"velocity":Vector3(2,0,0)}])
	check(not fx.effects.is_empty(),"marks recreated")
	stream.refresh(focus+Vector3(512,0,0))
	check(fx.effects.is_empty() and adapter.chunks.is_empty(),"stream unload removes marks")
	stream.disable_local_flood()
	check(stream.flood_mobility(wet)==1.0,"disable restores normal movement")
	stream.free()
	print("V37 RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)

func count_hits() -> Vector2i:
	var img:=root.get_texture().get_image()
	var result:=Vector2i.ZERO
	for y in img.get_height():
		for x in img.get_width():
			var c:=img.get_pixel(x,y)
			if c.g>0.7 and c.r<0.15 and c.b<0.15: result.x+=1
			if c.r>0.7 and c.b>0.7 and c.g<0.15: result.y+=1
	return result
