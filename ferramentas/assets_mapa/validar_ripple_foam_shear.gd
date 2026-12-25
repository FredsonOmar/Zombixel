extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Transfer = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_transfer.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func field(opening: float) -> Model:
	var m := Model.new()
	m.build(Rect2(0,0,.16,.12),Vector2i(4,3),func(_p):return .04,func(a: Vector2,b: Vector2):return opening if a.x<.08 and b.x>=.08 else 1.0)
	m.foam_enabled = true
	m.foam.generation_enabled = true
	return m
func flow(m: Model,q: float) -> void:
	for e in m.edges:
		var a: Vector2i = m.cells[e.a].id
		var b: Vector2i = m.cells[e.b].id
		e.q = q if a==Vector2i(1,1) and b==Vector2i(2,1) else 0.0
func _initialize() -> void:
	var m := field(.25)
	var a: int = m.indices[Vector2i(1,1)]
	var b: int = m.indices[Vector2i(2,1)]
	check("resting fluid cannot generate foam",m.foam.generate(m.cells,m.edges,m.spacing,.1)==0.0)
	flow(m,.0001)
	var e := m.energy()
	var produced := m.foam.generate(m.cells,m.edges,m.spacing,.1)
	check("constriction generates foam on downstream side only",produced>0.0 and m.foam.mass[b]>0.0 and m.foam.mass[a]==0.0)
	check("source does not affect energy or water volume",m.energy()==e and m.volume()==0.0)
	m.foam.setup(m.cells,m.spacing)
	flow(m,-.0001)
	m.foam.generate(m.cells,m.edges,m.spacing,.1)
	check("reversal changes downstream source",m.foam.mass[a]>0.0 and m.foam.mass[b]==0.0)
	var full := field(1.0)
	flow(full,.0001)
	check("open interior face has no constriction source",full.foam.generate(full.cells,full.edges,full.spacing,.1)==0.0)
	var closed := field(0.0)
	flow(closed,.0001)
	check("closed gate cannot generate downstream foam",closed.foam.generate(closed.cells,closed.edges,closed.spacing,.1)==0.0)
	m.foam.setup(m.cells,m.spacing)
	var bank: int = m.indices[Vector2i(0,0)]
	m.foam.seed(bank,.2)
	m.foam.seed(a,.2)
	flow(m,0.0)
	m.foam.advance(m.edges,.5)
	check("dry bank retains foam longer than wet interior",m.foam.bank[bank]>0.0 and m.foam.bank[a]==0.0 and m.foam.mass[bank]>m.foam.mass[a])
	for i in range(200):
		flow(m,.01)
		m.foam.generate(m.cells,m.edges,m.spacing,.1)
	check("sustained source respects global mass cap",m.foam.total<=1.000000000001)
	var next := field(.5)
	check("topology transfer retains generated tracer and mode",Transfer.transfer(m,next) and next.foam.mass==m.foam.mass and next.foam.generation_enabled)
	m.foam.generation_enabled = false
	check("disabled source produces no foam",m.foam.generate(m.cells,m.edges,m.spacing,.1)==0.0)
	var live := field(.25)
	flow(live,.0001)
	live.advance(Model.STEP)
	check("fixed solver step generates foam without impact seed",live.foam.total>0.0)
	print("RIPPLE_FOAM_SHEAR_CHECKS=",checks," FAILURES=",failures," produced=",produced)
	quit(0 if checks==11 and failures==0 else 1)
