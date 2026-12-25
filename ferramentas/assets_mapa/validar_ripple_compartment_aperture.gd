extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Transfer = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_transfer.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func field(fraction: float) -> Model:
	var m := Model.new()
	m.build(Rect2(0,0,.32,.16),Vector2i(8,4),func(_p):return .04,func(a: Vector2,b: Vector2):return fraction if a.x<.16 and b.x>=.16 else 1.0)
	return m
func _initialize() -> void:
	check("boolean and numeric adapter compatibility",Model.opening_fraction(true)==1.0 and Model.opening_fraction(false)==0.0 and Model.opening_fraction(.4)==.4)
	check("invalid aperture safely closed",Model.opening_fraction(NAN)==0.0 and Model.opening_fraction("open")==0.0 and Model.opening_fraction(-1.0)==0.0 and Model.opening_fraction(2.0)==1.0)
	var full := field(1.0)
	var partial := field(.25)
	var closed := field(0.0)
	var tiny := field(.005)
	check("near-zero aperture disconnects",tiny.edges.size()==closed.edges.size() and full.edges.size()==closed.edges.size()+4)
	var ratio_ok := true
	for i in range(full.edges.size()):
		if full.edges[i].aperture!=partial.edges[i].aperture:
			ratio_ok = ratio_ok and absf(partial.edges[i].inertance/full.edges[i].inertance-4.0)<.00001 and partial.edges[i].damping>full.edges[i].damping
	check("quarter opening increases inertia fourfold",ratio_ok)
	var peaks := []
	var dissipative := true
	for m in [closed,partial,full]:
		m.impact(Vector2i(2,1),.002)
		var prior: float = m.energy()
		var peak := 0.0
		for i in range(24):
			m.advance(Model.STEP)
			peak = maxf(peak,absf(m.height_at(Vector2i(4,1))))
			dissipative = dissipative and m.energy()<=prior+1e-15 and absf(m.volume())<1e-12
			prior = m.energy()
		peaks.append(peak)
	check("partial transmission lower than full in early response",peaks[0]==0.0 and peaks[1]>0.0 and peaks[1]<peaks[2])
	check("all apertures preserve volume and dissipate energy",dissipative)
	var energy := full.energy()
	var h := full.height_at(Vector2i(4,1))
	check("narrowing preserves height and limits kinetic energy",Transfer.transfer(full,partial) and partial.height_at(Vector2i(4,1))==h and partial.energy()<=energy+1e-15)
	energy = partial.energy()
	check("reopening does not create energy",Transfer.transfer(partial,full) and full.energy()<=energy+1e-15)
	print("RIPPLE_APERTURE_CHECKS=",checks," FAILURES=",failures," peaks=",peaks)
	quit(0 if checks==8 and failures==0 else 1)
