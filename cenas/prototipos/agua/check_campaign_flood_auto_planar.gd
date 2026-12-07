extends SceneTree
const WORLD:=preload("res://codigo/mundo/world_layout.gd")
class TestStream extends "res://codigo/sistema/streamed_environment.gd":
	func _prefetch_landmarks(_centers: Dictionary) -> void: pass
	func _landmarks(_chunk: Node3D,_key: Vector2i) -> void: pass
	func _vegetation(_chunk: Node3D,_rect: Rect2,_key: Vector2i) -> void: pass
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
	var at:=Vector2(-1424,-944)
	var stream:=TestStream.new()
	stream.layout=layout
	root.add_child(stream)
	var focus:=Vector3(at.x+8,0,at.y+8)
	stream.refresh(focus)
	check(stream.enable_local_flood(at,Vector2i(32,32)),"window enabled")
	var grid=stream.flood_grid
	var adapter=stream.flood_renderer
	var level:=0.16
	for z in range(8,24):
		for x in range(8,24):
			var i:=z*32+x
			if grid.solid[i]==0:
				grid.inject(i,maxf(0.0,level-grid.bed[i])*grid.AREA)
	adapter.refresh_field()
	var state: Dictionary=grid.export_state()
	check(not adapter.enable_planar_reflection(NAN),"invalid plane rejected")
	check(not adapter.automatic_planar,"automatic mode off by default")
	var choice: Dictionary=adapter.AUTO_PLANAR.choose(grid)
	check(not choice.is_empty() and absf(choice.level-level)<0.001,"dominant resident plane selected")
	var expected_center:=Vector2.ZERO
	var matching:=0
	for key in grid.resident:
		for i in grid.chunk_cells[key]:
			if grid.solid[i]==0 and grid.water[i]/grid.AREA>=0.025 and absf(grid.surface_bed(i)+grid.water[i]/grid.AREA-level)<0.03:
				expected_center+=grid.center_at(i)
				matching+=1
	check(matching>0 and choice.center.distance_to(expected_center/maxi(1,matching))<0.001,"reflection search centered on actual wet cells")
	var cam:=Camera3D.new()
	root.add_child(cam)
	var target:=focus+Vector3.UP*level
	cam.position=target+Vector3(5,8,6)
	cam.look_at(target,Vector3.UP)
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=5.0
	cam.current=true
	var forward: Vector3=-cam.global_basis.z
	forward.y=-forward.y
	var marker:=make_probe(target+forward*8.0,Color(0.9,0.05,0.02))
	var submerged:=make_probe(focus+Vector3(0,-2,0),Color.GREEN)
	var holder: Node3D=stream.chunks[layout.chunk_key(Vector2(focus.x,focus.z))]
	marker.reparent(holder)
	submerged.reparent(holder)
	var sun:=DirectionalLight3D.new()
	sun.light_energy=1.2
	sun.light_color=Color(0.9,0.8,0.7)
	root.add_child(sun)
	sun.rotation_degrees=Vector3(-60,35,0)
	check(stream.configure_flood_reflections(true,sun),"stream automatic reflections enabled")
	adapter.refresh_automatic_planar()
	check(is_instance_valid(adapter.planar) and adapter.planar.sources.has(marker.get_instance_id()),"automatic discovery from streamed chunk")
	if not is_instance_valid(adapter.planar) or not adapter.planar.sources.has(marker.get_instance_id()):
		stream.free()
		print("V45 RESULT checks=",checks," failures=",failures)
		quit(1)
		return
	check(not adapter.planar.sources.has(submerged.get_instance_id()),"below-plane mesh excluded")
	print("NATIVE MESHES ",adapter.planar.sources.size()-1)
	check(adapter.planar.sources.size()<=64,"proxy budget bounded")
	adapter.planar.update_view(cam,true)
	check(adapter.planar.proxy_sun.light_color==sun.light_color and adapter.planar.proxy_sun.light_energy==sun.light_energy,"directional lighting synchronized")
	var old_id: int=adapter.planar.get_instance_id()
	adapter.refresh_automatic_planar()
	check(adapter.planar.get_instance_id()==old_id,"same plane keeps viewport")
	# A source material may change during cutaways or other gameplay updates.
	var opaque: Material=marker.material_override
	var transparent:=StandardMaterial3D.new()
	transparent.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	marker.material_override=transparent
	adapter.planar.update_view(cam,true)
	check(not adapter.planar.sources.has(marker.get_instance_id()),"changed transparent material removes stale proxy")
	adapter.refresh_automatic_planar()
	check(not adapter.planar.sources.has(marker.get_instance_id()),"transparent source remains excluded")
	marker.material_override=opaque
	adapter.refresh_automatic_planar()
	check(adapter.planar.sources.has(marker.get_instance_id()),"restored opaque source registered again")
	var original_skin:=marker.skin
	marker.skin=Skin.new()
	adapter.planar.update_view(cam,true)
	check(not adapter.planar.sources.has(marker.get_instance_id()),"skinned source removes rigid proxy")
	marker.skin=original_skin
	adapter.refresh_automatic_planar()
	check(adapter.planar.sources.has(marker.get_instance_id()),"restored rigid source registered again")
	var bounds:=root.get_visible_rect()
	var offscreen:=not bounds.has_point(cam.unproject_position(marker.global_position))
	check(offscreen,"object center outside main camera")
	var projected:=Rect2(cam.unproject_position(marker.global_transform*marker.get_aabb().get_endpoint(0)),Vector2.ZERO)
	for i in range(1,8):
		projected=projected.expand(cam.unproject_position(marker.global_transform*marker.get_aabb().get_endpoint(i)))
	check(not bounds.intersects(projected),"entire marker bounds outside main camera")
	if not args.is_empty():
		adapter.water_mat.set_shader_parameter("screen_reflections",false)
		adapter.water_mat.set_shader_parameter("optical_debug",10)
		await frames()
		var hit:=magenta()
		check(hit>100,"planar reflection pixels with SSR disabled="+str(hit))
		check(root.get_texture().get_image().save_png(args[0].path_join("v45_planar_debug.png"))==OK,"capture planar diagnostic")
		check(adapter.planar.view.get_texture().get_image().save_png(args[0].path_join("v45_mirror_buffer.png"))==OK,"capture actual mirror buffer")
		adapter.water_mat.set_shader_parameter("optical_debug",0)
		await frames()
		var on_image:=root.get_texture().get_image()
		check(on_image.save_png(args[0].path_join("v45_planar_on.png"))==OK,"capture reflection")
		marker.visible=false
		await frames()
		adapter.water_mat.set_shader_parameter("optical_debug",10)
		await frames()
		check(magenta()<hit,"hidden marker reduces planar pixels")
		marker.visible=true
		await frames()
		adapter.water_mat.set_shader_parameter("optical_debug",0)
		stream.configure_flood_reflections(false)
		await frames()
		var off_image:=root.get_texture().get_image()
		check(off_image.save_png(args[0].path_join("v45_planar_off.png"))==OK,"capture fallback")
		var red_change:=0
		for y in on_image.get_height():
			for x in on_image.get_width():
				var a:=on_image.get_pixel(x,y)
				var b:=off_image.get_pixel(x,y)
				if (a.r-a.g)-(b.r-b.g)>0.018: red_change+=1
		check(red_change>100,"reflected red radiance difference="+str(red_change))
		check(stream.configure_flood_reflections(true),"automatic mode reenabled")
		adapter.refresh_automatic_planar()
		adapter.water_mat.set_shader_parameter("optical_debug",10)
		await frames()
		check(magenta()>100,"automatic reflection restored")
		adapter.water_mat.set_shader_parameter("optical_debug",0)
		adapter.water_mat.set_shader_parameter("screen_reflections",true)
	check(grid.export_state()==state,"planar reflection does not mutate solver")
	stream.refresh(focus+Vector3(512,0,0))
	adapter.refresh_automatic_planar()
	check(not is_instance_valid(adapter.planar),"unloaded window releases auxiliary viewport")
	stream.refresh(focus)
	adapter.refresh_automatic_planar()
	check(is_instance_valid(adapter.planar),"plane reselected on reload")
	var original: PackedFloat64Array=grid.water.duplicate()
	for i in grid.water.size():
		if grid.water[i]>0.0: grid.water[i]=grid.AREA*(0.03+float(i%17)*0.07)
	adapter.refresh_automatic_planar()
	check(not is_instance_valid(adapter.planar),"uneven water falls back to SSR")
	grid.water=original.duplicate()
	var changed:=0
	for i in grid.water.size():
		if grid.water[i]>0.0 and i%32>=16:
			grid.water[i]+=0.20*grid.AREA
			changed+=1
	var levels: Array[Dictionary]=adapter.AUTO_PLANAR.choose_planes(grid)
	check(changed>=24 and levels.size()==2,"two distinct flooded heights selected")
	adapter.refresh_automatic_planar()
	check(is_instance_valid(adapter.planar) and is_instance_valid(adapter.secondary_planar),"two independent reflection viewports")
	if is_instance_valid(adapter.planar) and is_instance_valid(adapter.secondary_planar):
		check(absf(adapter.planar.plane_y-adapter.secondary_planar.plane_y)>0.15,"distinct mirror heights")
		check(adapter.planar.sources.size()+adapter.secondary_planar.sources.size()<=64,"combined proxy budget bounded")
		check(adapter.planar.scale_factor==0.35 and adapter.secondary_planar.scale_factor==0.35,"dual resolution budget bounded")
		check(adapter.planar.view!=adapter.secondary_planar.view,"separate reflection textures")
	grid.water=original
	adapter.refresh_automatic_planar()
	check(is_instance_valid(adapter.planar) and not is_instance_valid(adapter.secondary_planar),"single pool releases second viewport")
	check(grid.export_state()==state,"test restores original hydraulic state")
	stream.free()
	print("V45 RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func make_probe(p: Vector3,color: Color) -> MeshInstance3D:
	var node:=MeshInstance3D.new()
	var mesh:=BoxMesh.new()
	mesh.size=Vector3(1.6,1.8,1.6)
	node.mesh=mesh
	var mat:=StandardMaterial3D.new()
	mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color=color
	node.material_override=mat
	root.add_child(node)
	node.position=p
	return node
func frames() -> void:
	for i in 8: await RenderingServer.frame_post_draw
func magenta() -> int:
	var img:=root.get_texture().get_image()
	var n:=0
	for y in img.get_height():
		for x in img.get_width():
			var c:=img.get_pixel(x,y)
			if c.r>0.7 and c.b>0.7 and c.g<0.15: n+=1
	return n
