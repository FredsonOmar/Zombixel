extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Foam = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_foam.gd")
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
func make(sparse: bool,mask: int) -> Model:
	var m := Model.new()
	m.build(Rect2(0,0,.6,.6),Vector2i(15,15),depth,opening)
	m.packed_sweep_enabled = true
	m.turbulence_enabled = true
	m.circulation_enabled = true
	m.foam_enabled = true
	m.particles_enabled = true
	m.foam.fused_faces_enabled = bool(mask&1)
	m.foam.aging_enabled = bool(mask&2)
	m.foam.retention_enabled = bool(mask&4)
	m.foam.generation_enabled = bool(mask&8)
	m.foam.deformation_enabled = true
	m.foam.packing_enabled = true
	m.foam.sparse_transport_enabled = sparse
	m.impact(Vector2i(6,7),.002)
	return m
func same_foam(a: Foam,b: Foam) -> bool:
	return a.mass==b.mass and a.retained==b.retained and a.mature==b.mature and a.mature_retained==b.mature_retained and a.total==b.total and a.deformation==b.deformation and a.packing==b.packing
func _initialize() -> void:
	for mask in range(16):
		gate = .35
		var a := make(false,mask)
		var b := make(true,mask)
		var exact := true
		for i in range(12):
			if i==4 or i==8:
				gate = 0.0 if i==4 else 1.0
				exact = exact and a.refresh_faces(depth,opening)==b.refresh_faces(depth,opening)
			if i%4==0:
				a.impact(Vector2i(6,7),.001)
				b.impact(Vector2i(6,7),.001)
			a.advance(4.0*Model.STEP)
			b.advance(4.0*Model.STEP)
			exact = exact and same_foam(a.foam,b.foam) and a.cells==b.cells and a.edges==b.edges and a.tracers.particles==b.tracers.particles
		check("exact integrated state mask "+str(mask),exact and b.foam.sparse_skipped_cells>0)
	var m := make(false,0)
	var a := Foam.new()
	var b := Foam.new()
	for f in [a,b]:
		f.setup(m.cells,m.spacing)
		f.aging_enabled = true
		f.retention_enabled = true
		f.seed(0,1e-100)
		f.seed(1,.2)
		f.retained[2] = .1
		f.mature[0] = 5e-101
		f.mature_retained[2] = .05
		f.total += .1
	b.sparse_transport_enabled = true
	for e in m.edges:
		e.q = .000001
	a.advance(m.edges,Model.STEP,0.0)
	b.advance(m.edges,Model.STEP,0.0)
	check("no threshold truncates tiny nonzero masses",same_foam(a,b) and b.mass[0]>0.0)
	check("zero-decay transport conserves mobile and retained mass",absf(b.total-.3)<1e-14)
	a.exchange(m.cells,m.edges,m.circulation.loops,m.spacing,Model.STEP)
	b.exchange(m.cells,m.edges,m.circulation.loops,m.spacing,Model.STEP)
	check("retained-only cells are not skipped",same_foam(a,b) and b.retained[2]>0 and b.sparse_skipped_exchange>0)
	check("sparse work counters exercised",b.sparse_skipped_faces>0 and b.sparse_skipped_cells>0)
	a.aging_enabled = false
	b.aging_enabled = false
	a.advance(m.edges,Model.STEP)
	b.advance(m.edges,Model.STEP)
	check("disabling aging clears all old moments",same_foam(a,b) and b.mature.count(0.0)==b.mass.size())
	b.sparse_transport_enabled = false
	a.advance(m.edges,Model.STEP)
	b.advance(m.edges,Model.STEP)
	check("disable restores original path",same_foam(a,b))
	for density in [1,10,100]:
		var results := [[],[]]
		var skips := [0,0]
		for mode in [0,1,1,0]:
			var f := Foam.new()
			f.setup(m.cells,m.spacing)
			f.aging_enabled = true
			f.generation_enabled = true
			f.sparse_transport_enabled = mode==1
			for i in range(36):
				f.mass.fill(0.0)
				f.retained.fill(0.0)
				f.mature.fill(0.0)
				f.mature_retained.fill(0.0)
				for j in range(maxi(1,ceili(f.mass.size()*density/100.0))):
					f.mass[j] = .001
					f.mature[j] = .0005
				var start := Time.get_ticks_usec()
				f.advance(m.edges,Model.STEP)
				var elapsed := Time.get_ticks_usec()-start
				if i>=6:
					results[mode].append(elapsed)
			if mode==1:
				skips[0] += f.sparse_skipped_faces
				skips[1] += f.sparse_skipped_cells
		for samples in results:
			samples.sort()
		var legacy: float = results[0][30]
		var sparse: float = results[1][30]
		print("SPARSE_DENSITY=",density," LEGACY_US=",legacy," SPARSE_US=",sparse," RATIO=",sparse/legacy," SKIPS=",skips)
		check("positive timing density "+str(density),legacy>0 and sparse>0)
	print("SPARSE_FOAM_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==25 and failures==0 else 1)
