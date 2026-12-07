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
	check(mat.shader.code.contains("uniform bool spectral_ripples"),"spectral optics active")
	if not args.is_empty():
		root.use_taa=false
		mat.set_shader_parameter("clock",3.0)
		mat.set_shader_parameter("wave_wind_filtered",Vector2(6,2))
		mat.set_shader_parameter("spectral_ripples",false)
		await frames()
		var old:=root.get_texture().get_image()
		check(old.save_png(args[0].path_join("v83_before.png"))==OK,"baseline capture")
		mat.set_shader_parameter("spectral_ripples",true)
		await frames()
		var current:=root.get_texture().get_image()
		check(current.save_png(args[0].path_join("v83_after.png"))==OK,"spectral capture")
		var changed:=0
		for y in current.get_height():
			for x in current.get_width():
				var p:=old.get_pixel(x,y)
				var q:=current.get_pixel(x,y)
				if maxf(absf(p.r-q.r),maxf(absf(p.g-q.g),absf(p.b-q.b)))>0.015: changed+=1
		print("NORMAL changed pixels ",changed)
		check(changed>100,"normal view shows ripple effect")
		mat.set_shader_parameter("optical_debug",31)
		rig.sun.visible=false
		rig.environment.ambient_light_energy=0.0
		rig.environment.fog_enabled=false
		rig.environment.tonemap_mode=Environment.TONE_MAPPER_LINEAR
		rig.environment.tonemap_exposure=1.0
		mat.set_shader_parameter("spectral_ripples",false)
		await frames()
		var off:=root.get_texture().get_image()
		mat.set_shader_parameter("spectral_ripples",true)
		mat.set_shader_parameter("wave_wind_filtered",Vector2.ZERO)
		await frames()
		var calm:=root.get_texture().get_image()
		mat.set_shader_parameter("wave_wind_filtered",Vector2(8,2))
		await frames()
		var windy:=root.get_texture().get_image()
		var calm_sum:=slope_energy(calm,off)
		var wind_sum:=slope_energy(windy,off)
		print("SLOPE calm/wind ",calm_sum,"/",wind_sum)
		check(calm_sum>100 and wind_sum>calm_sum*1.5,"wind increases optical slope variation")
		check(windy.save_png(args[0].path_join("v83_slopes.png"))==OK,"slope diagnostic")
		mat.set_shader_parameter("clock",3.3)
		await frames()
		check(root.get_texture().get_image().get_data()!=windy.get_data(),"optical waves animate")
		mat.set_shader_parameter("clock",3.0)
		mat.set_shader_parameter("spectral_ripples",false)
		await frames()
		check(root.get_texture().get_image().get_data()==off.get_data(),"disabled slope control")
		mat.set_shader_parameter("spectral_ripples",true)
		mat.set_shader_parameter("optical_debug",0)
		rig.sun.visible=true
		rig.environment.ambient_light_energy=0.8
		mat.set_shader_parameter("wave_wind_filtered",Vector2(6,2))
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps=0
		var vp:=root.get_viewport_rid()
		RenderingServer.viewport_set_measure_render_time(vp,true)
		var timings: Array[float]=[]
		for enabled in [false,true,false,true]:
			mat.set_shader_parameter("spectral_ripples",enabled)
			await frames()
			var total:=0.0
			var n:=0
			for i in 60:
				await RenderingServer.frame_post_draw
				var ms:=RenderingServer.viewport_get_measured_render_time_gpu(vp)
				if ms>0.0:
					total+=ms
					n+=1
			check(n>=50,"valid GPU samples")
			timings.append(total/maxi(n,1))
		print("BENCH legacy/new ",(timings[0]+timings[2])*0.5,"/",(timings[1]+timings[3])*0.5)
		RenderingServer.viewport_set_measure_render_time(vp,false)
		mat.set_shader_parameter("spectral_ripples",true)

	check(grid.export_state()==state,"render does not change hydraulic state")
	stream.free()
	owner.free()
	print("V83 SPECTRAL RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 8: await RenderingServer.frame_post_draw

func slope_energy(img: Image,off: Image) -> float:
	var sum:=0.0
	for y in img.get_height():
		for x in img.get_width():
			var a:=img.get_pixel(x,y)
			var b:=off.get_pixel(x,y)
			sum+=maxf(0.0,a.r-b.r)+maxf(0.0,a.g-b.g)
	return sum
