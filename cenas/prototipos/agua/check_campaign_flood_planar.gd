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
	check(adapter.enable_planar_reflection(level),"explicit planar enabled")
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
	check(adapter.register_planar_mesh(marker),"opaque above-plane object registered")
	check(not adapter.register_planar_mesh(marker) and not adapter.register_planar_mesh(submerged),"duplicate and below-plane objects rejected")
	check(adapter.planar.sources.size()==1,"one isolated proxy")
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
		check(root.get_texture().get_image().save_png(args[0].path_join("v44_planar_debug.png"))==OK,"capture planar diagnostic")
		check(adapter.planar.view.get_texture().get_image().save_png(args[0].path_join("v44_mirror_buffer.png"))==OK,"capture actual mirror buffer")
		adapter.water_mat.set_shader_parameter("optical_debug",0)
		await frames()
		var on_image:=root.get_texture().get_image()
		check(on_image.save_png(args[0].path_join("v44_planar_on.png"))==OK,"capture reflection")
		marker.visible=false
		await frames()
		adapter.water_mat.set_shader_parameter("optical_debug",10)
		await frames()
		check(magenta()==0,"hidden source produces no planar pixels")
		marker.visible=true
		await frames()
		adapter.water_mat.set_shader_parameter("optical_debug",0)
		adapter.disable_planar_reflection()
		await frames()
		var off_image:=root.get_texture().get_image()
		check(off_image.save_png(args[0].path_join("v44_planar_off.png"))==OK,"capture fallback")
		var red_change:=0
		for y in on_image.get_height():
			for x in on_image.get_width():
				var a:=on_image.get_pixel(x,y)
				var b:=off_image.get_pixel(x,y)
				if (a.r-a.g)-(b.r-b.g)>0.018: red_change+=1
		check(red_change>100,"reflected red radiance difference="+str(red_change))
		check(adapter.enable_planar_reflection(level+0.2) and adapter.register_planar_mesh(marker),"wrong-height control configured")
		adapter.water_mat.set_shader_parameter("optical_debug",10)
		await frames()
		check(magenta()==0,"mismatched plane rejected by water shader")
		adapter.water_mat.set_shader_parameter("optical_debug",0)
	check(grid.export_state()==state,"planar reflection does not mutate solver")
	stream.refresh(focus+Vector3(512,0,0))
	adapter.planar.update_view(cam,false)
	check(not adapter.planar.enabled,"no resident chunks disables auxiliary render")
	marker.free()
	submerged.free()
	stream.free()
	print("V44 RESULT checks=",checks," failures=",failures)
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
