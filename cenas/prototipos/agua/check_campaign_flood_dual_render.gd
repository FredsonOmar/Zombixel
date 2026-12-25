extends SceneTree
const PLANAR:=preload("res://cenas/prototipos/agua/campaign_flood_planar.gd")
const OPTICS:=preload("res://cenas/prototipos/agua/campaign_flood_surface_v44.gdshader")
var checks:=0
var failures:=0
func _initialize() -> void: call_deferred("run")
func check(ok: bool,label: String) -> void:
	checks+=1
	if not ok: failures+=1
	print("PASS " if ok else "FAIL ",label)
func run() -> void:
	var cam:=Camera3D.new()
	root.add_child(cam)
	cam.current=true
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=9.0
	var mat:=ShaderMaterial.new()
	mat.shader=OPTICS
	var mirrors: Array[Node3D]=[]
	var marker:=MeshInstance3D.new()
	var box:=BoxMesh.new()
	box.size=Vector3(0.8,0.8,0.8)
	marker.mesh=box
	var red:=StandardMaterial3D.new()
	red.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	red.albedo_color=Color(1,0,0)
	marker.material_override=red
	root.add_child(marker)
	marker.position=Vector3(0,1.8,0)
	for slot in range(2):
		var mirror:=PLANAR.new()
		mirror.slot=slot
		mirror.scale_factor=0.35
		root.add_child(mirror)
		mirror.setup(mat,float(slot)*0.4)
		check(mirror.register_mesh(marker),"source registered slot "+str(slot))
		mirrors.append(mirror)
	var args:=OS.get_cmdline_user_args()
	var max_error:=0.0
	var min_pixels:=100000000
	var min_separation:=100000.0
	for i in range(24):
		var t:=float(i)/23.0
		cam.position=Vector3(5.0+t*1.5,8.0,6.0+sin(t*TAU)*0.5)
		cam.look_at(Vector3.ZERO)
		for mirror in mirrors: mirror.update_view(cam,true)
		if not args.is_empty():
			await RenderingServer.frame_post_draw
			await RenderingServer.frame_post_draw
			var centers: Array[Vector2]=[]
			for mirror in mirrors:
				var img: Image=mirror.view.get_texture().get_image()
				var sum:=Vector2.ZERO
				var count:=0
				for y in img.get_height():
					for x in img.get_width():
						var c:=img.get_pixel(x,y)
						if c.r>0.6 and c.g<0.15 and c.b<0.15 and c.a>0.8:
							sum+=Vector2(x+0.5,y+0.5)
							count+=1
				min_pixels=mini(min_pixels,count)
				var center:=sum/float(maxi(count,1))
				centers.append(center)
				max_error=maxf(max_error,center.distance_to(mirror.mirror.unproject_position(marker.position)))
				if i==12: img.save_png(args[0].path_join("mirror_"+str(mirror.slot)+".png"))
			min_separation=minf(min_separation,centers[0].distance_to(centers[1]))
	check(mirrors[0].view!=mirrors[1].view,"independent buffers")
	if not args.is_empty():
		check(min_pixels>100,"visible marker in every buffer: min pixels="+str(min_pixels))
		check(max_error<3.0,"rendered centroid tracks camera: max error="+str(max_error))
		check(min_separation>5.0,"distinct reflected centers: min separation="+str(min_separation))
	mirrors[1].free()
	check(mat.get_shader_parameter("planar_enabled") and not mat.get_shader_parameter("planar_enabled_secondary"),"secondary removal preserves primary")
	mirrors[0].free()
	check(not mat.get_shader_parameter("planar_enabled"),"primary cleanup")
	print("DUAL RENDER RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
