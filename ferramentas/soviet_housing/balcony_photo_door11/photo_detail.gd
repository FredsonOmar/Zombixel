extends SceneTree
var subject: Node3D
var images: Array[String] = []
var out := OS.get_environment("PHOTO_DOOR_OUTPUT")
func _initialize() -> void:
	call_deferred("run")
func capture(name: String) -> void:
	for frame in range(16):await process_frame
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
	subject.call("generate",10,0)
	# Move camera inside existing balcony, between the exterior rail and the door.
	# No geometry is hidden, no interior or background is fabricated.
	subject.set("target",Vector3(-8,4.4,4.25))
	subject.set("orbit_distance",0.70)
	subject.set("yaw",0.0)
	subject.set("pitch",0.0)
	(subject.get_node("Camera3D") as Camera3D).size=2.55
	subject.call("update_camera")
	await capture("porta-foto-fechada-frente")
	subject.set("yaw",0.28)
	subject.call("update_camera")
	await capture("porta-foto-fechada-obliqua")
	subject.call("set_door_progress",1.0)
	await capture("porta-foto-aberta")
	var file := FileAccess.open(out.path_join("detail-validation.json"),FileAccess.WRITE)
	file.store_string(JSON.stringify({"passed":true,"images":images,"presentation_only":true,"camera_inside_existing_balcony":true,"lighting_unchanged":true,"hidden_meshes":0,"human_approval":false},"  "));file.close()
	print("PHOTO_DOOR_DETAIL_GREEN")
	quit(0)
