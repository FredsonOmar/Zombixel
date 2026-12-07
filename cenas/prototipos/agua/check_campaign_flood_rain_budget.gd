extends SceneTree
const WORLD:=preload("res://codigo/mundo/world_layout.gd")
const AUTO:=preload("res://cenas/prototipos/agua/campaign_flood_auto_planar.gd")
const GRASS:=preload("res://codigo/mundo/vegetacao/grass_contact_field.gd")
const RIG:=preload("res://codigo/apresentacao/iluminacao/rig_iluminacao_3d.gd")
# Native terrain, trees and grass; only asset-heavy landmarks and shrubs excluded.
class TestStream extends "res://codigo/sistema/streamed_environment.gd":
	func _prefetch_landmarks(_centers: Dictionary) -> void: pass
	func _landmarks(_chunk: Node3D,_key: Vector2i) -> void: pass
	func _shrubs(_chunk: Node3D,_key: Vector2i) -> void: pass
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
	var stream:=TestStream.new()
	stream.layout=layout
	root.add_child(stream)
	stream.refresh(Vector3(-2700,0,-1800))
	check(stream.chunks.size()==9 and not stream.grass_fields.is_empty(),"native forest streaming and grass")
	var roots: Array=stream.chunks.values()
	var trees: Array[Node]=stream.find_children("PeripheryTree","Node3D",true,false)
	check(trees.size()>0,"native trees="+str(trees.size()))
	var center:=Vector2.ZERO
	var best:=INF
	for tree in trees:
		var p:=Vector2(tree.global_position.x,tree.global_position.z)+Vector2(2,0)
		var at: Vector2=(p-Vector2(8,8)).snapped(Vector2(0.5,0.5))
		var area:=Rect2(at,Vector2(16,16))
		if not layout.bounds.encloses(area): continue
		var clear:=true
		for body in layout.water:
			if body.rect.intersects(area): clear=false
		if not clear: continue
		var lo:=INF
		var hi:=-INF
		for z in 5:
			for x in 5:
				var h: float=layout.height_at(at+Vector2(x,z)*4.0)
				lo=minf(lo,h)
				hi=maxf(hi,h)
		var nearest:=INF
		for field in stream.grass_fields.values():
			for pose in field.poses:
				var t: Transform3D=field.global_transform*pose
				nearest=minf(nearest,p.distance_to(Vector2(t.origin.x,t.origin.z)))
		var score: float=nearest+(hi-lo)*40.0
		if score<best:
			best=score
			center=at+Vector2(8,8)
	check(is_finite(best),"land-only forest site selected")
	if not is_finite(best):
		quit(1)
		return
	var at:=center-Vector2(8,8)
	var focus:=Vector3(center.x,layout.height_at(center),center.y)
	print("SITE ",at," focus ",focus," score ",best)
	check(stream.enable_local_flood(at,Vector2i(32,32)),"native site flood window")
	var grid=stream.flood_grid
	var adapter=stream.flood_renderer
	grid.enable_soil_weather()
	grid.enable_sediments()
	var level: float=roundf((focus.y+0.22)/0.02)*0.02
	for z in range(2,30):
		for x in range(2,30):
			var i:=z*32+x
			if grid.solid[i]!=0: continue
			var p:=Vector2((x-15.5)/13.0,(z-15.5)/11.0)
			var r:=p.length()
			var edge:=1.0+0.09*sin(p.angle()*3.0)+0.05*cos(p.angle()*5.0)
			if r<edge:
				var depth: float=maxf(0.0,level-grid.bed[i])*smoothstep(0.0,0.17,edge-r)
				grid.inject(i,depth*grid.AREA)
				if x<12: grid.add_sediment(i,0.002)
	for i in 10: grid.advance_weather(0.1)
	adapter.refresh_field()
	var state: Dictionary=grid.export_state()
	check(grid.diagnostics().stored_m3>0.1 and absf(grid.diagnostics().error_m3)<0.000001,"moving basin water conserved")
	check(absf(grid.sediment_budget().error_kg)<0.00000001,"sediment conserved")
	# Prove root ordering uses chunk coordinates rather than world-origin transforms.
	var key: Vector2i=layout.chunk_key(center)
	var near_chunk: Node3D=stream.chunks[key]
	check(AUTO.root_distance(near_chunk,center)==0.0,"containing chunk correctly prioritized")
	var far:=Node3D.new()
	far.set_meta("chunk",key+Vector2i(5,5))
	root.add_child(far)
	check(AUTO.root_distance(far,center)>100000.0,"distant origin-aligned chunk ranked later")
	# A sparse batch's giant AABB straddles the pool but neither tuft is close.
	var fake:=GRASS.new()
	root.add_child(fake)
	var poses: Array[Transform3D]=[Transform3D(Basis.IDENTITY,focus+Vector3(-50,0,0)),Transform3D(Basis.IDENTITY,focus+Vector3(50,0,0))]
	var colors: Array[Color]=[Color.WHITE,Color.WHITE]
	fake.configure(poses,colors)
	check(AUTO.candidates([fake],center,level).is_empty(),"distant sparse batch rejected despite overlapping AABB")
	fake.free()
	far.free()
	var owner:=Node3D.new()
	root.add_child(owner)
	var rig:=RIG.new()
	rig.setup(owner)
	rig.set_time(720.0)
	var cam:=Camera3D.new()
	root.add_child(cam)
	cam.position=focus+Vector3(9,8,10)
	cam.look_at(focus+Vector3.UP*0.4)
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=17
	cam.current=true
	cam.environment=rig.environment
	stream.set_flood_sky_lights(rig.sun,rig.moon)
	stream.configure_flood_reflections(true,rig.sun)
	adapter.refresh_automatic_planar()
	adapter.sync_sky_reflection(cam)
	adapter.set_process(false)
	var native_sources:=0
	if is_instance_valid(adapter.planar):
		adapter.planar.update_view(cam,true)
		native_sources=adapter.planar.sources.size()
	if is_instance_valid(adapter.secondary_planar):
		adapter.secondary_planar.update_view(cam,true)
		native_sources+=adapter.secondary_planar.sources.size()
	print("NATIVE reflection sources ",native_sources)
	check(native_sources>0 and native_sources<=64,"native reflection discovery bounded")
	var mat: ShaderMaterial=adapter.water_mat
	check(mat.shader.code.contains("uniform bool organic_rain"),"organic rain shader active")
	check(stream.start_local_storm(180.0,20.0,Vector2(4,-2)),"natural site storm starts")
	for i in 10: stream.advance_local_flood_weather(1.0)
	adapter.advance_wave_wind(10.0)
	check(grid.rain_rate>100.0 and adapter.rain_instance_count()>0,"active storm and rain particles")
	check(absf(grid.diagnostics().error_m3)<0.000001,"storm mass conserved")
	state=grid.export_state()
	check(adapter.rain_detail_active and adapter.rain_detail_region.size==Vector2i(32,32),"storm automatically refines at most 64 m2")
	var region: Rect2i=adapter.rain_detail_region
	var patch_key: Vector2i=adapter.chunks.keys()[0]
	var water: MeshInstance3D=adapter.chunks[patch_key].get_node("FloodSurface")
	var base: ArrayMesh=water.get_meta("base_mesh")
	var refined: ArrayMesh=water.mesh
	var builds: int=adapter.detail_builds
	check(refined!=base and builds>0,"refinement active")
	for i in 10: adapter.refresh_field()
	check(adapter.detail_builds==builds and water.mesh==refined,"no rebuilding during stable storm")
	var start:=Time.get_ticks_usec()
	adapter.rain_detail_enabled=false
	adapter.update_rain_detail()
	check(water.mesh==base,"quality override restores base")
	adapter.rain_detail_enabled=true
	adapter.update_rain_detail()
	var warm_ms:=float(Time.get_ticks_usec()-start)/1000.0
	print("CACHE switch ms=",warm_ms," builds=",adapter.detail_builds," hits=",adapter.detail_cache_hits)
	check(water.mesh==refined and adapter.detail_builds==builds and adapter.detail_cache_hits>0,"warm activation reuses exact mesh")
	# Explicitly exercise ownership arbitration independently of contact timing.
	adapter.contact_detail_locked=true
	var alternative:=Rect2i(Vector2i(0,0),Vector2i(32,32))
	if alternative==region: alternative.position=Vector2i(32,32)
	adapter.set_contact_detail(alternative)
	adapter.update_rain_detail()
	check(adapter.contact_detail_region==alternative,"rain cannot override locked contact detail")
	adapter.contact_detail_locked=false
	adapter.update_rain_detail()
	check(adapter.contact_detail_region==region and water.mesh==refined,"rain resumes its cached region")
	check(water.get_meta("detail_cache").size()<=2,"cache bounded")
	print("TRIANGLES coarse/refined ",base.surface_get_array_index_len(0)/3,"/",refined.surface_get_array_index_len(0)/3," region=",region)
	check(adapter.choose_rain_detail()==brute_region(grid),"summed-area selection matches original search")
	var times:=Vector2.ZERO
	for i in 20:
		var begin:=Time.get_ticks_usec()
		var old:=brute_region(grid)
		times.x+=float(Time.get_ticks_usec()-begin)
		begin=Time.get_ticks_usec()
		var fast: Rect2i=adapter.choose_rain_detail()
		times.y+=float(Time.get_ticks_usec()-begin)
		if old!=fast: failures+=1
	print("SELECTION mean brute/prefix ms ",times/20000.0)
	var previous_builds: int=adapter.detail_builds
	for i in 120: adapter.observe_rain_geometry_budget(1.0/30.0)
	check(adapter.rain_detail_suppressed and adapter.rain_geometry_budget.tier==2 and water.mesh==base,"sustained load drops rain tessellation")
	check(adapter.rain_detail_active and adapter.rain_detail_region==region,"suppression retains storm region")
	for i in 240: adapter.observe_rain_geometry_budget(1.0/60.0)
	check(adapter.rain_detail_suppressed and water.mesh==base,"neutral frame time keeps stable quality")
	for i in 300: adapter.observe_rain_geometry_budget(1.0/120.0)
	check(not adapter.rain_detail_suppressed and water.mesh==refined,"recovery restores cached fine mesh")
	check(adapter.detail_builds==previous_builds,"budget transitions do not rebuild")
	adapter.contact_detail_locked=true
	for i in 120: adapter.observe_rain_geometry_budget(1.0/30.0)
	check(adapter.rain_detail_suppressed and water.mesh==refined,"budget does not override active contact")
	adapter.contact_detail_locked=false
	adapter.update_rain_detail()
	check(water.mesh==base,"suppressed rain returns to base after contact")
	adapter.rain_geometry_budget.enabled=false
	adapter.observe_rain_geometry_budget(0.016)
	check(not adapter.rain_detail_suppressed and water.mesh==refined,"fixed quality override restores detail")
	check(adapter.detail_builds==previous_builds,"fixed quality uses cache")
	if not args.is_empty():
		mat.set_shader_parameter("clock",3.0)
		await frames()
		var high:=root.get_texture().get_image()
		check(high.save_png(args[0].path_join("v72_high.png"))==OK,"high quality capture")
		adapter.rain_geometry_budget.enabled=true
		for i in 120: adapter.observe_rain_geometry_budget(1.0/30.0)
		await frames()
		var low:=root.get_texture().get_image()
		check(low.save_png(args[0].path_join("v72_economy.png"))==OK,"economy capture")
		check(high.get_data()!=low.get_data(),"geometry quality difference rendered")
		for i in 300: adapter.observe_rain_geometry_budget(1.0/120.0)
		await frames()
		check(root.get_texture().get_image().get_data()==high.get_data(),"restored quality matches frozen original")
		check(adapter.detail_builds==previous_builds,"GPU transitions reuse cache")

	check(grid.export_state()==state,"render does not change hydraulic state")
	for i in 10: stream.advance_local_flood_weather(1.0)
	check(not grid.storm_enabled and adapter.rain_instance_count()==0,"natural storm ends")
	check(not adapter.rain_detail_active and water.mesh==base,"storm end restores coarse mesh")
	check(absf(grid.diagnostics().error_m3)<0.000001 and absf(grid.sediment_budget().error_kg)<0.00000001,"final budgets conserved")
	stream.free()
	owner.free()
	print("V72 RAIN BUDGET RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 8: await RenderingServer.frame_post_draw

func brute_region(grid: RefCounted) -> Rect2i:
	var best_score:=0
	var best:=Rect2i()
	var span:=Vector2i(mini(16,grid.size.x),mini(16,grid.size.y))
	var end:=Vector2i(grid.size)-span
	var xs: Array[int]=[]
	var zs: Array[int]=[]
	for x in range(0,end.x+1,8): xs.append(x)
	for z in range(0,end.y+1,8): zs.append(z)
	if xs.back()!=end.x: xs.append(end.x)
	if zs.back()!=end.y: zs.append(end.y)
	for z in zs:
		for x in xs:
			var score:=0
			for dz in span.y:
				for dx in span.x:
					var i: int=(z+dz)*grid.size.x+x+dx
					if grid.solid[i]==0 and grid.rain_exposed[i]!=0 and grid.water[i]>0.035*grid.AREA: score+=1
			if score>best_score:
				best_score=score
				best=Rect2i(Vector2i(x,z)*2,span*2)
	return best
