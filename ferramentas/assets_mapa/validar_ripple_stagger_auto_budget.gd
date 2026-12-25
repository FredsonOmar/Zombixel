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
	var policy := Stream.PublicationBudget.new()
	var costs: Array[float] = [700.0,800.0]
	var empty: Array[float] = []
	var one: Array[float] = [800.0]
	check("unknown costs start at manual floor",policy.observe(1.0/60.0,500,2000,60,empty,false)==500)
	check("60 Hz provides single publication headroom",is_equal_approx(policy.observe(1.0/60.0,500,2000,60,costs,true),920))
	var before := policy.frame_mean
	policy.observe(.5,500,2000,60,costs,true)
	check("long stall does not change cadence estimate",policy.frame_mean==before)
	for i in range(60):
		policy.observe(1.0/30.0,500,2000,60,costs,true)
	check("sustained 30 Hz makes room for both publications",is_equal_approx(policy.effective,1725))
	policy.reset()
	for i in range(60):
		policy.observe(1.0/30.0,500,2000,60,one,false)
	check("unknown second cost never speculates",is_equal_approx(policy.effective,920))
	for i in range(60):
		policy.observe(1.0/30.0,500,1200,60,costs,true)
	check("explicit ceiling respected",policy.effective==1200)
	var recovered := policy.observe(1.0/60.0,500,2000,60,costs,true)
	check("recovery does not instantly collapse budget",recovered>920)
	for i in range(300):
		policy.observe(1.0/60.0,500,2000,60,costs,true)
	check("recovery returns to single publication budget",absf(policy.effective-920)<1)
	check("invalid ceiling safely selects manual budget",policy.observe(.016,1000,500,60,costs,true)==1000 and policy.effective==0)
	var stream := Stream.new()
	stream.ripple_irregular_stagger_enabled = true
	stream.ripple_irregular_stagger_cost_enabled = true
	stream.ripple_irregular_stagger_auto_budget_enabled = true
	stream.ripple_irregular_stagger_budget_us = 500
	stream.ripple_irregular_stagger_auto_ceiling_us = 2000
	var world := Node3D.new()
	root.add_child(world)
	for j in range(2):
		var m := Model.new()
		m.build(Rect2(0,0,.6,.6),Vector2i(15,15),func(_p: Vector2):return .025)
		var s := Shore.new()
		s.setup(m)
		var node := MeshInstance3D.new()
		world.add_child(node)
		node.position.x = j*1.0
		node.material_override = Stream.Interference.make_material([])
		var job := {"model":m,"smooth":s,"node":node,"upload_age":0.0,"material_age":0.0,"published":PackedFloat32Array()}
		stream.ripple_irregular_jobs[str(j)] = job
		stream._publish_irregular(job)
		stream._record_visual_cost(job,true,costs[j])
	stream._dispatch_visual_publications({},1.0/60.0)
	check("stream uses calibrated budget even on idle frame",is_equal_approx(stream.ripple_irregular_stagger_effective_us,920))
	for i in range(60):
		stream._dispatch_visual_publications({},1.0/30.0)
	check("stream cadence and measured histories calibrate shared limit",is_equal_approx(stream.ripple_irregular_stagger_effective_us,1725))
	stream.ripple_irregular_foam_quality = 1
	stream._dispatch_visual_publications({},1.0/30.0)
	check("quality change invalidates old costs and calibration",stream.ripple_irregular_stagger_effective_us==500)
	stream.ripple_irregular_stagger_auto_budget_enabled = false
	stream._dispatch_visual_publications({})
	check("manual mode restores configured budget",stream.ripple_irregular_stagger_effective_us==500 and stream._stagger_auto_key.is_empty())
	stream.ripple_irregular_stagger_budget_us = .01
	for job in stream.ripple_irregular_jobs.values():
		job.upload_age = .05
	stream._dispatch_visual_publications({"0":true,"1":true})
	check("first unavoidable overrun counted separately",stream.ripple_irregular_stagger_first_overruns==1 and stream.ripple_irregular_stagger_optional_overruns==0 and stream.ripple_irregular_stagger_budget_overruns==1)
	for job in stream.ripple_irregular_jobs.values():
		job.upload_age = .28
	stream._dispatch_visual_publications({"0":true,"1":true})
	check("expired publications bypass budget and are not optional overruns",stream.ripple_irregular_stagger_urgent_bypasses==1 and stream.ripple_irregular_stagger_optional_overruns==0 and stream.ripple_irregular_stagger_first_overruns==2)
	stream._clear_irregular()
	check("clearing jobs resets calibration",stream.ripple_irregular_stagger_effective_us==0 and stream._stagger_auto_key.is_empty())
	stream.free()
	world.queue_free()
	await process_frame
	print("STAGGER_AUTO_BUDGET_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==16 and failures==0 else 1)
