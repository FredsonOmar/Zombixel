extends SceneTree
## Presentation-only views of the actual corrected window, no geometry hidden.
var subject: Node3D
var out := OS.get_environment("INNER17_PRESENTATION")
var images: Array[String]=[]
func _initialize() -> void:call_deferred("run")
func capture(name: String) -> void:
	for i in range(20):await process_frame
	RenderingServer.force_draw();await RenderingServer.frame_post_draw
	var path := out.path_join(name+".png")
	assert(root.get_texture().get_image().save_png(path)==OK);images.append(path)
func view(target: Vector3, distance: float, yaw: float, pitch: float, size: float) -> void:
	subject.set("target",target);subject.set("orbit_distance",distance);subject.set("yaw",yaw);subject.set("pitch",pitch);subject.get_node("Camera3D").size=size;subject.call("update_camera")
func run() -> void:
	subject=(load("res://inspection.tscn") as PackedScene).instantiate();root.add_child(subject);await process_frame
	subject.set_process(false);subject.call("generate",10,5)
	for child in subject.get_children():
		if child is CanvasLayer:child.visible=false
	view(Vector3(-8,4.58,5.0),6.0,.28,.08,3.4)
	subject.call("set_window_progress",0.0);await capture("fechada-fora")
	subject.call("set_window_progress",1.0);await capture("aberta-fora")
	view(Vector3(-8,4.95,5.28),.70,PI+.45,.06,2.5);await capture("aberta-dentro")
	view(Vector3(-8.794,4.18,5.29),1.2,.90,.20,.65);await capture("detalhe-trilho")
	var f := FileAccess.open(out.path_join("presentation.json"),FileAccess.WRITE)
	f.store_string(JSON.stringify({"images":images,"geometry_hidden":0,"UI_hidden":true,"material_overrides":false,"input_test_separate":true,"human_approval":false},"  "));f.close()
	print("INNER17_PRESENTATION_COMPLETE");quit(0)
