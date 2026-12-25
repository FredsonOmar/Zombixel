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
	var state := State.new()
	check("rest state is quiet and contains no energy",state.reset(basin) and state.is_quiet() and state.energy()==0.0)
	var at := Vector2(.015,0)
	state.impact(at,.1)
	check("zero displacement with nonzero velocity is not rest",state.amplitudes()==Vector3.ZERO and not state.is_quiet() and state.energy()>0.0)
	state.advance(.075)
	var before := state.amplitudes()
	state.impact(at,.1)
	check("saturated impulse preserves all instantaneous mode heights",state.amplitudes()==before and before.length()>.0001)
	var rng := RandomNumberGenerator.new()
	rng.seed = 75023
	var bounded := true
	var continuous := true
	var dissipative := true
	var max_ratio := 0.0
	var max_jump := 0.0
	var max_energy := 0.0
	for i in range(2500):
		var initial := state.amplitudes()
		var source := Vector2(rng.randf_range(0,.32),rng.randf_range(-.1,.1))
		state.impact(source,rng.randf_range(-.1,.1))
		max_jump = maxf(max_jump,initial.distance_to(state.amplitudes()))
		continuous = continuous and state.amplitudes()==initial
		var e := state.energy()
		max_energy = maxf(e,max_energy)
		state.advance(rng.randf_range(.001,.08))
		dissipative = dissipative and state.energy()<=e+.00000001
		for j in range(state.states.size()):
			var s: Vector2 = state.states[j]
			var ratio := Vector2(s.x,s.y/float(basin.modes[j].y)).length()/State.MODE_LIMIT
			max_ratio = maxf(max_ratio,ratio)
			bounded = bounded and ratio<=1.000001 and s.is_finite()
	check("2500 signed impacts never jump in surface height",continuous)
	check("all modal amplitudes stay within energy cap",bounded)
	check("every unforced interval dissipates modal energy",dissipative)
	var start_energy := state.energy()
	state.advance(8.0)
	print("MODAL_DECAY after_8_seconds_ratio=",state.energy()/start_energy)
	check("free evolution substantially damps energy",state.energy()<start_energy*.10)
	state.advance(60.0)
	check("quiet criterion eventually releases dormant mode",state.is_quiet() and state.energy()<.000000000001)
	check("invalid tolerance does not report rest",not state.is_quiet(NAN) and not state.is_quiet(-1.0))
	check("reset clears energy and modal state",not state.reset({}) and state.energy()==0.0 and state.is_quiet())
	print("RIPPLE_MODAL_ENERGY_V75 impacts=2500 max_height_jump=",max_jump," max_amplitude_ratio=",max_ratio," peak_normalized_energy=",max_energy)
	print("RIPPLE_MODAL_ENERGY_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==10 and failures==0 else 1)
