extends SceneTree
## Verify actual window-size layout and viewport-delivered button clicks.
var instance: Node3D
var checks := 0

func _initialize() -> void:
	call_deferred("run")

func check(condition: bool, message: String) -> void:
	if not condition:
		push_error("FAIL " + message)
		quit(1)
		assert(false, message)
	checks += 1

func click_button(button: Button) -> void:
	var pos := button.get_global_rect().get_center()
	for pressed in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.position = pos
		event.pressed = pressed
		root.push_input(event)
		await process_frame

func run() -> void:
	instance = (load("res://inspection.tscn") as PackedScene).instantiate()
	root.add_child(instance)
	for frame in range(8):
		await process_frame
	var viewport_rect := root.get_visible_rect()
	for key in ["seed_input", "apply_button", "random_button", "variant_menu", "status_label"]:
		var control := instance.get(key) as Control
		print("UI_RECT ", key, " ", control.get_global_rect(), " viewport ", viewport_rect)
		check(viewport_rect.encloses(control.get_global_rect()), "control wholly visible " + key)
	var spin := instance.get("seed_input") as SpinBox
	spin.value = 4242
	await click_button(instance.get("apply_button"))
	check(instance.get("current_seed") == 4242, "actual Apply click sets requested seed")
	var first: Array = instance.get("selection").duplicate()
	await click_button(instance.get("random_button"))
	check(instance.get("current_seed") == 4243, "actual New draw click changes seed")
	spin.value = 4242
	await click_button(instance.get("apply_button"))
	check(instance.get("selection") == first, "actual Apply click reproduces same selection")
	var file := FileAccess.open(OS.get_environment("VARIANTS_UI_REPORT"), FileAccess.WRITE)
	file.store_string(JSON.stringify({"passed":true,"checks":checks,"viewport":str(viewport_rect),"real_viewport_button_clicks":true},"  "))
	file.close()
	print("VARIANTS_UI_RESULT ", checks)
	quit(0)
