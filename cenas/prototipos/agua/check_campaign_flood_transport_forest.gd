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
	check(stream.enable_flood_contacts(),"forest contacts enabled")
	var fx=adapter.contact_fx
	var empty: Array[Dictionary]=[]
	var source:= -1
	var heading:=Vector2.ZERO
	var blocked:= -1
	# Select a real tree obstacle with wet cells on both sides. The path
	# from the source to the rear target crosses the solid cell.
	for tree in layout.vegetation_data(layout.chunk_key(center)):
		var p:=Vector2(tree.x,tree.z)
		var c: Vector2i=Vector2i(((p-grid.origin)/grid.DX).floor())
		if c.x<3 or c.y<3 or c.x>=29 or c.y>=29: continue
		var ci: int=c.y*32+c.x
		print("NATIVE trunk cell ",c," solid ",grid.solid[ci])
		if grid.solid[ci]==0: continue
		for d in [Vector2i.RIGHT,Vector2i.LEFT,Vector2i.UP,Vector2i.DOWN]:
			var near: Vector2i=c+d
			var far_cell: Vector2i=c-d
			if grid.solid[far_cell.y*32+far_cell.x]!=0: far_cell-=d
			var ni: int=near.y*32+near.x
			var fi: int=far_cell.y*32+far_cell.x
			if grid.solid[ni]!=0 or grid.solid[fi]!=0: continue
			source=ni
			blocked=fi
			heading=Vector2(d)
			break
		if source>=0: break
	check(source>=0,"wet path crossing native tree trunk selected")
	if source<0: quit(1); return
	var sc:=Vector2i(source%32,source/32)
	var bc:=Vector2i(blocked%32,blocked/32)
	var local_level: float=maxf(grid.surface_bed(source),grid.surface_bed(blocked))+0.32
	for y in range(maxi(0,mini(sc.y,bc.y)-3),mini(32,maxi(sc.y,bc.y)+4)):
		for x in range(maxi(0,mini(sc.x,bc.x)-3),mini(32,maxi(sc.x,bc.x)+4)):
			var i:=y*32+x
			if grid.solid[i]==0:
				grid.inject(i,maxf(0.0,local_level-grid.surface_bed(i)-grid.water[i]/grid.AREA)*grid.AREA)
	adapter.refresh_field()
	var sp: Vector2=grid.center_at(source)-heading*0.18
	var point:=Vector3(sp.x,grid.surface_bed(source),sp.y)
	var sample: Dictionary=grid.sample_contact(point)
	check(not sample.is_empty(),"native trunk adjacent impact")
	var saved: Dictionary=grid.export_state()
	# Controlled current points toward the native solid trunk.
	sample.flow=-heading*0.65
	fx._emit(point,heading,sample,true,4.5,0.42)
	fx._emit(point,-heading,sample,true,4.5,0.42)
	fx.sync_waves(mat)
	check(mat.get_shader_parameter("contact_flow_active"),"transport active near native trunk")
	for item in fx.effects: item.node.visible=false
	if not args.is_empty():
		root.use_taa=false
		mat.set_shader_parameter("clock",3.0)
		cam.position=Vector3(sp.x,sample.surface,sp.y)+Vector3(0,10,0)
		cam.look_at(Vector3(sp.x,sample.surface,sp.y),Vector3.FORWARD)
		cam.size=5.0
		rig.environment.tonemap_mode=Environment.TONE_MAPPER_LINEAR
		rig.environment.fog_enabled=false
		mat.set_shader_parameter("optical_debug",42)
		mat.set_shader_parameter("block_contact_waves",false)
		await frames()
		var old:=root.get_texture().get_image()
		check(old.save_png(args[0].path_join("v98_tree_unblocked.png"))==OK,"native obstacle unguarded diagnostic")
		mat.set_shader_parameter("block_contact_waves",true)
		await frames()
		var guarded:=root.get_texture().get_image()
		check(guarded.save_png(args[0].path_join("v98_tree_guarded.png"))==OK,"native obstacle guarded diagnostic")
		var lost:=0
		var retained:=0
		for y in guarded.get_height():
			for x in guarded.get_width():
				var p:=old.get_pixel(x,y)
				var q:=guarded.get_pixel(x,y)
				if p.r>0.08 and absf(p.r-p.g)<0.01 and p.b<0.01:
					if q.r<p.r*0.2: lost+=1
					elif absf(p.r-q.r)<0.01: retained+=1
		print("TREE blocked/retained foam pixels ",lost,"/",retained)
		check(lost>100 and retained>100,"native solid blocks foam locally")
		mat.set_shader_parameter("optical_debug",0)
		cam.position=point+Vector3(8,8,10)
		cam.look_at(point+Vector3.UP*0.3)
		cam.size=12.0
		adapter.sync_sky_reflection(cam)
		if is_instance_valid(adapter.planar): adapter.planar.update_view(cam,true)
		if is_instance_valid(adapter.secondary_planar): adapter.secondary_planar.update_view(cam,true)
		mat.set_shader_parameter("step_foam",false)
		await frames()
		var before:=root.get_texture().get_image()
		check(before.save_png(args[0].path_join("v98_forest_before.png"))==OK,"native forest baseline")
		mat.set_shader_parameter("step_foam",true)
		await frames()
		var after:=root.get_texture().get_image()
		check(after.save_png(args[0].path_join("v98_forest_after.png"))==OK,"native forest foam")
		var changed:=0
		for y in after.get_height():
			for x in after.get_width():
				var p:=before.get_pixel(x,y)
				var q:=after.get_pixel(x,y)
				if maxf(absf(p.r-q.r),maxf(absf(p.g-q.g),absf(p.b-q.b)))>0.015: changed+=1
		print("NATURAL changed pixels ",changed)
	fx.advance(2.0,empty)
	fx.sync_waves(mat)
	check(grid.export_state()==saved,"native obstacle effects leave model intact")


	stream.free()
	owner.free()
	print("V98 FOREST RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 8: await RenderingServer.frame_post_draw
