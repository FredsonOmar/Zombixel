extends SceneTree

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 4:
		quit(1)
		return
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(args[0], state) != OK:
		push_error("Import failed")
		quit(1)
		return
	var model := doc.generate_scene(state) as Node3D
	if model == null:
		quit(1)
		return
	root.add_child(model)
	var meshes := model.find_children("*", "MeshInstance3D", true, false)
	var bounds := AABB()
	var first := true
	var materials_ok := true
	for item in meshes:
		var part := item as MeshInstance3D
		var box := part.global_transform * part.get_aabb()
		bounds = box if first else bounds.merge(box)
		first = false
		materials_ok = materials_ok and part.mesh.surface_get_material(0) != null
	var ok := meshes.size() == args[1].to_int() and materials_ok and absf(bounds.position.y) < 0.0001 and absf(bounds.size.x - args[2].to_float()) < 0.001 and absf(bounds.size.y - args[3].to_float()) < 0.001
	print("MESHES=", meshes.size(), " BOUNDS=", bounds, " MATERIALS=", materials_ok)
	print("ASSET_VALIDATION=", "PASS" if ok else "FAIL")
	quit(0 if ok else 1)
