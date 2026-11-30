extends Control

var health := 100
var supplies := 0
var objective := "Encontre 3 suprimentos e volte ao abrigo."
var prompt := ""
var notice := ""
var notice_timer := 0.0
var ending := ""

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE

func set_state(new_health: int, new_supplies: int, new_prompt: String) -> void:
	health = new_health
	supplies = new_supplies
	prompt = new_prompt
	queue_redraw()

func show_notice(text: String, duration: float = 2.0) -> void:
	notice = text
	notice_timer = duration
	queue_redraw()

func show_ending(text: String) -> void:
	ending = text
	queue_redraw()

func _process(delta: float) -> void:
	if notice_timer > 0.0:
		notice_timer = maxf(0.0, notice_timer - delta)
		if notice_timer == 0.0:
			notice = ""
			queue_redraw()

func _draw() -> void:
	var font: Font = ThemeDB.fallback_font
	var size := get_viewport_rect().size
	_draw_panel(Rect2(26, 24, 288, 124))
	draw_string(font, Vector2(44, 51), "DIÁRIO DE CAMPO", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color("#d9bd83"))
	draw_string(font, Vector2(44, 76), "CONDIÇÃO", HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color("#aeb6a1"))
	draw_rect(Rect2(44, 86, 242, 11), Color("#403d35"), true)
	var health_color := Color("#cf795c") if health > 35 else Color("#e05249")
	draw_rect(Rect2(44, 86, 242.0 * float(health) / 100.0, 11), health_color, true)
	draw_string(font, Vector2(44, 119), "SUPRIMENTOS", HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color("#aeb6a1"))
	draw_string(font, Vector2(286, 120), "%d / 3" % supplies, HORIZONTAL_ALIGNMENT_RIGHT, -1, 14, Color("#f0d38b"))

	_draw_panel(Rect2(size.x - 374, 24, 348, 78))
	draw_string(font, Vector2(size.x - 354, 51), "OBJETIVO", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color("#d9bd83"))
	draw_string(font, Vector2(size.x - 354, 79), objective, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color("#eee8d8"))

	_draw_panel(Rect2(26, size.y - 57, 420, 34))
	draw_string(font, Vector2(42, size.y - 35), "WASD mover   •   ESPAÇO atacar   •   F interagir", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color("#d5d7cb"))
	if not prompt.is_empty():
		_draw_panel(Rect2(size.x * 0.5 - 130, size.y - 98, 260, 38))
		draw_string(font, Vector2(size.x * 0.5, size.y - 73), prompt, HORIZONTAL_ALIGNMENT_CENTER, 250, 15, Color("#f4df9f"))
	if not notice.is_empty():
		_draw_panel(Rect2(size.x * 0.5 - 200, 125, 400, 42))
		draw_string(font, Vector2(size.x * 0.5, 152), notice, HORIZONTAL_ALIGNMENT_CENTER, 380, 16, Color("#fff0c8"))
	if not ending.is_empty():
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.04, 0.06, 0.05, 0.72), true)
		_draw_panel(Rect2(size.x * 0.5 - 240, size.y * 0.5 - 78, 480, 156))
		draw_string(font, Vector2(size.x * 0.5, size.y * 0.5 - 15), ending, HORIZONTAL_ALIGNMENT_CENTER, 440, 24, Color("#f2dc9c"))
		draw_string(font, Vector2(size.x * 0.5, size.y * 0.5 + 30), "Pressione R para recomeçar", HORIZONTAL_ALIGNMENT_CENTER, 440, 15, Color("#d3d4c7"))

func _draw_panel(rect: Rect2) -> void:
	draw_rect(rect, Color(0.10, 0.12, 0.10, 0.91), true)
	draw_rect(rect, Color("#796d55"), false, 1.0)
