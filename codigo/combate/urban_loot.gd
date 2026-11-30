extends Node2D

signal collected(item: Node2D)
var item_name := "Enlatado"
var texture_name := "food"
var taken := false
var highlighted := false

func _ready() -> void:
	var sprite := Sprite2D.new()
	sprite.texture = load("res://assets/urban/" + texture_name + ".png")
	sprite.position = Vector2(0,-7)
	add_child(sprite)

func interact() -> void:
	if taken:
		return
	taken = true
	collected.emit(self)
	queue_free()

func _draw() -> void:
	if highlighted:
		draw_rect(Rect2(-10,-19,20,24),Color("#d4c48e"),false,1)

func set_highlight(value: bool) -> void:
	if highlighted != value:
		highlighted = value
		queue_redraw()
