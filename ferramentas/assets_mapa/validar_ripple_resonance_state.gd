extends SceneTree
const R = preload("res://assets/3d/mapas/colecao_vila_ripple_resonance.gd")
const State = preload("res://assets/3d/mapas/colecao_vila_ripple_resonance_state.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	var basin := R.prepare(Vector2.ZERO,Vector2.RIGHT,.32,.2,.03,"concrete","concrete",func(_p):return true)
	var a := State.new()
	var b := State.new()
	check("certified state initializes at rest",a.reset(basin) and b.reset(basin) and a.amplitudes()==Vector3.ZERO)
	var source := Vector2(.05,0)
	a.impact(source,.002)
	b.impact(source,.002)
	a.advance(.24)
	for i in range(24):
		b.advance(.01)
	check("exact evolution independent of step partition",a.amplitudes().distance_to(b.amplitudes())<.0000001)
	var expected := R.evaluate(Vector2(.13,0),basin,.24,.05,.002)
	check("single impulse matches analytic reference",a.evaluate(Vector2(.13,0)).distance_to(expected)<.000001)
	var before := a.amplitudes()
	a.impact(source,.003)
	check("subsequent impact preserves instantaneous height",a.amplitudes().is_equal_approx(before))
	a.advance(.10)
	b.advance(.10)
	check("successive impulse modifies evolving field",a.amplitudes().distance_to(b.amplitudes())>.000001)
	var p := Vector2(.13,.085)
	var v := a.evaluate(p)
	var eps := .00001
	var dx := (a.evaluate(p+Vector2(eps,0)).x-a.evaluate(p-Vector2(eps,0)).x)/(2.0*eps)
	var dy := (a.evaluate(p+Vector2(0,eps)).x-a.evaluate(p-Vector2(0,eps)).x)/(2.0*eps)
	check("analytic slope includes transverse taper",Vector2(dx,dy).distance_to(Vector2(v.y,v.z))<.0001)
	check("open end vanishes smoothly",a.evaluate(Vector2(.13,.1)).length()<.000001 and a.evaluate(Vector2(.13,.11))==Vector3.ZERO)
	check("out-of-domain impulse rejected",not a.impact(Vector2(-.1,0),.01))
	for i in range(100):
		a.impact(source,.1)
		a.advance(.02)
	var bounded := true
	for i in range(a.states.size()):
		var s: Vector2 = a.states[i]
		bounded = bounded and Vector2(s.x,s.y/float(basin.modes[i].y)).length()<=.004001
	check("successive excitation remains energy bounded",bounded)
	a.advance(60.0)
	check("unforced state dissipates",a.amplitudes().length()<.000001)
	check("reset clears stale geometry",not a.reset({}) and a.evaluate(source)==Vector3.ZERO)
	print("RIPPLE_RESONANCE_STATE_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==11 and failures==0 else 1)
