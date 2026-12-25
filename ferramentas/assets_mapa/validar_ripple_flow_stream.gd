extends SceneTree
const Layout = preload("res://codigo/mundo/world_layout.gd")
const Stream = preload("res://assets/3d/mapas/colecao_vila_ripple_flow_stream.gd")
const Save = preload("res://assets/3d/mapas/colecao_vila_stream_save.gd")
var checks := 0
var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func check(label: String, ok: bool) -> void:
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
	stream._emit_spill_mark(point+Vector3.RIGHT*.14,Vector3.UP,20.0,false)
	stream.set_process(false)
	check("two waves initially grouped",stream.spill_fx_marks.size()==2 and stream.ripple_groups.size()==1)
	if stream.spill_fx_marks.size()!=2 or stream.ripple_groups.is_empty():
		quit(1)
		return
	var first: MeshInstance3D = stream.spill_fx_marks[0].node
	var second: MeshInstance3D = stream.spill_fx_marks[1].node
	var a := first.global_position
	var b := second.global_position
	stream.step_spill_fx(.03)
	check("absent flow leaves wave centres unchanged",first.global_position==a and second.global_position==b)
	stream.ripple_flow_source = func(_at: Vector2): return Vector2(.45,0)
	var budget_ok := true
	for i in range(16):
		var before := stream.ripple_flow_bank_samples
		stream.step_spill_fx(1.0/60.0)
		budget_ok = budget_ok and stream.ripple_flow_bank_samples-before<=576
	check("both grouped waves advect downstream",first.global_position.x>a.x+.025 and second.global_position.x>b.x+.025)
	check("one full bank scan per update",budget_ok)
	check("flow displacement bounded",first.global_position.distance_to(a)<=.181 and second.global_position.distance_to(b)<=.181)
	check("moving group still composites both sources",stream.ripple_groups.size()==1 and not first.visible and not second.visible)
	var group: Dictionary = stream.ripple_groups.values()[0]
	var flows: PackedVector3Array = group.node.material_override.get_shader_parameter("flows")
	check("live flow jobs drive both shader deformation parameters",flows[0].x>.99 and flows[1].x>.99 and flows[0].z>.10 and flows[1].z>.10 and flows[0].z<=.22 and flows[1].z<=.22)
	var bank := second.global_position.x+.025
	stream.spill_water_depth_source = func(at: Vector3):return maxf(0.0,surface-at.y) if at.x<=bank else 0.0
	for i in range(12):
		stream.step_spill_fx(1.0/60.0)
	check("advected centre stays within wet bank",is_instance_valid(second) and second.global_position.x<=bank+.00001)
	check("flow preserves save and physics queries",Save.snapshot(stream)==snapshot and stream.spill_overlap_queries==queries)
	stream.step_spill_fx(1.0)
	check("expired waves release group and flow state",stream.spill_fx_marks.is_empty() and stream.ripple_groups.is_empty())
	stream.spill_water_depth_source = func(at: Vector3):return maxf(0.0,surface-at.y)
	stream._emit_spill_mark(point,Vector3.UP,20.0,false)
	stream.set_process(false)
	for i in range(12):
		stream.step_spill_fx(1.0/60.0)
	check("single flowing impact uses deformation shader",stream.ripple_groups.size()==1 and not stream.spill_fx_marks[0].node.visible and stream.ripple_groups.values()[0].node.material_override.get_shader_parameter("source_count")==1)
	stream.clear_spill_fx()
	check("single flow composite releases on clear",stream.ripple_groups.is_empty() and stream.spill_fx_marks.is_empty())
	# Profiled singleton: varying sampled depth while keeping the surface
	# inside the existing shoreline tolerance.
	stream.ripple_depth_enabled = true
	stream.ripple_flow_source = Callable()
	var level := point.y+.04
	stream.spill_water_depth_source = func(at: Vector3):
		var difference := -.012 if at.x>point.x+.001 else (.012 if at.x<point.x-.001 else 0.0)
		return maxf(0.0,level+difference-at.y)
	stream._emit_spill_mark(point,Vector3.UP,20.0,false)
	stream.set_process(false)
	stream.step_spill_fx(.15)
	check("profiled singleton uses signed composite",stream.spill_fx_marks.size()==1 and stream.ripple_groups.size()==1)
	if stream.spill_fx_marks.size()!=1 or stream.ripple_groups.is_empty():
		quit(1)
		return
	var angular: PackedVector2Array = stream.spill_fx_marks[0].angular
	check("depth profile differentiates crest radius",angular.size()==16 and angular[8].x>angular[0].x+.01)
	check("depth profile dissipates shallow sector",angular[0].y<angular[8].y)
	var uploaded: PackedVector2Array = stream.ripple_groups.values()[0].node.material_override.get_shader_parameter("angular_profiles")
	check("angular field reaches shader and clears unused slots",uploaded.size()==64 and uploaded[0].is_equal_approx(angular[0]) and uploaded[16]==Vector2.ZERO)
	var profiles := stream.ripple_depth_builds
	stream.sync_ripple_groups()
	check("stable depth profile reused",stream.ripple_depth_builds==profiles and stream.ripple_depth_samples<=profiles*288)
	stream.ripple_depth_enabled = false
	stream.sync_ripple_groups()
	check("disabled depth restores original singleton renderer",stream.ripple_groups.is_empty() and stream.spill_fx_marks[0].node.visible)
	stream.clear_spill_fx()
	check("profile state does not affect save",Save.snapshot(stream)==snapshot and stream.spill_overlap_queries==queries)
	stream.spill_water_depth_source = func(at: Vector3):return maxf(0.0,surface-at.y)
	stream.ripple_wall_source = func(_at: Vector3):
		return {"a":Vector2(point.x-.10,point.z-.20),"b":Vector2(point.x-.10,point.z+.20),"reflectivity":.7}
	stream._emit_spill_mark(point,Vector3.UP,20.0,false)
	stream.set_process(false)
	check("rigid wall enables singleton composite",stream.ripple_groups.size()==1)
	if stream.ripple_groups.is_empty():
		quit(1)
		return
	var wall_data: PackedVector4Array = stream.ripple_groups.values()[0].node.material_override.get_shader_parameter("reflection_data")
	check("world wall adapter uploads local reflection parameters",absf(wall_data[0].w-.10)<.0001 and absf(wall_data[0].z-.7)<.0001 and wall_data[1]==Vector4.ZERO)
	var mask: PackedFloat32Array = stream.ripple_groups.values()[0].node.material_override.get_shader_parameter("reflection_limits")
	check("live reflection mask uploads certified paths",mask.size()==128 and mask[0]>.3 and mask[32]==0.0)
	var builds := stream.ripple_path_builds
	stream.sync_ripple_groups()
	check("stable reflection mask is reused",stream.ripple_path_builds==builds)
	var before_samples := stream.ripple_path_samples
	stream.spill_water_depth_source = func(at: Vector3):return 0.0 if at.x>point.x-.07 and at.x<point.x-.03 else maxf(0.0,surface-at.y)
	stream.sync_ripple_groups()
	mask = stream.ripple_groups.values()[0].node.material_override.get_shader_parameter("reflection_limits")
	check("dry incident band removes reflected route",mask[0]==0.0)
	check("one mask rebuild per sync within sample budget",stream.ripple_path_builds==builds+1 and stream.ripple_path_samples-before_samples<=768)
	stream.spill_water_depth_source = func(at: Vector3):return maxf(0.0,surface-at.y)
	stream.ripple_diffraction_enabled = true
	stream.sync_ripple_groups()
	var diffraction_material: ShaderMaterial = stream.ripple_groups.values()[0].node.material_override
	var edges: PackedFloat32Array = diffraction_material.get_shader_parameter("diffraction_limits")
	check("live diffraction uploads two certified edge masks",edges.size()==128 and edges[0]>.15 and edges[16]>.15 and edges[32]==0.0 and diffraction_material.get_shader_parameter("diffraction_active")[0]==1)
	var edge_builds := stream.ripple_edge_builds
	stream.sync_ripple_groups()
	check("stable diffraction masks reused",stream.ripple_edge_builds==edge_builds)
	stream.spill_water_depth_source = func(at: Vector3):return 0.0 if at.x>point.x-.07 and at.x<point.x-.03 else maxf(0.0,surface-at.y)
	var edge_samples := stream.ripple_edge_samples
	stream.sync_ripple_groups()
	edges = diffraction_material.get_shader_parameter("diffraction_limits")
	check("dry incident band invalidates both edge sources",Array(edges).max()==0.0 and stream.ripple_edge_builds==edge_builds+1 and stream.ripple_edge_samples-edge_samples<=680)
	check("conservative shader cutoff is default",is_equal_approx(float(diffraction_material.get_shader_parameter("packet_cutoff")),5.0) and not stream.ripple_visual_lod_enabled)
	var original_focus := stream.spill_lod_focuses.duplicate()
	var composite_center: Vector3 = stream.ripple_groups.values()[0].node.global_position
	stream.ripple_visual_lod_enabled = true
	stream.spill_lod_focuses.assign([composite_center+Vector3.RIGHT*30.0])
	stream.sync_ripple_groups()
	check("optional distant visual lod updates existing material",is_equal_approx(float(diffraction_material.get_shader_parameter("packet_cutoff")),4.0))
	stream.spill_lod_focuses.append(composite_center)
	stream.sync_ripple_groups()
	check("nearest focus restores full visual detail",is_equal_approx(float(diffraction_material.get_shader_parameter("packet_cutoff")),5.0))
	stream.spill_lod_focuses.assign(original_focus)
	stream.ripple_visual_lod_enabled = false
	stream.ripple_diffraction_enabled = false
	stream.sync_ripple_groups()
	check("disabled diffraction clears shader state",diffraction_material.get_shader_parameter("diffraction_active")[0]==0)
	stream.ripple_wall_source = Callable()
	stream.sync_ripple_groups()
	check("absent wall restores ordinary singleton renderer",stream.ripple_groups.is_empty() and stream.spill_fx_marks[0].node.visible)
	stream.clear_spill_fx()
	check("reflection preserves save and physics",Save.snapshot(stream)==snapshot and stream.spill_overlap_queries==queries)
	world.queue_free()
	await process_frame
	await process_frame
	print("STREAM_PREVIEW_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==34 and failures==0 else 1)
