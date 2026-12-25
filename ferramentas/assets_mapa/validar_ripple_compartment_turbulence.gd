extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Transfer = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_transfer.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func field(fraction: float,enabled: bool) -> Model:
	var m := Model.new()
	m.turbulence_enabled = enabled
	m.build(Rect2(0,0,.16,.08),Vector2i(4,2),func(_p):return .04,func(a: Vector2,b: Vector2):return fraction if a.x<.08 and b.x>=.08 else 1.0)
	return m
func _initialize() -> void:
	var open := field(1.0,true)
	var narrow := field(.15,true)
	var reference := field(.15,false)
	check("full openings have no local contraction drag",open.edges.all(func(e):return e.quadratic_drag==0.0))
	check("fractional gate has positive bounded drag",narrow.edges.any(func(e):return e.quadratic_drag>0.0) and narrow.edges.all(func(e):return e.quadratic_drag<=Model.MAX_QUADRATIC_DRAG))
	for m in [open,narrow,reference]:
		m.impact(Vector2i(1,0),.002)
	var start := narrow.energy()
	var prior := start
	var monotonic := true
	var volume_error := 0.0
	for i in range(120):
		for m in [open,narrow,reference]:
			m.advance(Model.STEP)
		monotonic = monotonic and narrow.energy()<=prior+1e-15
		prior = narrow.energy()
		volume_error = maxf(volume_error,absf(narrow.volume()))
	check("quadratic drag dissipates energy without volume drift",monotonic and volume_error<1e-12)
	check("loss accounting bounded by initial energy",narrow.turbulence_loss>0.0 and narrow.energy()+narrow.turbulence_loss<=start+1e-15)
	check("linear baseline and full opening record no contraction loss",reference.turbulence_loss==0.0 and open.turbulence_loss==0.0)
	var mirrored := field(.15,true)
	var positive := field(.15,true)
	mirrored.impact(Vector2i(1,0),-.002)
	positive.impact(Vector2i(1,0),.002)
	for i in range(60):
		mirrored.advance(Model.STEP)
		positive.advance(Model.STEP)
	check("signed flows dissipate symmetrically",absf(mirrored.turbulence_loss-positive.turbulence_loss)<1e-15 and absf(mirrored.height_at(Vector2i(2,0))+positive.height_at(Vector2i(2,0)))<1e-12)
	var next := field(.5,false)
	check("gate remap preserves loss history and mode",Transfer.transfer(narrow,next) and next.turbulence_loss==narrow.turbulence_loss and next.turbulence_enabled)
	var tiny := field(.01,true)
	var finite := true
	for i in range(300):
		tiny.impact(Vector2i(1,0),.002 if i%2==0 else -.002)
		tiny.advance(Model.STEP)
		finite = finite and is_finite(tiny.energy()) and is_finite(tiny.turbulence_loss) and absf(tiny.volume())<1e-12
	check("near closed gate stays stable over repeated impacts",finite)
	print("RIPPLE_TURBULENCE_CHECKS=",checks," FAILURES=",failures," loss_ratio=",narrow.turbulence_loss/start," energy_ratio=",narrow.energy()/start," volume_error=",volume_error)
	quit(0 if checks==8 and failures==0 else 1)
