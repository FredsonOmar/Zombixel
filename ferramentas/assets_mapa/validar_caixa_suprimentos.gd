extends SceneTree

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.is_empty():
		push_error("GLB path required")
		quit(1)
		return
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(args[0], state) != OK:
		push_error("GLB import failed")
		quit(1)
		return
	var model := doc.generate_scene(state) as Node3D
	if model == null:
		push_error("No model")
		quit(1)
		return
	root.add_child(model)
	var meshes := model.find_children("*", "MeshInstance3D", true, false)
	var bounds := AABB()
	var first := true
	for item in meshes:
		var mesh := item as MeshInstance3D
		var part := mesh.global_transform * mesh.get_aabb()
		bounds = part if first else bounds.merge(part)
		first = false
	var hinge := model.find_child("Lid_Hinge", true, false) as Node3D
	var players := model.find_children("*", "AnimationPlayer", true, false)
	var ok := meshes.size() == 88 and absf(bounds.position.y) < 0.0001 and absf(bounds.size.y - 0.5945) < 0.001 and hinge != null and players.size() == 1
	print("MESHES=", meshes.size(), " BOUNDS=", bounds)
	if ok:
		var player := players[0] as AnimationPlayer
		var clips := player.get_animation_list()
		ok = clips.has("Abrir_e_fechar")
		if ok:
			player.play("Abrir_e_fechar")
			player.seek(1.1, true)
			var open_angle := rad_to_deg(atan2(-hinge.basis.z.y, hinge.basis.z.z))
			player.seek(0.0, true)
			var closed_angle := rad_to_deg(atan2(-hinge.basis.z.y, hinge.basis.z.z))
			player.seek(0.3, true)
			var early_angle := rad_to_deg(atan2(-hinge.basis.z.y, hinge.basis.z.z))
			player.seek(0.6, true)
			var middle_angle := rad_to_deg(atan2(-hinge.basis.z.y, hinge.basis.z.z))
			player.seek(2.9, true)
			var end_angle := rad_to_deg(atan2(-hinge.basis.z.y, hinge.basis.z.z))
			ok = absf(open_angle + 105.0) < 0.1 and absf(closed_angle) < 0.1 and absf(end_angle) < 0.1 and early_angle < -3.0 and early_angle > -9.0 and absf(middle_angle + 52.5) < 0.5
			print("OPEN=", open_angle, " CLOSED=", closed_angle, " EARLY=", early_angle, " MID=", middle_angle, " END=", end_angle)
	print("ASSET_VALIDATION=", "PASS" if ok else "FAIL")
	quit(0 if ok else 1)
