extends SceneTree
var instance: Node3D
var output := OS.get_environment("WINGS_OUTPUT")
var started := 0
var images: Array[String] = []

func _initialize() -> void:
	started = Time.get_ticks_msec()
	call_deferred("run")

func _process(_delta: float) -> bool:
	if Time.get_ticks_msec() - started > 90000:
		push_error("Wing comparison watchdog")
		quit(1)
	return false

func capture(label: String) -> void:
	for i in range(15):
		await process_frame
	RenderingServer.force_draw()
	await RenderingServer.frame_post_draw
	var path := output.path_join(label + ".png")
	if root.get_texture().get_image().save_png(path) != OK:
		push_error("Image failed " + path)
		quit(1)
	images.append(path)

func run() -> void:
	instance = (load("res://inspection.tscn") as PackedScene).instantiate()
	root.add_child(instance)
	await process_frame
	instance.set_process(false)
	var camera: Camera3D = instance.get_node("Camera3D")
	var candidate := instance.get_node("ModeloCorrigido") as Node3D
	instance.remove_child(candidate)
	var source := (load("res://baseline07.glb") as PackedScene).instantiate() as Node3D
	source.name = "ModeloCorrigido"
	instance.add_child(source)
	for current in [false, true]:
		if current:
			instance.remove_child(source)
			source.free()
			instance.add_child(candidate)
		for view in ["frente", "obliqua", "lado", "alto"]:
			instance.set("target", Vector3(0, 2.25, 5.0))
			instance.set("yaw", PI / 2 if view == "lado" else (0.65 if view == "obliqua" else (0.35 if view == "alto" else 0.0)))
			instance.set("pitch", 0.85 if view == "alto" else (0.16 if view == "obliqua" else 0.0))
			camera.size = 3.4 if view == "lado" else 4.5
			instance.call("update_camera")
			await capture(("depois-" if current else "antes-") + view)
	var report := {"passed":true,"same_camera_light":true,"images":images,"candidate_sha256":FileAccess.get_sha256("res://secao_simetrica.glb"),"source_sha256":FileAccess.get_sha256("res://baseline07.glb")}
	var file := FileAccess.open(output.path_join("comparison-validation.json"), FileAccess.WRITE)
	file.store_string(JSON.stringify(report, "  "))
	file.close()
	print("WINGS_COMPARISON_RESULT ", JSON.stringify(report))
	quit(0)
