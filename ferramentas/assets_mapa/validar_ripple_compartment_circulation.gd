extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Curl = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_circulation.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func divergence(model: Model) -> PackedFloat64Array:
	var result := PackedFloat64Array()
	result.resize(model.cells.size())
	for edge in model.edges:
		result[edge.a] -= float(edge.q)
		result[edge.b] += float(edge.q)
	return result
func _initialize() -> void:
	var m := Model.new()
	m.build(Rect2(0,0,.08,.08),Vector2i(2,2),func(_p):return .04,func(a: Vector2,b: Vector2):return .2 if a.x<.04 and b.x>=.04 else 1.0)
	var curl := Curl.new()
	curl.setup(m.cells,m.edges,m.spacing)
	check("complete wet square creates one circulation loop",curl.loops.size()==1)
	var loop := curl.loops[0]
	for i in range(4):
		m.edges[loop.refs[i]].q = Curl.SIGNS[i]*.00001
	var peak := curl.peak_vorticity(m.edges)
	check("signed closed flux produces measurable circulation",peak>0.0 and is_finite(peak))
	var before := divergence(m)
	var energy := m.energy()
	var lost := curl.dissipate(m.edges,.2)
	var after := divergence(m)
	check("projection leaves all cell flux balances unchanged",before==after)
	check("kinetic energy decreases by accounted circulation loss",lost>0.0 and absf(energy-m.energy()-lost)<1e-15)
	check("circulation amplitude decays without sign reversal",curl.peak_vorticity(m.edges)<peak and Curl.circulation(loop,m.edges)>0.0)
	var blocked := Model.new()
	blocked.build(Rect2(0,0,.08,.08),Vector2i(2,2),func(_p):return .04,func(a: Vector2,b: Vector2):return not (a.x<.04 and b.x>=.04))
	curl.setup(blocked.cells,blocked.edges,blocked.spacing)
	check("closed wall prevents circulation loop",curl.loops.is_empty() and curl.dissipate(blocked.edges,1.0)==0.0)
	var open := Model.new()
	open.build(Rect2(0,0,.08,.08),Vector2i(2,2),func(_p):return .04)
	curl.setup(open.cells,open.edges,open.spacing)
	check("unrestricted square has no additional constriction loss",curl.loops.size()==1 and curl.dissipate(open.edges,.2)==0.0)
	var grid := Model.new()
	grid.build(Rect2(0,0,.24,.16),Vector2i(6,4),func(p: Vector2):return .02 if p.y<.08 else .06,func(a: Vector2,b: Vector2):return .15 if a.x<.12 and b.x>=.12 and a.y<.08 else 1.0)
	curl.setup(grid.cells,grid.edges,grid.spacing)
	grid.impact(Vector2i(1,1),.002)
	var generated := 0.0
	var dissipated := 0.0
	var balanced := true
	for i in range(120):
		grid.advance(Model.STEP)
		generated = maxf(generated,curl.peak_vorticity(grid.edges))
		var prior := divergence(grid)
		var e := grid.energy()
		dissipated += curl.dissipate(grid.edges,Model.STEP)
		var post := divergence(grid)
		for j in range(prior.size()):
			balanced = balanced and absf(prior[j]-post[j])<1e-15
		balanced = balanced and grid.energy()<=e+1e-15
	check("irregular constriction produces local circulation diagnostic",generated>0.00001 and dissipated>0.0)
	check("overlapping cycle projections conserve continuity and dissipate",balanced and absf(grid.volume())<1e-12)
	print("RIPPLE_CIRCULATION_CHECKS=",checks," FAILURES=",failures," peak_vorticity=",generated," dissipated=",dissipated)
	quit(0 if checks==9 and failures==0 else 1)
