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
	check(adapter.water_mat.shader.code.contains("uniform bool geometric_contacts"),"geometric contact shader active")
	check(adapter.water_mat.shader.code.contains("uniform bool geometric_reflections"),"reflected geometry available")
	var old_solid: PackedByteArray=grid.solid.duplicate()
	for z in range(3,7):
		var i:=z*32+8
		grid.water[i+1]+=grid.water[i]
		grid.water[i]=0.0
		grid.solid[i]=1
	adapter.refresh_field()
	var faces: PackedVector4Array=fx.reflection_faces(Vector2(3.75,2.75))
	check(faces.size()>0 and faces.size()<=4,"bounded wall candidates")
	var events:=PackedVector4Array()
	var motions:=PackedVector4Array()
	var walls:=PackedVector4Array()
	events.resize(16)
	motions.resize(16)
	walls.resize(64)
	events[0]=Vector4(3.75,2.75,0.85,1.0)
	motions[0]=Vector4(1,0,2,0.16)
	for i in faces.size(): walls[i]=faces[i]
	var mat: ShaderMaterial=adapter.water_mat
	mat.set_shader_parameter("contact_events",events)
	mat.set_shader_parameter("contact_motion",motions)
	mat.set_shader_parameter("contact_walls",walls)
	mat.set_shader_parameter("contact_count",1)
	adapter.set_process(false)
	if not args.is_empty():
		var env:=Environment.new()
		env.background_mode=Environment.BG_COLOR
		env.background_color=Color(0.25,0.3,0.35)
		env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color=Color.WHITE
		env.ambient_light_energy=0.8
		var cam:=Camera3D.new()
		root.add_child(cam)
		var target:=Vector3(at.x+4,0.4,at.y+2.5)
		cam.position=target+Vector3(3,5,4)
		cam.look_at(target)
		cam.projection=Camera3D.PROJECTION_ORTHOGONAL
		cam.size=6
		cam.current=true
		cam.environment=env
		var sun:=DirectionalLight3D.new()
		root.add_child(sun)
		sun.rotation_degrees=Vector3(-50,35,0)
		mat.set_shader_parameter("clock",3.0)
		mat.set_shader_parameter("geometric_waves",false)
		mat.set_shader_parameter("geometric_reflections",false)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v69_wall_before.png"))==OK,"baseline capture")
		mat.set_shader_parameter("geometric_reflections",true)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v69_wall_after.png"))==OK,"reflected geometry capture")
		for e in fx.effects: e.node.visible=false
		cam.position=target+Vector3(0,10,0)
		cam.look_at(target,Vector3.FORWARD)
		env.ambient_light_energy=0.0
		sun.visible=false
		root.use_taa=false
		mat.set_shader_parameter("optical_debug",26)
		await frames()
		var bounced:=root.get_texture().get_image()
		var counts:=count_signed(bounced)
		print("REFLECTED crest/trough ",counts)
		check(counts.x>100 and counts.y>100,"reflected packet has positive and negative displacement")
		check(region_count(bounced,cam,grid.origin)==0,"no reflected height on far side")
		check(bounced.save_png(args[0].path_join("v69_reflected_debug.png"))==OK,"reflection diagnostic")
		mat.set_shader_parameter("geometric_reflections",false)
		await frames()
		check(count_signed(root.get_texture().get_image())==Vector2i.ZERO,"reflection geometry disabled")
		mat.set_shader_parameter("geometric_reflections",true)
		mat.set_shader_parameter("optical_debug",23)
		await frames()
		var combined:=root.get_texture().get_image()
		mat.set_shader_parameter("geometric_reflections",false)
		await frames()
		var incident:=root.get_texture().get_image()
		var agrees:=0
		var changed:=0
		var positive:=0
		var negative:=0
		for y in bounced.get_height():
			for x in bounced.get_width():
				var c:=bounced.get_pixel(x,y)
				var dh:=combined.get_pixel(x,y).r-incident.get_pixel(x,y).r
				var sign_value:=c.r-c.b
				if absf(sign_value)>0.12 and absf(dh)>0.008:
					changed+=1
					if sign_value*dh>0: agrees+=1
					if dh>0: positive+=1
					else: negative+=1
		print("HEIGHT combined vs incident changed/agrees/positive/negative ",changed,"/",agrees,"/",positive,"/",negative)
		check(changed>100 and agrees>changed*0.98 and positive>20 and negative>20,"reflected packet changes actual combined world height")
		mat.set_shader_parameter("geometric_reflections",true)
		mat.set_shader_parameter("optical_debug",26)
		events[0].z=0.01
		mat.set_shader_parameter("contact_events",events)
		await frames()
		check(count_signed(root.get_texture().get_image())==Vector2i.ZERO,"no visible early reflection")
		events[0].z=1.35
		mat.set_shader_parameter("contact_events",events)
		await frames()
		check(count_signed(root.get_texture().get_image())==Vector2i.ZERO,"expired reflection removed")
		events[0].z=0.85
		mat.set_shader_parameter("contact_events",events)
		grid.solid=old_solid
		check(grid.restore_state(state),"wall fixture restored")
		adapter.refresh_field()
		mat.set_shader_parameter("contact_walls",walls)
		mat.set_shader_parameter("contact_events",events)
		mat.set_shader_parameter("contact_motion",motions)
		mat.set_shader_parameter("contact_count",1)
		await frames()
		check(count_signed(root.get_texture().get_image())==Vector2i.ZERO,"stale wall candidates rejected")
		mat.set_shader_parameter("optical_debug",0)
		fx.sync_waves(mat)
	else:
		grid.solid=old_solid
		check(grid.restore_state(state),"wall fixture restored")
	check(grid.export_state()==state,"geometry preserves hydraulic state")
	stream.free()
	print("V69 REFLECTED RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for j in 6: await RenderingServer.frame_post_draw
func count_signed(img: Image) -> Vector2i:
	var n:=Vector2i.ZERO
	for y in img.get_height():
		for x in img.get_width():
			var c:=img.get_pixel(x,y)
			if c.r-c.b>0.08 and c.r-c.g>0.08: n.x+=1
			if c.b-c.r>0.08 and c.b-c.g>0.08: n.y+=1
	return n
func region_count(img: Image,cam: Camera3D,origin: Vector2) -> int:
	var p:=cam.unproject_position(Vector3(origin.x+4.65,0.4,origin.y+1.8))
	var q:=cam.unproject_position(Vector3(origin.x+5.6,0.4,origin.y+3.2))
	var count:=0
	for y in range(roundi(minf(p.y,q.y)),roundi(maxf(p.y,q.y))):
		for x in range(roundi(minf(p.x,q.x)),roundi(maxf(p.x,q.x))):
			var c:=img.get_pixel(x,y)
			if absf(c.r-c.b)>0.08 and maxf(c.r,c.b)-c.g>0.08: count+=1
	return count
