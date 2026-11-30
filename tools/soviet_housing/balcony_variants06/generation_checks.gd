extends SceneTree
## Real native generator/input evidence, separate from campaign gameplay.
var instance: Node3D
var checks := 0
var output := OS.get_environment("VARIANTS_OUTPUT")
var images: Array[String] = []
var started := 0

func _initialize() -> void:
	started = Time.get_ticks_msec()
	call_deferred("run")

func _process(_delta: float) -> bool:
	if Time.get_ticks_msec() - started > 120000:
		push_error("Generation checks watchdog")
		quit(1)
	return false

func check(condition: bool, message: String) -> void:
	if not condition:
		push_error("FAIL " + message)
		quit(1)
		assert(false, message)
	checks += 1

func capture(name: String) -> void:
	for i in range(12):
		await process_frame
	RenderingServer.force_draw()
	await RenderingServer.frame_post_draw
	var path := output.path_join(name + ".png")
	check(root.get_texture().get_image().save_png(path) == OK, "saved " + name)
	images.append(path)

func signature(node: Node) -> Dictionary:
	var result := {}
	for child in node.find_children("*", "MeshInstance3D", true, false):
		result[str(node.get_path_to(child))] = {"transform": child.global_transform, "mesh": child.mesh}
	return result

func run() -> void:
	var scene := load("res://inspection.tscn") as PackedScene
	instance = scene.instantiate()
	root.add_child(instance)
	await process_frame
	var shell := instance.get_node("ModeloCorrigido")
	var fixed := signature(shell)
	check(not fixed.is_empty(), "real shell loaded")
	instance.call("generate", 4242)
	var first: Array = instance.get("selection").duplicate()
	check(first.size() == 8, "eight real instances")
	var positions: Array[Vector3] = []
	for child in instance.get_node("SacadasVariaveis").get_children():
		positions.append(child.position)
		check(child.get_child_count() > 0, "variant has imported geometry")
	instance.call("generate", 4242)
	check(instance.get("selection") == first, "same seed same choices")
	var inventory := {}
	var distinct := {}
	for seed_number in range(32):
		instance.call("generate", seed_number)
		var selected: Array = instance.get("selection")
		distinct[JSON.stringify(selected)] = true
		for id in selected:
			inventory[id] = true
		for index in range(8):
			check(instance.get_node("SacadasVariaveis").get_child(index).position == positions[index], "slot unchanged")
	check(inventory.size() == 4, "all four variants reachable")
	check(distinct.size() > 1, "seed affects selection")
	check(signature(shell) == fixed, "shell meshes transforms unchanged across seeds")
	instance.call("generate", 4242)
	for frame in range(20):
		await process_frame
	check(instance.get("selection") == first, "no per-frame reroll")
	var event := InputEventKey.new()
	event.physical_keycode = KEY_N
	event.pressed = true
	root.push_input(event)
	await process_frame
	check(instance.get("current_seed") == 4243, "N via viewport triggers generation")
	event = InputEventKey.new()
	event.physical_keycode = KEY_N
	event.pressed = false
	root.push_input(event)
	var random_button: Button = instance.get("random_button")
	random_button.pressed.emit()
	check(instance.get("current_seed") == 4244, "UI random button wired")
	var spin: SpinBox = instance.get("seed_input")
	spin.value = 4242
	var apply: Button = instance.get("apply_button")
	apply.pressed.emit()
	check(instance.get("selection") == first, "UI supplied seed reproduces")
	instance.call("show_building")
	await capture("mistura-semente-4242")
	instance.call("generate", 4243)
	await capture("mistura-semente-4243")
	instance.set_process(false)
	var camera: Camera3D = instance.get_node("Camera3D")
	for variant in range(4):
		instance.call("generate", 4242, variant)
		var chosen: Array = instance.get("selection")
		for id in chosen:
			check(id == ["open_rail", "glazed_smooth", "glazed_siding", "glazed_aged"][variant], "forced preview coherent")
		instance.set("target", Vector3(8, 10.05, 4.9))
		instance.set("yaw", 0.48)
		instance.set("pitch", 0.10)
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = 4.1
		instance.call("update_camera")
		await capture("variante-%d-obliqua" % variant)
		instance.set("yaw", 0.0)
		instance.call("update_camera")
		await capture("variante-%d-frente" % variant)
	check(signature(shell) == fixed, "shell preserved after previews")
	var report := {"passed": true, "checks": checks, "images": images, "seed":4242, "selection":first, "scope":"Isolated native seeded assembly and UI, not campaign", "all_four_reachable":true, "frame_stability":true}
	var file := FileAccess.open(output.path_join("generation-validation.json"), FileAccess.WRITE)
	file.store_string(JSON.stringify(report, "  "))
	file.close()
	print("BALCONY_GENERATION_RESULT ", JSON.stringify(report))
	quit(0)
