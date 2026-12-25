extends SceneTree
const Walls = preload("res://assets/3d/mapas/colecao_vila_ripple_wall_geometry.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	call_deferred("_run")
func box(world: Node3D,at: Vector3,material: String) -> CollisionShape3D:
	var body := StaticBody3D.new()
	world.add_child(body)
	body.position = at
	if not material.is_empty():
		body.set_meta("water_barrier_material",material)
	var collider := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(.04,.40,.50)
	collider.shape = shape
	body.add_child(collider)
	return collider
func _run() -> void:
	var world := Node3D.new()
	root.add_child(world)
	var a := box(world,Vector3(-.10,.1,0),"concrete")
	var b := box(world,Vector3(.12,.1,0),"wood")
	var ordinary := box(world,Vector3(.03,.1,0),"")
	var p := Vector3.ZERO
	var walls := Walls.nearby([ordinary,a,b],p,.04)
	check("only explicit hydraulic static colliders accepted",walls.size()==2)
	check("world-space facing surfaces account for collider thickness",absf(walls[0].a.x+.08)<.0001 and absf(walls[1].a.x-.10)<.0001)
	check("material travels with physical geometry",walls[0].material=="concrete" and walls[1].material=="wood")
	check("water above or below collider cannot reflect",Walls.face(a,p,.4).is_empty() and Walls.face(a,p,-.2).is_empty())
	check("inside solid box rejected",Walls.face(a,Vector3(-.1,0,0),.04).is_empty())
	check("distant collider rejected",Walls.face(a,Vector3(1,0,0),.04).is_empty())
	a.disabled = true
	check("disabled collision ignored",Walls.face(a,p,.04).is_empty())
	a.disabled = false
	a.get_parent().rotation.y = PI*.5
	var rotated := Walls.face(a,Vector3(-.10,0,.20),.04)
	check("rotated world geometry follows actual box face",not rotated.is_empty() and absf(rotated.a.y-rotated.b.y)<.0001)
	a.get_parent().rotation.x = .25
	check("sloped obstacle rejected by vertical-wall model",Walls.face(a,p,.04).is_empty())
	var list := []
	for i in range(Walls.MAX_SHAPES):
		list.append(ordinary)
	list.append(b)
	check("candidate scan budget bounded",Walls.nearby(list,p,.04).is_empty())
	world.free()
	print("RIPPLE_WALL_GEOMETRY_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==10 and failures==0 else 1)
