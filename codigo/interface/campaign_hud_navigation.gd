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

static func connect_tab_row(buttons: Array) -> void:
	for index: int in buttons.size():
		var button: Button = buttons[index]
		button.focus_neighbor_left = button.get_path_to(buttons[posmod(index - 1, buttons.size())])
		button.focus_neighbor_right = button.get_path_to(buttons[(index + 1) % buttons.size()])
