extends SceneTree
const R = preload("res://assets/3d/mapas/colecao_vila_ripple_resonance.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	var wet := func(_p: Vector2):return true
	var basin := R.prepare(Vector2.ZERO,Vector2.RIGHT,.32,.20,.03,"concrete","concrete",wet)
	check("certified basin has three modes",not basin.is_empty() and basin.modes.size()==3 and basin.samples<=R.MAX_WET_SAMPLES)
	var first: Vector3 = basin.modes[0]
	check("finite depth gravity wave dispersion",absf(first.y*first.y-R.G*first.x*tanh(first.x*.03))<.0001)
	var shallow := R.prepare(Vector2.ZERO,Vector2.RIGHT,.32,.20,.01,"concrete","concrete",wet)
	check("shallower water lowers natural frequency",shallow.modes[0].y<first.y)
	var wood := R.prepare(Vector2.ZERO,Vector2.RIGHT,.32,.20,.03,"wood","wood",wet)
	check("absorptive walls increase damping",wood.modes[0].z>first.z)
	check("soft shore cannot sustain certified cavity",R.prepare(Vector2.ZERO,Vector2.RIGHT,.32,.20,.03,"concrete","earth",wet).is_empty())
	check("dry strip rejects cavity",R.prepare(Vector2.ZERO,Vector2.RIGHT,.32,.20,.03,"concrete","concrete",func(p: Vector2):return absf(p.x-.16)>.02).is_empty())
	check("initial conditions and no spontaneous energy",R.oscillator(first,0,.02).is_equal_approx(Vector2(0,.02)) and R.oscillator(first,5,0)==Vector2.ZERO and R.oscillator(first,0,0,.05,first.y).length()<.000001)
	var initial := R.oscillator(first,.2,.03).length()
	var late := R.oscillator(first,20,.03).length()
	check("unforced impulse decays",late<initial*.01)
	var resonant := 0.0
	var detuned := 0.0
	for i in range(200):
		var t := 15.0+float(i)*.02
		resonant = maxf(resonant,absf(R.oscillator(first,t,0,.04,first.y).x))
		detuned = maxf(detuned,absf(R.oscillator(first,t,0,.04,first.y*1.8).x))
	check("sustained resonant excitation exceeds detuned response",resonant>detuned*2.0)
	var wall_a := R.evaluate(Vector2.ZERO,basin,.24,.05,.015)
	var wall_b := R.evaluate(Vector2(.32,0),basin,.24,.05,.015)
	check("rigid wall normal slope vanishes",absf(wall_a.y)+absf(wall_b.y)<.000001)
	var sum := 0.0
	for i in range(200):
		sum += R.evaluate(Vector2(.32*(float(i)+.5)/200.0,0),basin,.24,.05,.015).x
	check("standing modes add no net water volume",absf(sum/200.0)<.000001)
	var p := Vector2(.133,.01)
	var h := R.evaluate(p,basin,.24,.05,.015)
	var eps := .00001
	var dx := (R.evaluate(p+Vector2(eps,0),basin,.24,.05,.015).x-R.evaluate(p-Vector2(eps,0),basin,.24,.05,.015).x)/(2.0*eps)
	check("analytic normal agrees with spatial derivative",absf(dx-h.y)<.0001 and h.z==0.0)
	check("outside certified corridor stays dark",R.evaluate(Vector2(.15,.2),basin,.24,.05,.015)==Vector3.ZERO)
	print("RIPPLE_RESONANCE_CHECKS=",checks," FAILURES=",failures," frequency_hz=",first.y/TAU," resonant=",resonant," detuned=",detuned," samples=",basin.samples)
	quit(0 if checks==13 and failures==0 else 1)
