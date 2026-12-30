extends Control
## Individual cartography plus confirmed waypoint input. Parent owns map visibility,
## simulation policy, observer updates and heading (Godot yaw, radians).

const MapModel = preload("res://codigo/mundo/campaign_map.gd")
const Copy = preload("res://dados/interface/textos_hud_campanha.gd")
const INK: Color = Color("302a23")
const MUTED: Color = Color("857767")
const UNKNOWN: Color = Color("dfcca2")
const WALKED: Color = Color("3d6552")
const PLAYER: Color = Color("8de9da")
const GOLD: Color = Color("e8bd77")
const CONFIRM_RADIUS: float = 8.0
const CURSOR_STEP := 6.0
const PAPER_SYMBOL_RADIUS := 3.5
const PAPER_MIN_SYMBOL_SCALE := 0.38
const PAPER_STREET_INK := Color("77654e")
const INTERIOR_PATCH_INK := Color("42675a")
const INTERIOR_WALL_INK := Color("e3eadb")
const PAPER_LEGEND_ORDER := ["house", "shop", "workshop", "clinic", "hospital"]
const PAPER_LEGEND_SIZE := 12
const DESTINATION_LABEL := "Destino"
const DESTINATION_ARRIVAL_RADIUS := 2.0
const DESTINATION_FONT_SIZE := 12

var model: RefCounted:
	set(value):
		if model == value:
			return
		model = value
		_centered = false
		_clear_pending()
		if is_node_ready():
			refresh()
var player_position: Vector3 = Vector3.ZERO
var heading: float = 0.0
var minute: float = 0.0
var has_physical_map: bool = true
var replacement_pending: bool = false
var _replacement_buttons: Array[Button] = []
var _replacement_hover: int = -1
var _controller_cursor := Vector2.ZERO
var _controller_active := false
var _paper_texture: Texture2D
var _handwriting: GDScript
var minimap: bool = false:
	set(value):
		minimap = value
		_apply_mode()
		_clear_pending()
		if is_node_ready():
			refresh()
var map_content_rect: Rect2 = Rect2(10, 32, 356, 166)
var zoom: float = 1.0
var map_center: Vector2 = Vector2.ZERO
var pending_destination: Vector2 = Vector2.ZERO
var has_pending_destination: bool = false
var navigation_notice: String = ""
var _pending_saved: bool = false
var _canvas: Control
var _display: Dictionary = {"regions": {}, "pois": {}, "containers": {}, "observations": {}}

var _dragging: bool = false
var _centered: bool = false
var _configured_layout: RefCounted

func _init() -> void:
	_apply_mode()
	focus_mode = Control.FOCUS_NONE

func _ready() -> void:
	_paper_texture = load("res://assets/cartography/paper_background.svg")
	_handwriting = load("res://assets/cartography/handwritten_labels.gd")
	_canvas = Control.new()
	_canvas.name = "Cartography"
	_canvas.clip_contents = true
	_canvas.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_canvas.draw.connect(_draw_cartography)
	add_child(_canvas)
	for i: int in range(10):
		var button := Button.new()
		button.text = str(i + 1)
		button.position = Vector2(250 + i * 32, 301)
		button.add_theme_font_size_override("font_size", 10)
		var style := StyleBoxFlat.new()
		style.bg_color = Color("30433e")
		style.border_color = Color("759386")
		style.set_border_width_all(1)
		style.content_margin_top = 2
		style.content_margin_bottom = 2
		style.content_margin_left = 2
		style.content_margin_right = 2
		button.add_theme_stylebox_override("normal", style)
		var hover: StyleBoxFlat = style.duplicate()
		hover.bg_color = Color("526f61")
		button.add_theme_stylebox_override("hover", hover)
		button.add_theme_stylebox_override("pressed", hover)
		button.add_theme_stylebox_override("focus", hover)
		button.size = Vector2(29, 22)
		button.tooltip_text = "Substituir a marca destacada " + str(i + 1)
		button.focus_mode = Control.FOCUS_NONE
		button.visible = false
		button.pressed.connect(replace_selected_waypoint.bind(i))
		button.mouse_entered.connect(func(): _replacement_hover = i; refresh())
		button.mouse_exited.connect(func(): _replacement_hover = -1; refresh())
		add_child(button)
		# Adding to the tree resolves inherited theme metrics; only then size it.
		button.size = Vector2(29, 22)
		_replacement_buttons.append(button)
	mouse_exited.connect(func(): _dragging = false)
	visibility_changed.connect(_visibility_updated)
	refresh()

func _visibility_updated() -> void:
	_dragging = false
	if not is_visible_in_tree():
		_controller_active = false
		_clear_pending()

func _clear_pending() -> void:
	replacement_pending = false
	_replacement_hover = -1
	for button: Button in _replacement_buttons: button.hide()
	has_pending_destination = false
	navigation_notice = ""
	pending_destination = Vector2.ZERO
	_pending_saved = false
	queue_redraw()
	if is_instance_valid(_canvas):
		_canvas.queue_redraw()

