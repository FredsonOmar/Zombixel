extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Transfer = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_transfer.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	var area := Rect2(0,0,.32,.24)
	var grid := Vector2i(8,6)
	var wet := func(_p: Vector2):return .04
	var gate := func(a: Vector2,b: Vector2):return not (a.x<.16 and b.x>=.16)
	var closed := Model.new()
	closed.build(area,grid,wet,gate)
	closed.impact(Vector2i(1,2),.002)
	for i in range(12):
		closed.advance(Model.STEP)
	var opened := Model.new()
	opened.build(area,grid,wet)
	var before := closed.energy()
	check("opening transfers existing wet state",Transfer.transfer(closed,opened))
	check("opening preserves exact volume and energy",absf(opened.volume()-closed.volume())<1e-15 and absf(opened.energy()-before)<1e-15)
	var same := true
	for cell in closed.cells:
		same = same and opened.height_at(cell.id)==float(cell.h)
	check("no instantaneous displacement jump",same)
	var new_zero := true
	for edge in opened.edges:
		if opened.cells[edge.a].id.x==3 and opened.cells[edge.b].id.x==4:
			new_zero = new_zero and edge.q==0.0
	check("new connections start with zero flux",new_zero)
	var transmitted := 0.0
	for i in range(60):
		opened.advance(Model.STEP)
		transmitted = maxf(transmitted,absf(opened.height_at(Vector2i(5,2))))
	check("opened passage transmits old disturbance",transmitted>.000001)
	var shut := Model.new()
	shut.build(area,grid,wet,gate)
	before = opened.energy()
	check("closing preserves volume and does not add energy",Transfer.transfer(opened,shut) and absf(shut.volume()-opened.volume())<1e-15 and shut.energy()<=before+1e-15)
	var shallow := Model.new()
	shallow.build(area,grid,func(_p):return .015,gate)
	before = shut.energy()
	check("inertance change preserves height and caps energy",Transfer.transfer(shut,shallow) and shallow.energy()<=before+1e-15 and shallow.height_at(Vector2i(1,2))==shut.height_at(Vector2i(1,2)))
	check("substep clock retained",shallow.steps==shut.steps and shallow.debt==shut.debt)
	var dry := Model.new()
	dry.build(area,grid,func(p: Vector2):return .04 if p.x<.20 else 0.0)
	check("drying is rejected rather than redistributing unknown volume",not Transfer.transfer(shallow,dry) and dry.energy()==0.0)
	print("RIPPLE_COMPARTMENT_TRANSFER_CHECKS=",checks," FAILURES=",failures," transmitted=",transmitted)
	quit(0 if checks==9 and failures==0 else 1)
