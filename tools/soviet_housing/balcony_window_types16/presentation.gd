extends SceneTree
## Clean inspection poses only: hide UI, never any geometry or material.
var subject: Node3D
var out := OS.get_environment("WINDOW16_PRESENTATION")
var images: Array[String]=[]
func _initialize() -> void:call_deferred("run")
func capture(name: String) -> void:
	for i in range(20):await process_frame
	RenderingServer.force_draw()
	await RenderingServer.frame_post_draw
	var path := out.path_join(name+".png")
	assert(root.get_texture().get_image().save_png(path)==OK)
	images.append(path)
func run() -> void:
	subject=(load("res://inspection.tscn") as PackedScene).instantiate()
	root.add_child(subject)
	await process_frame
	subject.set_process(false)
	for child in subject.get_children():
		if child is CanvasLayer:child.visible=false
	for variant in [5,6]:
		subject.call("generate",10,variant)
		subject.set("target",Vector3(-8,4.58,5.0))
		subject.set("orbit_distance",6.0)
		subject.set("yaw",0.28)
		subject.set("pitch",0.08)
		subject.get_node("Camera3D").size=3.4
		subject.call("update_camera")
		subject.call("set_window_progress",0.0)
		await capture("%d-fechada" % variant)
		subject.call("set_window_progress",1.0)
		await capture("%d-aberta" % variant)
	var f := FileAccess.open(out.path_join("presentation.json"),FileAccess.WRITE)
	f.store_string(JSON.stringify({"images":images,"UI_hidden_for_presentation":true,"geometry_hidden":0,"material_overrides":false,"human_approval":false,"poses_only_input_test_separate":true},"  "));f.close()
	print("WINDOW16_PRESENTATION_COMPLETE")
	quit(0)
