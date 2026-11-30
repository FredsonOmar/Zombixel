extends SceneTree
func _initialize() -> void:call_deferred("run")
func run() -> void:
	var subject := (load("res://inspection.tscn") as PackedScene).instantiate();root.add_child(subject);await process_frame
	subject.set_process(false);subject.call("generate",10,5);subject.call("set_window_progress",1.0)
	for child in subject.get_children():
		if child is CanvasLayer:child.visible=false
	subject.set("target",Vector3(-8,4.95,5.28));subject.set("orbit_distance",.70);subject.set("yaw",PI);subject.set("pitch",0.0);subject.get_node("Camera3D").size=2.45;subject.call("update_camera")
	for i in range(20):await process_frame
	RenderingServer.force_draw();await RenderingServer.frame_post_draw
	assert(root.get_texture().get_image().save_png(OS.get_environment("INNER17_CLEAR_INSIDE"))==OK)
	print("INNER17_CLEAR_INSIDE_COMPLETE");quit(0)
