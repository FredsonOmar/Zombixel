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
	var rain: ShaderMaterial=adapter.rain_material
	check(rain.shader.code.contains("uniform bool crown_splashes"),"new splash shader")
	var instances: int=adapter.rain_instance_count()
	check(instances>0 and instances<=2656,"existing instance budget retained")
	adapter.sync_sky_reflection(cam)
	check(Vector3(rain.get_shader_parameter("splash_light_dir")).length()>0.99,"directional light synchronized")
	check(grid.canopy_enabled and grid.canopy_stored()>0.0,"storm fills canopy")
	check(adapter.residual_drip_instance_count()==0,"no separate residual batch during rain")
	for i in 10: stream.advance_local_flood_weather(1.0)
	check(not grid.storm_enabled and grid.rain_rate==0.0 and adapter.rain_instance_count()==0,"ordinary rain stops")
	var retained: float=grid.canopy_stored()
	check(retained>0.0,"canopy retains water after rain")
	var count: int=adapter.residual_drip_instance_count()
	check(count>0 and count<=256,"bounded residual drip batch active")
	var saved: Dictionary=grid.export_state()
	var input: float=grid.input_total
	var targets_valid:=true
	for j: int in adapter.drip_selected:
		var p: Color=adapter.drip_image.get_pixel(j%grid.size.x,j/grid.size.x)
		targets_valid=targets_valid and grid.solid[j]==0 and grid.rain_exposed[j]!=0 and p.r>0.0 and p.g>grid.bed[j]
	check(targets_valid,"drip field matches eligible hydraulic targets")
	var original_field: PackedByteArray=adapter.drip_image.get_data()
	adapter.residual_drips_enabled=false
	adapter.refresh_field()
	check(adapter.residual_drip_instance_count()==0 and grid.export_state()==saved,"visual override preserves storage")
	adapter.residual_drips_enabled=true
	adapter.refresh_field()
	check(adapter.residual_drip_instance_count()==count and adapter.drip_image.get_data()==original_field,"effect restored exactly")
	var before_hits:=0
	var after_hits:=0
	var drip_center:=Vector3.ZERO
	for j: int in adapter.drip_selected:
		var p: Vector2=grid.center_at(j)
		drip_center+=Vector3(p.x,grid.surface_bed(j)+1.0,p.y)
	drip_center/=float(maxi(1,adapter.drip_selected.size()))
	if not args.is_empty():
		cam.position=drip_center+Vector3(5,3,5)
		cam.look_at(drip_center)
		cam.size=5.0
		root.use_taa=false
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps=0
		adapter.drip_material.set_shader_parameter("clock",3.0)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v78_after_storm.png"))==OK,"residual normal capture")
		for tree in trees: tree.visible=false
		cam.position=drip_center+Vector3(4,0.7,5)
		cam.look_at(drip_center)
		adapter.drip_material.set_shader_parameter("diagnostic",1)
		before_hits=await sample_drips(adapter,args[0],"v78_drips_debug.png")
		check(before_hits>20,"residual drops visible after storm")
		cam.position=drip_center+Vector3(3,8,3)
		cam.look_at(drip_center-Vector3.UP)
		adapter.drip_material.set_shader_parameter("diagnostic",2)
		var rings:=await sample_drips(adapter,args[0],"v78_impacts_debug.png")
		print("RESIDUAL ring pixels ",rings)
		check(rings>20,"residual impacts on wet ground visible")
		cam.position=drip_center+Vector3(4,0.7,5)
		cam.look_at(drip_center)
		adapter.drip_material.set_shader_parameter("diagnostic",1)
		check(grid.export_state()==saved,"render leaves model unchanged")
	for i in 45: grid.advance_weather(1.0)
	adapter.refresh_field()
	var later: float=grid.canopy_stored()
	check(absf(later-retained*exp(-1.0))<0.000000001,"residual storage declines")
	check(adapter.residual_drip_instance_count()>0,"dripping persists after 45 seconds")
	if not args.is_empty():
		after_hits=await sample_drips(adapter,args[0],"v78_late_drips_debug.png")
		print("RESIDUAL pixels initial/45s ",before_hits,"/",after_hits)
		check(after_hits>0 and after_hits<before_hits,"visible drip density declines")
		adapter.drip_material.set_shader_parameter("diagnostic",0)
	for i in 180: grid.advance_weather(1.0)
	adapter.refresh_field()
	check(adapter.residual_drip_instance_count()==0,"low storage hides residual batch")
	check(grid.input_total==input and absf(grid.diagnostics().error_m3)<0.000001,"dry drainage conserved")
	check(grid.restore_state(saved),"restore post-storm state")
	adapter.refresh_field()
	check(adapter.residual_drip_instance_count()==count and adapter.drip_image.get_data()==original_field,"restored reservoir restores visual density")
	adapter.set_resident([])
	check(adapter.residual_drip_instance_count()==0,"unload removes visual instances")
	adapter.sync(stream.chunks)
	check(adapter.residual_drip_instance_count()==count and grid.export_state()==saved,"reload restores effect without changing state")
	check(absf(grid.sediment_budget().error_kg)<0.00000001,"sediment conserved")
	print("RESIDUAL instances=",count," litres initial/45s=",retained*1000.0,"/",later*1000.0)
	stream.free()
	owner.free()
	print("V78 DRIP RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 3: await RenderingServer.frame_post_draw
func sample_drips(adapter: Node3D,folder: String,name: String) -> int:
	var sum:=0
	var best:=0
	for i in 12:
		adapter.drip_material.set_shader_parameter("clock",3.0+float(i)*0.16)
		await frames()
		var img:=root.get_texture().get_image()
		var n:=0
		for y in img.get_height():
			for x in img.get_width():
				var p:=img.get_pixel(x,y)
				if minf(p.r-p.g,p.b-p.g)>0.2: n+=1
		sum+=n
		if n>best:
			best=n
			img.save_png(folder.path_join(name))
	return sum
