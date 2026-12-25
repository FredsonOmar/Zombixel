extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Transfer = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_transfer.gd")
const Visual = preload("res://assets/3d/mapas/colecao_vila_ripple_foam_material.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func field(opening: float) -> Model:
	var m := Model.new()
	m.build(Rect2(0,0,.12,.08),Vector2i(3,2),func(_p):return .04,func(a: Vector2,b: Vector2):return opening if a.x<.08 and b.x>=.08 else 1.0)
	return m
func flow(m: Model,sign_value: float) -> void:
	for e in m.edges:
		var a: Vector2i = m.cells[e.a].id
		var b: Vector2i = m.cells[e.b].id
		e.q = sign_value*.0003 if a.y==b.y else 0.0
func _initialize() -> void:
	var m := field(1.0)
	m.particles_enabled = true
	m.impact(Vector2i(1,0),.002)
	check("impact seeds a tracer at wet cell center",m.tracers.particles.size()==1)
	var p: Dictionary = m.tracers.particles[0]
	var start: Vector2 = p.point
	flow(m,1.0)
	var e := m.energy()
	m.tracers.advance(m.edges,Model.STEP)
	check("subcell transport moves downstream without changing physics",p.point.x>start.x and p.id==Vector2i(1,0) and m.energy()==e)
	for i in range(35):
		m.tracers.advance(m.edges,Model.STEP)
	check("open face permits crossing",p.id==Vector2i(2,0))
	flow(m,-1.0)
	var before: float = p.point.x
	m.tracers.advance(m.edges,Model.STEP)
	check("flow reversal reverses tracer direction",p.point.x<before)
	var shut := field(0.0)
	shut.particles_enabled = true
	shut.tracers.seed(Vector2i(1,0),1.0)
	flow(shut,1.0)
	for i in range(80):
		shut.tracers.advance(shut.edges,Model.STEP)
	check("closed face blocks transport",shut.tracers.particles[0].id==Vector2i(1,0) and shut.tracers.particles[0].point.x<.08)
	var gate := field(.25)
	gate.particles_enabled = true
	gate.tracers.seed(Vector2i(1,0),1.0)
	var g: Dictionary = gate.tracers.particles[0]
	g.point += Vector2(0,.014)
	flow(gate,1.0)
	for i in range(80):
		gate.tracers.advance(gate.edges,Model.STEP)
	check("off-centre tracer cannot cross narrow opening",g.id==Vector2i(1,0) and g.point.x<.08)
	gate.tracers.particles.clear()
	gate.tracers.seed(Vector2i(1,0),1.0)
	for i in range(40):
		gate.tracers.advance(gate.edges,Model.STEP)
	check("centred tracer can pass partial opening",gate.tracers.particles[0].id==Vector2i(2,0))
	var next := field(0.0)
	var old_particle: Dictionary = gate.tracers.particles[0]
	var transferred := Transfer.transfer(gate,next)
	var new_particle: Dictionary = next.tracers.particles[0]
	check("topology transfer retains positions and age",transferred and new_particle.point==old_particle.point and new_particle.age==old_particle.age and new_particle.id==old_particle.id and new_particle.history.is_empty())
	for i in range(20):
		next.tracers.seed(Vector2i(0,0),1.0)
	var visual := Visual.prepare(next,next.bounds.get_center())
	check("particle and material budgets remain bounded",next.tracers.particles.size()==8 and visual.count<=8)
	next.tracers.advance(next.edges,3.0)
	check("expired tracers are removed",next.tracers.particles.is_empty())
	print("RIPPLE_PARTICLES_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==10 and failures==0 else 1)