func _apply_mode() -> void:
	size = Vector2(105, 105) if minimap else Vector2(616, 328)
	map_content_rect = Rect2(4, 4, 97, 97) if minimap else Rect2(24, 34, 568, 239)
	mouse_filter = Control.MOUSE_FILTER_IGNORE if minimap else Control.MOUSE_FILTER_STOP
	if is_instance_valid(_canvas):
		_canvas.position = map_content_rect.position
		_canvas.size = map_content_rect.size

func refresh() -> void:
	_apply_mode()
	_display = {"regions": {}, "pois": {}, "containers": {}, "observations": {}}
	if has_physical_map and model != null and model.layout != null:
		if not _centered or _configured_layout != model.layout:
			_clear_pending()
			map_center = model.layout.bounds.get_center()
			zoom = 1.0
			_centered = true
			_configured_layout = model.layout
		_display.pois = model.get_discovered_pois()
		map_center = model.layout.bounds.get_center()
		zoom = 1.0
	for button: Button in _replacement_buttons:
		button.visible = replacement_pending and not minimap
	queue_redraw()
	if is_instance_valid(_canvas):
		_canvas.queue_redraw()

func get_display_data() -> Dictionary:
	return _display.duplicate(true)

func get_hovered_container() -> String:
	return ""

## Compatibility accessor; no regions are known in advance.
func get_region_label_rects() -> Dictionary:
	return {}

func _scale() -> float:
	if minimap:
		return 1.3
	if model == null or model.layout == null:
		return 1.0
	return minf(map_content_rect.size.x / model.layout.bounds.size.x, map_content_rect.size.y / model.layout.bounds.size.y)

func world_to_map(point: Vector2) -> Vector2:
	var center: Vector2 = Vector2(player_position.x, player_position.z) if minimap else map_center
	var delta: Vector2 = point - center
	if minimap and _rotates():
		delta = delta.rotated(heading)
	return map_content_rect.get_center() + delta * _scale()

func map_to_world(point: Vector2) -> Vector2:
	var delta: Vector2 = (point - map_content_rect.get_center()) / _scale()
	if minimap and _rotates():
		delta = delta.rotated(-heading)
	return delta + (Vector2(player_position.x, player_position.z) if minimap else map_center)

## Presentation only: project the selected mark into the minimap, without
## querying unexplored geometry. An off-screen mark hugs the inner border.
func get_minimap_destination_marker() -> Dictionary:
	if not minimap or not has_physical_map or model == null or model.layout == null or not model.has_active_destination():
		return {}
	var target: Vector2 = world_to_map(model.waypoints[model.active_destination])
	if not target.is_finite():
		return {}
	var safe: Rect2 = map_content_rect.grow(-10.0)
	var center: Vector2 = safe.get_center()
	var delta: Vector2 = target - center
	var half: Vector2 = safe.size * 0.5
	var ratio: float = maxf(absf(delta.x) / half.x, absf(delta.y) / half.y)
	if ratio <= 1.0:
		return {"position": target, "offscreen": false, "direction": Vector2.ZERO}
	return {"position": center + delta / ratio, "offscreen": true, "direction": delta.normalized()}

func _draw_destination_arrow(marker: Dictionary) -> void:
	var at: Vector2 = marker.position
	var forward: Vector2 = marker.direction
	var side: Vector2 = forward.orthogonal()
	var shape := PackedVector2Array([at + forward * 5.0, at - forward * 5.0 + side * 4.0, at - forward * 2.0, at - forward * 5.0 - side * 4.0])
	_canvas.draw_colored_polygon(shape, GOLD)
	shape.append(shape[0])
	_canvas.draw_polyline(shape, Color("13221f"), 1.0, true)

func _gui_input(event: InputEvent) -> void:
	if minimap or not has_physical_map or not is_visible_in_tree():
		return
	if event is InputEventMouseMotion:
		if _controller_active:
			_controller_active = false
			refresh()
		accept_event()
		return
	if not event is InputEventMouseButton:
		return
	accept_event() # Includes the sidebar: modal map buttons must not hit the world.
	if not event.pressed or model == null or model.layout == null or not map_content_rect.has_point(event.position):
		return
	match event.button_index:
		MOUSE_BUTTON_LEFT:
			if replacement_pending:
				var selected: int = _waypoint_at(event.position, CONFIRM_RADIUS)
				if selected >= 0: replace_selected_waypoint(selected)
			else:
				_select_or_confirm(event.position)
		MOUSE_BUTTON_RIGHT:
			model.remove_waypoint(_waypoint_at(event.position, CONFIRM_RADIUS))
			_clear_pending()
	refresh()

func start_controller() -> void:
	if model == null or model.layout == null:
		return
	_controller_cursor = _clamp_cursor(world_to_map(Vector2(player_position.x, player_position.z)))
	_controller_active = true
	refresh()

func _clamp_cursor(point: Vector2) -> Vector2:
	var bounds: Rect2 = model.layout.bounds
	return point.clamp(world_to_map(bounds.position), world_to_map(bounds.end) - Vector2.ONE)

