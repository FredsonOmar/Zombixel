extends SceneTree
## Fresh native Godot captures; all images come from real 3D geometry.
const CaptureTransformSync = preload("res://ferramentas/capture_transform_sync.gd")
var scene
var folder: String = "res://output/validation/residential-quality/current"
var current_minute: float = 870.0
var views: Array[Dictionary] = []
func _initialize() -> void:
	for argument: String in OS.get_cmdline_user_args():
		if argument.begins_with("--label="):
			folder = "res://output/validation/residential-quality/" + argument.trim_prefix("--label=")
	call_deferred("_run")
func settle(seconds: float = 1.5) -> void:
	var start: int = Time.get_ticks_msec()
	while Time.get_ticks_msec() - start < seconds * 1000.0:
		await process_frame
		RenderingServer.force_draw()
func capture(label: String) -> void:
	await settle()
	if not CaptureTransformSync.flush_attached_subtree(scene):
		quit(1)
		return
	RenderingServer.force_draw()
	var image: Image = root.get_texture().get_image()
	var error: Error = image.save_png(folder.path_join(label + ".png"))
	if error != OK:
		push_error("RESIDENTIAL CAPTURE FAILED " + label + " " + error_string(error))
		quit(1)
		return
	views.append({"file": label + ".png", "minute": current_minute, "width": image.get_width(), "height": image.get_height(),
		"camera": str(scene.camera.global_transform), "size": scene.camera.size,
		"renderer": RenderingServer.get_current_rendering_method(), "sdfgi": scene.lighting.environment.sdfgi_enabled})
func _run() -> void:
	create_timer(180).timeout.connect(func(): push_error("RESIDENTIAL CAPTURE TIMEOUT"); quit(1))
	root.set_flag(Window.FLAG_NO_FOCUS, true)
	root.mouse_passthrough = true
	root.size = Vector2i(1920, 1080)
	DirAccess.make_dir_recursive_absolute(folder)
	scene = load("res://cenas/prototipos/residential_quality.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	scene.set_process_unhandled_input(false)
	scene.controls.visible = false
	await settle(4.0)
	await capture("01-reference-view")
	scene.target = Vector3(-3.0, 0.8, 1.0)
	scene.view_size = 13.5
	scene.update_camera()
	await capture("02-garden-detail")
	scene.target = Vector3(7.3, 4.5, -1.0)
	scene.view_size = 14.0
	scene.update_camera()
	await capture("03-house-detail")
	scene.azimuth = 28.0
	scene.target = Vector3(5.5, 3.0, 0.3)
	scene.view_size = 24.0
	scene.update_camera()
	await capture("04-reverse-geometry")
	scene.reset_view()
	current_minute = 1020.0
	scene.set_time(current_minute)
	await capture("05-evening")
	current_minute = 0.0
	scene.set_time(current_minute)
	await capture("06-night")
	var multi_instances: int = 0
	for node: MultiMeshInstance3D in scene.find_children("*", "MultiMeshInstance3D", true, false):
		if node.multimesh != null: multi_instances += node.multimesh.instance_count
	var manifest: Dictionary = {"views": views, "meshes": scene.find_children("*", "MeshInstance3D", true, false).size(),
		"multimesh_instances": multi_instances, "gpu": RenderingServer.get_video_adapter_name(),
		"source": "actual Godot residential-quality scene, no painted background or postprocessed lighting",
		"limits": "Authored residential quality slice, not a claim of complete open-world replacement or campaign integration. Close-ups/reverse view are explicitly inspection framing."}
	var file := FileAccess.open(folder.path_join("manifest.json"), FileAccess.WRITE)
	if file == null:
		push_error("RESIDENTIAL MANIFEST FAILED")
		quit(1)
		return
	file.store_string(JSON.stringify(manifest, "\t"))
	file.close()
	print("RESIDENTIAL CAPTURE COMPLETE ", views.size(), " actual 3D views, ", multi_instances, " geometry instances")
	quit(0)
