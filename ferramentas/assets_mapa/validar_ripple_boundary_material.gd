extends SceneTree
const Boundary = preload("res://assets/3d/mapas/colecao_vila_ripple_boundary_material.gd")
var checks := 0
var failures := 0

func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)

func _initialize() -> void:
	var a := Vector2(0,-.2)
	var b := Vector2(0,.2)
	var center := Vector2(.1,0)
	var target := Vector2(.12,.05)
	var wet := func(p: Vector2):return p.x>=-.00001
	var concrete := Boundary.prepare(center,a,b,"concrete")
	var stone := Boundary.prepare(center,a,b,"stone")
	var wood := Boundary.prepare(center,a,b,"wood")
	var c := Boundary.sample(target,concrete,.3,wet)
	var s := Boundary.sample(target,stone,.3,wet)
	var w := Boundary.sample(target,wood,.3,wet)
	check("rigid materials produce different coherent reflection",c.y>s.y and s.y>w.y and w.y>0.0 and is_equal_approx(c.x,w.x))
	check("soft shores and unknown materials absorb",Boundary.prepare(center,a,b,"earth").is_empty() and Boundary.prepare(center,a,b,"vegetation").is_empty() and Boundary.prepare(center,a,b,"unknown").is_empty())
	var normal := Boundary.response("wood",1.0)
	var oblique := Boundary.response("wood",.2)
	check("oblique rough surface scatters more coherent energy",oblique.x<normal.x and oblique.y>normal.y)
	var conservation := true
	for material in Boundary.MATERIALS:
		for i in range(101):
			var r := Boundary.response(material,float(i)/100.0)
			conservation = conservation and r.x>=0.0 and r.x<=Boundary.MAX_GAIN and r.y>=0.0 and r.y<=1.0 and absf(r.x*r.x+r.y-1.0)<.000001
	check("505 material incidence cases conserve normalized energy budget",conservation)
	check("nonfinite incidence absorbs",Boundary.response("concrete",NAN)==Vector2(0,1))
	check("incident wave has not yet reached wall",Boundary.sample(target,concrete,.05,wet)==Vector2.ZERO)
	check("finite wall still rejects missed reflection",Boundary.sample(Vector2(.1,.1),Boundary.prepare(center,Vector2(0,-.01),Vector2(0,.01),"concrete"),.3,wet)==Vector2.ZERO)
	check("dry target rejects reflected field",Boundary.sample(target,concrete,.3,func(p: Vector2):return p.distance_to(target)>.01)==Vector2.ZERO)
	check("dry incident path prevents reflection",Boundary.sample(Vector2(.12,0),concrete,.3,func(p: Vector2):return not (p.x>.035 and p.x<.065))==Vector2.ZERO)
	check("dry outgoing path prevents reflection",Boundary.sample(Vector2(.2,.12),concrete,.4,func(p: Vector2):return not (p.x>.12 and p.x<.17))==Vector2.ZERO)
	check("missing wet adapter cannot certify path",Boundary.sample(target,concrete,.3,Callable())==Vector2.ZERO)
	var calls := [0]
	var counted := func(p: Vector2):
		calls[0] += 1
		return wet.call(p)
	var result := Boundary.sample(target,concrete,.3,counted)
	check("wet path sampling cost bounded",result.is_equal_approx(c) and calls[0]>2 and calls[0]<=Boundary.MAX_PATH_SAMPLES)
	var reverse := Boundary.prepare(center,b,a,"concrete")
	check("endpoint order does not affect material response",Boundary.sample(target,reverse,.3,wet).is_equal_approx(c))
	print("RIPPLE_BOUNDARY_V67 concrete=",c.y," stone=",s.y," wood=",w.y," wet_samples=",calls[0])
	print("RIPPLE_BOUNDARY_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==13 and failures==0 else 1)
