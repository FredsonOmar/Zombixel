extends SceneTree
const Stream = preload("res://assets/3d/mapas/colecao_vila_ripple_irregular_stream.gd")
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Shore = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_shore.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	call_deferred("_run")
func _run() -> void:
	var guard := Stream.FrameGuard.new()
	check("ample headroom retains calibrated limit",guard.limit(2500,5,5,.016,16,16,1)==2500)
	check("CPU headroom caps optional cost immediately",is_equal_approx(guard.limit(2500,14,5,.016,16,16,1),1000))
	check("CPU target reached suppresses optional work",guard.limit(2500,16,5,.016,16,16,1)==0)
	check("long stall cannot restore optional work",guard.limit(2500,5,5,.5,16,16,1)==0)
	var recovery := guard.limit(2500,5,5,.016,16,16,1)
	check("recovery gradual",recovery>0 and recovery<2500)
	for i in range(200):
		guard.limit(2500,5,5,.016,16,16,1)
	check("sustained recovery restores budget",absf(guard.effective-2500)<1)
	check("GPU pressure scales CPU allowance",is_equal_approx(guard.limit(2500,5,14.8,.016,16,16,1),1250))
	check("GPU target reached suppresses optional work",guard.limit(2500,5,16,.016,16,16,1)==0)
	check("missing GPU measurement cannot grant budget",guard.limit(2500,5,NAN,.016,16,16,1)==0)
	check("invalid CPU measurement cannot grant budget",guard.limit(2500,NAN,5,.016,16,16,1)==0)
	check("invalid target cannot grant budget",guard.limit(2500,5,5,.016,0,16,1)==0)
	guard.reset()
	check("requested ceiling remains binding",guard.limit(800,1,1,.016,16,16,1)==800)
	var stream := Stream.new()
	stream.ripple_irregular_stagger_enabled = true
	stream.ripple_irregular_stagger_cost_enabled = true
	stream.ripple_irregular_stagger_budget_us = 100000.0
	stream.ripple_irregular_frame_guard_enabled = true
	var sample := {"cpu_ms":20.0,"gpu_ms":4.0}
	var calls := [0]
	stream.ripple_irregular_frame_guard_source = func(): calls[0] += 1; return sample
	var world := Node3D.new()
	root.add_child(world)
	for j in range(2):
		var m := Model.new()
		m.build(Rect2(0,0,.3,.3),Vector2i(6,6),func(_p: Vector2):return .04)
		var s := Shore.new()
		s.setup(m)
		var node := MeshInstance3D.new()
		world.add_child(node)
		node.material_override = Stream.Interference.make_material([])
		var job := {"model":m,"smooth":s,"node":node,"upload_age":0.0,"material_age":0.0,"published":PackedFloat32Array()}
		stream.ripple_irregular_jobs[str(j)] = job
		stream._publish_irregular(job)
		stream._record_visual_cost(job,true,10)
	for job in stream.ripple_irregular_jobs.values():
		job.upload_age = .05
	var start := stream.ripple_irregular_uploads
	stream._dispatch_visual_publications({"0":true,"1":true})
	check("guard samples once and still publishes first job",calls[0]==1 and stream.ripple_irregular_uploads-start==1 and stream.ripple_irregular_stagger_effective_us==0)
	for job in stream.ripple_irregular_jobs.values():
		job.upload_age = .28
	start = stream.ripple_irregular_uploads
	stream._dispatch_visual_publications({"0":true,"1":true})
	check("zero cap still permits overdue work",stream.ripple_irregular_uploads-start==2 and stream.ripple_irregular_stagger_urgent_bypasses==1 and stream.ripple_irregular_stagger_deadline_misses==0)
	sample.cpu_ms = 5
	sample.gpu_ms = 20
	stream._dispatch_visual_publications({})
	check("GPU pressure alone holds zero limit",stream.ripple_irregular_stagger_effective_us==0)
	sample.gpu_ms = 5
	for i in range(200):
		stream._dispatch_visual_publications({})
	check("healthy measured frame restores positive budget",stream.ripple_irregular_stagger_effective_us>5000 and stream.ripple_irregular_stagger_effective_us<=100000)
	sample.erase("gpu_ms")
	stream._dispatch_visual_publications({})
	check("missing provider signal fails closed",stream.ripple_irregular_stagger_effective_us==0 and stream.ripple_irregular_frame_guard_kind=="provider")
	stream.ripple_irregular_frame_guard_enabled = false
	stream._dispatch_visual_publications({})
	check("manual mode bypasses guard and resets history",stream.ripple_irregular_stagger_effective_us==100000 and stream._frame_guard_key.is_empty())
	stream.ripple_irregular_frame_guard_enabled = true
	stream.ripple_irregular_frame_guard_source = Callable()
	stream._dispatch_visual_publications({})
	check("unavailable engine telemetry handled conservatively",stream.ripple_irregular_stagger_effective_us==0 and stream.ripple_irregular_frame_guard_kind=="engine")
	stream._clear_irregular()
	check("clear resets guard",stream._frame_guard_key.is_empty() and stream.ripple_irregular_frame_guard_kind=="")
	stream.free()
	world.queue_free()
	await process_frame
	print("FRAME_GUARD_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==20 and failures==0 else 1)
