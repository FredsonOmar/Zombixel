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
	adapter.canopy_wetness.organic=false # Isolate the V79 baseline.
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
	check(grid.canopy_enabled and grid.canopy_stored()>0.0,"canopy wet storage active")
	var wetness=adapter.canopy_wetness
	var entries: Array=[]
	for list in wetness.entries.values(): entries.append_array(list)
	check(entries.size()==1,"only tree in hydraulic window bound")
	if entries.is_empty(): quit(1); return
	var entry: Dictionary=entries[0]
	var initial_fill: float=entry.fill
	var parts: Array=entry.parts
	check(parts.size()==5 and initial_fill>0.0,"four crowns and trunk wet")
	var valid:=true
	var dry_colors: Array[Color]=[]
	for part in parts:
		var original: StandardMaterial3D=part.original
		var wet: StandardMaterial3D=part.wet
		dry_colors.append(original.albedo_color)
		valid=valid and part.node.material_override==wet and wet!=original and wet.albedo_color.get_luminance()<original.albedo_color.get_luminance() and wet.roughness<original.roughness and wet.metallic==original.metallic
	check(valid,"wet material darkens and reduces roughness without metalness")
	var untouched:=true
	for tree in trees:
		if tree==entry.tree: continue
		for n in tree.get_children():
			if n is MeshInstance3D:
				for part in parts:
					if n.material_override==part.wet: untouched=false
	check(untouched,"other trees retain shared dry materials")
	for i in 10: stream.advance_local_flood_weather(1.0)
	var saved: Dictionary=grid.export_state()
	var fill: float=entry.fill
	check(grid.rain_rate==0.0 and fill>0.0,"surface remains wet after storm")
	var sample: Dictionary=parts[0]
	var dry: StandardMaterial3D=sample.original
	var wet: StandardMaterial3D=sample.wet
	print("WET initial fill=",fill," albedo dry/wet=",dry.albedo_color,"/",wet.albedo_color," roughness=",dry.roughness,"/",wet.roughness)
	if not args.is_empty():
		var point: Vector3=entry.tree.global_position+Vector3(0,2.2,0)
		cam.position=point+Vector3(5,2.0,6)
		cam.look_at(point)
		cam.size=6.0
		root.use_taa=false
		adapter.residual_drips_enabled=false
		adapter.refresh_field()
		adapter.sync_sky_reflection(cam)
		if is_instance_valid(adapter.planar): adapter.planar.update_view(cam,true)
		if is_instance_valid(adapter.secondary_planar): adapter.secondary_planar.update_view(cam,true)
		await frames()
		var soaked:=root.get_texture().get_image()
		check(soaked.save_png(args[0].path_join("v79_wet_tree.png"))==OK,"wet tree capture")
		wetness.enabled=false
		adapter.refresh_field()
		await frames()
		var original:=root.get_texture().get_image()
		check(original.save_png(args[0].path_join("v79_dry_control.png"))==OK,"dry control capture")
		var diff:=0
		var dark:=0
		for y in range(0,soaked.get_height()):
			for x in range(0,soaked.get_width()):
				var d: float=soaked.get_pixel(x,y).get_luminance()-original.get_pixel(x,y).get_luminance()
				if absf(d)>0.025:
					diff+=1
					if d<0.0: dark+=1
		print("MATERIAL changed/darker pixels ",diff,"/",dark)
		check(diff>1000 and dark>diff*0.5,"visible wetness darkening")
		wetness.enabled=true
		adapter.refresh_field()
		await frames()
		check(root.get_texture().get_image().get_data()==soaked.get_data(),"wet override restored exactly")
		check(grid.export_state()==saved,"material rendering preserves model state")
	for i in 45: grid.advance_weather(1.0)
	adapter.refresh_field()
	check(absf(entry.fill-fill*exp(-1.0))<0.00001,"wetness follows storage decay")
	check(wet.roughness>lerpf(dry.roughness,minf(dry.roughness,0.24 if sample.bark else 0.32),fill*(0.78 if sample.bark else 1.0)) and wet.roughness<dry.roughness,"roughness progressively restored")
	if not args.is_empty():
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v79_drying_tree.png"))==OK,"drying tree capture")
	# Isolate the remaining analytic canopy release, without 315 s of ground solver.
	grid._release_canopy(315.0)
	adapter.refresh_field()
	valid=true
	for part in parts: valid=valid and part.node.material_override==part.original
	check(valid,"fully dry restores exact original material")
	check(absf(grid.diagnostics().error_m3)<0.000001,"drying preserves water balance")
	check(grid.restore_state(saved),"restore wet state")
	adapter.refresh_field()
	check(absf(entry.fill-fill)<0.00001,"restored reservoir restores material wetness")
	# External material ownership must survive disabling and unloading.
	var external:=StandardMaterial3D.new()
	sample.node.material_override=external
	adapter.refresh_field()
	check(sample.node.material_override==external,"external override respected")
	adapter.sync({})
	valid=true
	for i in parts.size():
		var part: Dictionary=parts[i]
		valid=valid and part.node.material_override==(external if i==0 else part.original) and part.original.albedo_color==dry_colors[i]
	check(valid,"unloading restores originals and preserves external override")
	stream.free()
	owner.free()
	print("V79 WETNESS RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 5: await RenderingServer.frame_post_draw
