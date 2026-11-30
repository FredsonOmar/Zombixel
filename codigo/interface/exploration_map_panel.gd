extends Control
## Caller supplies model + live player_position (world x,z), then calls refresh().
## Caller owns visibility, M handling and pause policy; connect close_requested.

signal close_requested

const MapModel = preload("res://codigo/mundo/exploration_map.gd")
const INK := Color("d8e1d5")
const MUTED := Color("8d9d90")
const UNKNOWN := Color("101916")
const WALKED := Color("456451")
const PLAYER := Color("87ede0")
const DESTINATION := Color("f5c776")

var model: RefCounted
var player_position: Vector2 = Vector2.ZERO
var map_content_rect := Rect2(54.0, 36.0, 177.0 * 34.0 / 30.0, 177.0)
## Actual local player marker bounds, useful to callers without exposing draw internals.
var marker_rect: Rect2:
	get:
		return Rect2(world_to_map(player_position) - Vector2(5, 5), Vector2(10, 10))

func _init() -> void:
	position = Vector2(36, 88)
	size = Vector2(568, 222)
	visible = false
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_NONE

func _ready() -> void:
	var close_button := Button.new()
	close_button.name = "CloseButton"
	close_button.text = "Fechar [M]"
	close_button.position = Vector2(456, 7)
	close_button.size = Vector2(96, 23)
	close_button.focus_mode = Control.FOCUS_NONE
	close_button.mouse_filter = Control.MOUSE_FILTER_STOP
	close_button.add_theme_font_size_override("font_size", 12)
	close_button.pressed.connect(func(): close_requested.emit())
	add_child(close_button)
	refresh()

func refresh() -> void:
	queue_redraw()

## Coordinates are local to this Control, not viewport/screen coordinates.
func world_to_map(point: Vector2) -> Vector2:
	return map_content_rect.position + (point - MapModel.BOUNDS.position) / MapModel.BOUNDS.size * map_content_rect.size

func map_to_world(point: Vector2) -> Vector2:
	return MapModel.BOUNDS.position + (point - map_content_rect.position) / map_content_rect.size * MapModel.BOUNDS.size

func _gui_input(event: InputEvent) -> void:
	if not visible or not event is InputEventMouseButton:
		return
	# The whole panel consumes mouse buttons, including blank legend space.
	accept_event()
	if not event.pressed or model == null:
		return
	if event.button_index == MOUSE_BUTTON_RIGHT:
		model.clear_waypoint()
		refresh()
	elif event.button_index == MOUSE_BUTTON_LEFT and map_content_rect.has_point(event.position):
		model.set_waypoint(map_to_world(event.position))
		refresh()

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color("1b2923"))
	draw_rect(Rect2(Vector2.ZERO, size), Color("7d9276"), false, 1.0)
	_text(Vector2(16, 24), "MAPA DE EXPLORAÇÃO", INK, 15)
	draw_rect(map_content_rect, UNKNOWN)
	draw_rect(map_content_rect, Color("617968"), false, 1.0)
	draw_line(Vector2(312, 36), Vector2(312, 214), Color("415547"))
	if model != null:
		_draw_knowledge()
	# Orientation is navigation guidance, never a preview of unknown terrain.
	_text(Vector2(285, 50), "N ↑", MUTED, 10)
	_draw_legend()

func _draw_knowledge() -> void:
	var cell_pixels: Vector2 = map_content_rect.size / MapModel.BOUNDS.size * model.cell_size
	for key in model.visited:
		var parts: PackedStringArray = key.split(",")
		var cell_origin: Vector2 = Vector2(int(parts[0]), int(parts[1])) * model.cell_size + MapModel.BOUNDS.position
		var rect := Rect2(world_to_map(cell_origin), cell_pixels).grow(-0.4)
		draw_rect(rect, WALKED)
	var known: Dictionary = model.get_discovered_pois()
	for id in known:
		var poi: Dictionary = known[id]
		var point := world_to_map(poi.position)
		draw_rect(Rect2(point - Vector2(3, 3), Vector2(6, 6)), INK, false, 1.0)
		var font := get_theme_default_font()
		var label_width := font.get_string_size(poi.title, HORIZONTAL_ALIGNMENT_LEFT, -1, 10).x
		var label := Vector2(clampf(point.x + 7, map_content_rect.position.x + 3,
			map_content_rect.end.x - label_width - 3),
			clampf(point.y - 5, map_content_rect.position.y + 12, map_content_rect.end.y - 3))
		_text(label, poi.title, INK, 10)
	if model.has_waypoint:
		var destination := world_to_map(model.waypoint)
		draw_circle(destination, 5, Color("17231c"))
		draw_line(destination - Vector2(5, 0), destination + Vector2(5, 0), DESTINATION, 2.0)
		draw_line(destination - Vector2(0, 5), destination + Vector2(0, 5), DESTINATION, 2.0)
	if player_position.is_finite() and MapModel.BOUNDS.has_point(player_position):
		var player := marker_rect.get_center()
		draw_circle(player, 5.0, Color("10221e"))
		draw_circle(player, 3.5, PLAYER)

func _draw_legend() -> void:
	_text(Vector2(336, 50), "MUNDO ATIVO", DESTINATION, 13)
	_text(Vector2(336, 67), "você está vulnerável", DESTINATION, 12)
	draw_circle(Vector2(341, 88), 3.5, PLAYER)
	_text(Vector2(353, 93), "Você", INK, 12)
	draw_line(Vector2(337, 108), Vector2(345, 108), DESTINATION, 2)
	draw_line(Vector2(341, 104), Vector2(341, 112), DESTINATION, 2)
	_text(Vector2(353, 112), "Destino livre", INK, 12)
	draw_rect(Rect2(337, 122, 8, 8), WALKED)
	_text(Vector2(353, 131), "Terreno percorrido", INK, 12)
	draw_rect(Rect2(337, 141, 8, 8), UNKNOWN)
	_text(Vector2(353, 150), "Desconhecido", MUTED, 12)
	_text(Vector2(336, 174), "Clique: marcar destino", INK, 12)
	_text(Vector2(336, 191), "Direito: limpar marca", MUTED, 12)
	_text(Vector2(336, 212), "Locais surgem ao explorar.", MUTED, 11)

func _text(at: Vector2, text: String, color: Color, font_size: int) -> void:
	draw_string(get_theme_default_font(), at, text, HORIZONTAL_ALIGNMENT_LEFT, -1.0, font_size, color)
