extends SceneTree
const Layout = preload("res://codigo/mundo/world_layout.gd")
const Stream = preload("res://assets/3d/mapas/colecao_vila_ripple_stream.gd")
const Save = preload("res://assets/3d/mapas/colecao_vila_stream_save.gd")
var checks := 0
var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func check(label: String,ok: bool) -> void:
	checks += 1
	if not ok:
		failures += 1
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
	stream.spill_water_depth_source = func(at: Vector3):return maxf(0.0,surface-at.y)
	var snapshot := Save.snapshot(stream)
	var queries := stream.spill_overlap_queries
	stream._emit_spill_mark(point+Vector3.LEFT*.14,Vector3.UP,20.0,false)
	check("one impact uses original renderer",stream.spill_fx_marks.size()==1 and stream.ripple_groups.is_empty() and stream.spill_fx_marks[0].node.visible)
	stream._emit_spill_mark(point+Vector3.RIGHT*.14,Vector3.UP,20.0,false)
	check("two nearby impacts use one composite",stream.spill_fx_marks.size()==2 and stream.ripple_groups.size()==1 and stream.spill_fx_marks.all(func(m):return not m.node.visible))
	if stream.ripple_groups.is_empty():
		quit(1)
		return
	var group: Dictionary = stream.ripple_groups.values()[0]
	var node: MeshInstance3D = group.node
	var mat := node.material_override as ShaderMaterial
	var mesh := node.mesh
	var builds := stream.ripple_group_builds
	stream.set_process(false)
	stream.step_spill_fx(.16)
	check("stable group reuses mesh and material",stream.ripple_groups.values()[0].node==node and node.mesh==mesh and node.material_override==mat and stream.ripple_group_builds==builds and stream.ripple_group_updates>0)
	check("real mark age updates shader sources",mat.get_shader_parameter("source_count")==2 and mat.get_shader_parameter("waves")[0].z>.20)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var light := DirectionalLight3D.new()
		light.rotation_degrees = Vector3(-55,-35,0)
		light.light_energy = 1.5
		world.add_child(light)
		var camera := Camera3D.new()
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = 1.8
		world.add_child(camera)
		camera.position = point+Vector3(1.4,1.8,1.4)
		camera.look_at(point)
		camera.make_current()
		var water := MeshInstance3D.new()
		var plane := PlaneMesh.new()
		plane.size = Vector2(1.5,1.5)
		water.mesh = plane
		var water_mat := StandardMaterial3D.new()
		water_mat.albedo_color = Color("#39565b")
		water_mat.roughness = .17
		water.material_override = water_mat
		world.add_child(water)
		water.global_position = Vector3(point.x,surface,point.z)
		await RenderingServer.frame_post_draw
		check("integrated stream rendered composite",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_interference_v64.png"))==OK)
		water.free()
	stream._emit_spill_mark(point+Vector3.RIGHT*2.0,Vector3.UP,20.0,false)
	check("separate impact remains independent",stream.ripple_groups.size()==1 and stream.spill_fx_marks.size()==3 and stream.spill_fx_marks[2].node.visible)
	stream.ripple_groups_enabled = false
	stream.sync_ripple_groups()
	check("disable restores original renderers",stream.ripple_groups.is_empty() and not is_instance_valid(node) and stream.spill_fx_marks.all(func(m):return m.node.visible))
	stream.ripple_groups_enabled = true
	stream.sync_ripple_groups()
	check("reenable rebuilds only eligible group",stream.ripple_groups.size()==1)
	# Five connected sources must not partially composite or hide a source.
	for i in range(3):
		stream._emit_spill_mark(point+Vector3(i*.01,0,.02),Vector3.UP,20.0,false)
	check("overflow component falls back without hiding sources",stream.ripple_groups.is_empty() and stream.ripple_group_overflow>0 and stream.spill_fx_marks.all(func(m):return m.node.visible))
	stream.clear_spill_fx()
	stream._emit_spill_mark(point+Vector3.LEFT*.14,Vector3.UP,20.0,false)
	stream._emit_spill_mark(point+Vector3.RIGHT*.14,Vector3.UP,20.0,false)
	var first: Dictionary = stream.spill_fx_marks[0]
	var caps: PackedFloat32Array = first.sectors.duplicate()
	caps.fill(.08)
	first.sectors = caps
	first.bank_limit = .08
	stream.sync_ripple_groups()
	var active: Dictionary = stream.ripple_groups.values()[0]
	var bank_values: PackedFloat32Array = active.node.material_override.get_shader_parameter("banks")
	check("contracted source caps propagate into grouped shader",bank_values[0]<=.08001 or bank_values[16]<=.08001)
	stream.step_spill_fx(1.0)
	check("expired marks release grouped mesh",stream.ripple_groups.is_empty() and stream.spill_fx_marks.is_empty() and not stream.is_processing())
	check("cosmetic grouping does not modify authoritative state",Save.snapshot(stream)==snapshot and stream.spill_overlap_queries==queries)
	stream._emit_spill_mark(point+Vector3.LEFT*.14,Vector3.UP,20.0,false)
	stream._emit_spill_mark(point+Vector3.RIGHT*.14,Vector3.UP,20.0,false)
	stream.refresh_many([])
	check("chunk unload frees source and composite nodes",stream.ripple_groups.is_empty() and stream.spill_fx_marks.is_empty())
	print("RIPPLE_GROUP_V64 builds=",stream.ripple_group_builds," updates=",stream.ripple_group_updates," overflow=",stream.ripple_group_overflow)
	world.queue_free()
	await process_frame
	await process_frame
	print("STREAM_PREVIEW_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(13 if args.size()==1 else 12) else 1)
