extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Transfer = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_transfer.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func field() -> Model:
	var m := Model.new()
	m.build(Rect2(0,0,.6,.6),Vector2i(15,15),func(_p):return .04,func(a: Vector2,b: Vector2):return .4 if a.x<.3 and b.x>=.3 else 1.0)
	m.foam_enabled = true
	m.foam.generation_enabled = true
	m.foam.retention_enabled = true
	m.foam.aging_enabled = true
	m.foam.deformation_enabled = true
	m.foam.packing_enabled = true
	m.circulation_enabled = true
	m.turbulence_enabled = true
	m.impact(Vector2i(6,7),.002)
	return m
func _initialize() -> void:
	var samples: Array[float] = []
	for trial in range(5):
		var m := field()
		for i in range(8):
			m.advance(Model.STEP)
		var start := Time.get_ticks_usec()
		for i in range(60):
			if i%10==0:
				m.impact(Vector2i(6,7),.001)
			m.advance(Model.STEP)
		var elapsed := float(Time.get_ticks_usec()-start)/60.0
		samples.append(elapsed)
		print("CPU_TRIAL_US=",elapsed," energy=",m.energy()," volume=",m.volume()," foam=",m.foam.total," h=",m.height_at(Vector2i(6,7)))
	samples.sort()
	print("CPU_MEDIAN_US=",samples[2])
	var a := field()
	var b := field()
	check("unmeasured model starts conservatively",a.budget_cap(4000.0)==1)
	var taken := a.advance(Model.STEP*6,2,true)
	check("cap retains unserved fixed steps",taken==2 and absf(a.debt-Model.STEP*4)<1e-10 and a.last_step_cost_us>0.0)
	a.advance(Model.STEP*2,6)
	b.advance(Model.STEP*8)
	var equal := a.steps==b.steps and a.debt<1e-9 and absf(a.energy()-b.energy())<1e-16 and a.foam.mass==b.foam.mass
	for i in range(a.cells.size()):
		equal = equal and a.cells[i].h==b.cells[i].h
	check("catchup reproduces uncapped integration exactly",equal)
	a.last_step_cost_us = 1000.0
	check("measured cost selects bounded cap",a.budget_cap(4000.0)==4 and a.budget_cap(1.0)==1 and a.budget_cap(1e30)==Model.MAX_STEPS)
	check("invalid budget restores fixed default",a.budget_cap(NAN)==Model.MAX_STEPS)
	a.advance(1.0,1)
	check("overflow is accounted without enlarging fixed step",a.debt<=Model.STEP*Model.MAX_STEPS and absf(a.dropped_time-.8)<1e-9)
	var remap := field()
	check("remap retains time accounting",Transfer.transfer(a,remap) and remap.dropped_time==a.dropped_time and remap.debt==a.debt and remap.steps==a.steps)
	var other := field()
	check("scratch buffers are isolated across jobs",other.foam.total==.12 and other.steps==0)
	print("RIPPLE_CPU_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==8 and failures==0 else 1)
