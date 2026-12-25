extends SceneTree

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1:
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
	for item in meshes:
		var part := item as MeshInstance3D
		var box := part.global_transform * part.get_aabb()
		bounds = box if first else bounds.merge(box)
		first = false
	var wheels: Array[Node3D] = []
	for side in ["L","R"]:
		for axle in ["Back","Front"]:
			var wheel := model.find_child("Wheel_"+side+"_"+axle,true,false) as Node3D
			if wheel != null:
				wheels.append(wheel)
	var players := model.find_children("*","AnimationPlayer",true,false)
	var ok := meshes.size() == 149 and wheels.size() == 4 and players.size() == 1 and absf(bounds.position.y) < 0.001 and absf(bounds.size.y - 1.045) < 0.001
	print("MESHES=",meshes.size()," BOUNDS=",bounds," WHEELS=",wheels.size())
	if ok:
		var player := players[0] as AnimationPlayer
		ok = player.has_animation("Girar_rodas")
		if ok:
			player.play("Girar_rodas")
			for t in [0.0,0.25,0.5,0.75,1.0]:
				player.seek(t,true)
				var expected := Vector3(0,cos(t*TAU),sin(t*TAU))
				for wheel in wheels:
					ok = ok and wheel.basis.y.is_equal_approx(expected)
				print("TIME=",t," WHEEL_Y=",wheels[0].basis.y)
	print("ASSET_VALIDATION=", "PASS" if ok else "FAIL")
	quit(0 if ok else 1)
