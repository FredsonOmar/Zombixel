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
	var holder: Node3D=adapter.chunks.values()[0]
	var water: MeshInstance3D=holder.get_node("FloodSurface")
	var base: ArrayMesh=water.get_meta("base_mesh")
	var refined: ArrayMesh=water.mesh
	var region: Rect2i=adapter.contact_detail_region
	check(region.size==Vector2i(32,32) and region.has_area(),"automatic detail region bounded to 64 square metres")
	check(refined!=base,"real contact activates fine mesh")
	var base_tri:=base.surface_get_array_index_len(0)/3
	var fine_tri:=refined.surface_get_array_index_len(0)/3
	print("MESH triangles coarse/refined ",base_tri,"/",fine_tri)
	check(fine_tri>base_tri and fine_tri<base_tri*2,"bounded triangle growth")
	adapter.update_contact_detail()
	check(water.mesh==refined and adapter.contact_detail_region==region,"active contact retains same mesh")
	check_mesh(refined,Vector2(grid.size)*grid.DX)
	if not args.is_empty():
		var env:=Environment.new()
		env.background_mode=Environment.BG_COLOR
		env.background_color=Color(0.25,0.3,0.35)
		env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color=Color.WHITE
		env.ambient_light_energy=0.8
		var cam:=Camera3D.new()
		root.add_child(cam)
		var target:=Vector3(at.x+3.75,0.4,at.y+2.75)
		cam.position=target+Vector3(3,5,4)
		cam.look_at(target)
		cam.projection=Camera3D.PROJECTION_ORTHOGONAL
		cam.size=5
		cam.current=true
		cam.environment=env
		var sun:=DirectionalLight3D.new()
		root.add_child(sun)
		sun.rotation_degrees=Vector3(-50,35,0)
		adapter.set_process(false)
		var mat: ShaderMaterial=adapter.water_mat
		mat.set_shader_parameter("clock",3.0)
		mat.set_shader_parameter("geometric_waves",false)
		water.mesh=base
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v67_contact_coarse.png"))==OK,"coarse capture")
		water.mesh=refined
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v67_contact_refined.png"))==OK,"refined capture")
		for e in fx.effects: e.node.visible=false
		cam.position=target+Vector3(0,10,0)
		cam.look_at(target,Vector3.FORWARD)
		env.ambient_light_energy=0.0
		sun.visible=false
		root.use_taa=false
		mat.set_shader_parameter("optical_debug",24)
		var events:=PackedVector4Array()
		var motions:=PackedVector4Array()
		events.resize(16)
		motions.resize(16)
		events[0]=Vector4(3.75,2.75,0.55,1.0)
		motions[0]=Vector4(1,0,2,0.16)
		mat.set_shader_parameter("contact_events",events)
		mat.set_shader_parameter("contact_motion",motions)
		mat.set_shader_parameter("contact_count",1)
		water.mesh=base
		await frames()
		var coarse:=root.get_texture().get_image()
		water.mesh=refined
		await frames()
		var fine:=root.get_texture().get_image()
		check(coarse.save_png(args[0].path_join("v67_pulse_coarse.png"))==OK and fine.save_png(args[0].path_join("v67_pulse_refined.png"))==OK,"pulse diagnostic captures")
		var full: ArrayMesh=adapter.CONTACT_MESH.build(base,adapter.patch_rect(adapter.chunks.keys()[0]),grid.origin,Vector2(grid.size)*grid.DX,Rect2i(Vector2i.ZERO,grid.size*2))
		water.mesh=full
		await frames()
		var reference:=root.get_texture().get_image()
		var err_coarse:=0.0
		var err_fine:=0.0
		var active:=0
		for y in fine.get_height():
			for x in fine.get_width():
				var p:=reference.get_pixel(x,y)
				if absf(p.r-p.b)<0.04: continue
				var q:=coarse.get_pixel(x,y)
				var r:=fine.get_pixel(x,y)
				err_coarse+=absf((p.r-p.b)-(q.r-q.b))
				err_fine+=absf((p.r-p.b)-(r.r-r.b))
				active+=1
		print("REFERENCE active/coarse error/refined error ",active,"/",err_coarse,"/",err_fine)
		check(active>100 and err_fine<err_coarse*0.5,"local refinement approaches uniform fine reference")
		mat.set_shader_parameter("optical_debug",0)
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps=0
		var vp:=root.get_viewport_rid()
		RenderingServer.viewport_set_measure_render_time(vp,true)
		var timings: Array[float]=[]
		for mesh in [base,refined,base,refined]:
			water.mesh=mesh
			await frames()
			var sum:=0.0
			var n:=0
			for i in 90:
				await RenderingServer.frame_post_draw
				var ms:=RenderingServer.viewport_get_measured_render_time_gpu(vp)
				if ms>0.0:
					sum+=ms
					n+=1
			check(n>=80,"valid GPU samples")
			timings.append(sum/maxi(n,1))
			print("BENCH triangles=",mesh.surface_get_array_index_len(0)/3," gpu ms=",timings.back())
		print("BENCH coarse/refined ",(timings[0]+timings[2])*0.5,"/",(timings[1]+timings[3])*0.5)
		RenderingServer.viewport_set_measure_render_time(vp,false)
		water.mesh=refined
		fx.sync_waves(mat)
	adapter.contact_detail_enabled=false
	adapter.update_contact_detail()
	check(water.mesh==base and not adapter.contact_detail_region.has_area(),"fixed coarse override restores base")

	check(grid.export_state()==state,"geometry leaves hydraulic state unchanged")
	stream.free()
	print("V67 DETAIL RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for j in 6: await RenderingServer.frame_post_draw
func check_mesh(mesh: ArrayMesh,extent: Vector2) -> void:
	var arrays:=mesh.surface_get_arrays(0)
	var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
	var uv: PackedVector2Array=arrays[Mesh.ARRAY_TEX_UV]
	var idx: PackedInt32Array=arrays[Mesh.ARRAY_INDEX]
	var edges: Dictionary={}
	var area:=0.0
	var bad:=0
	for i in range(0,idx.size(),3):
		var a:=vertices[idx[i]]
		var b:=vertices[idx[i+1]]
		var c:=vertices[idx[i+2]]
		var signed: float=(b.x-a.x)*(c.z-a.z)-(b.z-a.z)*(c.x-a.x)
		if signed<=0.0: bad+=1
		area+=signed*0.5
		for e in [[idx[i],idx[i+1]],[idx[i+1],idx[i+2]],[idx[i+2],idx[i]]]:
			var key:=Vector2i(mini(e[0],e[1]),maxi(e[0],e[1]))
			edges[key]=int(edges.get(key,0))+1
	var cracks:=0
	for e in edges:
		if edges[e]==2: continue
		var a:=vertices[e.x]
		var b:=vertices[e.y]
		var boundary: bool=(a.x==b.x and (a.x==0.0 or a.x==extent.x)) or (a.z==b.z and (a.z==0.0 or a.z==extent.y))
		if edges[e]!=1 or not boundary: cracks+=1
	check(bad==0 and absf(area-extent.x*extent.y)<0.001,"all triangle orientations and total area preserved")
	check(cracks==0,"no unmatched internal edges")
	var uv_error:=0.0
	for i in vertices.size(): uv_error=maxf(uv_error,uv[i].distance_to(Vector2(vertices[i].x,vertices[i].z)/extent))
	check(uv_error<0.000001,"all vertices share exact field coordinates")
