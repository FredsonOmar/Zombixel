extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const AREA := Rect2(0,0,.6,.6)
const GRID := Vector2i(15,15)
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	var state := {"gate":1.0,"dry":false,"flood":false,"mid":false,"depth":.04}
	var depth := func(p: Vector2):
		if p.x>.56 and not state.flood:
			return 0.0
		if state.dry and p.x<.04:
			return 0.0
		if state.mid and absf(p.x-.28)<.001:
			return 0.0
		return state.depth
	var face := func(a: Vector2,b: Vector2):
		return state.gate if a.x<.28 and b.x>=.28 else 1.0
	var m := Model.new()
	m.build(AREA,GRID,depth,face)
	m.foam_enabled = true
	m.impact(Vector2i(6,7),.002)
	m.advance(.05)
	var energy := m.energy()
	var mass := m.foam.total
	var steps := m.steps
	var old_cells := m.cells.duplicate(true)
	var old_edges := m.edges.duplicate(true)
	var sampled := m.samples
	check("stable topology probe accepts same wet field",m.topology_matches(depth,face))
	check("stable probe samples all centres and open midpoints",m.samples-sampled==sampled)
	check("probe leaves live physical and cosmetic state unchanged",m.cells==old_cells and m.edges==old_edges and m.energy()==energy and m.foam.total==mass and m.steps==steps)
	state.gate = .9995
	check("small aperture change follows rebuild tolerance",m.topology_matches(depth,face))
	state.gate = .5
	check("fractional gate change invalidates cache",not m.topology_matches(depth,face))
	state.gate = 0.0
	check("closed gate invalidates cache",not m.topology_matches(depth,face))
	var closed := Model.new()
	closed.build(AREA,GRID,depth,face)
	state.gate = 1.0
	check("previously closed gate reopening detected",not closed.topology_matches(depth,face))
	state.mid = true
	check("dry midpoint invalidates face even with wet endpoints",not m.topology_matches(depth,face))
	var midpoint := Model.new()
	midpoint.build(AREA,GRID,depth,face)
	state.mid = false
	check("newly wetted midpoint detected",not midpoint.topology_matches(depth,face))
	state.dry = true
	check("drying wet centres invalidates cache",not m.topology_matches(depth,face))
	state.dry = false
	state.flood = true
	check("flooding previously dry centres invalidates cache",not m.topology_matches(depth,face))
	state.flood = false
	state.depth = .0405
	check("small depth change follows rebuild tolerance",m.topology_matches(depth,face))
	state.depth = .045
	check("large depth change invalidates cache",not m.topology_matches(depth,face))
	state.depth = .04
	check("failed probes do not contaminate next valid probe",m.topology_matches(depth,face))
	var durations := {"build":[],"probe":[]}
	for mode in ["build","probe","probe","build"]:
		for trial in range(5):
			var start := Time.get_ticks_usec()
			for i in range(20):
				if mode=="build":
					var fresh := Model.new()
					fresh.build(AREA,GRID,depth,face)
				else:
					m.topology_matches(depth,face)
			durations[mode].append(float(Time.get_ticks_usec()-start)/20.0)
	for mode in ["build","probe"]:
		var values: Array = durations[mode]
		values.sort()
		print("TOPOLOGY_MODE=",mode," MEDIAN_US=",(values[4]+values[5])*.5," SAMPLES=",values.size())
	print("RIPPLE_TOPOLOGY_CACHE_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==14 and failures==0 else 1)