func handle_controller(event: InputEventJoypadButton) -> bool:
	if minimap or not has_physical_map or not is_visible_in_tree() or not event.pressed or model == null or model.layout == null:
		return false
	if event.button_index == JOY_BUTTON_RIGHT_SHOULDER and not replacement_pending:
		start_controller()
		return true
	if event.button_index not in [JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_RIGHT, JOY_BUTTON_DPAD_UP, JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_A, JOY_BUTTON_X]:
		return false
	if not _controller_active:
		start_controller()
	if replacement_pending:
		var count: int = model.waypoints.size()
		if event.button_index == JOY_BUTTON_X:
			_clear_pending()
		elif count > 0:
			if event.button_index == JOY_BUTTON_A:
				replace_selected_waypoint(maxi(_replacement_hover, 0))
			elif event.button_index in [JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_UP]:
				_replacement_hover = posmod(maxi(_replacement_hover, 0) - 1, count)
			elif event.button_index in [JOY_BUTTON_DPAD_RIGHT, JOY_BUTTON_DPAD_DOWN]:
				_replacement_hover = (maxi(_replacement_hover, 0) + 1) % count
	else:
		match event.button_index:
			JOY_BUTTON_DPAD_LEFT: _controller_cursor = _clamp_cursor(_controller_cursor + Vector2.LEFT * CURSOR_STEP)
			JOY_BUTTON_DPAD_RIGHT: _controller_cursor = _clamp_cursor(_controller_cursor + Vector2.RIGHT * CURSOR_STEP)
			JOY_BUTTON_DPAD_UP: _controller_cursor = _clamp_cursor(_controller_cursor + Vector2.UP * CURSOR_STEP)
			JOY_BUTTON_DPAD_DOWN: _controller_cursor = _clamp_cursor(_controller_cursor + Vector2.DOWN * CURSOR_STEP)
			JOY_BUTTON_A:
				_select_or_confirm(_controller_cursor)
				if replacement_pending:
					_replacement_hover = 0
			JOY_BUTTON_X:
				model.remove_waypoint(_waypoint_at(_controller_cursor, CONFIRM_RADIUS))
				_clear_pending()
	refresh()
	return true

func _clamp_center() -> void:
	if model != null and model.layout != null:
		map_center = map_center.clamp(model.layout.bounds.position, model.layout.bounds.end)

func _select_or_confirm(point: Vector2) -> void:
	var saved: int = _waypoint_at(point, CONFIRM_RADIUS)
	var same_candidate: bool = has_pending_destination and point.distance_to(world_to_map(pending_destination)) <= CONFIRM_RADIUS
	# Resolve saved coordinates again: authority snapshots can reorder indices.
	if same_candidate and _pending_saved:
		same_candidate = saved >= 0 and model.waypoints[saved].is_equal_approx(pending_destination)
	elif same_candidate:
		same_candidate = saved == -1
	if same_candidate:
		var confirmed: bool = model.set_active_destination(saved) if _pending_saved else model.add_waypoint(pending_destination)
		if confirmed:
			_clear_pending()
		else:
			replacement_pending = true
			navigation_notice = "Limite 10 · substitua a marca:"
		return
	var candidate: Vector2 = model.waypoints[saved] if saved >= 0 else map_to_world(point)
	if not candidate.is_finite() or not model.layout.bounds.has_point(candidate):
		_clear_pending()
		return
	pending_destination = candidate
	navigation_notice = ""
	has_pending_destination = true
	_pending_saved = saved >= 0

func _waypoint_at(point: Vector2, radius: float) -> int:
	var closest: int = -1
	var distance: float = radius * radius
	for i: int in range(model.waypoints.size()):
		var candidate: float = world_to_map(model.waypoints[i]).distance_squared_to(point)
		if candidate <= distance:
			closest = i
			distance = candidate
	return closest

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color("13221f") if minimap else UNKNOWN)
	draw_rect(Rect2(Vector2.ZERO, size), Color("7c927b") if minimap else MUTED, false, 1.0)
	if minimap:
		return
	_draw_paper_edges()
	_text(self, Vector2(24, 23), "MAPA PESSOAL", INK, 13)
	_text(self, Vector2(210, 22), "Mundo ativo · parado e vulnerável", INK, 10)
	_text(self, Vector2(520, 22), "N ↑", INK, 11)
	var instructions: String = Copy.MAP_MOUSE
	if _controller_active:
		instructions = Copy.MAP_CONTROLLER_REPLACE if replacement_pending else Copy.MAP_CONTROLLER
	_text(self, Vector2(24, 288), instructions, INK, 10)
	var message: String = navigation_notice
	if message.is_empty():
		if has_pending_destination:
			message = "Seleção aguardando confirmação"
		elif model == null or not model.has_active_destination():
			message = "Sem destino ativo"
		else:
			var destination: Vector2 = model.waypoints[model.active_destination]
			var distance := Vector2(player_position.x, player_position.z).distance_to(destination)
			if not is_finite(distance):
				message = "Destino ativo"
			elif distance <= DESTINATION_ARRIVAL_RADIUS:
				message = "Você está junto ao destino"
			else:
				message = "%d m em linha reta" % roundi(distance)
	_text(self, Vector2(24, 318), message, INK, 10)
	if has_physical_map and not replacement_pending:
		_draw_paper_legend()


