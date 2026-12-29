extends RefCounted
## Controller shortcuts complement Godot's native Control focus navigation.

static func panel_shortcut(event: InputEventJoypadButton, tab: String) -> String:
	if not event.pressed:
		return ""
	match event.button_index:
		JOY_BUTTON_START:
			return "inventory" if tab.is_empty() else "close"
		JOY_BUTTON_Y:
			return "close" if tab == "map" else "map"
		JOY_BUTTON_B:
			return "close" if not tab.is_empty() else ""
	return ""

## Shoulder shortcuts are reserved for the open modal, never the map or world.
static func shoulder_tab(event: InputEventJoypadButton, active_tab: String, tabs: Array) -> String:
	if not event.pressed or active_tab.is_empty() or active_tab == "map" or tabs.is_empty():
		return ""
	var direction := 0
	match event.button_index:
		JOY_BUTTON_LEFT_SHOULDER:
			direction = -1
		JOY_BUTTON_RIGHT_SHOULDER:
			direction = 1
		_:
			return ""
	var current := tabs.find(active_tab)
	if current == -1:
		return str(tabs.front() if direction > 0 else tabs.back())
	return str(tabs[posmod(current + direction, tabs.size())])

## A focused control can become unavailable while the live campaign updates.
static func can_focus(control: Control) -> bool:
	return is_instance_valid(control) and control.is_visible_in_tree() and control.focus_mode != Control.FOCUS_NONE and not (control is BaseButton and control.disabled)

static func connect_tab_row(buttons: Array) -> void:
	# The HUD builds this row once, before the modal is shown.
	for button: Button in buttons:
		button.visibility_changed.connect(_refresh_tab_row.bind(buttons))
		button.gui_input.connect(_tab_row_input.bind(button, buttons))
	_refresh_tab_row(buttons)

static func _refresh_tab_row(buttons: Array) -> void:
	var eligible: Array[Button] = []
	for button in buttons:
		if not is_instance_valid(button):
			continue
		if can_focus(button):
			eligible.append(button)
		else:
			button.focus_neighbor_left = NodePath()
			button.focus_neighbor_right = NodePath()
	for index: int in eligible.size():
		var button: Button = eligible[index]
		button.focus_neighbor_left = button.get_path_to(eligible[posmod(index - 1, eligible.size())])
		button.focus_neighbor_right = button.get_path_to(eligible[(index + 1) % eligible.size()])

static func _tab_row_input(event: InputEvent, button: Button, buttons: Array) -> void:
	if event is InputEventMouse or not button.has_focus():
		return
	if not (event.is_action_pressed("ui_left", true) or event.is_action_pressed("ui_right", true)):
		return
	# Disabled state can change without a visibility signal. Update paths
	# before native focus traversal so the stick keeps its usual repeat rate.
	_refresh_tab_row(buttons)
	if button.focus_neighbor_left == NodePath("."):
		button.accept_event()
