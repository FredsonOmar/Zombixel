extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Transfer = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_transfer.gd")
const AREA := Rect2(0,0,.6,.6)
const GRID := Vector2i(15,15)
var checks := 0
var failures := 0
var gate := 1.0
var drying := false
var depth_change := false
var midpoint := false
func depth(p: Vector2) -> float:
	if drying and p.x<.04:
		return 0.0
	if midpoint and absf(p.x-.28)<.001:
		return 0.0
	return .041 if depth_change else .04
func opening(a: Vector2,b: Vector2) -> float:
	return gate if a.x<.28 and b.x>=.28 else 1.0
func field() -> Model:
	var m := Model.new()
	m.build(AREA,GRID,depth,opening)
	m.foam_enabled = true
	m.foam.aging_enabled = true
	m.foam.retention_enabled = true
	m.foam.deformation_enabled = true
	m.foam.packing_enabled = true
	m.particles_enabled = true
	m.circulation_enabled = true
	m.turbulence_enabled = true
	m.impact(Vector2i(6,7),.002)
	m.advance(.05)
	return m
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func rebuilt(m: Model) -> Model:
	var fresh := Model.new()
	fresh.build(AREA,GRID,depth,opening)
	Transfer.transfer(m,fresh)
	return fresh
func equivalent(a: Model,b: Model) -> bool:
	return a.cells==b.cells and a.edges==b.edges and a.circulation.loops==b.circulation.loops and a.tracers.faces==b.tracers.faces and a.tracers.particles==b.tracers.particles and a.foam.mass==b.foam.mass and a.foam.retained==b.foam.retained and a.foam.mature==b.foam.mature and a.foam.mature_retained==b.foam.mature_retained and a.foam.packing==b.foam.packing and a.foam.deformation==b.foam.deformation and a.steps==b.steps and a.debt==b.debt and a.energy()==b.energy()
func _initialize() -> void:
	var m := field()
	var cell := m.cells[0]
	var edge := m.edges[0]
	var foam = m.foam
	var prior_volume := m.volume()
	var prior_energy := m.energy()
	var untouched_loop := m.circulation.loops[0]
	var untouched_faces := m.tracers.faces.duplicate()
	check("unchanged faces do not alter live state",m.refresh_faces(depth,opening)==0 and m.energy()==prior_energy)
	gate = .9995
	check("small changes retain original tolerance",m.refresh_faces(depth,opening)==0)
	gate = .25
	var expected := rebuilt(m)
	check("partial restriction updates only 15 faces",m.refresh_faces(depth,opening)==15)
	check("partial restriction exactly matches rebuilt remap",equivalent(m,expected))
	check("only adjacent loop coefficients recalculated",m.last_local_loops==15 and is_same(m.circulation.loops[0],untouched_loop))
	check("aperture-only change leaves particle face index intact",m.last_local_particle_refs==0 and m.tracers.faces==untouched_faces)
	check("cells unaffected edges and foam object reused",is_same(m.cells[0],cell) and is_same(m.edges[0],edge) and is_same(m.foam,foam))
	check("restriction preserves volume and cannot add energy",m.volume()==prior_volume and m.energy()<=prior_energy+1e-16)
	m.advance(.025)
	expected.advance(.025)
	check("subsequent integration matches full rebuild",equivalent(m,expected))
	gate = 0.0
	expected = rebuilt(m)
	check("closure removes matching edges and updates all references",m.refresh_faces(depth,opening)==15 and equivalent(m,expected))
	check("closure removes particle crossings and preserves other loop identities",m.tracers._edge(Vector2i(6,7),Vector2i.RIGHT)==-1 and is_same(m.circulation.loops[0],untouched_loop) and m.last_local_particle_refs>0)
	gate = 1.0
	expected = rebuilt(m)
	check("reopening starts new fluxes at rest",m.refresh_faces(depth,opening)==15 and equivalent(m,expected))
	check("reopened crossings and shifted indices restored",m.tracers._edge(Vector2i(6,7),Vector2i.RIGHT)>=0 and m.tracers.faces==untouched_faces)
	midpoint = true
	expected = rebuilt(m)
	check("dry face midpoint closes existing connections",m.refresh_faces(depth,opening)==15 and equivalent(m,expected))
	midpoint = false
	expected = rebuilt(m)
	check("wet midpoint reopens connections",m.refresh_faces(depth,opening)==15 and equivalent(m,expected))
	var old_edges := m.edges.duplicate(true)
	drying = true
	check("wet-cell changes reject incremental refresh atomically",m.refresh_faces(depth,opening)==-1 and m.edges==old_edges)
	drying = false
	depth_change = true
	check("changed cell depths require legacy rebuild",m.refresh_faces(depth,opening)==-1 and m.edges==old_edges)
	depth_change = false
	check("valid retry after rejected refresh",m.refresh_faces(depth,opening)==0)
	var timings := {"full":[],"incremental":[],"local":[]}
	for mode in ["full","incremental","local","local","incremental","full"]:
		for trial in range(5):
			gate = 1.0
			var model := field()
			model.local_auxiliary_enabled = mode=="local"
			var start := Time.get_ticks_usec()
			for i in range(20):
				gate = .25 if i%2==0 else 1.0
				if mode=="full":
					model = rebuilt(model)
				else:
					model.refresh_faces(depth,opening)
			timings[mode].append(float(Time.get_ticks_usec()-start)/20.0)
	for mode in ["full","incremental","local"]:
		var values: Array = timings[mode]
		values.sort()
		print("FACE_MODE=",mode," MEDIAN_US=",(values[4]+values[5])*.5," SAMPLES=",values.size())
	print("RIPPLE_INCREMENTAL_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==18 and failures==0 else 1)
