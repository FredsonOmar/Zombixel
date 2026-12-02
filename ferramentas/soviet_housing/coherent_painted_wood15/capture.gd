extends SceneTree
## Same-camera14/15 review with all model geometry/materials present.
var subject: Node3D
var out := OS.get_environment("WOOD15_OUTPUT")
var images: Array = []
func _initialize() -> void: call_deferred("run")
func capture(label: String) -> void:
	for i in range(20): await process_frame
	RenderingServer.force_draw()
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	assert(image.save_png(out.path_join(label+".png"))==OK)
	images.append({"name":label,"size":[image.get_width(),image.get_height()],"camera_far":subject.get_node("Camera3D").far})
func window(prefix: String, yaw: float, label: String) -> void:
	var first := true
	var bounds := AABB()
	for mesh in subject.get_node("ModeloCorrigido").find_children("*","MeshInstance3D",true,false):
		if str(mesh.name).begins_with(prefix):
			var b: AABB = mesh.global_transform*mesh.get_aabb()
			bounds=b if first else bounds.merge(b)
			first=false
	assert(not first)
	subject.set("target",bounds.get_center())
	subject.set("orbit_distance",4.0)
	subject.set("yaw",yaw)
	subject.set("pitch",0.03)
	subject.get_node("Camera3D").size=2.2
	subject.call("update_camera")
	await capture(label)
func run() -> void:
	subject=(load("res://inspection.tscn") as PackedScene).instantiate()
	root.add_child(subject)
	await process_frame
	subject.set_process(false)
	subject.call("generate",10,0)
	await window("window_0_left_9_",0.24,"janela-frente")
	await window("rear_window_0_-9_",PI+0.24,"janela-tras")
	for pair in [[1,"sacada-lisa"],[2,"sacada-frisos"],[3,"sacada-envelhecida"]]:
		subject.call("generate",10,pair[0])
		subject.set("target",Vector3(-8,4.58,5.0))
		subject.set("orbit_distance",6.0)
		subject.set("yaw",0.26)
		subject.set("pitch",0.08)
		subject.get_node("Camera3D").size=3.0
		subject.call("update_camera")
		await capture(pair[1])
	subject.call("generate",10,0)
	subject.set("target",Vector3(-8,4.4,4.25))
	subject.set("orbit_distance",0.70)
	subject.set("yaw",0.28)
	subject.set("pitch",0.0)
	subject.get_node("Camera3D").size=2.55
	subject.call("update_camera")
	await capture("porta-preservada")
	subject.call("generate",12)
	subject.call("show_building")
	subject.set("yaw",0.20)
	subject.set("pitch",0.12)
	subject.get_node("Camera3D").size=24
	subject.call("update_camera")
	await capture("conjunto")
	var file := FileAccess.open(out.path_join("capture.json"),FileAccess.WRITE)
	file.store_string(JSON.stringify({"images":images,"all_geometry_present":true,"material_overrides":false,"lighting_unchanged":true,"appearance_approval":false},"  "))
	file.close()
	print("COHERENT15_CAPTURES_COMPLETE")
	quit(0)
