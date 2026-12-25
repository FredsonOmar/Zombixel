extends SceneTree
const Mask = preload("res://assets/3d/mapas/colecao_vila_ripple_diffraction_mask.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	var center := Vector2(-.1,0)
	var wall := {"a":Vector2(0,-.08),"b":Vector2(0,.08)}
	var target := Vector2(.12,0)
	var mask := Mask.new()
	check("endpoint cache builds",mask.build(center,wall,func(_p):return true))
	check("both tips illuminate shadow",Mask.factor(target-Vector2(wall.a),0,mask.limits)>.99 and Mask.factor(target-Vector2(wall.b),1,mask.limits)>.99)
	check("sample budget bounded",mask.samples<=Mask.MAX_SAMPLES)
	mask.build(center,wall,func(p: Vector2):return not (p.x<-.02 and p.x>-.07 and p.y<-.035))
	check("dry incident leg suppresses only one tip",Mask.factor(target-Vector2(wall.a),0,mask.limits)==0.0 and Mask.factor(target-Vector2(wall.b),1,mask.limits)>.99)
	mask.build(center,wall,func(p: Vector2):return not (p.x>.035 and p.x<.085))
	check("dry outgoing gap blocks both delayed paths",Mask.factor(target-Vector2(wall.a),0,mask.limits)==0.0 and Mask.factor(target-Vector2(wall.b),1,mask.limits)==0.0)
	mask.build(center,wall,func(_p):return true)
	check("far path beyond total travel budget blocked",Mask.factor(Vector2(.4,0),0,mask.limits)==0.0)
	check("invalid adapter clears cache",not mask.build(center,wall,Callable()) and Mask.factor(Vector2(.1,0),0,mask.limits)==0.0)
	print("RIPPLE_DIFFRACTION_MASK_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==7 and failures==0 else 1)
