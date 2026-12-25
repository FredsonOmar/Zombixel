extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Transfer = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_transfer.gd")
var checks := 0
var failures := 0
var gate := .35
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func depth(p: Vector2) -> float:
	return 0.0 if p.x>.4 and p.y>.4 else .025+.02*p.x
func opening(a: Vector2,b: Vector2) -> float:
	return gate if a.x<.28 and b.x>=.28 else 1.0
func make(packed: bool) -> Model:
	var m := Model.new()
	m.build(Rect2(0,0,.6,.6),Vector2i(15,15),depth,opening)
	m.packed_sweep_enabled = packed
	m.impact(Vector2i(6,7),.002)
	return m
func equal_state(a: Model,b: Model) -> bool:
	return a.cells==b.cells and a.edges==b.edges and a.steps==b.steps and a.debt==b.debt and a.dropped_time==b.dropped_time and a.volume()==b.volume() and a.energy()==b.energy() and a.turbulence_loss==b.turbulence_loss and a.circulation_loss==b.circulation_loss
func _initialize() -> void:
	var a := make(false)
	var b := make(true)
	var exact := true
	for i in range(80):
		var dt: float = [Model.STEP,2.0*Model.STEP,4.0*Model.STEP,.027,.1][i%5]
		exact = exact and a.advance(dt)==b.advance(dt) and equal_state(a,b)
	check("packed symmetric sweeps bit-exact across variable delta",exact and b.packed_sweep_steps==b.steps)
	a.turbulence_enabled = true
	b.turbulence_enabled = true
	a.impact(Vector2i(6,7),.002)
	b.impact(Vector2i(6,7),.002)
	exact = true
	for i in range(30):
		a.advance(.033333333)
		b.advance(.033333333)
		exact = exact and equal_state(a,b)
	check("quadratic drag and dissipation bit-exact",exact and b.turbulence_loss>0.0)
	gate = 0
	check("gate closure refresh matches",a.refresh_faces(depth,opening)==b.refresh_faces(depth,opening) and equal_state(a,b))
	a.advance(.05)
	b.advance(.05)
	check("closed topology remains exact",equal_state(a,b))
	gate = 1
	a.refresh_faces(depth,opening)
	b.refresh_faces(depth,opening)
	a.advance(.05)
	b.advance(.05)
	check("reopened topology remains exact",equal_state(a,b))
	a.cells[0].h = .0004
	b.cells[0].h = .0004
	a.edges[0].q = .000002
	b.edges[0].q = .000002
	a.advance(.02)
	b.advance(.02)
	check("external public-state edits honored",equal_state(a,b))
	var packed_before := b.packed_sweep_steps
	a.foam_enabled = true
	b.foam_enabled = true
	a.particles_enabled = true
	b.particles_enabled = true
	a.circulation_enabled = true
	b.circulation_enabled = true
	a.impact(Vector2i(6,7),.001)
	b.impact(Vector2i(6,7),.001)
	a.advance(.05)
	b.advance(.05)
	check("auxiliary features synchronize packed path",equal_state(a,b) and b.packed_sweep_steps==packed_before+6 and a.foam.mass==b.foam.mass and a.tracers.particles==b.tracers.particles)
	packed_before = b.packed_sweep_steps
	a.foam_enabled = false
	b.foam_enabled = false
	a.particles_enabled = false
	b.particles_enabled = false
	a.circulation_enabled = false
	b.circulation_enabled = false
	a.advance(.2,2,true)
	b.advance(.2,2,true)
	check("fixed step cap and debt preserved",equal_state(a,b) and b.packed_sweep_steps==packed_before+2 and b.last_step_cost_us>0)
	var c := make(false)
	var d := make(true)
	Transfer.transfer(a,c)
	Transfer.transfer(b,d)
	c.advance(.3,4)
	d.advance(.3,4)
	check("transferred state and dropped time exact",equal_state(c,d))
	var timings := {}
	for substeps in [1,2,4,8,24]:
		var result := [[],[]]
		for mode in [0,1,1,0]:
			var m := make(mode==1)
			for i in range(15):
				m.impact(Vector2i(6,7),.001)
				var start := Time.get_ticks_usec()
				m.advance(Model.STEP*substeps)
				var elapsed := float(Time.get_ticks_usec()-start)
				if i>=3:
					result[mode].append(elapsed)
		for sample in result:
			sample.sort()
		var legacy: float = result[0][12]
		var packed: float = result[1][12]
		timings[substeps] = [legacy,packed]
		print("SWEEP_SUBSTEPS=",substeps," LEGACY_US=",legacy," PACKED_US=",packed," RATIO=",packed/legacy)
	check("all benchmark configurations measured",timings.size()==5)
	print("PACKED_SWEEP_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==10 and failures==0 else 1)
