extends SceneTree
const WORLD:=preload("res://codigo/mundo/world_layout.gd")
const GRASS:=preload("res://codigo/mundo/vegetacao/grass_contact_field.gd")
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
	for z in range(4,28):
		for x in range(4,28):
			var i:=z*32+x
			if grid.solid[i]==0: grid.inject(i,maxf(0.0,0.16-grid.bed[i])*grid.AREA)
	adapter.refresh_field()
	var state: Dictionary=grid.export_state()
	var holder: Node3D=stream.chunks[layout.chunk_key(Vector2(focus.x,focus.z))]
	var grass:=GRASS.new()
	holder.add_child(grass)
	grass.global_position=focus+Vector3(-1,0,0)
	var poses: Array[Transform3D]=[]
	var colors: Array[Color]=[]
	for z in 8:
		for x in 8:
			poses.append(Transform3D(Basis(Vector3.UP,float(x+z)*0.4),Vector3(float(x)*0.17,0,float(z)*0.17)))
			colors.append(Color(0.32,0.52,0.18))
	grass.configure(poses,colors)
	var cam:=Camera3D.new()
	root.add_child(cam)
	cam.position=focus+Vector3(5,5,6)
	cam.look_at(focus+Vector3.UP*0.3)
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=6
	cam.current=true
	var sun:=DirectionalLight3D.new()
	root.add_child(sun)
	sun.rotation_degrees=Vector3(-55,-30,0)
	var original_mat: Material=grass.material_override
	stream.configure_flood_reflections(true,sun)
	adapter.refresh_automatic_planar()
	var id:=grass.get_instance_id()
	var ready: bool=is_instance_valid(adapter.planar) and adapter.planar.sources.has(id)
	check(ready,"real grass batch discovered")
	if not ready:
		quit(1)
		return
	adapter.set_process(false)
	var mirror=adapter.planar
	for key in mirror.sources.keys():
		if key!=id: mirror.remove_source(key)
	var proxy: MultiMeshInstance3D=mirror.sources[id].proxy
	mirror.update_view(cam,true)
	check(proxy.visible and proxy.multimesh==grass.multimesh,"shared instance buffer")
	check(proxy.material_override!=original_mat and grass.material_override==original_mat,"isolated clip material")
	check(mirror.batch_instances()==64,"64 instances counted in budget")
	var duplicate:=MultiMeshInstance3D.new()
	duplicate.multimesh=grass.multimesh
	duplicate.material_override=original_mat
	holder.add_child(duplicate)
	duplicate.global_transform=grass.global_transform
	mirror.batch_budget=64
	check(not mirror.register_batch(duplicate),"batch rejected above instance budget")
	mirror.batch_budget=1536
	duplicate.free()
	check(proxy.material_override.get_shader_parameter("water_level")==mirror.plane_y,"correct clipping height")
	grass.material_override.set_shader_parameter("contact_enabled",false)
	mirror.update_view(cam,true)
	check(proxy.material_override.get_shader_parameter("contact_enabled")==false,"live source uniform synchronized")
	grass.material_override.set_shader_parameter("contact_enabled",true)
	mirror.update_view(cam,true)
	# A small actual grass patch, not a synthetic replacement mesh.
	if not args.is_empty():
		await frames()
		var before: Image=mirror.view.get_texture().get_image()
		var n:=opaque(before)
		check(n>100,"grass reflection buffer pixels="+str(n))
		check(before.save_png(args[0].path_join("v48_grass_buffer.png"))==OK,"mirror capture")
		for i in 64: grass.multimesh.set_instance_custom_data(i,Color(0.55,0.2,0.15,0.0))
		mirror.update_view(cam,true)
		await frames()
		var bent: Image=mirror.view.get_texture().get_image()
		var changed:=0
		for y in before.get_height():
			for x in before.get_width():
				if absf(before.get_pixel(x,y).a-bent.get_pixel(x,y).a)>0.5: changed+=1
		check(changed>100,"shared deformation changes reflection pixels="+str(changed))
		check(bent.save_png(args[0].path_join("v48_grass_bent_buffer.png"))==OK,"deformed reflection capture")
		for i in 64: grass.multimesh.set_instance_custom_data(i,Color(0,0,0,0))
		mirror.update_view(cam,true)
		adapter.water_mat.set_shader_parameter("screen_reflections",false)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v48_grass_surface.png"))==OK,"surface capture")
		adapter.water_mat.set_shader_parameter("optical_debug",10)
		await frames()
		var img:=root.get_texture().get_image()
		var count:=0
		for y in img.get_height():
			for x in img.get_width():
				var c:=img.get_pixel(x,y)
				if c.r>0.7 and c.b>0.7 and c.g<0.15: count+=1
		check(count>100,"grass reflected on water pixels="+str(count))
		grass.position.y-=3.0
		mirror.update_view(cam,true)
		await frames()
		check(opaque(mirror.view.get_texture().get_image())==0,"submerged batch not rendered")
		grass.position.y+=3.0
		mirror.update_view(cam,true)
		await frames()
		check(opaque(mirror.view.get_texture().get_image())>100,"emerged batch restored")
	grass.visible=false
	mirror.update_view(cam,true)
	check(not proxy.visible,"hidden batch excluded")
	grass.visible=true
	grass.free()
	mirror.update_view(cam,true)
	check(not mirror.sources.has(id),"freed batch proxy removed")
	check(grid.export_state()==state,"hydraulic state unchanged")
	stream.free()
	print("V48 GRASS RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 6: await RenderingServer.frame_post_draw
func opaque(img: Image) -> int:
	var n:=0
	for y in img.get_height():
		for x in img.get_width():
			if img.get_pixel(x,y).a>0.8: n+=1
	return n
