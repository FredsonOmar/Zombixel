extends SceneTree
var subject: Node3D
var out := OS.get_environment("PANELS18_OUTPUT")
var images: Array[String]=[]
func _initialize() -> void:call_deferred("run")
func shot(label: String,target: Vector3,yaw: float,pitch: float,size: float) -> void:
	subject.set("target",target);subject.set("orbit_distance",6.0);subject.set("yaw",yaw);subject.set("pitch",pitch);subject.get_node("Camera3D").size=size;subject.call("update_camera")
	for i in range(20):await process_frame
	RenderingServer.force_draw();await RenderingServer.frame_post_draw
	var path := out.path_join(label+".png");assert(root.get_texture().get_image().save_png(path)==OK);images.append(path)
func run() -> void:
	subject=(load("res://inspection.tscn") as PackedScene).instantiate();root.add_child(subject);await process_frame
	subject.set_process(false);subject.call("generate",10,5)
	for child in subject.get_children():
		if child is CanvasLayer:child.visible=false
	await shot("sacada-fechada",Vector3(-8,4.58,5),.28,.08,3.4)
	await shot("fechamento-madeira",Vector3(-8,3.83,5.25),.38,.12,1.15)
	await shot("quina-esquerda",Vector3(-9.08,4.03,5.29),-.60,.07,.52)
	subject.call("set_window_progress",1.0)
	await shot("sacada-aberta",Vector3(-8,4.58,5),.28,.08,3.4)
	var f := FileAccess.open(out.path_join("capture.json"),FileAccess.WRITE);f.store_string(JSON.stringify({"images":images,"geometry_hidden":0,"UI_hidden":true,"lighting_unchanged":true,"human_approval":false},"  "));f.close()
	print("PANELS18_CAPTURE_COMPLETE");quit(0)
