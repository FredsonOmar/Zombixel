extends SceneTree
const Layout = preload("res://codigo/mundo/world_layout.gd")
const Stream = preload("res://assets/3d/mapas/colecao_vila_ripple_echo_stream.gd")
const Save = preload("res://assets/3d/mapas/colecao_vila_stream_save.gd")
var checks := 0
var failures := 0
func _initialize() -> void:
	call_deferred("_run")
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)

func _run() -> void:
	var layout := Layout.new()
	layout.generate(12345)
	var world := Node3D.new()
	root.add_child(world)
	var stream := Stream.new()
	stream.layout = layout
	stream.spill_auto_enabled = false
	stream.spill_visual_enabled = false
	world.add_child(stream)
	if not stream.prepare():
		quit(1)
		return
	var site: Rect2 = stream.proposals[0].site
	var p := site.get_center()
	var point := Vector3(p.x,layout.height_at(p),p.y)
	stream.refresh(point)
	await physics_frame
	await physics_frame
	stream.set_physics_process(false)
	var surface := point.y+.08
	var walls := [{"a":p+Vector2(-.06,-.30),"b":p+Vector2(-.06,.30),"material":"concrete"},{"a":p+Vector2(.10,-.30),"b":p+Vector2(.10,.30),"material":"concrete"}]
	var area := Rect2(p+Vector2(-.04,-.10),Vector2(.12,.20))
	var revision := [0]
	var taper_error := 0.0
	var local_area := Rect2(0,0,.12,.20)
	# Vector2 is single precision; the cubic taper is C1, not C2.
	# The finite difference crosses the endpoints of the taper.
	var eps := .00001
	for x in range(1,60):
		for z in range(1,20):
			var at := Vector2(float(x)*.002,float(z)*.01)
			var envelope := Stream.EchoMaterial.edge_support(at,local_area)
			var dx := (Stream.EchoMaterial.edge_support(at+Vector2(eps,0),local_area).x-Stream.EchoMaterial.edge_support(at-Vector2(eps,0),local_area).x)/(2.0*eps)
			var dz := (Stream.EchoMaterial.edge_support(at+Vector2(0,eps),local_area).x-Stream.EchoMaterial.edge_support(at-Vector2(0,eps),local_area).x)/(2.0*eps)
			taper_error = maxf(taper_error,Vector2(dx,dz).distance_to(Vector2(envelope.y,envelope.z)))
	check("echo support zero with zero derivative at all four edges",Stream.EchoMaterial.edge_support(Vector2(0,.1),local_area)==Vector3.ZERO and Stream.EchoMaterial.edge_support(Vector2(.12,.1),local_area)==Vector3.ZERO and Stream.EchoMaterial.edge_support(Vector2(.06,0),local_area)==Vector3.ZERO and Stream.EchoMaterial.edge_support(Vector2(.06,.2),local_area)==Vector3.ZERO)
	check("echo taper preserves interior and analytic gradient",Stream.EchoMaterial.edge_support(local_area.get_center(),local_area)==Vector3(1,0,0) and taper_error<.04)
	print("ECHO_TAPER_V73 max_derivative_error=",taper_error)
	stream.spill_water_depth_source = func(at: Vector3):return maxf(0.0,surface-at.y) if at.x>=point.x-.06001 and at.x<=point.x+.10001 and absf(at.z-point.z)<=.30 else 0.0
	stream.ripple_wall_source = func(_at: Vector3):return walls[0]
	stream.ripple_echo_source = func(_at: Vector3):return {"walls":walls,"bounds":area,"revision":revision[0]}
	var snapshot := Save.snapshot(stream)
	var queries := stream.spill_overlap_queries
	stream._emit_spill_mark(point,Vector3.UP,20.0,false)
	stream.set_process(false)
	check("echo disabled by default keeps original composite",stream.ripple_echo_jobs.is_empty() and stream.ripple_groups.size()==1)
	if stream.ripple_groups.is_empty():
		quit(1)
		return
	var material: ShaderMaterial = stream.ripple_groups.values()[0].node.material_override
	stream.ripple_echo_enabled = true
	stream.sync_ripple_groups()
	check("echo job initialized without publishing incomplete texture",stream.ripple_echo_jobs.size()==1 and material.get_shader_parameter("echo_active")==false)
	var bounded := true
	for i in range(10):
		var before := stream.ripple_echo_points
		stream.step_spill_fx(.02)
		bounded = bounded and stream.ripple_echo_points-before<=8
		if i<9:
			bounded = bounded and material.get_shader_parameter("echo_active")==false
	check("echo incremental work bounded to eight points per update",bounded and stream.ripple_echo_points==77)
	check("completed echo texture enabled in same composite",material.get_shader_parameter("echo_active")==true and stream.ripple_echo_uploads==1 and stream.ripple_groups.values()[0].node.material_override==material)
	var texture: ImageTexture = material.get_shader_parameter("echo_field")
	var image := texture.get_image()
	var peak := 0.0
	for x in range(image.get_width()):
		for y in range(image.get_height()):
			peak = maxf(peak,absf(image.get_pixel(x,y).r))
	check("second-order texture contains signed wave height",peak>.00001 and peak<=.012001)
	var initial_queries := stream.ripple_echo_queries
	stream.step_spill_fx(.02)
	check("animation reuses texture and certified topology",material.get_shader_parameter("echo_field")==texture and stream.ripple_echo_queries==initial_queries and stream.ripple_echo_uploads==2)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var camera := Camera3D.new()
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = .38
		world.add_child(camera)
		camera.global_position = point+Vector3(.35,.55,.35)
		camera.look_at(point)
		camera.make_current()
		var light := DirectionalLight3D.new()
		light.rotation_degrees = Vector3(-55,-35,0)
		light.light_energy = 1.5
		world.add_child(light)
		var water := MeshInstance3D.new()
		var plane := PlaneMesh.new()
		plane.size = Vector2(.16,.60)
		water.mesh = plane
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color("#39565b")
		mat.roughness = .17
		water.material_override = mat
		world.add_child(water)
		water.global_position = Vector3(point.x+.02,surface,point.z)
		for wall in walls:
			var barrier := MeshInstance3D.new()
			var box := BoxMesh.new()
			box.size = Vector3(.012,.09,.60)
			barrier.mesh = box
			world.add_child(barrier)
			barrier.global_position = Vector3(wall.a.x,surface+.04,point.z)
		await RenderingServer.frame_post_draw
		check("live echo material rendered",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_echo_stream_v73.png"))==OK)
	revision[0] += 1
	stream.sync_ripple_groups()
	check("changed topology immediately clears old shader contribution",material.get_shader_parameter("echo_active")==false and stream.ripple_echo_builds==2)
	stream.spill_water_depth_source = func(at: Vector3):return maxf(0.0,surface-at.y) if at.x>=point.x-.06001 and at.x<=point.x+.10001 and absf(at.z-point.z)<=.30 and not (at.x>point.x-.035 and at.x<point.x-.015) else 0.0
	stream.sync_ripple_groups()
	var rebuild_bounded := true
	for i in range(40):
		var prior := stream.ripple_echo_points
		stream.step_spill_fx(.001)
		rebuild_bounded = rebuild_bounded and stream.ripple_echo_points-prior<=8 and material.get_shader_parameter("echo_field")!=texture
	var fresh := material.get_shader_parameter("echo_field") as ImageTexture
	print("ECHO_REBUILD builds=",stream.ripple_echo_builds," active=",material.get_shader_parameter("echo_active")," reused=",fresh==texture)
	check("dry band rebuild finishes with fresh texture",rebuild_bounded and material.get_shader_parameter("echo_active")==true and stream.ripple_echo_builds>=3 and fresh!=null and fresh!=texture)
	var rebuilt: Image = fresh.get_image() if fresh!=null else null
	check("dry incident band blocks both second bounce paths at centre",rebuilt!=null and absf(rebuilt.get_pixel(3,5).r)<.000001)
	check("echo work does not modify physics or save",Save.snapshot(stream)==snapshot and stream.spill_overlap_queries==queries)
	stream.clear_spill_fx()
	stream.spill_water_depth_source = func(at: Vector3):return maxf(0.0,surface-at.y) if at.x>=point.x-.06001 and at.x<=point.x+.10001 and absf(at.z-point.z)<=.30 else 0.0
	stream._emit_spill_mark(point,Vector3.UP,20.0,false)
	stream._emit_spill_mark(point+Vector3.RIGHT*.02,Vector3.UP,20.0,false)
	stream.set_process(false)
	check("two impacts share one certified echo job",stream.ripple_groups.size()==1 and stream.ripple_echo_jobs.size()==1 and stream.ripple_echo_jobs.values()[0].fields.size()==2)
	var multi: Dictionary = stream.ripple_echo_jobs.values()[0]
	var multi_mat: ShaderMaterial = multi.material
	var initial_points := stream.ripple_echo_points
	var bounded_multi := true
	for i in range(20):
		var prior := stream.ripple_echo_points
		stream.step_spill_fx(.01)
		bounded_multi = bounded_multi and stream.ripple_echo_points-prior<=8
		if i<19:
			bounded_multi = bounded_multi and multi_mat.get_shader_parameter("echo_active")==false
	check("multi-source fields publish atomically within global trace budget",bounded_multi and stream.ripple_echo_points-initial_points==154 and multi_mat.get_shader_parameter("echo_active")==true)
	multi = stream.ripple_echo_jobs.values()[0]
	var composed: Image = multi_mat.get_shader_parameter("echo_field").get_image()
	var sum_error := 0.0
	var multi_peak := 0.0
	for i in range(77):
		var expected := 0.0
		for j in range(2):
			expected += multi.fields[j]._height(i,float(multi.published[0][j]))*float(multi.published[1][j])
		var actual := composed.get_pixel(i%7,i/7).r
		sum_error = maxf(sum_error,absf(actual-clampf(expected,-.012,.012)))
		multi_peak = maxf(multi_peak,absf(actual))
	check("combined texture preserves signed sum of both fields",sum_error<.00000001 and multi_peak>.00001)
	var focus_before := stream.spill_lod_focuses.duplicate()
	var center: Vector3 = stream.ripple_groups.values()[0].node.global_position
	stream.spill_lod_focuses.assign([center+Vector3.RIGHT*30.0])
	stream.sync_ripple_groups()
	check("far grid reduces spatial samples and invalidates old texture",stream.ripple_echo_jobs.values()[0].grid==Vector2i(4,6) and multi_mat.get_shader_parameter("echo_active")==false)
	stream.spill_lod_focuses.assign([center+Vector3.RIGHT*20.0])
	stream.sync_ripple_groups()
	check("grid distance hysteresis retains far tier",stream.ripple_echo_jobs.values()[0].grid==Vector2i(4,6))
	stream.spill_lod_focuses.append(center)
	stream.sync_ripple_groups()
	check("nearest focus restores near spatial grid",stream.ripple_echo_jobs.values()[0].grid==Vector2i(7,11))
	stream.spill_lod_focuses.assign(focus_before)
	stream.sync_ripple_groups()
	var prior_builds := stream.ripple_echo_builds
	var first_mark: Dictionary = stream.spill_fx_marks[0]
	var old_surface := float(first_mark.surface_y)
	first_mark.surface_y = old_surface+.03
	stream.sync_ripple_groups()
	check("surface change invalidates cached wet path certification",stream.ripple_echo_builds==prior_builds+1 and multi_mat.get_shader_parameter("echo_active")==false)
	first_mark.surface_y = old_surface
	stream.sync_ripple_groups()
	stream.ripple_echo_source = func(at: Vector3):return {"walls":walls,"bounds":area if at.x<point.x+.01 else Rect2(area.position,area.size+Vector2(.02,0)),"revision":revision[0]}
	stream.sync_ripple_groups()
	check("incompatible source domains reject partial composite",stream.ripple_echo_jobs.is_empty() and multi_mat.get_shader_parameter("echo_active")==false)
	print("RIPPLE_ECHO_V73 near_nodes=77 far_nodes=24 multi_peak=",multi_peak," sum_error=",sum_error)
	stream.refresh_many([])
	check("chunk unload releases jobs and composites",stream.ripple_echo_jobs.is_empty() and stream.ripple_groups.is_empty())
	print("RIPPLE_ECHO_STREAM_V73 points=",stream.ripple_echo_points," queries=",stream.ripple_echo_queries," uploads=",stream.ripple_echo_uploads," peak_height=",peak)
	world.queue_free()
	await process_frame
	await process_frame
	print("STREAM_PREVIEW_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(22 if args.size()==1 else 21) else 1)
