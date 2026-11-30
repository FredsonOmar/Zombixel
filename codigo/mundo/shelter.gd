extends Node2D

signal activated

func interaction_hint() -> String:
	return "F  Retornar ao abrigo"

func interact(_actor: Node2D) -> void:
	activated.emit()

func _draw() -> void:
	draw_circle(Vector2.ZERO, 56.0, Color(0.18, 0.31, 0.24, 0.16))
	draw_arc(Vector2.ZERO, 57.0, 0.0, TAU, 48, Color("#8d9c69"), 2.0)
	draw_circle(Vector2(0, 22), 38.0, Color(0, 0, 0, 0.18))
	draw_rect(Rect2(-34, -17, 68, 39), Color("#58483a"), true)
	draw_rect(Rect2(-29, -12, 58, 30), Color("#98734d"), true)
	var roof := PackedVector2Array([Vector2(-40, -12), Vector2(0, -42), Vector2(40, -12)])
	draw_colored_polygon(roof, Color("#704b3a"))
	draw_rect(Rect2(-7, 2, 14, 16), Color("#342f2a"), true)
	draw_rect(Rect2(15, -5, 8, 8), Color("#e0b76a"), true)
	draw_line(Vector2(-22, -8), Vector2(22, -8), Color("#c39867"), 2.0)
