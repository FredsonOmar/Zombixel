extends SceneTree
const Layout = preload("res://codigo/mundo/world_layout.gd")
const Stream = preload("res://assets/3d/mapas/colecao_vila_ripple_resonance_stream.gd")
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
	var p: Vector2 = stream.proposals[0].site.get_center()
	var point := Vector3(p.x,layout.height_at(p),p.y)
	stream.refresh(point)
	await physics_frame
	await physics_frame
	stream.set_physics_process(false)
	var surface := point.y+.08
	var walls := [{"a":p+Vector2(-.06,-.10),"b":p+Vector2(-.06,.10),"material":"concrete"},{"a":p+Vector2(.10,-.10),"b":p+Vector2(.10,.10),"material":"concrete"}]
	var revision := [0]
	stream.spill_water_depth_source = func(at: Vector3):return maxf(0.0,surface-at.y)
	stream.ripple_resonance_source = func(_at: Vector3):return {"id":"corridor","walls":walls,"revision":revision[0]}
	var g := Stream.corridor(walls)
	check("parallel wall geometry detected",not g.is_empty() and absf(g.width-.16)<.0001 and absf(g.span-.20)<.0001)
	var skew := walls.duplicate(true)
	skew[1].b += Vector2(.08,0)
	check("nonparallel walls rejected",Stream.corridor(skew).is_empty())
	var snapshot := Save.snapshot(stream)
	var queries := stream.spill_overlap_queries
	stream._emit_spill_mark(point,Vector3.UP,20.0,false)
	stream.set_process(false)
	check("disabled by default",stream.ripple_resonance_basins.is_empty())
	stream.ripple_resonance_enabled = true
	stream._emit_spill_mark(point,Vector3.UP,20.0,false)
	stream.set_process(false)
	check("wet impact creates certified persistent basin",stream.ripple_resonance_basins.size()==1 and stream.ripple_resonance_impacts==1)
	if stream.ripple_resonance_basins.is_empty():
		quit(1)
		return
	var job: Dictionary = stream.ripple_resonance_basins["corridor"]
	var node: MeshInstance3D = job.node
	stream.step_spill_fx(.05)
	check("modal state updates live material",node.material_override.get_shader_parameter("resonance_active")==true and job.state.amplitudes().length()>.00001)
	var samples := stream.ripple_resonance_samples
	stream._emit_spill_mark(point+Vector3.RIGHT*.02,Vector3.UP,10.0,false)
	stream.set_process(false)
	check("second impact reuses basin without rescan",stream.ripple_resonance_builds==1 and stream.ripple_resonance_impacts==2 and stream.ripple_resonance_samples==samples)
	stream._emit_spill_mark(point,Vector3.UP,10.0,true)
	stream.set_process(false)
	check("trail does not drive resonance",stream.ripple_resonance_impacts==2)
	stream.step_spill_fx(1.0)
	stream.set_process(false)
	check("resonance survives original ring expiry",stream.spill_fx_marks.is_empty() and stream.ripple_resonance_basins.size()==1 and is_instance_valid(node))
	revision[0]+=1
	stream.step_spill_fx(.01)
	check("geometry revision drops stale modal layer",stream.ripple_resonance_basins.is_empty() and not is_instance_valid(node))
	stream._emit_spill_mark(point,Vector3.UP,20.0,false)
	stream.set_process(false)
	check("new impact rebuilds revised basin",stream.ripple_resonance_basins.size()==1 and stream.ripple_resonance_builds==2)
	stream.spill_water_depth_source = func(at: Vector3):return maxf(0.0,surface-at.y) if absf(at.x-point.x-.04)>.015 else 0.0
	stream.step_spill_fx(.12)
	check("water adapter change invalidates basin",stream.ripple_resonance_basins.is_empty())
	stream._emit_spill_mark(point,Vector3.UP,20.0,false)
	stream.set_process(false)
	check("dry gap prevents certification",stream.ripple_resonance_basins.is_empty())
	stream.spill_water_depth_source = func(at: Vector3):return maxf(0.0,surface-at.y)
	stream._emit_spill_mark(point,Vector3.UP,20.0,false)
	stream.set_process(false)
	check("valid basin recreated",stream.ripple_resonance_basins.size()==1)
	var decaying: Dictionary = stream.ripple_resonance_basins["corridor"]
	var fading_node: MeshInstance3D = decaying.node
	var still_active: bool = not decaying.state.is_quiet() and decaying.state.amplitudes()==Vector3.ZERO
	stream.step_spill_fx(.001)
	check("zero crossing keeps live modal resources",still_active and stream.ripple_resonance_basins.size()==1)
	var elapsed := .001
	while not stream.ripple_resonance_basins.is_empty() and elapsed<11.0:
		stream.step_spill_fx(.25)
		elapsed += .25
	check("damped modal layer sleeps before hard age cap",stream.ripple_resonance_basins.is_empty() and not is_instance_valid(fading_node) and elapsed<11.0 and decaying.state.is_quiet())
	print("RIPPLE_MODAL_SLEEP_V75 elapsed=",elapsed)
	stream._emit_spill_mark(point,Vector3.UP,20.0,false)
	stream.set_process(false)
	check("new impact wakes a fresh basin",stream.ripple_resonance_basins.size()==1)
	stream.refresh_many([])
	check("chunk unload releases modal state",stream.ripple_resonance_basins.is_empty())
	check("visual simulation preserves physics and save",Save.snapshot(stream)==snapshot and stream.spill_overlap_queries==queries)
	world.queue_free()
	await process_frame
	await process_frame
	print("STREAM_PREVIEW_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==18 and failures==0 else 1)
