extends SceneTree
const Layout = preload("res://codigo/mundo/world_layout.gd")
const Stream = preload("res://assets/3d/mapas/colecao_vila_ripple_basin_stream.gd")
const Save = preload("res://assets/3d/mapas/colecao_vila_stream_save.gd")
var checks := 0
var failures := 0
func _initialize() -> void:
	call_deferred("_run")
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func box(owner: Node3D,at: Vector3,size: Vector3) -> CollisionShape3D:
	var body := StaticBody3D.new()
	owner.add_child(body)
	body.global_position = at
	body.set_meta("water_barrier_material","concrete")
	var shape := BoxShape3D.new()
	shape.size = size
	var collider := CollisionShape3D.new()
	collider.shape = shape
	body.add_child(collider)
	return collider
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
	var p: Vector2 = stream.proposals[0].site.get_center()
	var point := Vector3(p.x,layout.height_at(p),p.y)
	stream.refresh(point)
	await physics_frame
	await physics_frame
	stream.set_physics_process(false)
	var surface := point.y+.08
	var owner: Node3D = stream.chunks.get(stream.cart_chunk(point))
	var shapes := [box(owner,point+Vector3(-.12,.1,0),Vector3(.04,.4,.28)),box(owner,point+Vector3(.12,.1,0),Vector3(.04,.4,.28)),box(owner,point+Vector3(0,.1,-.12),Vector3(.20,.4,.04)),box(owner,point+Vector3(0,.1,.12),Vector3(.20,.4,.04))]
	stream.spill_water_depth_source = func(at: Vector3):return maxf(0.0,surface-at.y)
	stream.ripple_basin_shapes_source = func(_at: Vector3):return shapes
	var snapshot := Save.snapshot(stream)
	stream._emit_spill_mark(point,Vector3.UP,20.0,false)
	stream.set_process(false)
	check("closed basin disabled by default",stream.ripple_basin_jobs.is_empty())
	stream.ripple_basin_enabled = true
	stream._emit_spill_mark(point+Vector3(.025,0,.03),Vector3.UP,20.0,false)
	stream.set_process(false)
	check("four resident collision faces create certified basin",stream.ripple_basin_jobs.size()==1 and stream.ripple_basin_impacts==1)
	if stream.ripple_basin_jobs.is_empty():
		quit(1)
		return
	var job: Dictionary = stream.ripple_basin_jobs.values()[0]
	var node: MeshInstance3D = job.node
	stream.step_spill_fx(.05)
	check("eight modes drive live shader",node.material_override.get_shader_parameter("resonance_2d_active")==true and job.state.amplitudes().size()==8 and job.state.energy()>0.0)
	var samples := stream.ripple_basin_samples
	stream._emit_spill_mark(point+Vector3(-.03,0,.02),Vector3.UP,10.0,false)
	stream.set_process(false)
	check("second impact reuses same basin",stream.ripple_basin_builds==1 and stream.ripple_basin_impacts==2 and stream.ripple_basin_samples==samples)
	stream.step_spill_fx(1.0)
	stream.set_process(false)
	check("closed basin outlives ring marks",stream.spill_fx_marks.is_empty() and stream.ripple_basin_jobs.size()==1)
	shapes[3].get_parent().position.z+=.08
	stream.step_spill_fx(.01)
	check("moved wall invalidates enclosure",stream.ripple_basin_jobs.is_empty() and not is_instance_valid(node))
	shapes[3].get_parent().position.z-=.08
	shapes[0].disabled = true
	stream._emit_spill_mark(point,Vector3.UP,20.0,false)
	stream.set_process(false)
	check("disabled wall prevents enclosure",stream.ripple_basin_jobs.is_empty())
	shapes[0].disabled = false
	stream._emit_spill_mark(point+Vector3(.025,0,.03),Vector3.UP,20.0,false)
	stream.set_process(false)
	check("restored walls permit new basin",stream.ripple_basin_jobs.size()==1)
	stream.spill_water_depth_source = func(at: Vector3):return 0.0 if absf(at.x-point.x)<.02 else maxf(0.0,surface-at.y)
	stream.step_spill_fx(.12)
	check("changed wet topology removes state",stream.ripple_basin_jobs.is_empty())
	stream.spill_water_depth_source = func(at: Vector3):return maxf(0.0,surface-at.y)
	stream._emit_spill_mark(point+Vector3(.025,0,.03),Vector3.UP,20.0,false)
	stream.set_process(false)
	check("basin recreated before unload",stream.ripple_basin_jobs.size()==1)
	stream.refresh_many([])
	check("chunk unload releases basin state",stream.ripple_basin_jobs.is_empty())
	check("basin visual work preserves save",Save.snapshot(stream)==snapshot)
	world.queue_free()
	await process_frame
	await process_frame
	print("STREAM_PREVIEW_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==12 and failures==0 else 1)
