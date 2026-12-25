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
	check(rain.shader.code.contains("uniform bool rain_shelter"),"shelter shader active")
	var shelter: Image=adapter.rain_shelter_image
	var coverage:=0
	var valid:=true
	for y in shelter.get_height():
		for x in shelter.get_width():
			var p:=shelter.get_pixel(x,y)
			if p.b>0.0 and p.a<0.5:
				coverage+=1
				valid=valid and p.g>=p.r and p.b<=1.0
	check(coverage>0 and valid,"native canopy height field")
	print("CANOPY cells ",coverage)
	var city=preload("res://cenas/prototipos/agua/campaign_flood_grid.gd").new(layout,Vector2(-1432,-948),Vector2i(96,48))
	var roofs: Image=adapter.RAIN_SHELTER.build(city)
	var roof_cells:=0
	var roof_misses:=0
	for i in city.water.size():
		if city.solid[i]==0 and city.rain_exposed[i]==0:
			roof_cells+=1
			if roofs.get_pixel(i%city.size.x,i/city.size.x).a<0.5: roof_misses+=1
	check(roof_cells>0 and roof_misses==0,"all native sheltered building cells covered")
	print("ROOF cells/misses ",roof_cells,"/",roof_misses)
	if not args.is_empty():
		cam.position=focus+Vector3(4,5,4)
		cam.look_at(focus)
		cam.size=9.0
		root.use_taa=false
		rain.set_shader_parameter("clock",3.0)
		mat.set_shader_parameter("clock",3.0)
		rain.set_shader_parameter("rain_shelter",false)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v76_before.png"))==OK,"legacy rain capture")
		rain.set_shader_parameter("rain_shelter",true)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v76_after.png"))==OK,"shelter rain capture")
		# Diagnostic uses hidden canopy geometry so we can measure underneath.
		for tree in trees: tree.visible=false
		cam.position=focus+Vector3(0,20,0)
		cam.look_at(focus,Vector3.FORWARD)
		cam.size=16.0
		rain.set_shader_parameter("wind_m_s",Vector2.ZERO)
		rain.set_shader_parameter("diagnostic",6)
		rain.set_shader_parameter("rain_mm_h",180.0)
		var counts: Vector2
		# Isolate the rain layer: water displacement and grass can occlude tiny ground rings.
		var rain_nodes:=stream.find_children("RainVisual","MultiMeshInstance3D",true,false)
		var old_layers: Array[int]=[]
		var old_mask:=cam.cull_mask
		for node in rain_nodes:
			old_layers.append(node.layers)
			node.layers=1<<19
		cam.cull_mask=1<<19
		check(not rain_nodes.is_empty(),"native rain layer isolated for impact measurement")
		var drips:=0
		counts=await measure_impacts(rain,cam,grid,shelter,180.0)
		check(counts.x>100 and counts.y<counts.x*0.8,"canopy reduces ground impacts")
		var extreme:=await measure_impacts(rain,cam,grid,shelter,500.0)
		check(extreme==counts,"extreme storm preserves covered impact pixel counts")
		rain.set_shader_parameter("rain_mm_h",180.0)
		cam.cull_mask=old_mask
		for i in rain_nodes.size(): rain_nodes[i].layers=old_layers[i]
		var canopy_center:=Vector3.ZERO
		var n:=0
		for y in shelter.get_height():
			for x in shelter.get_width():
				var p:=shelter.get_pixel(x,y)
				if p.b>0.5 and p.a<0.5:
					var pos: Vector2=grid.center_at(y*grid.size.x+x)
					canopy_center+=Vector3(pos.x,p.r-1.0,pos.y)
					n+=1
		canopy_center/=float(maxi(n,1))
		cam.position=canopy_center+Vector3(4,1,5)
		cam.look_at(canopy_center)
		cam.size=5.0
		rain.set_shader_parameter("diagnostic",5)
		var best_drips:=0
		for i in 16:
			rain.set_shader_parameter("clock",3.0+float(i)*0.11)
			await frames()
			var drip_img:=root.get_texture().get_image()
			var hits:=magenta_pixels(drip_img)
			drips+=hits
			if hits>best_drips:
				best_drips=hits
				drip_img.save_png(args[0].path_join("v76_drips_debug.png"))
		print("COVERED impact pixels old/new ",counts," drip pixels ",drips," peak ",best_drips)
		check(drips>20,"canopy drip streaks visible")
		rain.set_shader_parameter("diagnostic",6)
		var roof:=Image.create_empty(grid.size.x,grid.size.y,false,Image.FORMAT_RGBAF)
		roof.fill(Color(focus.y+4.0,focus.y+4.0,1.0,1.0))
		rain.set_shader_parameter("shelter_field",ImageTexture.create_from_image(roof))
		await frames()
		check(magenta_pixels(root.get_texture().get_image())==0,"impermeable roof blocks all direct impacts")
		rain.set_shader_parameter("diagnostic",5)
		await frames()
		check(magenta_pixels(root.get_texture().get_image())==0,"impermeable roof does not emit leaf drips")
		rain.set_shader_parameter("shelter_field",adapter.rain_shelter_texture)
		rain.set_shader_parameter("diagnostic",0)
		adapter.refresh_field()
		for tree in trees: tree.visible=true

	check(adapter.rain_instance_count()==instances,"no added MultiMesh instances")

	check(grid.export_state()==state,"render does not change hydraulic state")
	for i in 10: stream.advance_local_flood_weather(1.0)
	check(not grid.storm_enabled and adapter.rain_instance_count()==0,"natural storm ends")
	check(absf(grid.diagnostics().error_m3)<0.000001 and absf(grid.sediment_budget().error_kg)<0.00000001,"final budgets conserved")
	stream.free()
	owner.free()
	print("V76 SHELTER RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func measure_impacts(rain: ShaderMaterial,cam: Camera3D,grid: RefCounted,shelter: Image,rate: float) -> Vector2:
	rain.set_shader_parameter("rain_mm_h",rate)
	var counts:=Vector2.ZERO
	for sample in 16:
		var t:=3.0+float(sample)*0.137
		rain.set_shader_parameter("clock",t)
		rain.set_shader_parameter("rain_shelter",false)
		await frames()
		var old:=root.get_texture().get_image()
		rain.set_shader_parameter("rain_shelter",true)
		await frames()
		var current:=root.get_texture().get_image()
		counts+=Vector2(covered_pixels(old,cam,grid,shelter),covered_pixels(current,cam,grid,shelter))
	print("IMPACT MASK ",rate," mm/h old/new ",counts)
	return counts
func frames() -> void:
	for i in 8: await RenderingServer.frame_post_draw

func magenta_pixels(img: Image) -> int:
	var count:=0
	for y in img.get_height():
		for x in img.get_width():
			var p:=img.get_pixel(x,y)
			if minf(p.r-p.g,p.b-p.g)>0.2: count+=1
	return count

func covered_pixels(img: Image,cam: Camera3D,grid: RefCounted,shelter: Image) -> int:
	var count:=0
	for z in grid.size.y:
		for x in grid.size.x:
			if shelter.get_pixel(x,z).b<0.5: continue
			var i: int=z*grid.size.x+x
			var p: Vector2=grid.center_at(i)
			var h: float=grid.surface_bed(i)+grid.water[i]/grid.AREA
			var a:=cam.unproject_position(Vector3(p.x-grid.DX*0.5,h,p.y-grid.DX*0.5))
			var b:=cam.unproject_position(Vector3(p.x+grid.DX*0.5,h,p.y+grid.DX*0.5))
			for py in range(maxi(0,roundi(minf(a.y,b.y))),mini(img.get_height(),roundi(maxf(a.y,b.y)))):
				for px in range(maxi(0,roundi(minf(a.x,b.x))),mini(img.get_width(),roundi(maxf(a.x,b.x)))):
					var c:=img.get_pixel(px,py)
					if minf(c.r-c.g,c.b-c.g)>0.2: count+=1
	return count
