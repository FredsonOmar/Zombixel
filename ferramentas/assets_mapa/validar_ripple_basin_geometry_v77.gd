extends SceneTree
const Geometry = preload("res://assets/3d/mapas/colecao_vila_ripple_basin_geometry.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func rectangle(at: Vector2,angle: float,size: Vector2) -> Array:
	var corners := [Vector2.ZERO,Vector2(size.x,0),size,Vector2(0,size.y)]
	var result := []
	for i in range(4):
		result.append({"a":at+Vector2(corners[i]).rotated(angle),"b":at+Vector2(corners[(i+1)%4]).rotated(angle),"shape_id":i+1,"material":"concrete"})
	return result
func _initialize() -> void:
	var size := Vector2(.32,.24)
	var at := Vector2(15.25,-9.5)
	var angle := .63
	var faces := rectangle(at,angle,size)
	var center := at+(size*.5).rotated(angle)
	var g := Geometry.recognize(center,faces)
	check("rotated enclosure preserves physical area",not g.is_empty() and absf(g.size.x*g.size.y-.0768)<.00001)
	var rng := RandomNumberGenerator.new()
	rng.seed = 77031
	var stable := true
	var area_error := 0.0
	for i in range(500):
		var a := rng.randf_range(-PI,PI)
		var origin := Vector2(rng.randf_range(-100,100),rng.randf_range(-100,100))
		var dimensions := Vector2(rng.randf_range(.15,.55),rng.randf_range(.15,.55))
		var walls := rectangle(origin,a,dimensions)
		var p := origin+(dimensions*Vector2(.3,.4)).rotated(a)
		var q := origin+(dimensions*Vector2(.7,.6)).rotated(a)
		var one := Geometry.recognize(p,walls)
		walls.reverse()
		for wall in walls:
			var old: Vector2 = wall.a
			wall.a = wall.b
			wall.b = old
		var two := Geometry.recognize(q,walls)
		if one.is_empty() or two.is_empty():
			stable = false
			continue
		area_error = maxf(area_error,absf(one.size.x*one.size.y-dimensions.x*dimensions.y))
		stable = stable and one.id==two.id and Vector2(one.axis).distance_to(two.axis)<.0001 and Vector2(one.origin).distance_to(two.origin)<.0001
	check("500 translated rotated basins preserve identity and frame",stable and area_error<.00002)
	var open := faces.duplicate()
	open.pop_back()
	check("open enclosure rejected",Geometry.recognize(center,open).is_empty())
	var gap := faces.duplicate(true)
	gap[0].b = Vector2(gap[0].a).lerp(gap[0].b,.8)
	check("finite corner gap rejected",Geometry.recognize(center,gap).is_empty())
	var skew := faces.duplicate(true)
	skew[0].b += Vector2(0,.03)
	check("skewed wall rejected",Geometry.recognize(center,skew).is_empty())
	var blocked := faces.duplicate(true)
	blocked.append({"a":center+Vector2(-.06,-.04),"b":center+Vector2(.06,.04),"shape_id":5,"material":"wood"})
	check("interior diagonal obstacle rejected",Geometry.recognize(center,blocked).is_empty())
	var outside := faces.duplicate(true)
	outside.append({"a":at+Vector2(1,0),"b":at+Vector2(1,.3),"shape_id":5,"material":"wood"})
	check("unrelated exterior wall does not alter basin",Geometry.recognize(center,outside).get("id","")==g.get("id","invalid"))
	check("point outside walls cannot recognize basin",Geometry.recognize(at+Vector2(1,1),faces).is_empty())
	var repeated := faces.duplicate(true)
	repeated[0].shape_id = repeated[1].shape_id
	check("same collider cannot supply two enclosure faces",Geometry.recognize(center,repeated).is_empty())
	print("RIPPLE_BASIN_GEOMETRY_V77 random_cases=500 max_area_error=",area_error)
	print("RIPPLE_BASIN_GEOMETRY_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==9 and failures==0 else 1)
