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
	check(rain.shader.code.contains("uniform bool natural_fall"),"natural falling rain shader")
	if DisplayServer.get_name()!="headless":
		var pairs:=0
		var valid:=true
		for holder in adapter.chunks.values():
			var node:=holder.get_node_or_null("RainVisual") as MultiMeshInstance3D
			if node==null: continue
			var mm:=node.multimesh
			for i in range(mm.instance_count-1):
				var d:=mm.get_instance_custom_data(i)
				if d.b>0.01: continue
				var e:=mm.get_instance_custom_data(i+1)
				valid=valid and absf(e.b-0.5)<0.01 and d.r==e.r and d.g==e.g and mm.get_instance_transform(i)==mm.get_instance_transform(i+1)
				pairs+=1
		check(valid and pairs>100,"fall and impact share phase, speed seed and anchor")
		print("PAIRED impacts ",pairs)
	if not args.is_empty():
		cam.position=focus+Vector3(4,5,4)
		cam.look_at(focus)
		cam.size=9.0
		root.use_taa=false
		rain.set_shader_parameter("clock",3.0)
		mat.set_shader_parameter("clock",3.0)
		rain.set_shader_parameter("natural_fall",false)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v75_before.png"))==OK,"legacy rain capture")
		rain.set_shader_parameter("natural_fall",true)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v75_after.png"))==OK,"natural rain capture")
		rain.set_shader_parameter("diagnostic",4)
		rain.set_shader_parameter("rain_mm_h",0.0)
		await frames()
		var dry:=root.get_texture().get_image()
		rain.set_shader_parameter("rain_mm_h",180.0)
		var sums:=Vector2.ZERO
		for t in [3.0,3.35,3.7,4.05]:
			rain.set_shader_parameter("clock",t)
			rain.set_shader_parameter("natural_fall",false)
			await frames()
			var old:=root.get_texture().get_image()
			rain.set_shader_parameter("natural_fall",true)
			await frames()
			var current:=root.get_texture().get_image()
			var old_count:=mask_count(old,dry)
			var new_count:=mask_count(current,dry)
			sums+=Vector2(old_count,new_count)
			print("STREAK t=",t," old/new=",old_count,"/",new_count)
			if t==3.0:
				check(old.save_png(args[0].path_join("v75_streak_before.png"))==OK and current.save_png(args[0].path_join("v75_streak_after.png"))==OK,"streak diagnostics")
		print("STREAK total old/new ",sums)
		check(sums.y>100 and sums.y<sums.x*0.85,"less uniform streak coverage")
		rain.set_shader_parameter("clock",3.0)
		rain.set_shader_parameter("wind_m_s",Vector2.ZERO)
		await frames()
		var still:=root.get_texture().get_image()
		rain.set_shader_parameter("wind_m_s",Vector2(4,-2))
		await frames()
		var windy:=root.get_texture().get_image()
		check(still.get_data()!=windy.get_data() and mask_count(windy,dry)>100,"wind changes falling trajectory")
		var original:=cam.global_transform
		var moving_frames:=0
		for i in 12:
			cam.position=original.origin+Vector3(float(i+1)*0.1,0,float(i+1)*0.06)
			cam.look_at(focus)
			rain.set_shader_parameter("clock",3.0+float(i+1)*0.04)
			await frames()
			if mask_count(root.get_texture().get_image(),dry)>20: moving_frames+=1
		check(moving_frames==12,"falling rain remains visible during camera movement")
		rain.set_shader_parameter("diagnostic",0)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v75_moving_camera.png"))==OK,"moving camera capture")
		cam.global_transform=original
		rain.set_shader_parameter("clock",3.0)
		rain.set_shader_parameter("diagnostic",4)
		await frames()
		check(root.get_texture().get_image().get_data()==windy.get_data(),"return to frozen camera and time restores rain")
		rain.set_shader_parameter("rain_mm_h",0.0)
		await frames()
		check(mask_count(root.get_texture().get_image(),dry)==0,"dry control removes streaks")
		adapter.refresh_field()
		rain.set_shader_parameter("diagnostic",0)

	check(adapter.rain_instance_count()==instances,"no added MultiMesh instances")

	check(grid.export_state()==state,"render does not change hydraulic state")
	for i in 10: stream.advance_local_flood_weather(1.0)
	check(not grid.storm_enabled and adapter.rain_instance_count()==0,"natural storm ends")
	check(absf(grid.diagnostics().error_m3)<0.000001 and absf(grid.sediment_budget().error_kg)<0.00000001,"final budgets conserved")
	stream.free()
	owner.free()
	print("V75 FALL RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 8: await RenderingServer.frame_post_draw

func mask_count(img: Image,off: Image) -> int:
	var count:=0
	for y in img.get_height():
		for x in img.get_width():
			var p:=img.get_pixel(x,y)
			var q:=off.get_pixel(x,y)
			if minf(p.r-p.g,p.b-p.g)>0.2 and minf(p.r-q.r,p.b-q.b)>0.1: count+=1
	return count
