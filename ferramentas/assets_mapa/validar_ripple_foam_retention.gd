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
	m.build(Rect2(0,0,.16,.16),Vector2i(4,4),func(_p):return .04,func(a: Vector2,b: Vector2):return opening if a.x<.08 and b.x>=.08 else 1.0)
	m.foam_enabled = true
	m.foam.retention_enabled = true
	return m
func set_flow(m: Model,speed: float) -> void:
	for e in m.edges:
		var a: Vector2i = m.cells[e.a].id
		var b: Vector2i = m.cells[e.b].id
		e.q = speed*.04/float(e.inertance) if a.y==b.y else 0.0
func exchange(m: Model,dt: float) -> void:
	m.foam.exchange(m.cells,m.edges,m.circulation.loops,m.spacing,dt)
func _initialize() -> void:
	var m := field(.25)
	var index: int = m.indices[Vector2i(1,1)]
	m.foam.seed(index,.5)
	set_flow(m,0.0)
	exchange(m,.2)
	check("resting water does not capture mobile foam",m.foam.retained[index]==0.0)
	set_flow(m,.02)
	var energy := m.energy()
	exchange(m,.2)
	var captured: float = m.foam.retained[index]
	check("moderate current at restriction captures foam",captured>0.0 and m.foam.mass[index]<.5)
	check("exchange conserves tracer and leaves water unchanged",absf(m.foam.visible_mass(index)-.5)<1e-12 and m.energy()==energy and m.volume()==0.0)
	var visual := Visual.prepare(m,m.bounds.get_center())
	check("retained and mobile tracer share material",visual.count==1 and visual.patches[0].w==1.0)
	set_flow(m,.2)
	exchange(m,.2)
	check("strong current releases retained foam",m.foam.retained[index]<captured*.5)
	set_flow(m,.02)
	exchange(m,.2)
	var next := field(.5)
	check("remap preserves both reservoirs",Transfer.transfer(m,next) and next.foam.retained==m.foam.retained and next.foam.mass==m.foam.mass and next.foam.retention_enabled)
	m.foam.retention_enabled = false
	exchange(m,.1)
	check("disabling retention releases all tracer",m.foam.retained[index]==0.0 and absf(m.foam.mass[index]-.5)<1e-12)
	var open := field(1.0)
	var interior: int = open.indices[Vector2i(1,1)]
	var bank: int = open.indices[Vector2i(0,0)]
	open.foam.seed(interior,.25)
	open.foam.seed(bank,.25)
	set_flow(open,.02)
	exchange(open,.2)
	check("bank retains more than unrestricted interior",open.foam.retained[bank]>open.foam.retained[interior])
	var rot := field(1.0)
	var loop: Dictionary
	for candidate in rot.circulation.loops:
		if candidate.id==Vector2i(1,1):
			loop = candidate
			break
	rot.foam.seed(interior,.25)
	for j in range(4):
		var e: Dictionary = rot.edges[int(loop.refs[j])]
		e.q = (1.0 if j<2 else -1.0)*.02*.04/float(e.inertance)
	exchange(rot,.2)
	check("local circulating flux captures interior tracer",rot.foam.retained[interior]>0.0)
	set_flow(rot,0.0)
	var mobile: float = rot.foam.mass[interior]
	var fixed: float = rot.foam.retained[interior]
	rot.foam.advance(rot.edges,.5)
	check("retained reservoir decays more slowly",rot.foam.retained[interior]/fixed>rot.foam.mass[interior]/mobile)
	var sum := 0.0
	for i in range(rot.foam.mass.size()):
		sum += rot.foam.visible_mass(i)
	check("total includes both reservoirs",absf(sum-rot.foam.total)<1e-12 and rot.foam.total<=1.0)
	print("RIPPLE_FOAM_RETENTION_CHECKS=",checks," FAILURES=",failures," captured=",captured)
	quit(0 if checks==11 and failures==0 else 1)
