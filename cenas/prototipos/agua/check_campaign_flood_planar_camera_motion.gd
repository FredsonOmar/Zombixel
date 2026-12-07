extends SceneTree
const PLANAR := preload("res://cenas/prototipos/agua/campaign_flood_planar.gd")
const OPTICS := preload("res://cenas/prototipos/agua/campaign_flood_surface_v44.gdshader")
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
	var material:=ShaderMaterial.new()
	material.shader=OPTICS
	var planar:=PLANAR.new()
	root.add_child(planar)
	var level:=0.16
	planar.setup(material,level)
	var viewport_id: int=planar.view.get_instance_id()
	var probes: Array[Vector3]=[Vector3(-1,level,-1),Vector3(0,level,0),Vector3(1,level,1),Vector3(-1,level,1)]
	for projection in [Camera3D.PROJECTION_ORTHOGONAL,Camera3D.PROJECTION_PERSPECTIVE]:
		cam.projection=projection
		cam.size=8.0
		cam.fov=55.0
		var max_error:=0.0
		var max_height_error:=0.0
		for i in range(60):
			var t:=float(i)/59.0
			var target:=Vector3(t*2.0,level,sin(t*TAU)*0.7)
			cam.position=target+Vector3(5.0+sin(t*TAU),8.0,6.0)
			cam.look_at(target,Vector3.UP)
			cam.h_offset=sin(t*TAU)*0.15
			cam.v_offset=cos(t*TAU)*0.1
			planar.update_view(cam,true)
			var main_size:=cam.get_viewport().get_visible_rect().size
			var mirror_size:=Vector2(planar.view.size)
			max_height_error=maxf(max_height_error,absf(planar.mirror.global_position.y+cam.global_position.y-2.0*level))
			for p in probes:
				var a:=cam.unproject_position(p)/main_size
				var b: Vector2=planar.mirror.unproject_position(p)/mirror_size
				max_error=maxf(max_error,Vector2(1.0-a.x,a.y).distance_to(b))
		check(max_height_error<0.0001,"reflected camera height projection="+str(projection)+" error="+str(max_height_error))
		check(max_error<0.002,"plane alignment projection="+str(projection)+" max normalized error="+str(max_error))
		check(planar.view.get_instance_id()==viewport_id,"viewport stable projection="+str(projection))
	cam.position.y=level+0.17
	planar.update_view(cam,true)
	var strength: float=material.get_shader_parameter("planar_strength")
	check(planar.enabled and absf(strength-0.5)<0.001,"smooth transition near water plane")
	cam.position.y=level+0.02
	planar.update_view(cam,true)
	check(not planar.enabled and material.get_shader_parameter("planar_strength")==0.0,"near-plane guard disables unstable reflection")
	cam.position.y=-1.0
	planar.update_view(cam,true)
	check(not planar.enabled and planar.view.render_target_update_mode==SubViewport.UPDATE_DISABLED,"camera below water disables pass")
	cam.position.y=8.0
	planar.update_view(cam,true)
	check(planar.enabled,"camera above water resumes pass")
	check(material.get_shader_parameter("planar_strength")==1.0,"full reflection strength restored")
	planar.free()
	check(not material.get_shader_parameter("planar_enabled"),"cleanup disables shader")
	print("CAMERA MOTION RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
