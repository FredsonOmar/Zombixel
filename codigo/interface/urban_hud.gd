extends CanvasLayer

var condition: ProgressBar
var count: Label
var objective: Label
var hint: Label
var toast: Label
var banner: PanelContainer
var result: Label
var toast_time := 0.0
var health := 100
var supplies := 0

func _ready() -> void:
	layer = 10
	var theme := Theme.new()
	theme.default_font = load("res://assets/ui/field_font.ttf")
	theme.default_font_size = 10
	var ui := Control.new()
	ui.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.theme = theme
	add_child(ui)
	var status := _panel(Vector2(12, 12), Vector2(163, 47))
	ui.add_child(status)
	var stack := VBoxContainer.new()
	stack.add_theme_constant_override("separation", 3)
	status.add_child(stack)
	var title := Label.new()
	title.text = "SANTA LUZ  /  DIA 01"
	title.add_theme_color_override("font_color", Color("#b5b29b"))
	stack.add_child(title)
	condition = ProgressBar.new()
	condition.custom_minimum_size = Vector2(145,5)
	condition.show_percentage = false
	condition.value = 100
	var fill := StyleBoxFlat.new()
	fill.bg_color = Color("#b66b53")
	condition.add_theme_stylebox_override("fill", fill)
	var back := StyleBoxFlat.new()
	back.bg_color = Color("#343b32")
	condition.add_theme_stylebox_override("background", back)
	stack.add_child(condition)
	count = Label.new()
	stack.add_child(count)
	objective = Label.new()
	objective.position = Vector2(640 - 213, 13)
	objective.size = Vector2(201,26)
	objective.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	objective.text = "BUSQUE SUPRIMENTOS  0/3\nRetorne à farmácia"
	objective.add_theme_color_override("font_color", Color("#ddd1af"))
	ui.add_child(objective)
	hint = Label.new()
	hint.position = Vector2(100, 295)
	hint.size = Vector2(440,22)
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hint.add_theme_color_override("font_color", Color("#f3d99e"))
	ui.add_child(hint)
	toast = Label.new()
	toast.position = Vector2(120,68)
	toast.size = Vector2(400,20)
	toast.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ui.add_child(toast)
	var controls_panel := _panel(Vector2(8,333),Vector2(286,19))
	ui.add_child(controls_panel)
	var controls := Label.new()
	controls.text = "WASD mover    ESPAÇO golpear    F interagir"
	controls.add_theme_font_size_override("font_size",9)
	controls.add_theme_color_override("font_color", Color("#c9c6ae"))
	controls_panel.add_child(controls)
	banner = _panel(Vector2(139, 132), Vector2(362, 90))
	ui.add_child(banner)
	var end_stack := VBoxContainer.new()
	end_stack.add_theme_constant_override("separation", 10)
	banner.add_child(end_stack)
	result = Label.new()
	result.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	result.add_theme_font_size_override("font_size", 15)
	end_stack.add_child(result)
	var replay := Button.new()
	replay.text = "NOVA EXPEDIÇÃO  [R]"
	replay.pressed.connect(func(): get_tree().reload_current_scene())
	end_stack.add_child(replay)
	banner.hide()
	set_state(100, 0, "")

func _panel(at: Vector2, dimensions: Vector2) -> PanelContainer:
	var panel := PanelContainer.new()
	panel.position = at
	panel.size = dimensions
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.08, 0.11, 0.09, 0.9)
	style.border_color = Color("#665f4b")
	style.set_border_width_all(1)
	style.content_margin_left = 7
	style.content_margin_right = 7
	style.content_margin_top = 5
	style.content_margin_bottom = 5
	panel.add_theme_stylebox_override("panel",style)
	return panel

func set_state(value: int, items: int, prompt: String) -> void:
	health = value
	supplies = items
	condition.value = value
	count.text = "SAÚDE %03d   MOCHILA %d/3" % [value, items]
	objective.text = ("VOLTE À FARMÁCIA" if items >= 3 else "BUSQUE SUPRIMENTOS  %d/3" % items) + "\nABRIGO  →  FARMÁCIA SANTA LUZ"
	hint.text = prompt

func show_notice(message: String, duration: float = 2) -> void:
	toast.text = message
	toast_time = duration

func show_ending(message: String) -> void:
	result.text = message
	hint.text = ""
	banner.show()

func _process(delta: float) -> void:
	toast_time = maxf(0, toast_time - delta)
	if toast_time == 0:
		toast.text = ""
