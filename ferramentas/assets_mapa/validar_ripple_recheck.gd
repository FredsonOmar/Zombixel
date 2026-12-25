extends SceneTree
const Recheck = preload("res://assets/3d/mapas/colecao_vila_ripple_recheck.gd")
var checks := 0
var failures := 0

func check(label: String, valid: bool) -> void:
	checks += 1
	if not valid:
		failures += 1
	print("PASS " if valid else "FAIL ", label)

func _initialize() -> void:
	var previous := PackedFloat32Array()
	previous.resize(16)
	previous.fill(.45)
	var job := Recheck.new()
	job.begin(previous, Vector2.ZERO)
	var wet := func(p: Vector2) -> bool: return p.x <= .16
	var budget_ok := true
	var steps := 0
	while not job.complete and steps < 2000:
		var used := job.advance(wet, 13)
		budget_ok = budget_ok and used <= 13
		steps += 1
	check("bounded sampling per slice", budget_ok and job.complete)
	check("dry shoreline contracts only affected side", job.caps[0] <= .16 and job.caps[8] > .44)
	check("original footprint remains unchanged", previous[0] > .44)
	var clipped := job.caps.duplicate()
	job.begin(clipped, Vector2.ZERO)
	job.advance(func(_p): return true, 2000)
	check("water returning does not expand old waves", job.complete and job.caps == clipped)
	job.begin(previous, Vector2.ZERO)
	var gap := func(p: Vector2) -> bool: return not (p.x > .075 and p.x < .15)
	job.advance(gap, 2000)
	check("dry gap stops wave even when wet ground follows", job.complete and job.caps[0] <= .0751 and job.caps[8] > .44)
	job.begin(previous, Vector2.ZERO)
	job.advance(func(_p): return false, 1)
	check("newly dry sector shrinks immediately", job.caps[0] == 0.0 and not job.complete)
	job.advance(func(_p): return false, 2000)
	check("fully drained area removes all sector caps", job.complete and Array(job.caps).max() == 0.0)
	job.begin(previous, Vector2.ZERO)
	check("zero budget does not consume samples", job.advance(wet, 0) == 0 and job.samples == 0)
	job.begin(PackedFloat32Array(), Vector2.ZERO)
	check("empty footprint finishes without sampling", job.complete and job.advance(wet, 13) == 0)
	print("RIPPLE_RECHECK_CHECKS=", checks, " FAILURES=", failures)
	quit(0 if checks == 9 and failures == 0 else 1)