func _draw_cartography() -> void:
	# Let the parent's continuous paper grain and creases show through the map.
	if minimap or _paper_texture == null:
		_canvas.draw_rect(Rect2(Vector2.ZERO, map_content_rect.size), Color("13221f") if minimap else Color("e6d6b2"))
	if minimap and not has_physical_map:
		_text(_canvas, Vector2(20, 51), "SEM MAPA", Color("9eac9c"), 10)
		_text(_canvas, Vector2(11, 66), "Fabrique em Criação", Color("9eac9c"), 8)
	if not has_physical_map or model == null or model.layout == null:
		return
	_canvas.draw_set_transform(-map_content_rect.position)
	if model.has_method("get_recorded_streets"):
		for stroke: Variant in model.get_recorded_streets():
			_draw_world_stroke(stroke, Color("bdcbbd") if minimap else PAPER_STREET_INK)
	var edge_marker: Dictionary = get_minimap_destination_marker()
	var visible_ids: Array[String] = get_visible_poi_ids()
	var symbol_scales: Dictionary = _paper_symbol_scales(visible_ids)
	var lettering := _map_label_layout(visible_ids, symbol_scales, edge_marker)
	var labels: Array[Dictionary] = lettering.places
	if not minimap:
		# Keep normal ink on top when two real positions are inseparable at this scale.
		visible_ids.sort_custom(func(a: String, b: String) -> bool:
			if _display.pois[a].looted != _display.pois[b].looted:
				return _display.pois[a].looted
			return a < b)
	for id: String in visible_ids:
		var poi: Dictionary = _display.pois[id]
		var at: Vector2 = world_to_map(Vector2(poi.position.x, poi.position.z))
		var color: Color = _poi_ink(poi)
		if poi.get("footprint") is Rect2:
			var footprint: Rect2 = poi.footprint
			if not minimap and maxf(footprint.size.x, footprint.size.y) * _scale() < 4.0:
				# A point symbol, not a magnified building outline.
				_draw_paper_symbol(_canvas, at, str(poi.get("type", "")), color, bool(poi.looted), float(symbol_scales.get(id, 1.0)))
			else:
				if not minimap:
					_world_rect(footprint, Color(color, 0.09), true)
				_world_rect(footprint, color, false)
		if minimap:
			_draw_interior(get_minimap_interior_records(id), color)
	var tag: Rect2 = lettering.destination
	if tag.has_area():
		_canvas.draw_rect(tag, INK)
		_text(_canvas, tag.position + Vector2(5, 14), DESTINATION_LABEL, Color("fff3ce"), DESTINATION_FONT_SIZE)
	# Names are a separate pass: geometry cannot paint over an earlier label.
	for label: Dictionary in labels:
		var label_rect: Rect2 = label.rect
		var color: Color = _poi_ink(_display.pois[label.id])
		if minimap:
			_canvas.draw_rect(label_rect.grow(1.0), Color("13221f"))
			_text(_canvas, label_rect.position + Vector2(0, 9), label.title, color, 9, label_rect.size.x)
		else:
			_canvas.draw_line(label.leader_from, label.leader_to, Color(color, 0.65), 0.8, true)
			_handwriting.draw_label(_canvas, label.title, label_rect.position, 7.5, color)
	for i: int in range(model.waypoints.size()):
		if i == model.active_destination and edge_marker.get("offscreen", false):
			continue
		_waypoint_icon(_canvas, world_to_map(model.waypoints[i])) # Identical icons, no numbers/names.
	if model.has_active_destination():
		var target: Vector2 = world_to_map(model.waypoints[model.active_destination])
		var destination_ink: Color = GOLD if minimap else Color("a34e2d")
		if not edge_marker.get("offscreen", false):
			_canvas.draw_arc(target, 5, 0, TAU, 16, destination_ink, 2.0, true)
			_canvas.draw_circle(target, 1.3, destination_ink)
	if replacement_pending:
		for i: int in range(model.waypoints.size()):
			var mark: Vector2 = world_to_map(model.waypoints[i])
			_text(_canvas, mark + Vector2(5, -4), str(i + 1), Color("386882"), 9)
			if i == _replacement_hover: _canvas.draw_arc(mark, 8, 0, TAU, 20, GOLD, 2)
	if has_pending_destination and not minimap:
		_canvas.draw_arc(world_to_map(pending_destination), 7.0, 0, TAU, 24, Color("386882"), 1.0)
	var player: Vector2 = world_to_map(Vector2(player_position.x, player_position.z))
	_canvas.draw_circle(player, 4.0, Color("10231d"))
	_canvas.draw_circle(player, 2.5, PLAYER)
	var forward: Vector2 = Vector2(0, -8) if minimap and _rotates() else Vector2(-sin(heading), -cos(heading)) * 8
	var tip: Vector2 = player + forward
	_canvas.draw_line(player, tip, PLAYER, 1.5)
	_canvas.draw_polyline(PackedVector2Array([tip - forward.normalized().rotated(-0.65) * 4, tip, tip - forward.normalized().rotated(0.65) * 4]), PLAYER, 1.5)
	if _controller_active and not replacement_pending:
		for corner: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]:
			var bracket := PackedVector2Array([
				_controller_cursor + corner * Vector2(4, 9),
				_controller_cursor + corner * 9.0,
				_controller_cursor + corner * Vector2(9, 4),
			])
			_canvas.draw_polyline(bracket, Color("10231d"), 4.0, true)
			_canvas.draw_polyline(bracket, Color("fff7db"), 2.0, true)
	# Last pass keeps the direction visible above recorded geometry.
	if edge_marker.get("offscreen", false):
		_draw_destination_arrow(edge_marker)
	_canvas.draw_set_transform(Vector2.ZERO)

