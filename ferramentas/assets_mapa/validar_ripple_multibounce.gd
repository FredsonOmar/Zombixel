extends SceneTree
const Bounce = preload("res://assets/3d/mapas/colecao_vila_ripple_multibounce.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	var walls := [{"a":Vector2(0,-.3),"b":Vector2(0,.3),"material":"concrete"},{"a":Vector2(.16,-.3),"b":Vector2(.16,.3),"material":"concrete"}]
	var center := Vector2(.06,0)
	var point := Vector2(.08,0)
	var wet := func(p: Vector2):return p.x>=-.00001 and p.x<=.16001
	var result := Bounce.trace(center,point,.4,walls,wet)
	var doubles := 0
	var length_ok := true
	var total := 0.0
	for path in result.paths:
		total += float(path.gain)
		if path.walls.size()==2:
			doubles += 1
			length_ok = length_ok and path.points.size()==4 and (absf(path.length-.30)<.0001 or absf(path.length-.34)<.0001)
	# A shared amplitude budget may leave only the earliest paths visible.
	check("finite corridor produces specular paths",result.paths.size()>=2)
	check("double bounce geometry and lengths",doubles>0 and length_ok)
	check("combined gain bounded",total<=.850001)
	check("terrain query budget bounded",result.queries<=Bounce.MAX_QUERIES)
	var early := Bounce.trace(center,point,.05,walls,wet)
	check("no bounce before first contact",early.paths.is_empty())
	var dry := Bounce.trace(center,point,.4,walls,func(p: Vector2):return wet.call(p) and not (p.x>.025 and p.x<.045))
	var blocked := true
	for path in dry.paths:
		blocked = blocked and not (0 in path.walls)
	check("dry interval removes paths crossing it",blocked)
	var absorbing := walls.duplicate(true)
	absorbing[0].material = "earth"
	var absorbed := Bounce.trace(center,point,.4,absorbing,wet)
	var no_earth := true
	for path in absorbed.paths:
		no_earth = no_earth and not (0 in path.walls)
	check("absorbing barrier never reflects",no_earth)
	var occluded := walls.duplicate(true)
	occluded.append({"a":Vector2(.03,-.3),"b":Vector2(.03,.3),"material":"earth"})
	var shadow := Bounce.trace(center,point,.4,occluded,wet)
	var no_left := true
	for path in shadow.paths:
		no_left = no_left and not (0 in path.walls)
	check("third finite wall occludes reflected legs",no_left)
	var reverse := walls.duplicate(true)
	for wall in reverse:
		var a: Vector2 = wall.a
		wall.a = wall.b
		wall.b = a
	var reversed := Bounce.trace(center,point,.4,reverse,wet)
	check("endpoint ordering preserves path count and gain",reversed.paths.size()==result.paths.size() and is_equal_approx(float(reversed.paths[0].gain),float(result.paths[0].gain)))
	check("invalid wet source rejects paths",Bounce.trace(center,point,.4,walls,Callable()).paths.is_empty())
	print("MULTIBOUNCE paths=",result.paths.size()," doubles=",doubles," gain=",total," queries=",result.queries)
	print("RIPPLE_MULTIBOUNCE_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==10 and failures==0 else 1)
