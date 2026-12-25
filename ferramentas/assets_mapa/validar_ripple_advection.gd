extends SceneTree
const Advection = preload("res://assets/3d/mapas/colecao_vila_ripple_advection.gd")
var checks := 0
var failures := 0

func check(label: String, ok: bool) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("PASS " if ok else "FAIL ",label)

func _initialize() -> void:
	var job := Advection.new()
	var wet := func(_p): return true
	var east := func(_p): return Vector2(.4,0)
	job.reset(Vector2(3,5))
	for i in range(30):
		job.advance(1.0/60.0,east,wet)
	check("current moves wave downstream",job.offset.x>.1 and absf(job.offset.y)<.00001)
	var slow := Advection.new()
	slow.reset(Vector2(3,5))
	for i in range(15):
		slow.advance(1.0/30.0,east,wet)
	check("fixed step independent of frame grouping",slow.offset.is_equal_approx(job.offset))
	for i in range(60):
		job.advance(1.0/60.0,east,wet)
	check("transport bounded relative to original impact",job.offset.length()<=Advection.MAX_OFFSET+.00001)
	job.reset(Vector2.ZERO)
	var bank := func(p: Vector2): return p.x<=.045
	for i in range(60):
		job.advance(1.0/60.0,east,bank)
	check("current cannot cross sampled dry bank",job.offset.x<=.04501 and job.blocked)
	var before := job.offset
	var west := func(_p): return Vector2(-.4,0)
	for i in range(20):
		job.advance(1.0/60.0,west,bank)
	check("reversed current can move away from bank",job.offset.x<before.x and not job.blocked)
	job.reset(Vector2.ZERO)
	job.advance(1.0,func(_p):return Vector2(999,999),wet)
	check("huge flow and time step bounded",job.velocity.length()<=Advection.MAX_FLOW+.00001 and job.offset.length()<=Advection.MAX_OFFSET+.00001)
	job.reset(Vector2.ZERO)
	for i in range(12):
		job.advance(1.0/60.0,func(_p):return Vector2.INF,wet)
	check("invalid flow ignored",job.offset==Vector2.ZERO and job.velocity==Vector2.ZERO)
	job.advance(-1.0,east,wet)
	check("negative delta ignored",job.offset==Vector2.ZERO)
	job.reset(Vector2(2,4))
	check("reset clears previous trajectory",job.origin==Vector2(2,4) and job.offset==Vector2.ZERO and job.time_debt==0.0)
	print("RIPPLE_ADVECTION_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==9 and failures==0 else 1)