## Cull only presentation geometry; never change recorded knowledge.
func get_visible_poi_ids() -> Array[String]:
	var ids: Array[String] = []
	if not has_physical_map or model == null or model.layout == null:
		return ids
	for id: String in _display.pois:
		if _poi_symbol_rect(_display.pois[id]).grow(1.0).intersects(map_content_rect):
			ids.append(id)
	return ids

## Keep point glyphs at their exact coordinates. Shrink only crowded symbols,
## never shift a building or invent a cluster location. Spatial bins bound the
## neighbour search to the immediate screen area.
func get_paper_symbol_scales() -> Dictionary:
	return {} if minimap else _paper_symbol_scales(get_visible_poi_ids())

func _paper_symbol_scales(visible_ids: Array[String]) -> Dictionary:
	var scales: Dictionary = {}
	if minimap:
		return scales
	var positions: Dictionary = {}
	var bins: Dictionary = {}
	var spacing: float = PAPER_SYMBOL_RADIUS * 2.0 + 1.0
	for id: String in visible_ids:
		var poi: Dictionary = _display.pois[id]
		if not poi.get("footprint") is Rect2:
			continue
		var footprint: Rect2 = poi.footprint
		if maxf(footprint.size.x, footprint.size.y) * _scale() >= 4.0:
			continue
		var at: Vector2 = world_to_map(Vector2(poi.position.x, poi.position.z))
		positions[id] = at
		var cell := Vector2i((at / spacing).floor())
		if not bins.has(cell):
			bins[cell] = []
		bins[cell].append(id)
	for id: String in positions:
		var at: Vector2 = positions[id]
		var cell := Vector2i((at / spacing).floor())
		var nearest: float = spacing
		for x: int in range(-1, 2):
			for y: int in range(-1, 2):
				for other: String in bins.get(cell + Vector2i(x, y), []):
					if other != id:
						nearest = minf(nearest, at.distance_to(positions[other]))
		scales[id] = clampf(nearest / spacing, PAPER_MIN_SYMBOL_SCALE, 1.0)
	return scales

## Closed point glyphs: fill denotes normal ink; outline denotes faded loot.
## The shapes encode known building type, never an inferred footprint.
func paper_symbol_shape(kind: String) -> PackedVector2Array:
	match kind:
		"house":
			return PackedVector2Array([Vector2(-3, 3), Vector2(-3, -0.5), Vector2(0, -3.5), Vector2(3, -0.5), Vector2(3, 3)])
		"shop":
			return PackedVector2Array([Vector2(-3, -3), Vector2(3, -3), Vector2(3, 3), Vector2(-3, 3)])
		"workshop":
			return PackedVector2Array([Vector2(0, -3.5), Vector2(3.5, 0), Vector2(0, 3.5), Vector2(-3.5, 0)])
		"clinic", "hospital":
			return PackedVector2Array([Vector2(-1, -3.5), Vector2(1, -3.5), Vector2(1, -1), Vector2(3.5, -1), Vector2(3.5, 1), Vector2(1, 1), Vector2(1, 3.5), Vector2(-1, 3.5), Vector2(-1, 1), Vector2(-3.5, 1), Vector2(-3.5, -1), Vector2(-1, -1)])
		_:
			var points := PackedVector2Array()
			for i: int in range(12):
				points.append(Vector2.from_angle(TAU * i / 12.0) * 2.8)
			return points

func _draw_paper_symbol(canvas: CanvasItem, at: Vector2, kind: String, color: Color, looted: bool, symbol_scale: float = 1.0) -> void:
	var points: PackedVector2Array = paper_symbol_shape(kind)
	for i: int in range(points.size()):
		points[i] = at + points[i] * symbol_scale
	if looted:
		points.append(points[0])
		canvas.draw_polyline(points, color, maxf(0.65, symbol_scale), true)
	else:
		canvas.draw_colored_polygon(points, color)

