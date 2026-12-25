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
	if not args.is_empty():
		var mat: ShaderMaterial=adapter.water_mat
		mat.set_shader_parameter("clock",3.0)
		mat.set_shader_parameter("rounded_shore",false)
		await frames()
		var before:=root.get_texture().get_image()
		check(before.save_png(args[0].path_join("v57_forest_before.png"))==OK,"original shoreline capture")
		mat.set_shader_parameter("rounded_shore",true)
		await frames()
		var after:=root.get_texture().get_image()
		check(after.save_png(args[0].path_join("v57_forest_after.png"))==OK,"rounded shoreline capture")
		# Isolate coverage from ACES, fog and scene lighting.
		rig.environment.tonemap_mode=Environment.TONE_MAPPER_LINEAR
		rig.environment.tonemap_exposure=1.0
		rig.environment.fog_enabled=false
		rig.environment.ambient_light_energy=0.0
		rig.sun.visible=false
		root.use_taa=false
		mat.set_shader_parameter("optical_debug",16)
		await frames()
		var smooth_mask:=root.get_texture().get_image()
		mat.set_shader_parameter("rounded_shore",false)
		await frames()
		var old_mask:=root.get_texture().get_image()
		var full:=0.0
		for y in old_mask.get_height():
			for x in old_mask.get_width():
				full=maxf(full,mask_value(old_mask.get_pixel(x,y)))
		var edge_old:=0
		var edge_new:=0
		var core_changed:=0
		var outside_changed:=0
		var sum_old:=0.0
		var sum_new:=0.0
		var brightened:=0
		for y in old_mask.get_height():
			for x in old_mask.get_width():
				var a:=mask_value(old_mask.get_pixel(x,y))/maxf(full,0.001)
				var b:=mask_value(smooth_mask.get_pixel(x,y))/maxf(full,0.001)
				if a>0.05 and a<0.95: edge_old+=1
				if b>0.05 and b<0.95: edge_new+=1
				if a>0.995 and b<0.995: core_changed+=1
				if a<=0.001 and b>0.001: outside_changed+=1
				if b>a+0.02: brightened+=1
				sum_old+=a
				sum_new+=b
		print("COVERAGE partial old/new ",edge_old,"/",edge_new," core changed=",core_changed," outside=",outside_changed," brightened=",brightened," weighted old/new=",sum_old,"/",sum_new)
		check(full>0.3 and edge_old>100,"valid shoreline diagnostic")
		check(edge_new>edge_old,"broader partially covered transition")
		check(outside_changed==0 and brightened==0,"no extension of optical wet support")
		check(sum_new>sum_old*0.90,"preserves at least 90 percent of weighted optical coverage")
		check(old_mask.save_png(args[0].path_join("v57_coverage_before.png"))==OK and smooth_mask.save_png(args[0].path_join("v57_coverage_after.png"))==OK,"coverage captures")
		mat.set_shader_parameter("rounded_shore",true)
		mat.set_shader_parameter("optical_debug",0)

	check(grid.export_state()==state,"render does not change hydraulic state")
	stream.free()
	owner.free()
	print("V57 SHORE RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 8: await RenderingServer.frame_post_draw

func mask_value(c: Color) -> float:
	return maxf(0.0,minf(c.r,c.b)-c.g)
