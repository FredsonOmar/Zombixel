extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Foam = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_foam.gd")
var checks := 0
var failures := 0
var gate := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func depth(p: Vector2) -> float:
	return 0.0 if p.x>.4 and p.y>.4 else .025+.02*p.x
func opening(a: Vector2,b: Vector2) -> float:
	if a.x<.28 and b.x>=.28 and int(a.y*25)==gate:
		return 0.0
	return .7
func make(indexed: bool) -> Model:
	var m := Model.new()
	m.build(Rect2(0,0,.6,.6),Vector2i(15,15),depth,opening)
	m.packed_sweep_enabled = true
	m.foam_enabled = true
	m.foam.aging_enabled = true
	m.foam.sparse_transport_enabled = true
	m.foam.adjacency_transport_enabled = indexed
	m.impact(Vector2i(6,7),.002)
	return m
func same(a: Foam,b: Foam) -> bool:
	return a.mass==b.mass and a.mature==b.mature and a.retained==b.retained and a.mature_retained==b.mature_retained and a.total==b.total
func _initialize() -> void:
	var a := make(false)
	var b := make(true)
	var exact := true
	for i in range(4):
		a.advance(Model.STEP)
		b.advance(Model.STEP)
		exact = exact and same(a.foam,b.foam) and a.edges==b.edges
	check("integrated sparse transport exact",exact and b.foam.adjacency_steps>0)
	check("cache built once and reused",b.foam.adjacency_builds==1)
	check("incident-face scan avoids most edges",b.foam.adjacency_avoided_faces>b.foam.adjacency_visited_faces)
	var old_count := b.edges.size()
	gate = 1
	a.refresh_faces(depth,opening)
	b.refresh_faces(depth,opening)
	check("same-size changed gate invalidates cache",b.edges.size()==old_count and b.foam._adjacency_edge_count==-1)
	a.advance(Model.STEP)
	b.advance(Model.STEP)
	check("changed topology rebuilt and exact",same(a.foam,b.foam) and b.foam.adjacency_builds==2)
	var f := Foam.new()
	var g := Foam.new()
	for x in [f,g]:
		x.setup(a.cells,a.spacing)
		x.sparse_transport_enabled = true
		x.aging_enabled = true
		x.seed(0,1e-100)
		x.seed(1,.2)
		x.mature[1] = .1
	g.adjacency_transport_enabled = true
	g.prepare_transport_faces(a.edges)
	for edge in a.edges:
		edge.q = .000001 if int(edge.a)%2==0 else -.000001
	f.advance(a.edges,Model.STEP,0.0)
	g.advance(a.edges,Model.STEP,0.0,true)
	check("signed flows and tiny masses exact",same(f,g) and g.mass[0]>0)
	check("zero-decay mass conserved",absf(g.total-.2)<1e-14)
	var count := g.adjacency_steps
	f.advance(a.edges,Model.STEP)
	g.advance(a.edges,Model.STEP)
	check("uncertified standalone call falls back",same(f,g) and g.adjacency_steps==count)
	for x in [f,g]:
		x.mass.fill(.001)
	f.advance(a.edges,Model.STEP)
	g.advance(a.edges,Model.STEP,Foam.DECAY,true)
	check("dense support falls back without losing mass",same(f,g) and g.adjacency_steps==count)
	for density in [1,10,25,100]:
		var times := [[],[]]
		var visited := 0
		var avoided := 0
		for mode in [0,1,1,0]:
			var foam := Foam.new()
			foam.setup(a.cells,a.spacing)
			foam.aging_enabled = true
			foam.sparse_transport_enabled = true
			foam.adjacency_transport_enabled = mode==1
			foam.prepare_transport_faces(a.edges)
			for i in range(100):
				foam.mass.fill(0.0)
				foam.mature.fill(0.0)
				for j in range(maxi(1,ceili(foam.mass.size()*density/100.0))):
					foam.mass[j] = .001
					foam.mature[j] = .0005
				var start := Time.get_ticks_usec()
				foam.advance(a.edges,Model.STEP,Foam.DECAY,true)
				if i>=20:
					times[mode].append(Time.get_ticks_usec()-start)
			if mode==1:
				visited += foam.adjacency_visited_faces
				avoided += foam.adjacency_avoided_faces
		for t in times:
			t.sort()
		var baseline: float = times[0][80]
		var indexed: float = times[1][80]
		print("ADJ_DENSITY=",density," BASE_US=",baseline," INDEXED_US=",indexed," VISITED=",visited," AVOIDED=",avoided)
		check("positive timings density "+str(density),baseline>0 and indexed>0)
	print("FOAM_ADJACENCY_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==13 and failures==0 else 1)