func _draw_paper_legend() -> void:
	# Use the same discovery snapshot as the labels, never the world catalog.
	var known: Dictionary = {}
	var looted_example: Dictionary = {}
	for poi: Dictionary in _display.pois.values():
		var poi_type := str(poi.type)
		known[poi_type] = str(poi.title)
		if poi.looted and looted_example.is_empty():
			looted_example = poi
	if known.is_empty():
		_text(self, Vector2(24, 303), "Nenhum local registrado", INK, PAPER_LEGEND_SIZE)
		return

	# Three columns above the navigation notice, two beside it.
	var slot := 0
	for kind: String in PAPER_LEGEND_ORDER:
		if not known.has(kind):
			continue
		var at := Vector2(31 + (slot % 3) * 190, 299)
		if slot >= 3:
			at = Vector2(255 + (slot - 3) * 175, 315)
		_draw_paper_symbol(self, at, kind, INK, false, 1.5)
		_text(self, at + Vector2(11, 4), known[kind], INK, PAPER_LEGEND_SIZE)
		slot += 1
	if not looted_example.is_empty():
		_draw_paper_symbol(self, Vector2(487, 284), str(looted_example.type), _poi_ink(looted_example), true, 1.5)
		_text(self, Vector2(498, 288), "Saqueado", INK, PAPER_LEGEND_SIZE)

## Only recorded interiors on the player's current physical level.
func get_minimap_interior_records(id: String) -> Array:
	if not minimap or not has_physical_map or model == null or not _display.pois.has(id):
		return []
	var poi: Dictionary = _display.pois[id]
	var floor_index: int = MapModel.floor_at_height(player_position.y - float(poi.position.y))
	return model.get_recorded_interiors(id, floor_index) if floor_index >= 0 else []

## Screen-space bounds of the symbol, including rotated building outlines.
func _poi_symbol_rect(poi: Dictionary, symbol_scale: float = 1.0) -> Rect2:
	var at: Vector2 = world_to_map(Vector2(poi.position.x, poi.position.z))
	var radius: float = 2.0 if minimap else PAPER_SYMBOL_RADIUS * symbol_scale
	var symbol := Rect2(at - Vector2.ONE * radius, Vector2.ONE * radius * 2.0)
	if not poi.get("footprint") is Rect2:
		return symbol
	var footprint: Rect2 = poi.footprint
	if not minimap and maxf(footprint.size.x, footprint.size.y) * _scale() < 4.0:
		return symbol
	for corner: Vector2 in [footprint.position, Vector2(footprint.end.x, footprint.position.y), footprint.end, Vector2(footprint.position.x, footprint.end.y)]:
		symbol = symbol.expand(world_to_map(corner))
	return symbol

func _poi_ink(poi: Dictionary) -> Color:
	return (Color("91a18e") if poi.looted else Color("dce6d6")) if minimap else (Color("756650") if poi.looted else INK)

## Stable, collision-free names from known POIs only. Symbols remain even when
## there is no room for a name. Navigation always takes priority over lettering.
func get_poi_label_layout() -> Array[Dictionary]:
	var visible_ids: Array[String] = get_visible_poi_ids()
	return _map_label_layout(visible_ids, _paper_symbol_scales(visible_ids), get_minimap_destination_marker()).places

func _destination_label_rect(occupied: Array[Rect2], inset: Rect2) -> Rect2:
	if minimap or replacement_pending or not model.has_active_destination():
		return Rect2()
	var pin: Vector2 = world_to_map(model.waypoints[model.active_destination])
	if not map_content_rect.has_point(pin):
		return Rect2()
	var width := get_theme_default_font().get_string_size(DESTINATION_LABEL, HORIZONTAL_ALIGNMENT_LEFT, -1, DESTINATION_FONT_SIZE).x
	var extent := Vector2(ceilf(width) + 10, 19)
	var offset := extent * 0.5 + Vector2.ONE * 12.0
	# Keep the tag close to the pin, including along the paper edges.
	for direction: Vector2 in [Vector2.UP, Vector2.DOWN, Vector2.RIGHT, Vector2.LEFT,
			Vector2(1, -1), Vector2(-1, -1), Vector2(1, 1), Vector2(-1, 1)]:
		var origin := pin + direction * offset - extent * 0.5
		var candidate := Rect2(origin.round().clamp(inset.position, inset.end - extent), extent)
		var blocked := false
		for reserved: Rect2 in occupied:
			if reserved.intersects(candidate.grow(1.0)):
				blocked = true
				break
		if not blocked:
			return candidate
	return Rect2()

