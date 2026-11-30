extends Node2D

signal collected(resource_name: String)

var resource_name := "Suprimento"
var tint := Color("#d9b86c")
var bob := 0.0

func _process(delta: float) -> void:
	bob += delta * 2.2
	queue_redraw()

func interaction_hint() -> String:
	return "F  Recolher " + resource_name

func interact(_actor: Node2D) -> void:
	collected.emit(resource_name)
	queue_free()

func _draw() -> void:
	var lift := sin(bob) * 2.0
	draw_circle(Vector2(0, 7), 11.0, Color(0, 0, 0, 0.22))
	draw_rect(Rect2(-10, -11 + lift, 20, 19), Color("#533e30"), true)
	draw_rect(Rect2(-8, -9 + lift, 16, 15), tint, true)
	draw_line(Vector2(-5, -5 + lift), Vector2(5, -5 + lift), Color("#f1dfae"), 2.0)
	draw_line(Vector2(0, -8 + lift), Vector2(0, 0 + lift), Color("#f1dfae"), 2.0)
	draw_arc(Vector2.ZERO, 20.0, -2.7, -0.45, 16, Color(tint.r, tint.g, tint.b, 0.45), 1.5)
