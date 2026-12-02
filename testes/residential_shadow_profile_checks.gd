extends SceneTree
## Native profile/entry-point regression; not an artistic or pixel-quality assertion.
var passed: Array[String] = []
var failed: Array[String] = []
func _initialize() -> void:
	call_deferred("run")
func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)
func run() -> void:
	create_timer(120).timeout.connect(func(): push_error("SHADOW PROFILE TIMEOUT"); quit(1))
	var shared_root := Node3D.new()
	root.add_child(shared_root)
	var shared: RefCounted = load("res://codigo/apresentacao/iluminacao/rig_iluminacao_3d.gd").new()
	shared.setup(shared_root)
	check(shared.sun.shadow_enabled and shared.sun.directional_shadow_mode == DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS, "shared campaign lighting applies the measured two-split shadow policy")
	shared_root.free()
	shared = null
	var scene: Node3D = load("res://cenas/prototipos/residential_quality.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await process_frame
	await process_frame
	check(scene.lighting.sun.directional_shadow_mode == DirectionalLight3D.SHADOW_ORTHOGONAL, "residential entry point applies reviewed single-projection sunlight without a diagnostic helper")
	check(scene.lighting.sun.shadow_enabled, "residential sunlight still casts real shadows")
	check(scene.camera.projection == Camera3D.PROJECTION_ORTHOGONAL, "residential orthogonal inspection camera is unchanged")
	check(is_equal_approx(scene.lighting.sun.rotation_degrees.x, -48.0), "residential reference hour preserves the reviewed solar elevation")
	for minute: float in [870.0, 1020.0, 0.0, 870.0]:
		scene.set_time(minute)
		check(scene.lighting.sun.directional_shadow_mode == DirectionalLight3D.SHADOW_ORTHOGONAL, "time cycle retains reviewed residential shadow mode at " + str(minute))
	scene.reset_view()
	check(scene.lighting.sun.directional_shadow_mode == DirectionalLight3D.SHADOW_ORTHOGONAL and scene.lighting.sun.shadow_enabled, "reset preserves the sunlight shadow profile")
	check(scene.garden_variant == "Mixed" and scene.get_node_or_null("ResidentialLandscape/ResidentialMixedLeafProfiles") != null, "canonical Mixed vegetation remains integrated")
	scene.free()
	await process_frame
	print("RESULT " + JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