func _map_label_layout(visible_ids: Array[String], symbol_scales: Dictionary, edge: Dictionary) -> Dictionary:
	var labels: Array[Dictionary] = []
	var lettering := {"places": labels, "destination": Rect2()}
	if not has_physical_map or model == null or model.layout == null:
		return lettering
	var occupied: Array[Rect2] = []
	var player: Vector2 = world_to_map(Vector2(player_position.x, player_position.z))
	occupied.append(Rect2(player - Vector2.ONE * 11.0, Vector2.ONE * 22.0))
	for i: int in range(model.waypoints.size()):
		var mark: Vector2 = edge.position if i == model.active_destination and edge.get("offscreen", false) else world_to_map(model.waypoints[i])
		occupied.append(Rect2(mark - Vector2.ONE * 8.0, Vector2.ONE * 16.0))
	if has_pending_destination and not minimap:
		occupied.append(Rect2(world_to_map(pending_destination) - Vector2.ONE * 9.0, Vector2.ONE * 18.0))
	if _controller_active and not replacement_pending:
		occupied.append(Rect2(_controller_cursor - Vector2.ONE * 11.0, Vector2.ONE * 22.0))
	var inset: Rect2 = map_content_rect.grow(-3.0)
	var ids: Array[String] = []
	for id: String in visible_ids:
		var poi: Dictionary = _display.pois[id]
		var symbol: Rect2 = _poi_symbol_rect(poi, float(symbol_scales.get(id, 1.0)))
		if symbol.intersects(map_content_rect):
			occupied.append(symbol)
		if inset.has_point(world_to_map(Vector2(poi.position.x, poi.position.z))):
			ids.append(id)
	var tag := _destination_label_rect(occupied, inset)
	if tag.has_area():
		lettering.destination = tag
		occupied.append(tag.grow(1.0))
	ids.sort_custom(func(a: String, b: String) -> bool:
		var first: Dictionary = _display.pois[a]
		var second: Dictionary = _display.pois[b]
		if first.looted != second.looted:
			return not first.looted
		if minimap:
			var da: float = world_to_map(Vector2(first.position.x, first.position.z)).distance_squared_to(player)
			var db: float = world_to_map(Vector2(second.position.x, second.position.z)).distance_squared_to(player)
			if da != db:
				return da < db
		return a < b)
	for id: String in ids:
		var poi: Dictionary = _display.pois[id]
		var at: Vector2 = world_to_map(Vector2(poi.position.x, poi.position.z))
		var title: String = str(poi.title)
		var width: float = get_theme_default_font().get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, 9).x if minimap or _handwriting == null else _handwriting.measure_label(title, 7.5).x
		var extent := Vector2(ceilf(width), 12.0)
		if extent.x <= 0.0 or extent.x > inset.size.x:
			continue
		var symbol: Rect2 = _poi_symbol_rect(poi, float(symbol_scales.get(id, 1.0)))
		var candidates: Array[Vector2] = [
			Vector2(symbol.end.x + 5, at.y - 6),
			Vector2(symbol.position.x - 5 - extent.x, at.y - 6),
			Vector2(at.x - extent.x * 0.5, symbol.end.y + 7),
			Vector2(at.x - extent.x * 0.5, symbol.position.y - 7 - extent.y)]
		for candidate: Vector2 in candidates:
			var rect := Rect2(candidate, extent)
			if not inset.encloses(rect):
				continue
			var blocked: bool = false
			for reserved: Rect2 in occupied:
				if reserved.intersects(rect.grow(2.0)):
					blocked = true
					break
			if not blocked:
				var leader_to: Vector2 = at.clamp(rect.position, rect.end)
				var leader_from: Vector2 = leader_to.clamp(symbol.position, symbol.end)
				if not minimap and not _paper_leader_clear(leader_from, leader_to, symbol, rect, occupied, labels):
					continue
				labels.append({"id": id, "title": title, "rect": rect, "leader_from": leader_from, "leader_to": leader_to})
				occupied.append(rect.grow(2.0))
				break
	return lettering

## Paper leaders are cardinal, so their padded bounding box is the exact
## conservative corridor. Coincident symbol bounds share the same origin.
func _paper_leader_clear(a: Vector2, b: Vector2, symbol: Rect2, label: Rect2, occupied: Array[Rect2], labels: Array[Dictionary]) -> bool:
	var corridor: Rect2 = Rect2(a, Vector2.ZERO).expand(b).grow(0.5)
	for reserved: Rect2 in occupied:
		if reserved != symbol and reserved.intersects(corridor):
			return false
	for previous: Dictionary in labels:
		var previous_corridor: Rect2 = Rect2(previous.leader_from, Vector2.ZERO).expand(previous.leader_to).grow(0.5)
		if previous_corridor.intersects(corridor) or previous_corridor.intersects(label.grow(1.0)):
			return false
	return true


## Fit known-place names inside both viewports, even at the minimap edges.
func poi_label_rect(at: Vector2, title: String) -> Rect2:
	var inset: Rect2 = map_content_rect.grow(-2.0)
	var measured: float = get_theme_default_font().get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, 9).x if minimap or _handwriting == null else _handwriting.measure_label(title, 7.5).x
	var width: float = minf(measured, inset.size.x)
	var position: Vector2 = at + Vector2(7, -6)
	if position.x + width > inset.end.x:
		position.x = at.x - 7 - width
		if position.x < inset.position.x:
			position.x = at.x - width * 0.5
			position.y = at.y + 9
			if position.y + 12 > inset.end.y:
				position.y = at.y - 19
	position = position.clamp(inset.position, inset.end - Vector2(width, 12))
	return Rect2(position, Vector2(width, 12))

func _poi_icon(canvas: CanvasItem, at: Vector2, color: Color) -> void:
	canvas.draw_rect(Rect2(at + Vector2(-3, 0), Vector2(6, 5)), color, false, 1.0)
	canvas.draw_polyline(PackedVector2Array([at + Vector2(-4, 0), at + Vector2(0, -4), at + Vector2(4, 0)]), color, 1.0)

