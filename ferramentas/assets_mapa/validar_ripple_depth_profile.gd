extends SceneTree
const Profile = preload("res://assets/3d/mapas/colecao_vila_ripple_depth_profile.gd")
var checks := 0
var failures := 0

func check(label: String, ok: bool) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("PASS " if ok else "FAIL ",label)

func _initialize() -> void:
	var caps := PackedFloat32Array()
	caps.resize(16)
	caps.fill(.45)
	var profile := Profile.new()
	check("uniform depth profile builds",profile.build(Vector2.ZERO,caps,.08,func(_p):return .04))
	var uniform := profile.sector_at(0,.2)
	check("uniform water reproduces shallow speed",absf(uniform.x-(.08+sqrt(9.81*.04)*.2))<.0001)
	check("uniform water stays circular",uniform.is_equal_approx(profile.sector_at(8,.2)))
	check("sample budget bounded",profile.samples==288 and profile.samples<=Profile.MAX_SAMPLES)
	profile.build(Vector2.ZERO,caps,.08,func(p: Vector2):return .015 if p.x>0 else .08)
	var shallow := profile.sector_at(0,.2)
	var deep := profile.sector_at(8,.2)
	check("different depths deform wave front",deep.x>shallow.x+.07)
	check("shallow water dissipates more energy",shallow.y<deep.y)
	profile.build(Vector2.ZERO,caps,.08,func(p: Vector2):return .04 if p.length()<.15 else 0.0)
	check("dry gap stops propagation",profile.sector_at(0,.4).x<=.15001)
	check("crest damps after reaching dry boundary",profile.sector_at(0,.6).y<profile.sector_at(0,.4).y)
	profile.build(Vector2.ZERO,caps,.08,func(p: Vector2):return .02 if p.y>0 else .08)
	check("angular seam continuous",profile.at_angle(-.00001,.2).distance_to(profile.at_angle(TAU-.00001,.2))<.00001)
	check("radius never exceeds bound",profile.at_angle(1.0,100.0).x<=.45001)
	profile.build(Vector2.ZERO,caps,.08,func(_p):return NAN)
	check("invalid depth produces no crest",profile.sector_at(0,.2)==Vector2.ZERO)
	check("invalid profile rejects input",not profile.build(Vector2.ZERO,PackedFloat32Array(),.08,func(_p):return .04) and profile.sector_at(0,.2)==Vector2.ZERO)
	print("RIPPLE_DEPTH_PROFILE_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==12 and failures==0 else 1)
