extends SceneTree
const Reflection = preload("res://assets/3d/mapas/colecao_vila_ripple_reflection.gd")
var checks := 0
var failures := 0

func check(label: String,ok: bool) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("PASS " if ok else "FAIL ",label)

func _initialize() -> void:
	var a := Vector2(0,-.2)
	var b := Vector2(0,.2)
	var origin := Vector2(.1,0)
	var wall := Reflection.prepare(origin,a,b,.7)
	check("rigid wall mirrors source",not wall.is_empty() and wall.image.is_equal_approx(Vector2(-.1,0)))
	var point := Vector2(.12,.05)
	var reflected := Reflection.sample(point,wall,.3)
	check("reflected path uses image distance",absf(reflected.x-point.distance_to(Vector2(-.1,0)))<.00001 and reflected.y>0.0)
	check("no reflection before incident front reaches wall",Reflection.sample(point,wall,.05)==Vector2.ZERO)
	check("dry side is rejected",Reflection.sample(Vector2(-.02,0),wall,.3)==Vector2.ZERO)
	var short_wall := Reflection.prepare(origin,Vector2(0,-.01),Vector2(0,.01),.7)
	check("finite segment rejects missed specular hit",Reflection.sample(Vector2(.1,.1),short_wall,.3)==Vector2.ZERO)
	var reversed := Reflection.prepare(origin,b,a,.7)
	check("wall endpoint ordering does not change reflection",Reflection.sample(point,reversed,.3).is_equal_approx(reflected))
	check("absorbing shore produces no reflection",Reflection.prepare(origin,a,b,0.0).is_empty())
	check("degenerate or invalid wall rejected",Reflection.prepare(origin,a,a,.7).is_empty() and Reflection.prepare(origin,Vector2.INF,b,.7).is_empty())
	var strong := Reflection.prepare(origin,a,b,999.0)
	check("reflection coefficient is bounded",is_equal_approx(strong.reflectivity,.85) and Reflection.sample(point,strong,.3).y<.85)
	var near := Reflection.sample(Vector2(.05,0),wall,.3)
	var far := Reflection.sample(Vector2(.25,0),wall,.4)
	check("path attenuation increases with distance",near.y>far.y and far.y>0.0)
	check("distant wall outside footprint rejected",Reflection.prepare(Vector2(1,0),a,b,.7).is_empty())
	print("RIPPLE_REFLECTION_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==11 and failures==0 else 1)