func _waypoint_icon(canvas: CanvasItem, at: Vector2) -> void:
	var tint: Color = GOLD if minimap else Color("386882")
	canvas.draw_line(at - Vector2(4, 0), at + Vector2(4, 0), tint, 1.5)
	canvas.draw_line(at - Vector2(0, 4), at + Vector2(0, 4), tint, 1.5)

func _world_rect(rect: Rect2, color: Color, filled: bool) -> void:
	var points: PackedVector2Array = PackedVector2Array([world_to_map(rect.position), world_to_map(Vector2(rect.end.x, rect.position.y)), world_to_map(rect.end), world_to_map(Vector2(rect.position.x, rect.end.y))])
	if minimap and not _projected_bounds(points).grow(1.0).intersects(map_content_rect):
		return
	if filled:
		_canvas.draw_colored_polygon(points, color)
	else:
		points.append(points[0])
		_canvas.draw_polyline(points, color, 1.2 if minimap else 1.0, true)

func _text(canvas: CanvasItem, at: Vector2, value: String, color: Color, font_size: int, width: float = -1.0) -> void:
	canvas.draw_string(get_theme_default_font(), at, value, HORIZONTAL_ALIGNMENT_LEFT, width, font_size, color)

func _rotates() -> bool:
	return model != null and model.get("minimap_rotates") == true

func replace_selected_waypoint(index: int) -> void:
	if not replacement_pending or not has_pending_destination or model == null or not has_physical_map:
		return
	if model.has_method("replace_waypoint") and model.replace_waypoint(index, pending_destination):
		_clear_pending()
	refresh()

func _draw_paper_edges() -> void:
	if _paper_texture != null:
		draw_texture_rect(_paper_texture, Rect2(Vector2.ZERO, size), false)
	for i: int in range(95):
		var x: float = 5 + fposmod(i * 73.73, size.x - 10)
		var y: float = 4 + fposmod(i * 41.31, 16)
		var tone := Color(0.36, 0.26, 0.13, 0.08 + fposmod(i * 0.13, 0.13))
		draw_line(Vector2(x, y), Vector2(x + 3, y + 1), tone)
		draw_line(Vector2(x, size.y - y), Vector2(x + 4, size.y - y - 1), tone)
	for i: int in range(24):
		var y: float = 8 + i * 13.0
		draw_line(Vector2(4, y), Vector2(18, y + 5), Color(0.4, 0.3, 0.2, 0.17))
		draw_line(Vector2(size.x - 15, y), Vector2(size.x - 3, y + 3), Color(0.4, 0.3, 0.2, 0.17))

func _draw_world_stroke(stroke: Variant, color: Color, width: float = -1.0) -> void:
	if not (stroke is Array or stroke is PackedVector2Array) or stroke.size() < 2:
		return
	var points := PackedVector2Array()
	for value: Variant in stroke:
		if value is Vector2: points.append(world_to_map(value))
	if points.size() < 2: return
	if minimap:
		if not _projected_bounds(points).grow(2.0).intersects(map_content_rect):
			return
	# One fine stroke on paper keeps close parallel curbs and crossings legible.
	# Never join, erase or extrapolate recorded curb segments.
	_canvas.draw_polyline(points, color, width if width > 0.0 else (1.2 if minimap else 0.8), true)

func _projected_bounds(points: PackedVector2Array) -> Rect2:
	var bounds := Rect2(points[0], Vector2.ZERO)
	for point: Vector2 in points:
		bounds = bounds.expand(point)
	return bounds


## Merge only contiguous rectangles on the same row. Never fill a gap or
## combine different room records. The model's individual samples stay intact.
func get_interior_draw_areas(records: Array) -> Array[Rect2]:
	var areas: Array[Rect2] = []
	for record: Dictionary in records:
		var row_areas: Array[Rect2] = []
		row_areas.assign(record.areas)
		row_areas.sort_custom(func(a: Rect2, b: Rect2) -> bool:
			if a.position.y != b.position.y:
				return a.position.y < b.position.y
			if a.size.y != b.size.y:
				return a.size.y < b.size.y
			return a.position.x < b.position.x)
		var merged: Array[Rect2] = []
		for area: Rect2 in row_areas:
			if not merged.is_empty():
				var previous: Rect2 = merged[-1]
				if previous.position.y == area.position.y and previous.size.y == area.size.y and previous.end.x == area.position.x:
					merged[-1] = previous.merge(area)
					continue
			merged.append(area)
		areas.append_array(merged)
	return areas


func _draw_interior(records: Array, color: Color) -> void:
	# Opaque, subdued visited patches avoid dark seams from repeated blending.
	# Walls use a separate brighter ink, and are drawn over the patches.
	var looted: bool = not records.is_empty() and bool(records[0].looted)
	var patch_ink: Color = INTERIOR_PATCH_INK.darkened(0.30) if looted else INTERIOR_PATCH_INK
	var wall_ink: Color = color if looted else INTERIOR_WALL_INK
	for area: Rect2 in get_interior_draw_areas(records):
		_world_rect(area, patch_ink, true)
	for record: Dictionary in records:
		for wall: PackedVector2Array in record.walls:
			_draw_world_stroke(wall, wall_ink, 1.6)


