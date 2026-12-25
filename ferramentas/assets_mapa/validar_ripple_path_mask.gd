extends SceneTree
const Mask = preload("res://assets/3d/mapas/colecao_vila_ripple_path_mask.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	var center := Vector2(.1,0)
	var wall := {"a":Vector2(0,-.4),"b":Vector2(0,.4)}
	var mask := Mask.new()
	var wet := func(p: Vector2): return p.x>=0.0
	check("valid wet reflection mask builds",mask.build(center,wall,wet))
	check("open reflected path certified",Mask.factor(Vector2(.25,0),mask.limits)>.99)
	check("wrong side never certified",Mask.factor(Vector2(-.15,0),mask.limits)==0.0)
	check("sampling work bounded",mask.samples<=Mask.MAX_SAMPLES)
	mask.build(center,wall,func(p: Vector2):return p.x>=0.0 and not (p.x>.04 and p.x<.07))
	check("dry incident leg suppresses reflection",Mask.factor(Vector2(.25,0),mask.limits)==0.0)
	mask.build(center,wall,func(p: Vector2):return p.x>=0.0 and not (p.x>.14 and p.x<.19))
	check("dry outgoing gap blocks farther wet destination",Mask.factor(Vector2(.35,0),mask.limits)==0.0)
	check("near wet outgoing path remains visible",Mask.factor(Vector2(.19,0),mask.limits)>.99)
	mask.build(center,wall,func(p: Vector2):return p.x>=0.0 and p.x<.2)
	check("unloaded region represented by wet adapter blocks path",Mask.factor(Vector2(.35,0),mask.limits)==0.0)
	check("periodic conservative lookup",is_equal_approx(Mask.limit_at(Vector2.from_angle(-.01),mask.limits),Mask.limit_at(Vector2.from_angle(TAU-.01),mask.limits)))
	check("invalid adapter clears previous mask",not mask.build(center,wall,Callable()) and Mask.factor(Vector2(.25,0),mask.limits)==0.0)
	print("RIPPLE_PATH_MASK_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==10 and failures==0 else 1)
