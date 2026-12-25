extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Foam = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_foam.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	var m := Model.new()
	m.build(Rect2(0,0,.12,.08),Vector2i(3,2),func(_p):return .04,func(a: Vector2,b: Vector2):return not (a.x<.08 and b.x>=.08))
	var f := Foam.new()
	f.setup(m.cells,m.spacing)
	var source: int = m.indices[Vector2i(0,0)]
	var target: int = m.indices[Vector2i(1,0)]
	var isolated: int = m.indices[Vector2i(2,0)]
	check("seed capped and invalid input rejected",f.seed(source,2.0) and f.total==1.0 and not f.seed(-1,.1) and not f.seed(source,NAN))
	for e in m.edges:
		e.q = .0001 if e.a==source and e.b==target else 0.0
	var energy := m.energy()
	f.advance(m.edges,.1,0.0)
	check("positive flux transports foam downstream",f.mass[target]>0.0 and f.mass[source]<1.0)
	check("closed partition receives no foam",f.mass[isolated]==0.0)
	check("passive tracer conserves mass without decay",absf(f.total-1.0)<1e-12)
	check("transport leaves physical flux and volume unchanged",m.energy()==energy and m.volume()==0.0)
	for e in m.edges:
		e.q = -float(e.q)
	var before := f.mass[source]
	f.advance(m.edges,.1,0.0)
	check("reversing flow moves tracer back",f.mass[source]>before)
	for e in m.edges:
		e.q = 0.0
	before = f.total
	f.advance(m.edges,.5)
	check("resting foam fades exponentially",absf(f.total-before*exp(-Foam.DECAY*.5))<1e-12)
	var full := Model.new()
	full.build(Rect2(0,0,.12,.12),Vector2i(3,3),func(_p):return .04)
	f.setup(full.cells,full.spacing)
	var center: int = full.indices[Vector2i(1,1)]
	f.seed(center,1.0)
	for e in full.edges:
		e.q = 1.0 if e.a==center else (-1.0 if e.b==center else 0.0)
	f.advance(full.edges,1.0,0.0)
	check("four outgoing faces cannot produce negative tracer",f.mass[center]>=0.0 and absf(f.total-1.0)<1e-12 and f.mass.size()==9)
	print("RIPPLE_FOAM_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==8 and failures==0 else 1)
