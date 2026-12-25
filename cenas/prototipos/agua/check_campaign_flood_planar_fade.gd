extends SceneTree
const PLANAR:=preload("res://cenas/prototipos/agua/campaign_flood_planar.gd")
const OPTICS:=preload("res://cenas/prototipos/agua/campaign_flood_surface_v44.gdshader")
var checks:=0
var failures:=0
func _initialize() -> void: call_deferred("run")
func check(ok: bool,label: String) -> void:
	checks+=1
	if not ok: failures+=1
	print("PASS " if ok else "FAIL ",label)
func run() -> void:
	var cam:=Camera3D.new()
	root.add_child(cam)
	cam.current=true
	var mat:=ShaderMaterial.new()
	mat.shader=OPTICS
	var mirrors: Array[Node3D]=[]
	for slot in range(2):
		var p:=PLANAR.new()
		p.slot=slot
		root.add_child(p)
		p.setup(mat,float(slot)*0.4)
		mirrors.append(p)
		var previous:=0.0
		var max_jump:=0.0
		var monotonic:=true
		for i in range(61):
			var clearance:=float(i)*0.005
			cam.position=Vector3(3.0,p.plane_y+clearance,4.0)
			cam.look_at(Vector3(0,p.plane_y,0))
			p.update_view(cam,true)
			var strength: float=mat.get_shader_parameter(p.parameter("strength"))
			monotonic=monotonic and strength>=previous-0.00001 and strength>=0.0 and strength<=1.0
			max_jump=maxf(max_jump,absf(strength-previous))
			previous=strength
		check(monotonic,"monotonic fade slot="+str(slot))
		check(max_jump<0.035,"5 mm camera increments max strength jump="+str(max_jump))
		check(is_equal_approx(previous,1.0),"full reflection above fade range slot="+str(slot))
		cam.position.y=p.plane_y+0.02
		p.update_view(cam,true)
		check(not p.enabled and is_zero_approx(float(mat.get_shader_parameter(p.parameter("strength")))),"near-plane cutoff slot="+str(slot))
		cam.position.y=p.plane_y+1.0
		p.update_view(cam,false)
		check(not p.enabled and is_zero_approx(float(mat.get_shader_parameter(p.parameter("strength")))),"inactive pass has zero weight slot="+str(slot))
		p.update_view(cam,true)
		check(p.enabled,"pass resumes slot="+str(slot))
	for p in mirrors: p.free()
	print("FADE RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
