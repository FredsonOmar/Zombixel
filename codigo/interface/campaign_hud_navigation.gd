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
	for index: int in buttons.size():
		var button: Button = buttons[index]
		button.focus_neighbor_left = button.get_path_to(buttons[posmod(index - 1, buttons.size())])
		button.focus_neighbor_right = button.get_path_to(buttons[(index + 1) % buttons.size()])
