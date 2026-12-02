extends SceneTree
## Both the embedded clip and inspector must keep the sliding pair inside.
var checks := 0
func _initialize() -> void:call_deferred("run")
func check(ok: bool, label: String) -> void:
	if not ok:
		push_error("INNER17_FAIL "+label);quit(1);assert(false,label)
	checks+=1
func bounds(node: Node3D) -> AABB:
	var first := true
	var result := AABB()
	for mesh in node.find_children("*","MeshInstance3D",true,false):
		var box: AABB=mesh.global_transform*mesh.get_aabb()
		result=box if first else result.merge(box);first=false
	check(not first,"leaf geometry present")
	return result
func is_inside(pivot: Node3D, fixed_parent: Node3D) -> void:
	var moving := bounds(pivot)
	for name in ["Win16FixedLeft","Win16FixedRight"]:
		var fixed := fixed_parent.find_child(name,true,false) as Node3D
		check(fixed!=null,"fixed leaf present")
		check(moving.end.z<bounds(fixed).position.z,"entire sliding frame and glass lie inside fixed leaves")
func run() -> void:
	var model := (load("res://glazed_slide4.glb") as PackedScene).instantiate()
	root.add_child(model);await process_frame
	check(model.get_script()==null,"raw GLB, no inspector controller")
	var player := model.find_child("AnimationPlayer",true,false) as AnimationPlayer
	check(player!=null,"native animation imported")
	var clip := ""
	for name in player.get_animation_list():
		if str(name).ends_with("BalconySlideOpen"):clip=name
	check(not clip.is_empty(),"slide clip found")
	player.play(clip)
	for time in [0.0,.25,.5,.75,1.0]:
		player.seek(time,true);player.advance(0)
		for pair in [["Win16SlideLeft",-.520],["Win16SlideRight",.520]]:
			var pivot := model.find_child(pair[0],true,false) as Node3D
			check(absf(pivot.position.z+.120)<0.00001,"embedded clip preserves inner depth")
			check(absf(pivot.position.x-float(pair[1])*time)<0.00001,"same lateral course")
			is_inside(pivot,model)
	player.stop();model.queue_free();await process_frame
	var subject := (load("res://inspection.tscn") as PackedScene).instantiate()
	root.add_child(subject);await process_frame
	subject.call("generate",10,5)
	for progress in [0.0,.25,.5,.75,1.0]:
		subject.call("set_window_progress",progress)
		for record in subject.get("window_records"):
			var pivot := record["node"] as Node3D
			check(absf(pivot.position.z+.120)<0.00001,"inspector preserves inner depth")
			is_inside(pivot,pivot.get_parent() as Node3D)
	subject.call("generate",10,5)
	for record in subject.get("window_records"):
		var pivot := record["node"] as Node3D
		check(absf(pivot.position.z+.120)<0.00001,"rebind does not reset depth")
		is_inside(pivot,pivot.get_parent() as Node3D)
	var f := FileAccess.open(OS.get_environment("INNER17_REPORT"),FileAccess.WRITE)
	f.store_string(JSON.stringify({"passed":true,"checks":checks,"embedded_clip_depth_checked":true,"runtime_depth_checked":true,"rebind_depth_checked":true,"human_approval":false},"  "));f.close()
	print("INNER17_NATIVE_DEPTH_GREEN ",checks);quit(0)
