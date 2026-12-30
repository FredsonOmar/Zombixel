extends CanvasLayer
## Root owns simulation/input policy. This layer only presents state and requests actions.
## panels_changed("") closes modal/map; only "skills" should pause campaign time.
signal panels_changed(tab: String)

const INK := Color("e5e4cf")
const MUTED := Color("a6b6a7")
const GOLD := Color("ecc684")
const NOTICE_DURATION_MSEC := 4000
const Layout = preload("res://codigo/interface/campaign_hud_layout.gd")
const Navigation = preload("res://codigo/interface/campaign_hud_navigation.gd")
const Copy = preload("res://dados/interface/textos_hud_campanha.gd")
const ITEM_NAMES := Copy.ITEM_NAMES
const TABS := Copy.TABS
const TREES := Copy.TREES

class DestinationCompass extends Control:
	var direction := Vector2.ZERO

	func update_arrow(next_direction: Vector2) -> void:
		if next_direction == Vector2.ZERO:
			if visible:
				visible = false
				direction = Vector2.ZERO
			return
		# Compare against the last requested drawing so small rotations accumulate.
		if visible and direction.is_equal_approx(next_direction):
			return
		direction = next_direction
		if not visible:
			visible = true
		queue_redraw()

	func _draw() -> void:
		var center := size * 0.5
		draw_circle(center, 19.0, Color("111f1af5"))
		draw_arc(center, 19.0, 0, TAU, 48, Color("465e50"), 1.0, true)
		var side := direction.orthogonal()
		var arrow := PackedVector2Array([center + direction * 13.0, center - direction * 9.0 + side * 7.0, center - direction * 4.0, center - direction * 9.0 - side * 7.0])
		draw_colored_polygon(arrow, Color("ecc684"))

var world
var seed_label: Label
var notice_label: Label
var minimap
var map_panel
var compass: DestinationCompass
var confirm_button: Button
var active_tab := ""
var status_panel: Panel
var help_panel: Panel
var modal: Panel
var body: Control
var footer: Label
var action_help_panel: Panel
var action_help_label: Label
var action_help_button: Button
var _blocked_action: Button
var status_label: Label
var conditions_label: Label
var help_label: Label
var warning_label: Label
var weapon_labels: Dictionary = {}
var inventory_counts: Dictionary = {}
var inventory_quantities: Dictionary = {}
var inventory_capacity_label: Label
var consume_buttons: Dictionary = {}
var transfer_buttons: Dictionary = {}
var status_fields: Dictionary = {}
var nav_buttons: Dictionary = {}
var pages: Dictionary = {}
var health_bar: ProgressBar
var food_bar: ProgressBar
var water_bar: ProgressBar
var stamina_bar: ProgressBar

var shelter_open_button: Button
var shelter_scroll: ScrollContainer
var shelter_list: VBoxContainer
var shelter_buttons: Dictionary = {}
var shelter_title_label: Label
var shelter_shared_label: Label
var shelter_progress_label: Label
var shelter_bed_label: Label
var shelter_reason_label: Label
var shelter_entry_label: Label
var shelter_recipe_label: Label
var shelter_abandon_label: Label
var _shelter_shortfall := ""
var _shelter_abandon_confirmation: Dictionary = {}

var _built := false
var inventory_rows: Dictionary = {}
var stock_rows: Dictionary = {}
var resource_filters := {"inventory": "all", "stock": "all"}
var resource_filter_buttons: Dictionary = {}
var resource_hide_empty := {"inventory": false, "stock": false}
var resource_empty_buttons: Dictionary = {}
const RESOURCE_SORT_NAMES := {"default": "Padrão", "name": "Nome A-Z", "quantity": "Quantidade", "category": "Categoria"}
var resource_sort := {"inventory": "default", "stock": "default"}
var resource_preferences_path := "user://campaign_resource_preferences_v1.json"
var resource_preferences_warning := ""
var resource_preferences_read_only := false
var resource_sort_buttons: Dictionary = {}
var resource_row_order: Dictionary = {}
var _resource_name_keys: Dictionary = {}
var resource_empty_labels: Dictionary = {}
var resource_filter_scrolls: Dictionary = {}
var quantity_inputs: Dictionary = {}
var stock_counts: Dictionary = {}
var stock_bag_quantities: Dictionary = {}
var stock_stored_quantities: Dictionary = {}
var withdraw_buttons: Dictionary = {}
var withdraw_kind := ""
var withdraw_quantity: SpinBox
var _withdraw_result := ""
var deposit_preview: Dictionary = {"accepted": {}, "excess": {}}
var deposit_receipt: Dictionary = {}
var _receipt_session
var select_all_button: Button
var clear_selection_button: Button
var review_scroll: ScrollContainer
var review_label: Label
var review_selected: Label
var review_accepted: Label
var review_excess: Label
var review_capacity: Label
var stock_title: Label
var _transfer_prepared := false
var _sync_quantities := false
var repair_buttons: Dictionary = {}
var upgrade_buttons: Dictionary = {}
var workshop_labels: Dictionary = {}
var expand_button: Button
var workshop_stock: Label
var address_input: LineEdit
var code_input: LineEdit
var port_input: SpinBox
var host_button: Button
var join_button: Button
var invite_button: Button
var disconnect_button: Button
var microphone_button: Button
var radio_button: Button
var voice_label: Label
var network_status: Label
var network_feedback := ""
var skill_buttons: Dictionary = {}
var skill_requirements: Dictionary = {}
var skill_lists: Dictionary = {}
var skill_tree_buttons: Dictionary = {}
var active_skill_tree := "combat"
var _skill_definitions: Dictionary = {}
var _skill_accept_button: Button
var modal_title: Label
var craft_map_button: Button
var craft_materials: Label
var craft_recipe_thumbnail: TextureRect
var item_icons: Dictionary = {}
var inventory_open_button: Button
var map_settings_button: Button
var minimap_orientation: OptionButton
var resource_reset_button: Button
var resource_reset_status: Label
var _map_access_denied := false
var details_visible := false
var details_button: Button
var close_button: Button
var state_label: Label
var ammo_label: Label
var _last_notice_text := ""
var _notice_until: int = 0

var ally_open_button: Button
var ally_scroll: ScrollContainer
var ally_list: VBoxContainer
var ally_provisional_label: Label
var ally_summary_label: Label
var ally_empty_label: Label
var ally_buttons: Dictionary = {}
var ally_rows: Dictionary = {}
var _ally_ids: Array[String] = []

func _process(_delta: float) -> void:
	if _built and world != null:
		_refresh_notice()

## Handle pad quantity editing before LineEdit can request a virtual keyboard.
func _input(event: InputEvent) -> void:
	if not _built or not modal.visible or not event is InputEventJoypadButton:
		return
	var focused := get_viewport().gui_get_focus_owner()
	if resource_filter_buttons.has(active_tab) and focused == resource_filter_buttons[active_tab] and event.button_index == JOY_BUTTON_X:
		get_viewport().set_input_as_handled()
		if event.pressed:
			_toggle_resource_empty(active_tab)
		return
	if active_tab != "stock":
		return
	if not withdraw_kind.is_empty() and focused == withdraw_quantity.get_line_edit():
		if event.button_index not in [JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_RIGHT, JOY_BUTTON_DPAD_UP, JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_X, JOY_BUTTON_A]:
			return
		get_viewport().set_input_as_handled()
		if not event.pressed:
			return
		match event.button_index:
			JOY_BUTTON_DPAD_LEFT: withdraw_quantity.value -= 1
			JOY_BUTTON_DPAD_RIGHT: withdraw_quantity.value += 1
			JOY_BUTTON_X: withdraw_quantity.value = 0
			JOY_BUTTON_DPAD_UP: _focus_deposit_shortcut()
			JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_A: review_scroll.grab_focus()
		return
	var kinds := _visible_resource_kinds("stock")
	for index in kinds.size():
		var spin: SpinBox = quantity_inputs[kinds[index]]
		if focused != spin.get_line_edit():
			continue
		if event.button_index not in [JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_RIGHT, JOY_BUTTON_DPAD_UP, JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_X, JOY_BUTTON_A]:
			return
		get_viewport().set_input_as_handled()
		if not event.pressed:
			return
		match event.button_index:
			JOY_BUTTON_DPAD_LEFT:
				spin.value = maxf(spin.min_value, spin.value - spin.step)
			JOY_BUTTON_DPAD_RIGHT:
				spin.value = minf(spin.max_value, spin.value + spin.step)
			JOY_BUTTON_X:
				spin.value = 0
			JOY_BUTTON_DPAD_UP:
				if index == 0:
					resource_filter_buttons.stock.grab_focus()
				else:
					quantity_inputs[kinds[index - 1]].get_line_edit().grab_focus()
			JOY_BUTTON_DPAD_DOWN:
				if index == kinds.size() - 1:
					review_scroll.grab_focus()
				else:
					quantity_inputs[kinds[index + 1]].get_line_edit().grab_focus()
			JOY_BUTTON_A:
				review_scroll.grab_focus()
		return

func _unhandled_input(event: InputEvent) -> void:
	if not _built or world == null or not event is InputEventJoypadButton:
		return
	if modal.visible:
		var available_tabs: Array = []
		for tab in nav_buttons:
			var button: Button = nav_buttons[tab]
			if Navigation.can_focus(button) and (tab != "allies" or _has_ally_api()):
				available_tabs.append(tab)
		var next_tab := Navigation.shoulder_tab(event, active_tab, available_tabs)
		if not next_tab.is_empty():
			get_viewport().set_input_as_handled()
			if next_tab != active_tab:
				show_tab(next_tab)
			return
	var shortcut := Navigation.panel_shortcut(event, active_tab)
	if not shortcut.is_empty():
		get_viewport().set_input_as_handled()
		if shortcut == "close":
			close_panels()
		else:
			show_tab(shortcut)
			if shortcut == "map" and active_tab == "map":
				map_panel.start_controller()
		return
	if active_tab == "map" and map_panel != null and map_panel.handle_controller(event):
		get_viewport().set_input_as_handled()
	elif modal.visible and event.pressed and not Navigation.can_focus(get_viewport().gui_get_focus_owner()):
		_focus_modal(false)
		get_viewport().set_input_as_handled()

func _show_notice(text: String) -> void:
	notice_label.text = text
	_notice_until = Time.get_ticks_msec() + NOTICE_DURATION_MSEC
	notice_label.visible = not text.is_empty()

func _refresh_notice() -> void:
	var source := str(world.notice_text)
	if source != _last_notice_text:
		_last_notice_text = source
		_map_access_denied = false
		_show_notice(source)
	if _map_access_denied and _has_carried_map():
		_map_access_denied = false
		notice_label.text = source
		_notice_until = 0
	# Never erase root information or restart a timer for an unchanged notice.
	notice_label.visible = not notice_label.text.is_empty() and Time.get_ticks_msec() < _notice_until and not _shelter_notice_in_view()

func _shelter_notice_in_view() -> bool:
	if active_tab != "shelter":
		return false
	var view := shelter_scroll.get_global_rect()
	if notice_label.text == Copy.BED_CRAFTED:
		return shelter_reason_label.is_visible_in_tree() and shelter_reason_label.text.contains(Copy.BED_CRAFTED) and view.encloses(shelter_reason_label.get_global_rect())
	if _shelter_shortfall.is_empty() or notice_label.text != _shelter_shortfall:
		return false
	for label: Label in [shelter_entry_label, shelter_reason_label]:
		if label.is_visible_in_tree() and label.text.contains(_shelter_shortfall) and view.encloses(label.get_global_rect()):
			return true
	return false

func _is_developer_mode() -> bool:
	return world != null and world.has_method("is_developer_mode") and world.is_developer_mode()

## The campaign routes F1 to this presentation action.
func set_details_visible(enabled: bool) -> void:
	details_visible = enabled
	refresh()

func toggle_details() -> void:
	set_details_visible(not details_visible)

func _refresh_details() -> void:
	status_panel.size.y = Layout.STATUS_EXPANDED_HEIGHT if details_visible else Layout.STATUS_COMPACT_HEIGHT
	conditions_label.visible = details_visible
	seed_label.visible = details_visible
	help_panel.visible = details_visible
	details_button.text = "DEV · F1 detalhes" if _is_developer_mode() else "F1 detalhes"
	details_button.tooltip_text = "Ocultar detalhes [F1]" if details_visible else "Mostrar detalhes [F1]"
	state_label.position.y = 68 if details_visible else 36
	warning_label.position.y = 90 if details_visible else 58

func _refresh_critical_state() -> void:
	var record: Dictionary = world.local_record()
	var status: String = record.get("status", "active")
	if world.finished:
		state_label.text = "CAMPANHA ENCERRADA · [N] reiniciar"
	elif status == "dead" or world.session.permadead:
		state_label.text = "FATAL · morte definitiva"
	elif status == "downed":
		state_label.text = "CAÍDO · aliado: segure [F]"
	elif status == "waiting":
		state_label.text = "AGUARDANDO RETORNO · [Enter]"
	elif world.paused:
		state_label.text = "PAUSA · [Esc] continuar"
	elif record.get("sleeping", false):
		state_label.text = "DORMINDO · [T] acordar"
	elif world.session.health > 0.0 and (world.session.hunger <= 0.0 or world.session.thirst <= 0.0):
		if world.session.hunger <= 0.0 and world.session.thirst <= 0.0:
			state_label.text = "FOME E SEDE · perdendo saúde"
		elif world.session.thirst <= 0.0:
			state_label.text = "SEDE · perdendo saúde"
		else:
			state_label.text = "FOME · perdendo saúde"
	else:
		state_label.text = world.field_hint() if active_tab.is_empty() and world.has_method("field_hint") else ""
	state_label.visible = not state_label.text.is_empty() and active_tab.is_empty()
	ammo_label.text = "%d/4" % world.combat.magazine if world.combat != null else ""
	ammo_label.visible = not details_visible and world.combat != null and world.session.has_weapon("firearm") and active_tab.is_empty() and not world.finished and not world.session.permadead and status == "active"

func _style(color: Color, border: Color = Color("465e50")) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = color
	style.border_color = border
	style.set_border_width_all(1)
	style.set_corner_radius_all(3)
	return style

func _focus_style() -> StyleBoxFlat:
	# A ring, not a fill: keyboard/controller focus must not obscure selection.
	var style := _style(Color.TRANSPARENT, GOLD)
	style.draw_center = false
	style.set_border_width_all(2)
	return style

func _panel(parent: Node, at: Vector2, dimensions: Vector2) -> Panel:
	var panel := Panel.new()
	parent.add_child(panel)
	panel.position = at
	panel.size = dimensions
	panel.add_theme_stylebox_override("panel", _style(Color("111f1af5")))
	return panel

func _label(parent: Node, at: Vector2, dimensions: Vector2, text: String = "", font_size: int = 11) -> Label:
	var label := Label.new()
	parent.add_child(label)
	label.position = at
	label.size = dimensions
	label.text = text
	label.clip_text = true
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", INK)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return label

func _button(parent: Node, at: Vector2, dimensions: Vector2, text: String, action: Callable) -> Button:
	var button := Button.new()
	parent.add_child(button)
	button.position = at
	button.size = dimensions
	button.text = text
	button.clip_text = true
	button.tooltip_text = text
	button.add_theme_font_size_override("font_size", 11)
	button.add_theme_color_override("font_color", INK)
	button.add_theme_stylebox_override("normal", _style(Color("283e32")))
	button.add_theme_stylebox_override("hover", _style(Color("3b5744"), GOLD))
	button.add_theme_stylebox_override("pressed", _style(Color("10281d"), GOLD))
	button.add_theme_stylebox_override("focus", _focus_style())
	button.add_theme_stylebox_override("disabled", _style(Color("192720")))
	button.add_theme_color_override("font_disabled_color", MUTED)
	for state in ["font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		button.add_theme_color_override(state, INK)
	button.pressed.connect(action)
	return button

func _select_button(button: Button, selected: bool) -> void:
	# Keep a thicker bottom edge even when focus moves to another control.
	var normal := _style(Color("344b39"), GOLD) if selected else _style(Color("283e32"))
	var hover := _style(Color("3b5744"), GOLD)
	var pressed := _style(Color("10281d"), GOLD)
	for style in [normal, hover, pressed]:
		style.border_width_bottom = 3 if selected else 1
	button.add_theme_stylebox_override("normal", normal)
	button.add_theme_stylebox_override("hover", hover)
	button.add_theme_stylebox_override("pressed", pressed)
	var text_color: Color = GOLD if selected else INK
	for state in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		button.add_theme_color_override(state, text_color)

## Action importance is presentation only; permission and focus remain independent.
func _action_role(button: Button, role: String) -> void:
	if button.get_meta("visual_action_role", "") == role:
		return
	button.set_meta("visual_action_role", role)
	var edge := Color("a6d8b0")
	var fill := Color("25443d")
	var hover_fill := Color("30574b")
	var pressed_fill := Color("203a33")
	var width := 3
	if role == "caution":
		edge = GOLD
		fill = Color("342e23")
		hover_fill = Color("473c29")
		pressed_fill = Color("2b251c")
		width = 2
	elif role in ["danger", "danger_confirm"]:
		edge = Color("f2a69b")
		fill = Color("38282a") if role == "danger" else Color("713c3a")
		hover_fill = Color("543335") if role == "danger" else Color("804542")
		pressed_fill = Color("302123") if role == "danger" else Color("633331")
		width = 2
	var normal := _style(fill, edge)
	var hover := _style(hover_fill, edge)
	var pressed := _style(pressed_fill, edge)
	for style in [normal, hover, pressed]:
		if role == "primary":
			style.border_width_left = width
		else:
			style.set_border_width_all(width)
	button.add_theme_stylebox_override("normal", normal)
	button.add_theme_stylebox_override("hover", hover)
	button.add_theme_stylebox_override("pressed", pressed)
	var text_color := INK if role == "danger_confirm" else edge
	for state in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		button.add_theme_color_override(state, text_color)

## Keep the explanation and the displayed permission in sync, without changing root authority.
func _action_feedback(button: Button, description: String, reason: String = "") -> void:
	button.disabled = not reason.is_empty()
	button.tooltip_text = description if reason.is_empty() else description + "\nIndisponível: " + reason
	button.set_meta("action_description", description.get_slice("\n", 0))
	button.set_meta("action_reason", reason)

func _visible_action_buttons() -> Array[Button]:
	var candidates: Array = []
	match active_tab:
		"inventory":
			candidates = consume_buttons.values() + transfer_buttons.values()
		"stock":
			candidates = withdraw_buttons.values() + [select_all_button, clear_selection_button, confirm_button]
		"craft":
			candidates = [craft_map_button]
		"workshop":
			candidates = repair_buttons.values() + upgrade_buttons.values() + [expand_button]
		"skills":
			candidates = skill_buttons.values()
		"shelter":
			candidates = shelter_buttons.values()
		"allies":
			for id in _ally_ids:
				candidates.append_array(ally_buttons[id].values())
		"network":
			candidates = [host_button, join_button, invite_button, disconnect_button, microphone_button, radio_button]
		"settings":
			candidates = [minimap_orientation, resource_reset_button]
	var result: Array[Button] = []
	for button in candidates:
		if button.is_visible_in_tree() and button.has_meta("action_description"):
			result.append(button)
	return result

func _blocked_actions() -> Array[Button]:
	var result: Array[Button] = []
	for button in _visible_action_buttons():
		if button.disabled and not String(button.get_meta("action_reason", "")).is_empty():
			result.append(button)
	return result

func _cycle_blocked_action() -> void:
	var blocked := _blocked_actions()
	if not blocked.is_empty():
		_blocked_action = blocked[(blocked.find(_blocked_action) + 1) % blocked.size()]
	_refresh_action_help()

func _refresh_action_help() -> void:
	if not _built:
		return
	var actions := _visible_action_buttons()
	action_help_panel.visible = modal.visible and (not actions.is_empty() or resource_filter_buttons.has(active_tab))
	help_panel.visible = details_visible and not action_help_panel.visible
	if not action_help_panel.visible:
		_blocked_action = null
		action_help_label.text = ""
		action_help_label.tooltip_text = ""
		return
	var blocked := _blocked_actions()
	if not blocked.has(_blocked_action):
		_blocked_action = blocked.front() if not blocked.is_empty() else null
	action_help_button.disabled = blocked.is_empty()
	action_help_button.text = "Motivos %d/%d ›" % [blocked.find(_blocked_action) + 1, blocked.size()] if not blocked.is_empty() else "Sem bloqueios"
	var focused := get_viewport().gui_get_focus_owner()
	if resource_filter_buttons.get(active_tab) == focused and is_instance_valid(focused):
		action_help_label.text = "Categoria: esquerda/direita ou A; X alterna vazios.\nCima: ordem. Baixo: itens visíveis."
	elif resource_sort_buttons.get(active_tab) == focused and is_instance_valid(focused):
		action_help_label.text = "Ordem: esquerda/direita ou A. Baixo: categoria.\nQuantidade: maior primeiro" + (" (mochila + depósito)." if active_tab == "stock" else " (mochila).")
	elif resource_empty_buttons.get(active_tab) == focused and is_instance_valid(focused):
		action_help_label.text = "A: mostrar/ocultar zerados. Esquerda: categoria.\nBaixo: itens visíveis. Filtros não transferem."
	elif active_tab == "stock" and not withdraw_kind.is_empty() and focused == withdraw_quantity.get_line_edit():
		action_help_label.text = "Retirada: esquerda/direita ajustam; X zera.\nCima: atalhos. A/baixo: revisar."
	elif active_tab == "stock" and focused is LineEdit and quantity_inputs.values().any(func(spin): return spin.get_line_edit() == focused):
		action_help_label.text = "Controle: esquerda/direita ajustam; X zera.\nCima/baixo: itens. A: revisar."
	elif active_tab == "stock" and focused == review_scroll:
		action_help_label.text = "Ler detalhes: cima/baixo rolam.\nEsq.: itens visíveis. Dir.: sair. No topo, cima: atalhos."
	elif focused is Button and actions.has(focused) and not focused.disabled:
		action_help_label.text = String(focused.get_meta("action_description"))
	elif active_tab == "stock" and focused == nav_buttons.stock:
		action_help_label.text = "Baixo: ler detalhes da revisão. Tab: outros controles."
	elif _blocked_action != null:
		action_help_label.text = String(_blocked_action.get_meta("action_description")) + "\nIndisponível: " + String(_blocked_action.get_meta("action_reason")).replace("\n", " • ")
	else:
		action_help_label.text = "Ações disponíveis. Selecione uma para consultar."
	action_help_label.tooltip_text = action_help_label.text

func _bar(at: Vector2, color: Color) -> ProgressBar:
	var bar := ProgressBar.new()
	bar.show_percentage = false
	bar.add_theme_stylebox_override("background", _style(Color("253b30")))
	bar.add_theme_stylebox_override("fill", _style(color, color))
	status_panel.add_child(bar)
	bar.position = at
	bar.size = Vector2(116, 4)
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return bar

func _ready() -> void:
	_load_resource_preferences()
	layer = 4
	process_mode = Node.PROCESS_MODE_ALWAYS
	status_panel = _panel(self, Layout.STATUS.position, Layout.STATUS.size)
	status_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for i in range(4):
		var key: String = ["health", "hunger", "thirst", "stamina"][i]
		status_fields[key] = _label(status_panel, Vector2(12 + i * 126, 3), Vector2(116, 18))
	status_label = status_fields.health
	health_bar = _bar(Vector2(12, 24), Color("bd785f"))
	food_bar = _bar(Vector2(138, 24), Color("b8a362"))
	water_bar = _bar(Vector2(264, 24), Color("739da3"))
	stamina_bar = _bar(Vector2(390, 24), Color("91aa74"))
	conditions_label = _label(status_panel, Vector2(12, 32), Vector2(496, 28), "", 10)
	# Two 14px rows; default line spacing would silently hide the second row.
	conditions_label.add_theme_constant_override("line_spacing", 0)
	conditions_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	conditions_label.visible = false
	seed_label = _label(status_panel, Vector2(515, 29), Vector2(113, 31), "Seed —", 10)
	seed_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	seed_label.visible = false
	details_button = _button(status_panel, Vector2(514, 3), Vector2(116, 25), "F1 detalhes", toggle_details)
	details_button.add_theme_font_size_override("font_size", 10)
	details_button.focus_mode = Control.FOCUS_NONE
	help_panel = _panel(self, Layout.HELP.position, Layout.HELP.size)
	help_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	help_panel.visible = false
	help_label = _label(help_panel, Vector2(12, 3), Vector2(616, 35), Copy.HELP_PLAY, 10)
	notice_label = _label(self, Layout.NOTICE.position, Layout.NOTICE.size)
	notice_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	notice_label.add_theme_color_override("font_color", GOLD)
	notice_label.add_theme_constant_override("outline_size", 3)
	notice_label.add_theme_color_override("font_outline_color", Color("0c1711"))
	warning_label = _label(self, Vector2(18, 76), Vector2(485, 20), "", 10)
	warning_label.add_theme_color_override("font_color", GOLD)
	state_label = _label(self, Vector2(18, 36), Vector2(604, 20), "", 11)
	state_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	state_label.add_theme_color_override("font_color", GOLD)
	state_label.add_theme_constant_override("outline_size", 3)
	state_label.add_theme_color_override("font_outline_color", Color("0c1711"))
	ammo_label = _label(self, Vector2(570, 330), Vector2(54, 22), "", 12)
	ammo_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	ammo_label.add_theme_constant_override("outline_size", 3)
	ammo_label.add_theme_color_override("font_outline_color", Color("0c1711"))
	compass = DestinationCompass.new()
	add_child(compass)
	compass.position = Vector2(559, 186)
	compass.size = Vector2(40, 40)
	compass.mouse_filter = Control.MOUSE_FILTER_IGNORE
	compass.visible = false
	modal = _panel(self, Layout.MODAL.position, Layout.MODAL.size)
	modal_title = _label(modal, Layout.TITLE.position, Layout.TITLE.size, "SOBREVIVENTE  /  O mundo continua ativo", 12)
	close_button = _button(modal, Layout.CLOSE.position, Layout.CLOSE.size, "×", close_panels)
	close_button.tooltip_text = Copy.CLOSE_TOOLTIP
	var tab_index := 0
	for tab in TABS:
		var rect: Rect2 = Layout.tab_rect(tab_index)
		var button := _button(modal, rect.position, rect.size, TABS[tab], show_tab.bind(tab))
		button.add_theme_font_size_override("font_size", 10)
		button.tooltip_text = Copy.TAB_NAVIGATION_TOOLTIP
		nav_buttons[tab] = button
		tab_index += 1
	Navigation.connect_tab_row(nav_buttons.values())
	body = Control.new()
	modal.add_child(body)
	body.position = Layout.PAGE.position
	body.size = Layout.PAGE.size
	footer = _label(modal, Layout.FOOTER.position, Layout.FOOTER.size, "", 10)
	footer.add_theme_color_override("font_color", GOLD)
	for tab in TABS:
		var page := Control.new()
		body.add_child(page)
		page.size = body.size
		page.visible = false
		pages[tab] = page
	_build_inventory()
	_build_stock()
	_build_craft()
	_build_workshop()
	_build_shelter()
	_build_allies()
	_build_network()
	_build_skills()
	_build_map_settings()
	# Separate contextual strip; preserves the modal footer and world notices.
	action_help_panel = _panel(modal, Layout.ACTION_HELP.position, Layout.ACTION_HELP.size)
	action_help_label = _label(action_help_panel, Layout.ACTION_HELP_TEXT.position, Layout.ACTION_HELP_TEXT.size, "", 10)
	action_help_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	action_help_label.add_theme_constant_override("line_spacing", 0)
	action_help_button = _button(action_help_panel, Layout.ACTION_HELP_BUTTON.position, Layout.ACTION_HELP_BUTTON.size, "Motivos ›", _cycle_blocked_action)
	action_help_button.tooltip_text = "Consultar o próximo motivo de bloqueio, sem executar ações."
	action_help_panel.hide()
	get_viewport().gui_focus_changed.connect(func(_control): _refresh_action_help())
	modal.visible = false
	_built = true
	refresh()

func _scroll(parent: Node, at: Vector2, dimensions: Vector2) -> VBoxContainer:
	var scroll := ScrollContainer.new()
	parent.add_child(scroll)
	scroll.position = at
	scroll.size = dimensions
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = true
	var list := VBoxContainer.new()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", 4)
	scroll.add_child(list)
	return list

func _row(list: VBoxContainer, height: float = 27.0) -> Control:
	var row := Control.new()
	row.custom_minimum_size = Vector2(0, height)
	list.add_child(row)
	return row

## Counts are separate from item names so long names never hide availability.
func _quantity_label(parent: Node, at: Vector2, width: float) -> Label:
	var label := _label(parent, at, Vector2(width, 15), "", 10)
	label.size = Vector2(width, 15)
	return label

func _show_quantity(label: Label, prefix: String, count: int) -> void:
	label.text = prefix + str(count)
	label.add_theme_color_override("font_color", INK if count > 0 else MUTED)

func _show_capacity(label: Label, title: String, used: int, limit: int) -> void:
	var free := maxi(0, limit - used)
	var detail := "%d livres" % free
	if limit <= 0:
		detail = "indisponível"
	elif free == 0:
		detail = "cheio"
	label.text = "%s %d/%d slots • %s" % [title, used, limit, detail]
	label.add_theme_color_override("font_color", GOLD if free == 0 and limit > 0 else INK if limit > 0 else MUTED)

## Filters change presentation only; drafts and the authoritative inventory stay intact.
func _build_resource_filter(page_key: String, list: VBoxContainer) -> void:
	var scroll := list.get_parent() as ScrollContainer
	resource_filter_scrolls[page_key] = scroll
	var button := _button(pages[page_key], Vector2(0, 23), Vector2(190, 22), "", _cycle_resource_filter.bind(page_key, 1))
	resource_filter_buttons[page_key] = button
	button.gui_input.connect(_resource_filter_input.bind(page_key))
	button.add_theme_font_size_override("font_size", 10)
	var empty_button := _button(pages[page_key], Vector2(194, 23), Vector2(96, 22), "", _toggle_resource_empty.bind(page_key))
	empty_button.add_theme_font_size_override("font_size", 10)
	resource_empty_buttons[page_key] = empty_button
	empty_button.gui_input.connect(_resource_empty_input.bind(page_key))
	var sort_button := _button(pages[page_key], Vector2(194, 0), Vector2(96, 22), "", _cycle_resource_sort.bind(page_key, 1))
	sort_button.add_theme_font_size_override("font_size", 10)
	resource_sort_buttons[page_key] = sort_button
	sort_button.gui_input.connect(_resource_sort_input.bind(page_key))
	var capacity_label: Label = inventory_capacity_label if page_key == "inventory" else stock_title
	capacity_label.size.x = 190
	capacity_label.add_theme_font_size_override("font_size", 10)
	var empty_label := _label(_row(list, 44), Vector2.ZERO, Vector2(270, 42), "", 11)
	empty_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	empty_label.add_theme_color_override("font_color", MUTED)
	resource_empty_labels[page_key] = empty_label
	_update_resource_filter(page_key)

func _default_resource_preferences() -> void:
	for page_key in ["inventory", "stock"]:
		resource_filters[page_key] = "all"
		resource_hide_empty[page_key] = false
		resource_sort[page_key] = "default"

func _load_resource_preferences() -> void:
	resource_preferences_warning = ""
	resource_preferences_read_only = false
	_default_resource_preferences()
	if resource_preferences_path.is_empty() or not FileAccess.file_exists(resource_preferences_path):
		return
	var file := FileAccess.open(resource_preferences_path, FileAccess.READ)
	var parser := JSON.new()
	var valid := false
	if file != null:
		if file.get_length() <= 16384:
			valid = parser.parse(file.get_as_text()) == OK and parser.data is Dictionary
		file.close()
	if not valid:
		resource_preferences_warning = "Preferências inválidas; usando padrão."
		push_warning(resource_preferences_warning)
		return
	var data: Dictionary = parser.data
	if data.get("version", 1) != 1:
		resource_preferences_read_only = true
		resource_preferences_warning = "Versão incompatível; preferências apenas nesta sessão."
		push_warning(resource_preferences_warning)
		return
	for page_key in ["inventory", "stock"]:
		var page = data.get(page_key, {})
		if not page is Dictionary:
			continue
		var category = page.get("category", "all")
		var sort_mode = page.get("sort", "default")
		var hide_empty = page.get("hide_empty", false)
		if category is String and Copy.RESOURCE_CATEGORY_NAMES.has(category) and (category == "all" or ITEM_NAMES.keys().any(func(kind): return _resource_category(kind) == category)):
			resource_filters[page_key] = category
		if sort_mode is String and RESOURCE_SORT_NAMES.has(sort_mode):
			resource_sort[page_key] = sort_mode
		if hide_empty is bool:
			resource_hide_empty[page_key] = hide_empty

func _save_resource_preferences() -> void:
	if resource_preferences_path.is_empty() or resource_preferences_read_only:
		return
	var data := {"version": 1}
	for page_key in ["inventory", "stock"]:
		data[page_key] = {"category": resource_filters[page_key], "sort": resource_sort[page_key], "hide_empty": resource_hide_empty[page_key]}
	var temporary := resource_preferences_path + ".tmp"
	var file := FileAccess.open(temporary, FileAccess.WRITE)
	var error := FileAccess.get_open_error()
	if file != null:
		file.store_string(JSON.stringify(data, "\t"))
		file.flush()
		error = file.get_error()
		file.close()
	if error == OK:
		error = DirAccess.rename_absolute(temporary, resource_preferences_path)
	if error != OK:
		if FileAccess.file_exists(temporary):
			DirAccess.remove_absolute(temporary)
		resource_preferences_warning = "Preferências não salvas; usando apenas nesta sessão."
		push_warning(resource_preferences_warning)
		return
	resource_preferences_warning = ""

func _reset_resource_preferences() -> void:
	if not _built or not modal.visible or active_tab != "settings":
		return
	_default_resource_preferences()
	_save_resource_preferences()
	for page_key in ["inventory", "stock"]:
		_update_resource_filter(page_key)
		resource_filter_scrolls[page_key].scroll_vertical = 0
	resource_reset_status.text = "Padrões restaurados e salvos." if resource_preferences_warning.is_empty() and not resource_preferences_path.is_empty() else "Padrões restaurados nesta sessão."
	resource_reset_status.tooltip_text = resource_preferences_warning if not resource_preferences_warning.is_empty() else resource_reset_status.text
	_refresh_action_help()

func _resource_reset_input(event: InputEvent, from_orientation: bool) -> void:
	if active_tab != "settings" or not modal.visible:
		return
	var source: Control = minimap_orientation if from_orientation else resource_reset_button
	if not source.has_focus():
		return
	if from_orientation and (event.is_action_pressed("ui_right") or event.is_action_pressed("ui_down")):
		resource_reset_button.grab_focus()
	elif not from_orientation and (event.is_action_pressed("ui_left") or event.is_action_pressed("ui_up")):
		minimap_orientation.grab_focus()
	else:
		return
	source.accept_event()

func _resource_category(kind: String) -> String:
	for category in Copy.RESOURCE_CATEGORIES:
		if kind in Copy.RESOURCE_CATEGORIES[category]:
			return category
	return "other"

func _resource_rows(page_key: String) -> Dictionary:
	return inventory_rows if page_key == "inventory" else stock_rows

func _visible_resource_kinds(page_key: String) -> Array:
	var result: Array = []
	var category: String = resource_filters[page_key]
	for kind in _ordered_resource_kinds(page_key):
		if (category == "all" or _resource_category(kind) == category) and (not resource_hide_empty[page_key] or _resource_has_units(page_key, kind)):
			result.append(kind)
	return result

# The list order never changes ITEM_NAMES, the draft dictionary or deposit priority.
func _resource_name_key(kind: String) -> String:
	if _resource_name_keys.has(kind):
		return _resource_name_keys[kind]
	var name_key := String(ITEM_NAMES.get(kind, kind)).to_lower()
	for pair in [["áàâãä", "a"], ["éêèë", "e"], ["íìîï", "i"], ["óôõòö", "o"], ["úùûü", "u"], ["ç", "c"]]:
		for letter in String(pair[0]):
			name_key = name_key.replace(letter, pair[1])
	_resource_name_keys[kind] = name_key
	return name_key

func _resource_quantity(page_key: String, kind: String) -> int:
	if world == null or world.session == null:
		return 0
	var s = world.session
	return int(s.inventory.get(kind, 0)) + (int(s.stash.get(kind, 0)) if page_key == "stock" else 0)

func _resource_less(a: String, b: String, page_key: String) -> bool:
	match resource_sort[page_key]:
		"quantity":
			var count_a := _resource_quantity(page_key, a)
			var count_b := _resource_quantity(page_key, b)
			if count_a != count_b:
				return count_a > count_b
		"category":
			var categories := Copy.RESOURCE_CATEGORY_NAMES.keys()
			var category_a := categories.find(_resource_category(a))
			var category_b := categories.find(_resource_category(b))
			if category_a != category_b:
				return category_a < category_b
	var name_a := _resource_name_key(a)
	var name_b := _resource_name_key(b)
	return a < b if name_a == name_b else name_a < name_b

func _ordered_resource_kinds(page_key: String) -> Array:
	var kinds := _resource_rows(page_key).keys()
	if resource_sort[page_key] != "default":
		kinds.sort_custom(_resource_less.bind(page_key))
	return kinds

func _apply_resource_order(page_key: String) -> void:
	var kinds := _ordered_resource_kinds(page_key)
	if resource_row_order.get(page_key, []) == kinds:
		return
	resource_row_order[page_key] = kinds
	var rows := _resource_rows(page_key)
	var focused := get_viewport().gui_get_focus_owner()
	for index in kinds.size():
		var row: Control = rows[kinds[index]]
		if row.get_index() != index:
			row.get_parent().move_child(row, index)
		if active_tab == page_key and is_instance_valid(focused) and row.is_ancestor_of(focused) and row.visible:
			_ensure_sorted_focus_visible.call_deferred(page_key, focused)

func _ensure_sorted_focus_visible(page_key: String, focused: Control) -> void:
	if active_tab == page_key and is_instance_valid(focused) and focused.has_focus() and focused.is_visible_in_tree():
		resource_filter_scrolls[page_key].ensure_control_visible(focused)

func _cycle_resource_sort(page_key: String, direction: int) -> void:
	if not _built or active_tab != page_key or not modal.visible:
		return
	var modes := RESOURCE_SORT_NAMES.keys()
	resource_sort[page_key] = modes[posmod(modes.find(resource_sort[page_key]) + direction, modes.size())]
	_save_resource_preferences()
	_update_resource_filter(page_key)
	resource_filter_scrolls[page_key].scroll_vertical = 0
	_refresh_action_help()

func _resource_sort_input(event: InputEvent, page_key: String) -> void:
	var button: Button = resource_sort_buttons[page_key]
	if active_tab != page_key or not button.has_focus():
		return
	if event.is_action_pressed("ui_left"):
		_cycle_resource_sort(page_key, -1)
	elif event.is_action_pressed("ui_right"):
		_cycle_resource_sort(page_key, 1)
	elif event.is_action_pressed("ui_down"):
		resource_filter_buttons[page_key].grab_focus()
	elif event.is_action_pressed("ui_up"):
		nav_buttons[page_key].grab_focus()
	else:
		return
	button.accept_event()

func _solo_stored_provisions(kind: String) -> int:
	if world.authoritative and (world.network == null or not world.network.active) and world.session.has_method("accessible_provision_count"):
		return world.session.accessible_provision_count(kind)
	return 0

func _resource_has_units(page_key: String, kind: String) -> bool:
	if world == null or world.session == null:
		return false
	var s = world.session
	if int(s.inventory.get(kind, 0)) > 0:
		return true
	return int(s.stash.get(kind, 0)) > 0 if page_key == "stock" else _solo_stored_provisions(kind) > 0

func _toggle_resource_empty(page_key: String) -> void:
	if not _built or active_tab != page_key or not modal.visible:
		return
	resource_hide_empty[page_key] = not resource_hide_empty[page_key]
	_save_resource_preferences()
	_update_resource_filter(page_key)
	resource_filter_scrolls[page_key].scroll_vertical = 0
	if page_key == "stock":
		_refresh_stock()
	else:
		_refresh_action_help()

func _resource_empty_input(event: InputEvent, page_key: String) -> void:
	var button: Button = resource_empty_buttons[page_key]
	if active_tab != page_key or not button.has_focus():
		return
	if event.is_action_pressed("ui_left") or event.is_action_pressed("ui_right"):
		resource_filter_buttons[page_key].grab_focus()
	elif event.is_action_pressed("ui_down"):
		_focus_first_resource(page_key)
	elif event.is_action_pressed("ui_up"):
		resource_sort_buttons[page_key].grab_focus()
	else:
		return
	button.accept_event()

func _update_resource_filter(page_key: String) -> void:
	var rows := _resource_rows(page_key)
	_apply_resource_order(page_key)
	var visible_kinds := _visible_resource_kinds(page_key)
	var button: Button = resource_filter_buttons[page_key]
	var focused := get_viewport().gui_get_focus_owner()
	for kind in rows:
		var row: Control = rows[kind]
		if not visible_kinds.has(kind) and is_instance_valid(focused) and row.is_ancestor_of(focused):
			button.grab_focus()
		row.visible = visible_kinds.has(kind)
	button.text = "%s (%d/%d) ›" % [Copy.RESOURCE_CATEGORY_NAMES[resource_filters[page_key]], visible_kinds.size(), rows.size()]
	button.tooltip_text = "Categoria: " + String(Copy.RESOURCE_CATEGORY_NAMES[resource_filters[page_key]]) + "\nClique/A: próxima. Esquerda/direita: escolher. X: alternar vazios."
	var empty_button: Button = resource_empty_buttons[page_key]
	empty_button.text = "Só disponíveis" if resource_hide_empty[page_key] else "Com vazios"
	empty_button.tooltip_text = "Exibindo apenas recursos com unidades. Clique/A para mostrar todos." if resource_hide_empty[page_key] else "Exibindo também recursos zerados. Clique/A para ocultar vazios."
	var sort_button: Button = resource_sort_buttons[page_key]
	sort_button.text = "Ordem: " + String(RESOURCE_SORT_NAMES[resource_sort[page_key]]) if resource_sort[page_key] == "default" else String(RESOURCE_SORT_NAMES[resource_sort[page_key]]) + " ›"
	sort_button.tooltip_text = "Ordenação: " + String(RESOURCE_SORT_NAMES[resource_sort[page_key]]) + "\nClique/A ou esquerda/direita para mudar. Quantidade: maior primeiro" + (" (mochila + depósito)." if page_key == "stock" else " (mochila).") + "\nA ordem não altera a prioridade de depósito."
	for control in [button, empty_button, sort_button]:
		control.tooltip_text += "\nPreferências locais salvas automaticamente." if resource_preferences_warning.is_empty() else "\n" + resource_preferences_warning
	var empty_label: Label = resource_empty_labels[page_key]
	empty_label.get_parent().visible = visible_kinds.is_empty()
	empty_label.text = "Nenhum recurso disponível nesta categoria.\nAltere a categoria ou mostre os vazios."

func _cycle_resource_filter(page_key: String, direction: int) -> void:
	if not _built or active_tab != page_key or not modal.visible:
		return
	var categories: Array = ["all"]
	for category in Copy.RESOURCE_CATEGORY_NAMES:
		if category != "all" and _resource_rows(page_key).keys().any(func(kind): return _resource_category(kind) == category):
			categories.append(category)
	resource_filters[page_key] = categories[posmod(categories.find(resource_filters[page_key]) + direction, categories.size())]
	_save_resource_preferences()
	_update_resource_filter(page_key)
	resource_filter_scrolls[page_key].scroll_vertical = 0
	if page_key == "stock":
		_refresh_stock()
	else:
		_refresh_action_help()

func _focus_first_resource(page_key: String) -> void:
	for kind in _visible_resource_kinds(page_key):
		var target: Control
		if page_key == "stock":
			target = quantity_inputs[kind].get_line_edit() if withdraw_kind.is_empty() else withdraw_buttons[kind]
		else:
			target = consume_buttons.get(kind)
			if not Navigation.can_focus(target):
				target = transfer_buttons[kind]
		if Navigation.can_focus(target):
			target.grab_focus()
			return
	if page_key == "stock":
		review_scroll.grab_focus()
	else:
		resource_empty_buttons[page_key].grab_focus()

func _resource_filter_input(event: InputEvent, page_key: String) -> void:
	var button: Button = resource_filter_buttons[page_key]
	if active_tab != page_key or not button.has_focus():
		return
	if event.is_action_pressed("ui_left"):
		_cycle_resource_filter(page_key, -1)
	elif event.is_action_pressed("ui_right"):
		_cycle_resource_filter(page_key, 1)
	elif event.is_action_pressed("ui_down"):
		_focus_first_resource(page_key)
	elif event.is_action_pressed("ui_up"):
		resource_sort_buttons[page_key].grab_focus()
	else:
		return
	button.accept_event()

func _build_inventory() -> void:
	var page: Control = pages.inventory
	inventory_capacity_label = _label(page, Vector2.ZERO, Vector2(282, 18), "", 11)
	var items := _scroll(page, Vector2(0, 48), Vector2(290, 96))
	for kind in ITEM_NAMES:
		var row := _row(items, 34.0)
		inventory_rows[kind] = row
		var inset: float = 0
		if kind in ["paper", "pencil", "pen", "map"]:
			item_icons[kind] = _item_icon(row, Vector2(0, 1), Vector2(24, 24), "res://assets/cartography/" + str(kind) + ".svg")
			inset = 28
		inventory_counts[kind] = _label(row, Vector2(inset, 0), Vector2(150 - inset, 17), ITEM_NAMES[kind], 11)
		inventory_counts[kind].size = Vector2(150 - inset, 17)
		inventory_quantities[kind] = _quantity_label(row, Vector2(inset, 17), 150 - inset)
		if kind in ["food", "water", "medicine", "cure"]:
			consume_buttons[kind] = _button(row, Vector2(154, 5), Vector2(48, 25), "Usar", _invoke.bind("consume", [kind]))
		transfer_buttons[kind] = _button(row, Vector2(207, 5), Vector2(64, 25), "Passar 1", _invoke.bind("transfer_nearest", [kind]))
	_build_resource_filter("inventory", items)
	_label(page, Vector2(306, 0), Vector2(274, 18), "ARMAS EQUIPADAS • fora dos slots", 10)
	weapon_labels.melee = _label(page, Vector2(306, 23), Vector2(274, 48))
	weapon_labels.firearm = _label(page, Vector2(306, 75), Vector2(274, 48))
	_label(page, Vector2(306, 126), Vector2(274, 18), "Passar: aliado próximo • 1 unidade por ação", 10)

func _invoke(method: String, arguments: Array = []) -> void:
	if world == null or not world.has_method(method):
		push_error("Campaign HUD: root callback missing: " + method)
		if notice_label != null:
			_refresh_notice()
			_show_notice("Ação indisponível: callback " + method)
		return
	world.callv(method, arguments)
	refresh()

func _build_craft() -> void:
	var page: Control = pages.craft
	var card := _panel(page, Vector2.ZERO, Vector2(580, 140))
	craft_recipe_thumbnail = _item_icon(card, Vector2(8, 7), Vector2(98, 72), "res://assets/cartography/recipe.svg")
	_label(card, Vector2(118, 11), Vector2(450, 23), Copy.CRAFT_MAP_TITLE, 13)
	_label(card, Vector2(118, 38), Vector2(450, 20), Copy.CRAFT_MAP_RECIPE, 11)
	craft_materials = _label(card, Vector2(12, 75), Vector2(550, 18), "", 10)
	_label(card, Vector2(12, 103), Vector2(363, 20), Copy.CRAFT_MAP_USE, 10)
	craft_map_button = _button(card, Vector2(387, 98), Vector2(180, 28), Copy.CRAFT_MAP_ACTION, _invoke.bind("craft_map", []))
	_action_role(craft_map_button, "primary")
	craft_map_button.tooltip_text = Copy.CRAFT_MAP_TOOLTIP

func _item_icon(parent: Node, at: Vector2, dimensions: Vector2, path: String) -> TextureRect:
	var icon := TextureRect.new()
	parent.add_child(icon)
	icon.position = at
	icon.size = dimensions
	icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if ResourceLoader.exists(path): icon.texture = load(path)
	return icon

func _build_map_settings() -> void:
	var page := Control.new()
	body.add_child(page)
	page.size = body.size
	page.visible = false
	pages.settings = page
	_label(page, Vector2(12, 10), Vector2(280, 23), "MINIMAPA", 13)
	_label(page, Vector2(12, 43), Vector2(280, 20), "Orientação pessoal · salva com o personagem", 11)
	minimap_orientation = OptionButton.new()
	page.add_child(minimap_orientation)
	minimap_orientation.position = Vector2(12, 75)
	minimap_orientation.size = Vector2(270, 30)
	minimap_orientation.add_theme_font_size_override("font_size", 12)
	minimap_orientation.add_theme_stylebox_override("focus", _focus_style())
	minimap_orientation.add_item("Girar com o personagem")
	minimap_orientation.add_item("Norte para cima")
	_action_feedback(minimap_orientation, "Orientação do minimapa: girar com o personagem ou manter o norte para cima. O mapa-múndi não muda.")
	minimap_orientation.item_selected.connect(func(index: int): _invoke("set_minimap_orientation", [index == 0]))
	var help := _label(page, Vector2(12, 113), Vector2(270, 36), "O mapa-múndi permanece sempre com o norte para cima.", 11)
	help.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_build_resource_reset(page, Vector2(310, 10))

func _build_resource_reset(parent: Control, at: Vector2) -> void:
	_label(parent, at, Vector2(256, 23), "Filtros e ordenação", 14)
	_label(parent, at + Vector2(0, 28), Vector2(256, 14), "Mochila e depósito: todos os recursos.", 10)
	_label(parent, at + Vector2(0, 43), Vector2(256, 14), "Com vazios e ordem padrão.", 10)
	resource_reset_button = _button(parent, at + Vector2(0, 62), Vector2(256, 26), "Restaurar filtros e ordem", _reset_resource_preferences)
	_action_feedback(resource_reset_button, "Restaura os filtros e a ordem da mochila e do depósito. Não altera recursos, minimapa ou saves.")
	resource_reset_status = _label(parent, at + Vector2(0, 94), Vector2(256, 28), "Apenas preferências locais.", 10)
	resource_reset_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	resource_reset_status.add_theme_color_override("font_color", MUTED)
	minimap_orientation.gui_input.connect(_resource_reset_input.bind(true))
	resource_reset_button.gui_input.connect(_resource_reset_input.bind(false))

func _refresh_craft() -> void:
	var s = world.session
	craft_materials.text = "NA MOCHILA  /  Papel ×%d • Lápis ×%d • Caneta ×%d • Mapa ×%d" % [s.inventory.get("paper", 0), s.inventory.get("pencil", 0), s.inventory.get("pen", 0), s.inventory.get("map", 0)]
	# Keep session authority for the normal recipe; reasons only explain a denial.
	var reason := ""
	if _is_developer_mode():
		craft_map_button.text = "Mapa disponível ✓" if _has_carried_map() else "Fabricar mapa · DEV"
		if s.permadead or s.health <= 0:
			reason = "Sobrevivente indisponível."
		elif _has_carried_map():
			reason = "Já existe um mapa na mochila."
		elif s.bag_count() >= s.capacity:
			reason = "Mochila cheia."
	else:
		craft_map_button.text = Copy.CRAFT_MAP_ACTION
		if not s.has_method("can_craft_map") or not s.can_craft_map():
			if s.permadead or s.health <= 0:
				reason = "Sobrevivente indisponível."
			elif not s.has_method("can_craft_map"):
				reason = "Receita indisponível nesta sessão."
			else:
				var missing: Array[String] = []
				if int(s.inventory.get("paper", 0)) <= 0:
					missing.append("papel")
				if int(s.inventory.get("pencil", 0)) <= 0 and int(s.inventory.get("pen", 0)) <= 0:
					missing.append("lápis ou caneta")
				if not missing.is_empty():
					reason = "Falta: " + " + ".join(missing) + "."
				elif s.bag_count() - 1 > s.capacity:
					reason = "Sem espaço para o resultado."
				else:
					reason = "Receita bloqueada pela sessão."
	var description := craft_map_button.text + (" • criação grátis" if _is_developer_mode() else " • " + Copy.CRAFT_MAP_RECIPE)
	_action_feedback(craft_map_button, description, reason)

func _build_workshop() -> void:
	var page: Control = pages.workshop
	workshop_stock = _label(page, Vector2.ZERO, Vector2(580, 20))
	workshop_stock.size.x = 426
	shelter_open_button = _button(page, Vector2(434, 0), Vector2(146, 23), "Abrigo [H] →", show_tab.bind("shelter"))
	for i in range(2):
		var kind: String = ["melee", "firearm"][i]
		var x: float = i * 296
		workshop_labels[kind] = _label(page, Vector2(x, 26), Vector2(280, 40))
		repair_buttons[kind] = _button(page, Vector2(x, 70), Vector2(280, 25), "", _invoke.bind("repair", [kind]))
		upgrade_buttons[kind] = _button(page, Vector2(x, 100), Vector2(280, 25), "", _invoke.bind("upgrade", [kind]))
	expand_button = _button(modal, Vector2(342, 209), Vector2(250, 24), "", _invoke.bind("expand_storage", []))
	expand_button.visible = false

func _build_shelter() -> void:
	var page := Control.new()
	body.add_child(page)
	page.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	page.visible = false
	pages.shelter = page
	shelter_list = _scroll(page, Vector2.ZERO, body.size)
	shelter_scroll = shelter_list.get_parent()
	shelter_scroll.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	shelter_list.add_theme_constant_override("separation", 3)
	shelter_title_label = _shelter_label(13)
	shelter_shared_label = _shelter_label()
	shelter_progress_label = _shelter_label()
	shelter_bed_label = _shelter_label()
	shelter_reason_label = _shelter_label()
	shelter_reason_label.add_theme_color_override("font_color", GOLD)
	shelter_reason_label.add_theme_constant_override("line_spacing", 0)
	_shelter_button_row({"craft_bed": "Fabricar cama", "place_bed": "Colocar cama", "pickup_bed": "Recolher cama"})
	_shelter_button_row({"activate_shelter": "Ativar abrigo"})
	_action_role(shelter_buttons.activate_shelter, "primary")
	# Reuse the existing action row; legacy fixtures retain exactly its old layout.
	ally_open_button = _button(shelter_buttons.activate_shelter.get_parent(), Vector2.ZERO, Vector2.ZERO, "Aliados NPC [J] →", show_tab.bind("allies"))
	ally_open_button.custom_minimum_size.y = 27
	ally_open_button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ally_open_button.visible = _has_ally_api()
	shelter_buttons.craft_bed.clip_text = false
	shelter_buttons.pickup_bed.clip_text = false
	shelter_recipe_label = _shelter_label()
	shelter_entry_label = _shelter_label()
	_shelter_button_row({"reinforce_entry": "Reforçar entrada • 1 sucata", "repair_barricade": "Reparar barricada"})
	shelter_abandon_label = _shelter_label()
	# Reserve the confirmation copy height so its button never jumps off the pointer.
	shelter_abandon_label.custom_minimum_size.y = 58
	_shelter_button_row({"abandon_shelter": "Abandonar abrigo"})
	_action_role(shelter_buttons.abandon_shelter, "danger")


func _has_ally_api() -> bool:
	return world != null and world.has_method("ally_context") and world.has_method("ally_action")

func _build_allies() -> void:
	var page := Control.new()
	body.add_child(page)
	page.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	page.visible = false
	pages.allies = page
	ally_provisional_label = _label(page, Vector2.ZERO, Vector2(580, 18), "VISUAL E PRAZOS PROVISÓRIOS · sem recrutamento/especialidades", 10)
	ally_provisional_label.add_theme_color_override("font_color", GOLD)
	ally_summary_label = _label(page, Vector2(0, 18), Vector2(580, 18), "", 10)
	ally_list = _scroll(page, Vector2(0, 38), Vector2(580, 106))
	ally_scroll = ally_list.get_parent()
	ally_empty_label = _label(ally_list, Vector2.ZERO, Vector2.ZERO, "Nenhum aliado NPC registrado; recrutamento ainda não implementado", 11)
	ally_empty_label.clip_text = false
	ally_empty_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	ally_empty_label.custom_minimum_size.y = 34

func _refresh_allies() -> void:
	var c: Dictionary = world.ally_context()
	ally_summary_label.text = "%s · Eventos de viagem %s" % ["Abrigo ativo" if c.get("has_shelter", false) else "Sem abrigo ativo", "habilitados" if c.get("events_enabled", false) else "desabilitados"]
	var ids: Array[String] = []
	for record: Dictionary in c.get("rows", []):
		var id := str(record.get("id", ""))
		if not id.is_empty() and not ids.has(id):
			ids.append(id)
	# Keep existing controls alive across ordinary refreshes and permission changes.
	if ids != _ally_ids:
		for row: Dictionary in ally_rows.values():
			ally_list.remove_child(row.card)
			row.card.queue_free()
		ally_rows.clear()
		ally_buttons.clear()
		_ally_ids = ids
		for id in ids:
			_build_ally_row(id)
	ally_empty_label.visible = ids.is_empty()
	for record: Dictionary in c.get("rows", []):
		var id := str(record.get("id", ""))
		if not ally_rows.has(id):
			continue
		var row: Dictionary = ally_rows[id]
		var state := str(record.get("state", ""))
		var state_text: String = {"travelling": "Em viagem", "traveling": "Em viagem", "at_shelter": "No abrigo", "following": "Acompanhando", "to_shelter": "Rumo ao abrigo", "waiting": "No abrigo", "returning": "Voltando ao grupo", "trapped": "Encurralado", "kidnapped": "Sequestrado", "dead": "Morto", "stranded": "Aguarda resgate", "idle": "Parado"}.get(state, state.replace("_", " "))
		row.title.text = str(record.get("name", id)) + " · " + state_text
		var remaining := float(record.get("remaining", 0.0))
		row.status.text = "%s · %s%s" % [str(record.get("status", "")), "Próximo" if record.get("nearby", false) else "Distante", " · %.0f s restantes" % remaining if remaining > 0.0 else ""]
		var approx := str(record.get("approx", ""))
		var sos: bool = record.get("can_rescue", false) or state in ["trapped", "kidnapped", "stranded", "sos", "distress", "needs_rescue", "awaiting_rescue"]
		row.location.text = ("SOS · " if sos else "") + ("Local aproximado: " + approx if not approx.is_empty() else "Localização aproximada não informada.")
		row.location.add_theme_color_override("font_color", GOLD if sos else MUTED)
		for label: Label in [row.title, row.status, row.location]:
			label.tooltip_text = label.text
		for action in ally_buttons[id]:
			var button: Button = ally_buttons[id][action]
			var description := "%s: %s" % [button.text, str(record.get("name", id))]
			if action == "call_radio":
				description += " • texto, sem microfone"
			var reason := "" if _ally_allowed(action, id, c) else _ally_block_reason(action, record, c)
			_action_feedback(button, description, reason)
	var message := str(c.get("message", ""))
	footer.text = message if not message.is_empty() else "Mundo ativo · rádio por texto, sem microfone · role a lista."
	footer.tooltip_text = footer.text

func _build_ally_row(id: String) -> void:
	var card := _row(ally_list, 94)
	var title := _label(card, Vector2.ZERO, Vector2(560, 18), "", 12)
	var status := _label(card, Vector2(0, 18), Vector2(560, 18), "", 10)
	var location := _label(card, Vector2(0, 36), Vector2(560, 28), "", 10)
	location.add_theme_constant_override("line_spacing", 0)
	location.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	for label: Label in [title, status, location]:
		label.anchor_right = 1.0
		label.offset_right = 0
	var actions := HBoxContainer.new()
	card.add_child(actions)
	actions.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	actions.offset_top = 66
	actions.offset_bottom = 92
	actions.add_theme_constant_override("separation", 6)
	ally_buttons[id] = {}
	var captions := {"send": "Enviar ao abrigo", "call_local": "Chamar perto", "call_radio": "Chamar rádio", "rescue": "Resgatar"}
	for action in captions:
		var button := _button(actions, Vector2.ZERO, Vector2.ZERO, captions[action], _ally_request.bind(action, id))
		button.custom_minimum_size = Vector2(0, 26)
		button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		button.disabled = true
		if action == "call_radio":
			button.tooltip_text = "Chamada de texto pelo rádio; não ativa o microfone."
		ally_buttons[id][action] = button
	ally_rows[id] = {"card": card, "title": title, "status": status, "location": location}

func _ally_allowed(action: String, id: String, c: Dictionary) -> bool:
	if not _has_ally_api() or id.is_empty():
		return false
	var flag: String = {"send": "can_send", "call_local": "can_call_local", "call_radio": "can_call_radio", "rescue": "can_rescue"}.get(action, "")
	if flag.is_empty():
		return false
	for record: Dictionary in c.get("rows", []):
		if str(record.get("id", "")) == id:
			return bool(record.get(flag, false))
	return false

func _ally_block_reason(action: String, record: Dictionary, c: Dictionary) -> String:
	# Permission flags remain authoritative. Explain known restrictions, not inferred causes.
	if str(record.get("state", "")) == "dead":
		return "Aliado morto."
	if action in ["send", "rescue"] and not c.get("has_shelter", false):
		return "A equipe não tem abrigo ativo."
	if action in ["send", "call_local"] and not record.get("nearby", false):
		return "Aproxime-se do aliado."
	match action:
		"send": return "Confira o estado do aliado e do sobrevivente."
		"call_local": return "O aliado precisa estar aguardando no abrigo."
		"call_radio": return "Confira o rádio e se o aliado aguarda no abrigo."
		"rescue": return "Confira a situação do aliado e as ameaças próximas."
	return "Ordem não autorizada no momento."

func _ally_request(action: String, id: String) -> void:
	# Displayed permission is never a reservation; reconsult this exact identity.
	if not _has_ally_api() or not _ally_allowed(action, id, world.ally_context()):
		refresh()
		return
	_invoke("ally_action", [action, id])

func _shelter_label(font_size: int = 11) -> Label:
	var label := _label(shelter_list, Vector2.ZERO, Vector2.ZERO, "", font_size)
	label.clip_text = false
	label.custom_minimum_size.y = 18
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	return label

func _shelter_button_row(actions: Dictionary) -> void:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 6)
	shelter_list.add_child(row)
	for op in actions:
		var button := _button(row, Vector2.ZERO, Vector2.ZERO, actions[op], _shelter_request.bind(op))
		button.custom_minimum_size = Vector2(0, 27)
		button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		button.disabled = true
		shelter_buttons[op] = button

func _shelter_context() -> Dictionary:
	# Old HUD fixtures intentionally omit the new root protocol.
	if world == null or not world.has_method("shelter_context"):
		return {}
	return world.shelter_context()

func _shelter_actor_ready() -> bool:
	return world != null and not world.finished and not world.session.permadead and world.session.health > 0 and world.local_record().get("status", "active") == "active"

func _shelter_allowed(op: String, c: Dictionary) -> bool:
	if not _shelter_actor_ready() or not world.has_method("shelter_action"):
		return false
	match op:
		"craft_bed": return bool(c.get("can_craft_bed", false)) and not c.get("bed_recipe", {}).is_empty()
		"place_bed": return bool(c.get("can_place", false))
		"pickup_bed": return bool(c.get("can_pickup", false))
		"activate_shelter": return bool(c.get("can_activate", false))
		"abandon_shelter": return bool(c.get("can_abandon", false)) and int(c.get("stash_count", -1)) == 0
		"reinforce_entry": return bool(c.get("can_reinforce", false)) and not str(c.get("entry_id", "")).is_empty()
		"repair_barricade": return bool(c.get("can_repair", false)) and not c.get("entry_attacked", false) and not str(c.get("entry_id", "")).is_empty() and not c.get("repair_recipe", {}).is_empty()
	return false

func _shelter_block_reason(op: String, c: Dictionary) -> String:
	if not _shelter_actor_ready():
		return "Sobrevivente indisponível."
	if not world.has_method("shelter_action") or c.is_empty():
		return "Ações de abrigo indisponíveis nesta sessão."
	match op:
		"craft_bed":
			if c.get("bed_recipe", {}).is_empty(): return "Receita da cama não configurada."
			return "Confira os materiais e o espaço na mochila."
		"place_bed":
			if str(c.get("building", "")).is_empty(): return "Entre em um prédio."
			if c.get("bed", false): return "Já existe cama neste prédio."
			if int(c.get("bed_count", 0)) == 0: return "Nenhuma cama na mochila."
		"pickup_bed":
			if c.get("active", false): return "Cama de abrigo ativo; conclua o abandono primeiro."
			if not c.get("bed", false): return "Nenhuma cama colocada."
			return "Confira a distância da cama e o espaço na mochila."
		"activate_shelter":
			return str(c.get("reason", "Confira a cama, os cômodos e as ameaças.")) if not str(c.get("reason", "")).is_empty() else "Ativação não autorizada."
		"abandon_shelter":
			if int(c.get("stash_count", -1)) > 0: return "Esvazie o depósito da equipe."
			return "Confira o abrigo ativo, a distância e o espaço na mochila."
		"reinforce_entry", "repair_barricade":
			if str(c.get("entry_id", "")).is_empty(): return "Aproxime-se de uma entrada."
			if op == "repair_barricade":
				if c.get("entry_attacked", false): return "Entrada sob ataque."
				if c.get("repair_recipe", {}).is_empty(): return "Receita de reparo não configurada."
				if not c.get("entry_reinforced", false): return "Entrada ainda sem reforço."
				if float(c.get("entry_health", 0)) >= 100.0: return "Barricada com vida máxima."
			elif c.get("entry_reinforced", false): return "Entrada já reforçada."
			return "Confira os materiais necessários."
	return "Ação não autorizada no momento."

func _shelter_request(op: String) -> void:
	# Query authority again at the click, not just at presentation time.
	var c := _shelter_context()
	if not _shelter_allowed(op, c):
		_shelter_abandon_confirmation.clear()
		refresh()
		return
	if op == "abandon_shelter" and _shelter_abandon_confirmation != _shelter_abandon_key(c):
		_shelter_abandon_confirmation = _shelter_abandon_key(c)
		refresh()
		return
	_shelter_abandon_confirmation.clear()
	_invoke("shelter_action", [op])
	if op == "craft_bed" and shelter_reason_label.text.contains(Copy.BED_CRAFTED):
		_reveal_bed_rows()

func _reveal_bed_rows() -> void:
	# Let the wrapping label and its parent container finish layout once.
	var initial := shelter_scroll.scroll_vertical
	await get_tree().process_frame
	await get_tree().process_frame
	if active_tab != "shelter" or shelter_scroll.scroll_vertical != initial:
		return
	if get_viewport().gui_get_focus_owner() not in [shelter_buttons.craft_bed, nav_buttons.get("shelter", close_button)] or not shelter_reason_label.text.contains(Copy.BED_CRAFTED):
		return
	var view := shelter_scroll.get_global_rect()
	var row: Control = shelter_buttons.activate_shelter.get_parent()
	var delta := ceili(row.get_global_rect().end.y - view.end.y)
	if delta > 0 and shelter_reason_label.get_global_rect().position.y - delta >= view.position.y:
		# At the top, move the title out as a whole instead of slicing its text.
		if initial == 0:
			delta = maxi(delta, floori(shelter_shared_label.get_global_rect().position.y - view.position.y))
		shelter_scroll.scroll_vertical += delta
		_refresh_notice()

func _shelter_abandon_key(c: Dictionary) -> Dictionary:
	return {"building": c.get("building"), "shared_active_title": c.get("shared_active_title"), "active": c.get("active"), "bed": c.get("bed"), "stash_count": c.get("stash_count")}

func _shelter_recipe_text(title: String, recipe: Dictionary) -> String:
	if recipe.is_empty():
		return title + ": receita pendente de configuração; ação bloqueada."
	var costs: Array[String] = []
	for kind in recipe:
		costs.append("%s ×%s" % [ITEM_NAMES.get(kind, kind), str(recipe[kind])])
	return title + ": " + " + ".join(costs)

func _set_shelter_recipe_button(button: Button, title: String, recipe: Dictionary, compact: String = "") -> void:
	button.text = compact if not compact.is_empty() and body.size.x <= 360 else title
	button.tooltip_text = _shelter_recipe_text(title, recipe)
	if recipe.size() == 1:
		button.text += " • " + _shelter_recipe_text("", recipe).trim_prefix(": ")
	elif recipe.size() > 1:
		button.text += " • Vários itens"

func _refresh_shelter() -> void:
	var c := _shelter_context()
	_shelter_shortfall = str(c.get("repair_shortfall", ""))
	if not _shelter_allowed("abandon_shelter", c) or _shelter_abandon_confirmation != _shelter_abandon_key(c):
		_shelter_abandon_confirmation.clear()
	shelter_title_label.text = "PRÉDIO  /  " + str(c.get("title", "Entre em um prédio para inspecionar"))
	var shared := str(c.get("shared_active_title", ""))
	shelter_shared_label.text = "ABRIGO DA EQUIPE  /  " + (shared if not shared.is_empty() else "Nenhum ativo")
	var infected: Variant = c.get("infected", false)
	var threat_text: String = "Há infectados presentes" if infected is bool and infected else "%d infectados presentes" % int(infected) if not infected is bool and int(infected) > 0 else "Sem infectados presentes"
	shelter_progress_label.text = "Cômodos verificados %d/%d • %s" % [int(c.get("checked", 0)), int(c.get("total", 0)), threat_text]
	shelter_bed_label.text = "%s • Na mochila ×%d • %s" % ["Cama colocada" if c.get("bed", false) else "Cama ausente", int(c.get("bed_count", 0)), "ABRIGO ATIVO" if c.get("active", false) else "Prédio não ativado"]
	shelter_reason_label.text = str(c.get("reason", "Aproxime-se de um prédio; ações indisponíveis."))
	shelter_recipe_label.text = _shelter_recipe_text("Cama", c.get("bed_recipe", {})) + "\n" + _shelter_recipe_text("Reparo", c.get("repair_recipe", {}))
	_set_shelter_recipe_button(shelter_buttons.craft_bed, "Fabricar cama", c.get("bed_recipe", {}))
	if _is_developer_mode() and not c.get("bed_recipe", {}).is_empty():
		shelter_buttons.craft_bed.text = "Fabricar cama • Grátis no DEV"
		shelter_buttons.craft_bed.tooltip_text = "O modo DEV fabrica camas sem gastar materiais."
	_set_shelter_recipe_button(shelter_buttons.repair_barricade, "Reparar barricada", c.get("repair_recipe", {}), Copy.REPAIR_SHORT)
	shelter_entry_label.text = "ENTRADAS  /  Reforçar é opcional e não impede ativar o abrigo.\nAproxime-se da entrada que deseja reforçar ou reparar."
	var entry := str(c.get("entry_id", ""))
	if not entry.is_empty():
		var state := "Reforçada" if c.get("entry_reinforced", false) else "Vulnerável"
		var format := Copy.ENTRY_STATUS
		var hint := Copy.ENTRY_ATTACK if c.get("entry_attacked", false) else Copy.ENTRY_HINT
		if c.has("repair_hint") and not c.get("entry_attacked", false):
			format = Copy.ENTRY_REPAIR
			hint = c.repair_hint
		shelter_entry_label.text = format % [state, float(c.get("entry_health", 0)), hint]
	shelter_abandon_label.text = Copy.ABANDON_HINT
	if int(c.get("stash_count", 0)) > 0:
		shelter_abandon_label.text = Copy.ABANDON_BLOCKED % int(c.stash_count)
	if not _shelter_abandon_confirmation.is_empty():
		shelter_abandon_label.text = Copy.ABANDON_CONFIRM
	shelter_buttons.abandon_shelter.text = "Confirmar abandono do abrigo" if not _shelter_abandon_confirmation.is_empty() else "Abandonar abrigo"
	_action_role(shelter_buttons.abandon_shelter, "danger" if _shelter_abandon_confirmation.is_empty() else "danger_confirm")
	if not _shelter_actor_ready():
		shelter_reason_label.text = "Ações bloqueadas: morte ou sobrevivente indisponível. O abrigo da equipe é preservado."
	if c.has("barricade_recipe"):
		var title := Copy.REINFORCE_SHORT if body.size.x <= 360 else "Reforçar entrada"
		shelter_buttons.reinforce_entry.text = title + " • " + _shelter_recipe_text("", c.barricade_recipe).trim_prefix(": ")
		shelter_buttons.reinforce_entry.tooltip_text = _shelter_recipe_text("Reforçar entrada", c.barricade_recipe)
	for op in shelter_buttons:
		var button: Button = shelter_buttons[op]
		var description := button.text
		if op in ["craft_bed", "repair_barricade"] or (op == "reinforce_entry" and c.has("barricade_recipe")):
			description = button.tooltip_text
		if op == "abandon_shelter":
			description += " • devolve a cama; mantém barricadas."
		var reason := "" if _shelter_allowed(op, c) else _shelter_block_reason(op, c)
		_action_feedback(button, description, reason)

func _refresh_workshop() -> void:
	var s = world.session
	var developer := _is_developer_mode()
	var facility_reason := ""
	if s.permadead:
		facility_reason = "Personagem morto."
	elif not developer and not (s.shelter_built and s.in_shelter):
		facility_reason = "Construa e entre no abrigo."
	var scrap: int = s.stash.get("scrap", 0)
	workshop_stock.text = "DEV  /  reparos grátis em qualquer lugar • restaura 100%" if developer else "SUCATA NO DEPÓSITO %d  /  reparo proporcional • restaura 100%%" % scrap
	for kind in repair_buttons:
		var exists: bool = s.has_weapon(kind)
		var cost: int = s.repair_cost(kind)
		workshop_labels[kind].text = "%s\nDurabilidade %d%% • manuseio %s" % [s.weapons[kind].title, s.weapon_durability(kind), "aprimorado" if s.weapons[kind].handling > 0 else "padrão"] if exists else "SEM ARMA / DESTRUÍDA\nObtenha uma nova; a antiga não pode ser reparada."
		repair_buttons[kind].text = "Reparar • %d sucata" % cost if exists else "Destruída • reparo indisponível"
		if developer and exists:
			repair_buttons[kind].text = "Reparar · grátis (DEV)"
		var repair_reason := facility_reason
		if repair_reason.is_empty():
			if not exists:
				repair_reason = "Arma destruída ou ausente."
			elif s.weapon_durability(kind) >= 100:
				repair_reason = "Durabilidade já está em 100%."
			elif not developer and cost == 0:
				repair_reason = "Não há reparo disponível."
			elif not developer and scrap < cost:
				repair_reason = "Faltam %d sucata no depósito." % (cost - scrap)
		var weapon_name: String = "Corpo a corpo" if kind == "melee" else "Arma de fogo"
		_action_feedback(repair_buttons[kind], weapon_name + " • " + repair_buttons[kind].text, repair_reason)
		var upgraded: bool = exists and s.weapons[kind].handling > 0
		upgrade_buttons[kind].text = "Manuseio aplicado ✓" if upgraded else "Manuseio desta arma • 4 sucata"
		var upgrade_reason := facility_reason
		if upgrade_reason.is_empty():
			if not exists:
				upgrade_reason = "Arma destruída ou ausente."
			elif upgraded:
				upgrade_reason = "Aprimoramento já aplicado."
			elif scrap < 4:
				upgrade_reason = "Faltam %d sucata no depósito." % (4 - scrap)
		_action_feedback(upgrade_buttons[kind], weapon_name + " • " + upgrade_buttons[kind].text, upgrade_reason)
	var expansion: int = s.storage_expansion_cost()
	expand_button.text = "Depósito no nível máximo" if expansion == 0 else "Ampliar depósito • %d sucata" % expansion
	var expansion_reason := facility_reason
	if expansion_reason.is_empty():
		if expansion == 0:
			expansion_reason = "Capacidade máxima atingida."
		elif scrap < expansion:
			expansion_reason = "Faltam %d sucata no depósito." % (expansion - scrap)
	_action_feedback(expand_button, expand_button.text, expansion_reason)

func show_tab(tab: String) -> void:
	if tab == "allies" and not _has_ally_api():
		return
	if not TABS.has(tab) and tab not in ["map", "settings", "shelter", "allies"]:
		push_error("Campaign HUD: unknown tab: " + tab)
		return
	if not _built:
		return
	if tab == "map" and not _has_carried_map():
		_refresh_notice()
		_map_access_denied = true
		_show_notice(Copy.MAP_REQUIRED)
		refresh()
		return
	_map_access_denied = false
	if tab != "shelter":
		_shelter_abandon_confirmation.clear()
	var same_tab := active_tab == tab and modal.visible
	if active_tab != tab:
		withdraw_kind = ""
		_withdraw_result = ""
		_blocked_action = null
	active_tab = tab
	if tab == "stock" and not _transfer_prepared:
		prepare_transfer()
	modal.visible = tab != "map"
	for key in pages:
		pages[key].visible = key == tab
	for key in nav_buttons:
		_select_button(nav_buttons[key], key == tab)
	nav_buttons.stock.focus_neighbor_bottom = nav_buttons.stock.get_path_to(review_scroll) if tab == "stock" else NodePath()
	nav_buttons.inventory.focus_neighbor_bottom = nav_buttons.inventory.get_path_to(resource_filter_buttons.inventory) if tab == "inventory" else NodePath()
	panels_changed.emit(tab)
	refresh()
	if modal.visible:
		var current_focus := get_viewport().gui_get_focus_owner()
		# Repeated requests for the same page must not interrupt a valid action.
		if not same_tab or not Navigation.can_focus(current_focus) or not modal.is_ancestor_of(current_focus):
			_focus_modal()

func _focus_modal(enter_page: bool = true) -> void:
	# Prefer the active tab. On recovery, never focus a different gameplay action.
	var target: Control = nav_buttons.get(active_tab)
	if enter_page and active_tab == "settings":
		resource_reset_status.text = "Apenas preferências locais."
		resource_reset_status.tooltip_text = resource_preferences_warning
		# The settings page has no tab button; start on the minimap option.
		target = minimap_orientation
	if not Navigation.can_focus(target):
		target = close_button
	if Navigation.can_focus(target):
		target.grab_focus()

func close_panels() -> void:
	withdraw_kind = ""
	_withdraw_result = ""
	_shelter_abandon_confirmation.clear()
	active_tab = ""
	if modal != null:
		modal.visible = false
	if map_panel != null:
		map_panel.visible = false
	panels_changed.emit("")
	refresh()

func prepare_transfer() -> void:
	if world == null or world.session == null or not _built:
		return
	if not _transfer_prepared:
		deposit_receipt.clear()
		_sync_quantities = true
		for kind in quantity_inputs:
			quantity_inputs[kind].max_value = int(world.session.inventory.get(kind, 0))
			quantity_inputs[kind].value = int(world.session.inventory.get(kind, 0))
		_sync_quantities = false
		_transfer_prepared = true
	_refresh_stock()

func _build_skills() -> void:
	if world == null or world.session == null:
		push_error("Campaign HUD requires world.session before entering the tree")
		return
	_skill_definitions = world.session.get_script().get_script_constant_map().get("SKILLS", {})
	var page: Control = pages.skills
	var index := 0
	for tree in TREES:
		skill_tree_buttons[tree] = _button(page, Vector2(index * 146, 0), Vector2(141, 25), TREES[tree], show_skill_tree.bind(tree))
		skill_lists[tree] = _scroll(page, Vector2(0, 31), Vector2(580, 113))
		index += 1
	for id in _skill_definitions:
		var definition: Dictionary = _skill_definitions[id]
		var tree: String = definition.get("tree", String(id).get_slice("_", 0))
		if not skill_lists.has(tree):
			push_error("Campaign HUD: unsupported skill tree for " + String(id))
			continue
		var row := _row(skill_lists[tree], 82)
		var card := _panel(row, Vector2.ZERO, Vector2(560, 78))
		_label(card, Vector2(7, 1), Vector2(425, 20), definition.title, 12)
		var description := _label(card, Vector2(7, 26), Vector2(547, 25), definition.description, 10)
		description.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		skill_requirements[id] = _label(card, Vector2(7, 51), Vector2(547, 23), "", 10)
		skill_requirements[id].autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		var manual: String = definition.get("manual", "")
		var callback := _invoke.bind("buy_skill", [id]) if manual.is_empty() else _invoke.bind("study_manual", [manual])
		var button := _button(card, Vector2(434, 3), Vector2(119, 24), "", _activate_skill.bind(id, callback))
		skill_buttons[id] = button
		button.gui_input.connect(_skill_input.bind(button))
	show_skill_tree(active_skill_tree)

func _skill_input(event: InputEvent, button: Button) -> void:
	# A mouse click can also give the button focus.
	if event is InputEventMouseButton:
		_skill_accept_button = null
	elif event.is_action_pressed("ui_accept") and button.has_focus() and not button.disabled:
		_skill_accept_button = button

func _activate_skill(id: String, callback: Callable) -> void:
	var source: Button = skill_buttons[id]
	var tree := active_skill_tree
	var advance := source == _skill_accept_button and source.has_focus() and not source.disabled
	_skill_accept_button = null
	callback.call()
	if not advance or active_tab != "skills" or tree != active_skill_tree or not modal.visible:
		return
	if not source.disabled or not world.session.has_skill(id):
		return
	if not world.authoritative or (world.network != null and world.network.active):
		return
	# Requirements and costs are refreshed. Wrap in display order.
	var buttons := skill_buttons.values()
	var start := buttons.find(source)
	for offset in range(1, buttons.size()):
		var candidate: Button = buttons[(start + offset) % buttons.size()]
		if skill_lists[tree].is_ancestor_of(candidate) and Navigation.can_focus(candidate):
			candidate.grab_focus()
			return
	var selector: Button = skill_tree_buttons[tree]
	if Navigation.can_focus(selector):
		selector.grab_focus()

func show_skill_tree(tree: String) -> void:
	if not skill_lists.has(tree):
		push_error("Campaign HUD: unknown skill tree: " + tree)
		return
	active_skill_tree = tree
	for id in skill_lists:
		skill_lists[id].get_parent().visible = id == tree
		_select_button(skill_tree_buttons[id], id == tree)
	if _built:
		_refresh_skills()
		_refresh_action_help()

func _refresh_skills() -> void:
	var s = world.session
	for id in skill_buttons:
		var definition: Dictionary = _skill_definitions[id]
		var learned: bool = s.has_skill(id)
		var ready := true
		var requirements: Array[String] = []
		for prerequisite in definition.get("prerequisites", []):
			var acquired: bool = s.has_skill(prerequisite)
			ready = ready and acquired
			requirements.append(("✓ " if acquired else "○ ") + String(_skill_definitions.get(prerequisite, {}).get("title", prerequisite)))
		var manual: String = definition.get("manual", "")
		if not manual.is_empty():
			var available: int = int(s.stash.get(manual, 0))
			ready = ready and available > 0 and s.shelter_built and s.in_shelter
			requirements.append("%s no depósito ×%d • estudar dentro do abrigo" % [ITEM_NAMES.get(manual, manual), available])
			skill_buttons[id].text = "Adquirida ✓" if learned else "Estudar manual"
		else:
			ready = ready and s.xp >= int(definition.cost)
			skill_buttons[id].text = "Adquirida ✓" if learned else "Aprender • %d XP" % definition.cost
		skill_requirements[id].text = "Requer: " + " + ".join(requirements) if not requirements.is_empty() else "Sem pré-requisito • habilidade do sobrevivente"
		skill_requirements[id].add_theme_color_override("font_color", MUTED if learned else GOLD if not ready else INK)
		var description := String(definition.title) + "\n" + String(definition.description) + "\n" + String(skill_buttons[id].text)
		if learned:
			skill_buttons[id].disabled = true
			skill_buttons[id].tooltip_text = description
			skill_buttons[id].set_meta("action_description", String(definition.title))
			skill_buttons[id].set_meta("action_reason", "")
		else:
			var reason := ""
			if s.permadead:
				reason = "Personagem morto."
			elif not ready:
				var missing: Array[String] = []
				if not requirements.is_empty():
					missing.append(skill_requirements[id].text)
				if manual.is_empty() and s.xp < int(definition.cost):
					missing.append("Faltam %d XP." % (int(definition.cost) - s.xp))
				reason = "\n".join(missing)
			_action_feedback(skill_buttons[id], description, reason)

func _line_input(parent: Node, at: Vector2, dimensions: Vector2, hint: String) -> LineEdit:
	var field := LineEdit.new()
	parent.add_child(field)
	field.position = at
	field.size = dimensions
	field.placeholder_text = hint
	field.add_theme_font_size_override("font_size", 11)
	field.add_theme_color_override("font_color", INK)
	field.add_theme_stylebox_override("focus", _focus_style())
	return field

func _build_network() -> void:
	var page: Control = pages.network
	network_status = _label(page, Vector2.ZERO, Vector2(580, 18), "PRIVADA • ATÉ 8 SOBREVIVENTES", 10)
	_label(page, Vector2(0, 30), Vector2(24, 20), "IP", 10)
	address_input = _line_input(page, Vector2(28, 25), Vector2(262, 26), "IP real do anfitrião / convite")
	address_input.max_length = 45
	address_input.tooltip_text = "Para entrar: IP do anfitrião. Para copiar convite: seu IP acessível aos convidados. UDP deve estar liberado."
	_label(page, Vector2(0, 59), Vector2(38, 20), "Porta", 10)
	port_input = SpinBox.new()
	page.add_child(port_input)
	port_input.position = Vector2(40, 55)
	port_input.size = Vector2(86, 26)
	port_input.min_value = 1
	port_input.max_value = 65535
	port_input.step = 1
	port_input.value = 27970
	port_input.add_theme_font_size_override("font_size", 11)
	port_input.get_line_edit().add_theme_font_size_override("font_size", 11)
	code_input = _line_input(page, Vector2(134, 55), Vector2(156, 26), "Código privado")
	code_input.max_length = 128
	host_button = _button(page, Vector2(0, 86), Vector2(92, 25), "Hospedar", _network_action.bind("host"))
	join_button = _button(page, Vector2(99, 86), Vector2(92, 25), "Entrar", _network_action.bind("join"))
	invite_button = _button(page, Vector2(198, 86), Vector2(92, 25), "Convite", _network_action.bind("invite"))
	disconnect_button = _button(page, Vector2(0, 116), Vector2(290, 25), "Desconectar • personagem permanece", _invoke.bind("disconnect_session", []))
	_action_role(disconnect_button, "caution")
	microphone_button = _button(page, Vector2(306, 25), Vector2(274, 26), "Ativar microfone (opcional)", _toggle_microphone)
	radio_button = _button(page, Vector2(306, 55), Vector2(274, 26), "", _invoke.bind("toggle_radio", []))
	voice_label = _label(page, Vector2(306, 87), Vector2(274, 57), "", 10)
	voice_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART

func _voice_capture_active() -> bool:
	if world == null or world.voice == null:
		return false
	# Capture status is not transmission status. Accept the public compatibility name.
	for property in world.voice.get_property_list():
		if property.name in ["capturing", "capture_enabled"]:
			return bool(world.voice.get(property.name))
	return false

func _toggle_microphone() -> void:
	if _voice_capture_active():
		if not world.voice.has_method("stop_capture"):
			push_error("Campaign HUD: voice.stop_capture is required to revoke consent")
			return
		world.voice.stop_capture()
		refresh()
	else:
		_invoke("enable_microphone", [])

func _network_action(action: String) -> void:
	network_feedback = ""
	var address := address_input.text.strip_edges()
	var code := code_input.text
	var port := int(port_input.value)
	if action in ["join", "invite"] and not address.is_valid_ip_address():
		network_feedback = "Informe um IP IPv4/IPv6 válido; não use um endereço inventado."
	elif action == "join" and code.strip_edges().is_empty():
		network_feedback = "Informe o código privado recebido do anfitrião."
	elif action == "host":
		_invoke("host_private", [port, code])
	elif action == "join":
		_invoke("join_private", [address, port, code])
	elif action == "invite":
		_invoke("copy_invite", [address])
	refresh()

func _refresh_network() -> void:
	var s = world.session
	var online: bool = world.network != null and world.network.active
	var count: int = world.network.peers.size() if online else 1
	var role := "ANFITRIÃO" if online and world.network.is_host else "CONECTADO" if online else "SOLO"
	network_status.text = "%s  •  %d/8 SOBREVIVENTES  •  IP + porta UDP + código privado" % [role, count]
	# Capture is never started here, nor when opening any panel.
	var transmitting: bool = world.voice != null and world.voice.transmitting
	var capturing: bool = _voice_capture_active()
	microphone_button.text = "Microfone ativo • desativar" if capturing else "Ativar microfone (opcional)"
	voice_label.text = "V segurar: proximidade • B segurar: rádio\n%s\nRádio nos dois lados • carga só ao transmitir" % ("TRANSMITINDO" if transmitting else "Sem transmissão • microfone só por opção")
	radio_button.text = "%s rádio • carga %d%%" % ["Desligar" if s.radio_on else "Ligar", s.radio_charge]
	var radio_reason := ""
	if not s.radio_on:
		if int(s.inventory.get("radio", 0)) <= 0:
			radio_reason = "Nenhum rádio na mochila."
		elif s.radio_charge <= 0:
			radio_reason = "Rádio sem carga."
	_action_feedback(radio_button, radio_button.text + " • carga gasta ao transmitir", radio_reason)
	var connected_reason := "Desconecte a sessão atual primeiro." if online else ""
	_action_feedback(host_button, "Hospedar sessão privada • porta UDP e código", connected_reason)
	_action_feedback(join_button, "Entrar: IP válido do anfitrião, porta UDP e código privado", connected_reason)
	_action_feedback(invite_button, "Copiar convite com seu IP acessível aos convidados", "Disponível apenas ao anfitrião conectado." if not online or not world.network.is_host else "")
	_action_feedback(disconnect_button, "Desconectar • personagem permanece", "Nenhuma sessão conectada." if not online else "")
	_action_feedback(microphone_button, "Microfone opcional • " + ("desativar captura" if capturing else "ativar somente por escolha explícita"))

func _build_stock() -> void:
	var page: Control = pages.stock
	stock_title = _label(page, Vector2.ZERO, Vector2(300, 20), "", 11)
	stock_title.size = Vector2(300, 20)
	select_all_button = _button(page, Vector2(306, 0), Vector2(132, 22), "Selecionar tudo", _set_deposit_selection.bind(true))
	clear_selection_button = _button(page, Vector2(444, 0), Vector2(132, 22), "Limpar seleção", _set_deposit_selection.bind(false))
	for button in [select_all_button, clear_selection_button]:
		button.gui_input.connect(_deposit_shortcut_input.bind(button))
	var list := _scroll(page, Vector2(0, 48), Vector2(290, 96))
	for kind in ITEM_NAMES:
		var row := _row(list, 34.0)
		stock_rows[kind] = row
		stock_counts[kind] = _label(row, Vector2(0, 0), Vector2(142, 17), ITEM_NAMES[kind], 11)
		stock_counts[kind].size = Vector2(142, 17)
		stock_bag_quantities[kind] = _quantity_label(row, Vector2(0, 17), 72)
		stock_stored_quantities[kind] = _quantity_label(row, Vector2(74, 17), 68)
		var spin := SpinBox.new()
		row.add_child(spin)
		spin.position = Vector2(145, 5)
		spin.get_line_edit().add_theme_font_size_override("font_size", 11)
		spin.get_line_edit().add_theme_stylebox_override("focus", _focus_style())
		spin.get_line_edit().tooltip_text = "Controle: esquerda/direita ajustam; X zera; A abre a revisão."
		spin.size = Vector2(76, 25)
		spin.step = 1
		spin.min_value = 0
		spin.max_value = 0
		spin.add_theme_font_size_override("font_size", 11)
		spin.value_changed.connect(func(_value):
			if not _sync_quantities:
				deposit_receipt.clear()
				_refresh_stock())
		quantity_inputs[kind] = spin
		withdraw_buttons[kind] = _button(row, Vector2(225, 5), Vector2(47, 25), "Ret.", _open_withdraw.bind(kind))
	_build_resource_filter("stock", list)
	review_selected = _quantity_label(page, Vector2(306, 25), 91)
	review_accepted = _quantity_label(page, Vector2(399, 25), 77)
	review_excess = _quantity_label(page, Vector2(478, 25), 84)
	review_capacity = _quantity_label(page, Vector2(306, 41), 256)
	withdraw_quantity = SpinBox.new()
	page.add_child(withdraw_quantity)
	withdraw_quantity.position = Vector2(306, 25)
	withdraw_quantity.size = Vector2(96, 29)
	withdraw_quantity.min_value = 0
	withdraw_quantity.max_value = 0
	withdraw_quantity.step = 1
	withdraw_quantity.get_line_edit().add_theme_font_size_override("font_size", 11)
	withdraw_quantity.get_line_edit().add_theme_stylebox_override("focus", _focus_style())
	withdraw_quantity.get_line_edit().tooltip_text = "Quantidade a retirar; A revisa."
	withdraw_quantity.value_changed.connect(func(_value):
		if not _sync_quantities and not withdraw_kind.is_empty():
			_withdraw_result = ""
			_refresh_stock())
	withdraw_quantity.hide()
	var review_list := _scroll(page, Vector2(306, 59), Vector2(256, 85))
	review_scroll = review_list.get_parent() as ScrollContainer
	review_scroll.focus_mode = Control.FOCUS_ALL
	review_scroll.draw_focus_border = true
	review_scroll.add_theme_stylebox_override("focus", _focus_style())
	review_scroll.tooltip_text = "Ler detalhes: cima/baixo rolam; no topo, cima abre seleção rápida; esquerda volta aos itens; direita sai da revisão."
	review_scroll.gui_input.connect(_review_input)
	review_label = _label(review_list, Vector2.ZERO, Vector2(250, 100), "", 11)
	review_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	review_label.custom_minimum_size = Vector2(250, 0)
	confirm_button = _button(modal, Vector2(402, 209), Vector2(190, 24), "Confirmar depósito", _confirm_stock)
	_action_role(confirm_button, "primary")
	confirm_button.visible = false

## Batch shortcuts edit only the draft; the root still owns confirmation.
func _set_deposit_selection(select_all: bool) -> void:
	if not _built or active_tab != "stock" or not modal.visible or world == null:
		return
	if not withdraw_kind.is_empty():
		if select_all:
			withdraw_quantity.value = withdraw_quantity.max_value
			review_scroll.grab_focus()
		else:
			_cancel_withdraw()
		return
	deposit_receipt.clear()
	_sync_quantities = true
	for kind in quantity_inputs:
		var spin: SpinBox = quantity_inputs[kind]
		spin.max_value = int(world.session.inventory.get(kind, 0))
		spin.value = spin.max_value if select_all else 0
	_sync_quantities = false
	_refresh_stock()
	# Do not leave focus on a now-disabled shortcut or on the confirm button.
	review_scroll.grab_focus()

func _focus_deposit_shortcut() -> void:
	if Navigation.can_focus(select_all_button):
		select_all_button.grab_focus()
	elif Navigation.can_focus(clear_selection_button):
		clear_selection_button.grab_focus()

func _deposit_shortcut_input(event: InputEvent, button: Button) -> void:
	if active_tab != "stock" or not button.has_focus():
		return
	if event.is_action_pressed("ui_down"):
		review_scroll.grab_focus()
	elif event.is_action_pressed("ui_up"):
		nav_buttons.stock.grab_focus()
	elif event.is_action_pressed("ui_left") or event.is_action_pressed("ui_right"):
		var other := clear_selection_button if button == select_all_button else select_all_button
		if Navigation.can_focus(other):
			other.grab_focus()
	else:
		return
	button.accept_event()

## Read-only review navigation: arrows scroll, horizontal directions leave the review.
func _review_input(event: InputEvent) -> void:
	if active_tab != "stock" or not review_scroll.has_focus():
		return
	var step := 0
	if event.is_action_pressed("ui_down", true):
		step = 24
	elif event.is_action_pressed("ui_up", true):
		if review_scroll.scroll_vertical == 0 and not event.is_echo():
			_focus_deposit_shortcut()
			review_scroll.accept_event()
			return
		step = -24
	elif event.is_action_pressed("ui_page_down", true):
		step = int(review_scroll.size.y)
	elif event.is_action_pressed("ui_page_up", true):
		step = -int(review_scroll.size.y)
	if step != 0:
		review_scroll.scroll_vertical += step
		review_scroll.accept_event()
	elif event.is_action_pressed("ui_left"):
		if not withdraw_kind.is_empty():
			withdraw_quantity.get_line_edit().grab_focus()
		else:
			_focus_first_resource("stock")
		review_scroll.accept_event()
	elif event.is_action_pressed("ui_right"):
		if Navigation.can_focus(confirm_button):
			confirm_button.grab_focus()
		else:
			nav_buttons.stock.grab_focus()
		review_scroll.accept_event()
	elif event.is_action_pressed("ui_accept"):
		# Reading must never confirm a transfer, even when the confirm button is enabled.
		review_scroll.accept_event()

func selected_quantities() -> Dictionary:
	var selection: Dictionary = {}
	for kind in quantity_inputs:
		if quantity_inputs[kind].value > 0:
			selection[kind] = int(quantity_inputs[kind].value)
	return selection

## The current root callback returns void. Only synchronous local authority can
## be reconciled safely; remote snapshots are not acknowledgements of a request.
func _confirm_deposit() -> void:
	if not _built or active_tab != "stock" or not modal.visible or confirm_button.disabled or world == null or world.session == null:
		return
	var selection := selected_quantities()
	if selection.is_empty():
		return
	if not world.has_method("confirm_deposit"):
		_invoke("confirm_deposit", [selection])
		return
	var s = world.session
	var before_inventory: Dictionary = s.inventory.duplicate(true)
	var before_stash: Dictionary = s.stash.duplicate(true)
	var local: bool = world.authoritative
	var connected: bool = world.network != null and world.network.active
	deposit_receipt.clear()
	world.callv("confirm_deposit", [selection])
	_receipt_session = world.session
	if local and world.authoritative and world.session == s:
		var deposited: Dictionary = {}
		var remaining: Dictionary = {}
		var unavailable: Dictionary = {}
		var consistent := true
		for kind in quantity_inputs:
			var wanted := int(selection.get(kind, 0))
			var moved := int(before_inventory.get(kind, 0)) - int(s.inventory.get(kind, 0))
			var stored := int(s.stash.get(kind, 0)) - int(before_stash.get(kind, 0))
			if moved < 0 or moved > wanted or moved != stored:
				consistent = false
				break
			if moved > 0:
				deposited[kind] = moved
			var left := mini(wanted - moved, int(s.inventory.get(kind, 0)))
			if left > 0:
				remaining[kind] = left
			if wanted - moved - left > 0:
				unavailable[kind] = wanted - moved - left
		if consistent:
			deposit_receipt = {"status": "observed", "deposited": deposited, "remaining": remaining, "unavailable": unavailable}
		else:
			deposit_receipt = {"status": "unknown"}
	else:
		deposit_receipt = {"status": "pending" if connected and not local else "unknown"}
	# Consume the legacy generic root notice before replacing it with truthful feedback.
	_refresh_notice()
	_show_notice(_deposit_receipt_summary())
	refresh()
	if active_tab == "stock" and modal.visible:
		review_scroll.scroll_vertical = 0
		review_scroll.grab_focus()

func _receipt_count(items: Dictionary) -> int:
	var total := 0
	for count in items.values():
		total += int(count)
	return total

func _deposit_receipt_summary() -> String:
	match deposit_receipt.get("status", ""):
		"observed":
			var moved := _receipt_count(deposit_receipt.deposited)
			var left := _receipt_count(deposit_receipt.remaining)
			var missing := _receipt_count(deposit_receipt.unavailable)
			return "Último: %d depositados / %d na mochila" % [moved, left] + (" / %d indispon." % missing if missing > 0 else "")
		"pending":
			return "Pedido sem confirmação do anfitrião."
		"unknown":
			return "Resultado do depósito não verificado."
	return ""

func _deposit_receipt_lines() -> Array[String]:
	var lines: Array[String] = []
	if deposit_receipt.is_empty():
		return lines
	lines.append("RESULTADO DO ÚLTIMO PEDIDO")
	if deposit_receipt.status == "observed":
		for group in ["deposited", "remaining", "unavailable"]:
			var items: Dictionary = deposit_receipt[group]
			if items.is_empty():
				continue
			lines.append({"deposited": "Depositado:", "remaining": "Da seleção, ficou na mochila:", "unavailable": "Não disponível:"}[group])
			for kind in items:
				lines.append("%s ×%d" % [ITEM_NAMES.get(kind, kind), items[kind]])
		if deposit_receipt.deposited.is_empty():
			lines.append("Nenhuma unidade depositada.")
	else:
		lines.append(_deposit_receipt_summary())
		lines.append("Confira os saldos atuais; não há recibo individual da rede.")
	lines.append("")
	lines.append("NOVA REVISÃO (PREVISÃO)")
	return lines

## Withdrawal is a separate draft. The existing root API accepts one unit per call.
func _withdraw_limit(kind: String) -> int:
	var s = world.session
	if s.permadead or not s.shelter_built or not s.in_shelter:
		return 0
	if not world.authoritative and (world.network == null or not world.network.active):
		return 0
	var available := mini(int(s.stash.get(kind, 0)), maxi(0, int(s.capacity) - int(s.bag_count())))
	return available if world.authoritative else mini(1, available)

func _open_withdraw(kind: String) -> void:
	if not _built or active_tab != "stock" or not modal.visible or not withdraw_buttons.has(kind) or withdraw_buttons[kind].disabled or _withdraw_limit(kind) <= 0:
		return
	withdraw_kind = kind
	_withdraw_result = ""
	_sync_quantities = true
	withdraw_quantity.max_value = _withdraw_limit(kind)
	withdraw_quantity.value = 1
	_sync_quantities = false
	_refresh_stock()
	withdraw_quantity.get_line_edit().grab_focus()

func _cancel_withdraw() -> void:
	var previous := withdraw_kind
	withdraw_kind = ""
	_withdraw_result = ""
	_refresh_stock()
	if withdraw_buttons.has(previous) and Navigation.can_focus(withdraw_buttons[previous]):
		withdraw_buttons[previous].grab_focus()
	else:
		review_scroll.grab_focus()

func _confirm_stock() -> void:
	if withdraw_kind.is_empty():
		_confirm_deposit()
		return
	if not _built or active_tab != "stock" or not modal.visible or confirm_button.disabled or not world.has_method("withdraw"):
		return
	var kind := withdraw_kind
	var requested := int(withdraw_quantity.value)
	var limit := mini(requested, _withdraw_limit(kind))
	if limit <= 0:
		_refresh_stock()
		return
	var s = world.session
	var local: bool = world.authoritative
	var moved := 0
	var verified := true
	if local:
		# Capacity is at most 12 in the current model. Revalidate each root call.
		for i in range(limit):
			if world.session != s or not world.authoritative or _withdraw_limit(kind) <= 0:
				break
			var bag := int(s.inventory.get(kind, 0))
			var stock := int(s.stash.get(kind, 0))
			world.call("withdraw", kind)
			if world.session != s or not world.authoritative:
				verified = false
				break
			var gained := int(s.inventory.get(kind, 0)) - bag
			var removed := stock - int(s.stash.get(kind, 0))
			if gained != removed or gained < 0 or gained > 1:
				verified = false
				break
			if gained == 0:
				break
			moved += gained
		_withdraw_result = "Retirados: %d de %d solicitados." % [moved, requested] if verified else "Resultado da retirada não verificado."
	else:
		world.call("withdraw", kind)
		_withdraw_result = "Pedido sem confirmação do anfitrião."
	_sync_quantities = true
	withdraw_quantity.value = 0
	_sync_quantities = false
	_refresh_notice()
	_show_notice(_withdraw_result)
	refresh()
	if active_tab == "stock" and modal.visible:
		review_scroll.scroll_vertical = 0
		review_scroll.grab_focus()

func _refresh_withdraw(access_reason: String) -> void:
	var choosing := not withdraw_kind.is_empty()
	withdraw_quantity.visible = choosing
	for spin: SpinBox in quantity_inputs.values():
		spin.editable = not choosing
		spin.get_line_edit().focus_mode = Control.FOCUS_NONE if choosing else Control.FOCUS_ALL
	for label in [review_selected, review_accepted, review_excess]:
		label.visible = not choosing
	select_all_button.text = "Máximo" if choosing else "Selecionar tudo"
	clear_selection_button.text = "Cancelar retirada" if choosing else "Limpar seleção"
	confirm_button.text = "Confirmar retirada" if choosing else "Confirmar depósito"
	if not choosing:
		return
	var s = world.session
	var limit := _withdraw_limit(withdraw_kind)
	_sync_quantities = true
	withdraw_quantity.max_value = limit
	_sync_quantities = false
	var wanted := int(withdraw_quantity.value)
	var reason := access_reason
	if reason.is_empty() and limit == 0:
		if not world.authoritative and (world.network == null or not world.network.active):
			reason = "Sem conexão com o anfitrião."
		elif int(s.stash.get(withdraw_kind, 0)) <= 0:
			reason = "Nenhuma unidade no depósito."
		else:
			reason = "Mochila cheia."
	_action_feedback(select_all_button, "Selecionar o máximo para retirada (não transfere)", reason if not reason.is_empty() else "Quantidade máxima selecionada." if wanted == limit else "")
	_action_feedback(clear_selection_button, "Cancelar retirada sem alterar o rascunho de depósito", "")
	_action_feedback(confirm_button, "Retirar %d %s" % [wanted, ITEM_NAMES[withdraw_kind]], reason if not reason.is_empty() else "Escolha uma quantidade." if wanted == 0 else "")
	if not confirm_button.disabled:
		confirm_button.text = "Retirar %d" % wanted
	if reason.is_empty():
		review_capacity.text = "Mochila: %d/%d após retirar" % [int(s.bag_count()) + wanted, s.capacity]
	else:
		review_capacity.text = "Mochila: %d/%d" % [s.bag_count(), s.capacity]
	review_capacity.position.x = 410
	review_capacity.size.x = 166
	review_capacity.add_theme_color_override("font_color", INK)
	var lines: Array[String] = ["RETIRAR: " + String(ITEM_NAMES[withdraw_kind]), "No depósito: %d | Máximo: %d" % [s.stash[withdraw_kind], limit], "Quantidade escolhida: %d" % wanted]
	if not _withdraw_result.is_empty():
		lines.append(_withdraw_result)
	if not reason.is_empty():
		lines.append(reason)
	if not world.authoritative:
		lines.append("Rede: uma unidade por pedido; sem recibo individual.")
	lines.append("Apenas confirmar transfere.")
	review_label.text = "\n".join(lines)
	review_label.custom_minimum_size.y = maxf(100.0, lines.size() * 20.0)
	footer.text = _withdraw_result if not _withdraw_result.is_empty() else "Retirada: escolha a quantidade e confirme."
	footer.tooltip_text = review_label.text

func _refresh_stock() -> void:
	if world == null or not _built:
		return
	var s = world.session
	if _receipt_session != s:
		deposit_receipt.clear()
		withdraw_kind = ""
		_withdraw_result = ""
		_receipt_session = s
	var access_reason := ""
	if s.permadead:
		access_reason = "Personagem morto."
	elif not s.shelter_built or not s.in_shelter:
		access_reason = "Construa e entre no abrigo."
	_sync_quantities = true
	for kind in quantity_inputs:
		quantity_inputs[kind].max_value = int(s.inventory.get(kind, 0))
		_show_quantity(stock_bag_quantities[kind], "Mochila ", int(s.inventory.get(kind, 0)))
		_show_quantity(stock_stored_quantities[kind], "Dep. ", int(s.stash.get(kind, 0)))
		var reason := access_reason
		if reason.is_empty():
			if s.bag_count() >= s.capacity:
				reason = "Mochila cheia."
			elif int(s.stash.get(kind, 0)) == 0:
				reason = "Nenhuma unidade no depósito."
			elif not world.authoritative and (world.network == null or not world.network.active):
				reason = "Sem conexão com o anfitrião."
		_action_feedback(withdraw_buttons[kind], "Escolher quantidade de " + String(ITEM_NAMES[kind]) + " para retirar", reason)
	_sync_quantities = false
	_update_resource_filter("stock")
	var selection := selected_quantities()
	var can_select_more := false
	for spin: SpinBox in quantity_inputs.values():
		if spin.value < spin.max_value:
			can_select_more = true
			break
	if withdraw_kind.is_empty():
		_action_feedback(select_all_button, "Selecionar todos os recursos, inclusive fora do filtro (não transfere)", "Todos os recursos disponíveis já estão selecionados." if not can_select_more else "")
		_action_feedback(clear_selection_button, "Limpar toda a seleção, inclusive fora do filtro (não transfere)", "Nenhum recurso selecionado." if selection.is_empty() else "")
	deposit_preview = s.preview_deposit(selection)
	_show_capacity(stock_title, "DEPÓSITO", s.stash_count(), s.stash_capacity())
	var lines: Array[String] = _deposit_receipt_lines()
	var hidden_selected := 0
	for kind in selection:
		if not stock_rows[kind].visible:
			hidden_selected += int(selection[kind])
	if hidden_selected > 0:
		lines.append("Fora do filtro: %d un. incluídas." % hidden_selected)
	lines.append("ENTRA NO DEPÓSITO")
	var total := 0
	for kind in deposit_preview.accepted:
		var count: int = deposit_preview.accepted[kind]
		total += count
		lines.append("%s ×%d" % [ITEM_NAMES.get(kind, kind), count])
	var selected_total := 0
	for count in selection.values():
		selected_total += int(count)
	var excess_total := 0
	for count in deposit_preview.excess.values():
		excess_total += int(count)
	_show_quantity(review_selected, "Selec. ", selected_total)
	_show_quantity(review_accepted, "Aceitos ", total)
	_show_quantity(review_excess, "Exced. ", excess_total)
	if excess_total > 0:
		review_excess.add_theme_color_override("font_color", GOLD)
	review_capacity.position.x = 306
	review_capacity.size.x = 256
	var projected := int(s.stash_count()) + total
	var capacity := int(s.stash_capacity())
	var free := maxi(0, capacity - projected)
	if capacity <= 0:
		review_capacity.text = "Depósito indisponível"
	elif not access_reason.is_empty():
		review_capacity.text = "Sem transferência: %d/%d • %d livres" % [projected, capacity, free]
	else:
		review_capacity.text = "Após confirmar: %d/%d • %d livres" % [projected, capacity, free]
	review_capacity.add_theme_color_override("font_color", MUTED if not access_reason.is_empty() else GOLD if free == 0 else INK)
	if selected_total == 0:
		lines.append("Selecione pelo menos um item.")
	elif total == 0:
		lines.append("Nenhum item cabe nesta seleção.")
	if not deposit_preview.excess.is_empty():
		lines.append("EXCEDENTE FICA NA MOCHILA:")
		for kind in deposit_preview.excess:
			lines.append("%s ×%d" % [ITEM_NAMES.get(kind, kind), deposit_preview.excess[kind]])
		lines.append("O excedente permanece na mochila.")
	if not s.shelter_built or not s.in_shelter:
		lines.append("Construa e entre no abrigo para depositar.")
	review_label.text = "\n".join(lines)
	# A clipped/autowrapped Label inside VBox can otherwise collapse to zero height.
	review_label.custom_minimum_size.y = maxf(100.0, lines.size() * 16.0)
	var deposit_reason := access_reason
	if deposit_reason.is_empty() and total == 0:
		deposit_reason = "Nenhum item cabe nesta seleção." if not selection.is_empty() else "Selecione pelo menos um item."
	if withdraw_kind.is_empty():
		_action_feedback(confirm_button, "Confirmar depósito • %d unidades aceitas" % total, deposit_reason)
	_refresh_withdraw(access_reason)
	var solo: bool = world.authoritative and (world.network == null or not world.network.active)
	if solo and withdraw_kind.is_empty() and selected_total > 0 and access_reason.is_empty():
		confirm_button.text = "Depositar %d de %d" % [total, selected_total]
	var focused := get_viewport().gui_get_focus_owner()
	if active_tab == "stock" and (focused == select_all_button or focused == clear_selection_button) and not Navigation.can_focus(focused):
		review_scroll.grab_focus()
	if active_tab == "stock" and withdraw_kind.is_empty():
		footer.text = _deposit_receipt_summary() if not deposit_receipt.is_empty() else "Revisão não reserva slots • excesso não é descartado." if access_reason.is_empty() else access_reason
		footer.tooltip_text = "\n".join(_deposit_receipt_lines()) if not deposit_receipt.is_empty() else ""
	_refresh_action_help()

func _ensure_maps() -> void:
	if minimap != null or not ResourceLoader.exists("res://codigo/mundo/campaign_map_view.gd"):
		return
	var script = load("res://codigo/mundo/campaign_map_view.gd")
	minimap = script.new()
	add_child(minimap)
	minimap.minimap = true
	minimap.position = Layout.MINIMAP.position
	minimap.size = Layout.MINIMAP.size
	# Under menus, not on top of their controls. The shell stays available in play.
	move_child(minimap, 0)
	inventory_open_button = _button(self, Layout.INVENTORY.position, Layout.INVENTORY.size, Copy.INVENTORY_BUTTON, show_tab.bind("inventory"))
	inventory_open_button.tooltip_text = Copy.INVENTORY_TOOLTIP
	inventory_open_button.focus_mode = Control.FOCUS_NONE
	inventory_open_button.add_theme_font_size_override("font_size", 10)
	map_settings_button = _button(self, Layout.MAP_SETTINGS.position, Layout.MAP_SETTINGS.size, "⚙", show_tab.bind("settings"))
	map_settings_button.tooltip_text = Copy.MAP_SETTINGS
	map_settings_button.focus_mode = Control.FOCUS_NONE
	map_panel = script.new()
	add_child(map_panel)
	map_panel.position = Layout.PAPER_MAP.position
	map_panel.size = Layout.PAPER_MAP.size
	var exit_map := _button(map_panel, Layout.CLOSE_MAP.position, Layout.CLOSE_MAP.size, "×", close_panels)
	exit_map.tooltip_text = Copy.CLOSE_TOOLTIP
	exit_map.focus_mode = Control.FOCUS_NONE
	if map_panel.has_signal("close_requested"):
		map_panel.connect("close_requested", close_panels)

func _has_carried_map() -> bool:
	return world != null and world.session != null and world.session.has_method("has_map") and world.session.has_map()

func _refresh_compass() -> void:
	if not _has_carried_map() or not active_tab.is_empty() or world.player == null:
		compass.update_arrow(Vector2.ZERO)
		return
	var model = world.local_record().get("map")
	if model == null or not model.has_method("has_active_destination") or not model.has_active_destination():
		compass.update_arrow(Vector2.ZERO)
		return
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		compass.update_arrow(Vector2.ZERO)
		return
	var origin: Vector3 = world.player.global_position
	var direction: Vector2 = model.destination_direction(origin)
	if direction.is_zero_approx():
		compass.update_arrow(Vector2.ZERO)
		return
	# Project a short local displacement, not a distant point behind the camera.
	var projected := camera.unproject_position(origin + Vector3(direction.x, 0, direction.y)) - camera.unproject_position(origin)
	if not projected.is_finite() or projected.is_zero_approx():
		compass.update_arrow(Vector2.ZERO)
		return
	compass.update_arrow(projected.normalized())

func _refresh_maps() -> void:
	_ensure_maps()
	if minimap == null:
		return
	if not _has_carried_map():
		map_panel.visible = false
		if active_tab == "map":
			close_panels()
	var record: Dictionary = world.local_record()
	var model = record.get("map")
	var heading := 0.0
	if world.player != null:
		var aim = world.player.get("aim_direction")
		heading = atan2(-aim.x, -aim.z) if aim is Vector3 and aim.length_squared() > 0.001 else world.player.rotation.y
	for view in [minimap, map_panel]:
		view.model = model
		view.has_physical_map = _has_carried_map()
		view.player_position = world.player.global_position if world.player != null else Vector3.ZERO
		view.heading = heading
		view.minute = world.session.minute
		view.refresh()
	minimap.visible = true
	inventory_open_button.visible = active_tab.is_empty()
	map_settings_button.visible = active_tab.is_empty()
	map_panel.visible = active_tab == "map"
	if minimap_orientation != null and model != null:
		minimap_orientation.select(0 if model.get("minimap_rotates") == true else 1)

func _refresh_help() -> void:
	var record: Dictionary = world.local_record()
	var retired_hint: String = ""
	if not world.finished and record.get("status", "active") == "active" and not record.get("sleeping", false) and (world.paused or not active_tab.is_empty()) and world.combat != null and world.combat.has_method("retired_target_hint"):
		retired_hint = world.combat.retired_target_hint()
	if world.finished:
		help_label.text = Copy.HELP_ENDED
	elif world.paused:
		help_label.text = Copy.HELP_PAUSED if retired_hint.is_empty() else Copy.HELP_PAUSED.get_slice("\n", 0) + "\n" + retired_hint
	elif active_tab == "skills":
		help_label.text = Copy.HELP_SKILLS if retired_hint.is_empty() else Copy.HELP_SKILLS.get_slice("\n", 0) + "\n" + retired_hint
	elif record.get("status", "active") == "downed":
		help_label.text = Copy.HELP_DOWNED
	elif record.get("status", "active") == "waiting":
		help_label.text = Copy.HELP_WAITING
	elif record.get("status", "active") == "dead":
		help_label.text = Copy.HELP_DEAD
	elif record.get("sleeping", false):
		help_label.text = Copy.HELP_SLEEPING
	elif active_tab.is_empty() and world.combat != null and world.combat.has_method("prompt"):
		help_label.text = world.combat.prompt() + Copy.HELP_WITH_COMBAT
	elif not retired_hint.is_empty():
		help_label.text = "Painel aberto • [Esc] voltar\n" + retired_hint
	else:
		help_label.text = Copy.HELP_PLAY

func refresh() -> void:
	if not _built or world == null or world.session == null:
		return
	var previous_focus := get_viewport().gui_get_focus_owner()
	var had_modal_focus := modal.visible and previous_focus != null and modal.is_ancestor_of(previous_focus)
	var s = world.session
	_refresh_details()
	ally_open_button.visible = _has_ally_api()
	status_fields.health.text = "SAÚDE %03d" % s.health
	status_fields.hunger.text = "COMIDA %03d" % s.hunger
	status_fields.thirst.text = "ÁGUA %03d" % s.thirst
	status_fields.stamina.text = "VIGOR %03d/%03d" % [s.stamina, s.stamina_limit()]
	health_bar.value = s.health
	food_bar.value = s.hunger
	water_bar.value = s.thirst
	stamina_bar.value = s.stamina
	stamina_bar.max_value = maxf(1.0, s.stamina_limit())
	var magazine: int = world.combat.magazine if world.combat != null else 0
	conditions_label.text = "MOCHILA %d/%d • XP %d • PISTOLA %d/4 + %d • %s" % [s.bag_count(), s.capacity, s.xp, magazine, s.inventory.get("ammo", 0), "NO ABRIGO" if s.in_shelter else "AO RELENTO"]
	var conditions: Array[String] = []
	# Small HUD fixtures/legacy roots may not expose the shared condition helper.
	if world.has_method("condition_index"):
		var weather: String = ["Calmo", "Vento", "Agitado"][world.condition_index()]
		if world.has_method("precipitation") and world.precipitation() > 0.01:
			weather = "Chuva"
		conditions.append("CONDIÇÃO " + weather)
	if s.infection > 0:
		var stage: String = {"initial": "Inicial", "severe": "Grave", "terminal": "Terminal", "dead": "Fatal"}.get(s.infection_stage(), "")
		conditions.append("INFECÇÃO %s %.1f%%" % [stage, s.infection])
	elif s.immunity_minutes > 0:
		conditions.append("IMUNIDADE")
	else:
		conditions.append("SAUDÁVEL")
	conditions_label.text += "\n" + " • ".join(conditions)
	var seed_text := "—"
	if world.campaign != null and world.campaign.layout != null:
		seed_text = str(world.campaign.layout.seed_value)
	var minute := int(s.minute) % 1440
	seed_label.text = "%02d:%02d\nSEED %s" % [minute / 60, minute % 60, seed_text]
	_refresh_notice()
	var notice_rect: Rect2 = Layout.MODAL_NOTICE if not active_tab.is_empty() else Layout.NOTICE
	notice_label.position = notice_rect.position
	notice_label.add_theme_font_size_override("font_size", 10 if not active_tab.is_empty() else 11)
	notice_label.size = notice_rect.size
	var warnings: Array[String] = []
	for kind in ["melee", "firearm"]:
		if not s.has_weapon(kind):
			weapon_labels[kind].text = ("CORPO A CORPO" if kind == "melee" else "ARMA DE FOGO") + "\nDestruída / sem arma • obtenha outra"
			continue
		var weapon: Dictionary = s.weapons[kind]
		weapon_labels[kind].text = "%s  •  %d%%\nManuseio %s • mod. só desta arma" % [weapon.title, s.weapon_durability(kind), "aprimorado" if weapon.handling > 0 else "padrão"]
		if s.weapon_durability(kind) <= 20:
			warnings.append(String(weapon.title))
	warning_label.text = "⚠ Perto de quebrar: " + ", ".join(warnings) if not warnings.is_empty() else ""
	warning_label.visible = active_tab == ""
	if s.infection_stage() in ["severe", "terminal"]:
		warning_label.text += (" · " if not warning_label.text.is_empty() else "") + ("INFECÇÃO FATAL" if s.infection_stage() == "terminal" else "INFECÇÃO GRAVE")
	_refresh_critical_state()
	_show_capacity(inventory_capacity_label, "MOCHILA", s.bag_count(), s.capacity)
	for kind in inventory_counts:
		var count := int(s.inventory.get(kind, 0))
		_show_quantity(inventory_quantities[kind], "×", count)
		if count == 0:
			inventory_quantities[kind].text += " • vazio"
		var reason := ""
		if s.permadead:
			reason = "Personagem morto."
		elif int(s.inventory.get(kind, 0)) == 0:
			reason = "Nenhuma unidade na mochila."
		_action_feedback(transfer_buttons[kind], "Passar 1 %s a um aliado próximo" % ITEM_NAMES[kind], reason)
		if consume_buttons.has(kind):
			var stored: int = _solo_stored_provisions(kind) if count == 0 and not s.permadead else 0
			if stored > 0:
				_show_quantity(inventory_quantities[kind], "Abrigo ×", stored)
				_action_feedback(consume_buttons[kind], "Usar do abrigo: " + String(ITEM_NAMES[kind]))
			else:
				_action_feedback(consume_buttons[kind], "Usar: " + String(ITEM_NAMES[kind]), reason)
	_update_resource_filter("inventory")
	footer.text = "Mundo ativo • vulnerável. Comer/beber: caminhar sim; correr/lutar não."
	footer.tooltip_text = ""
	modal_title.text = "HABILIDADES  /  Campanha pausada" if active_tab == "skills" else "SOBREVIVENTE  /  O mundo continua ativo"
	confirm_button.visible = active_tab == "stock"
	expand_button.visible = active_tab == "workshop"
	footer.size.x = 380 if active_tab == "stock" else 580
	if active_tab == "stock":
		_refresh_stock()
		footer.text = "Revisão não reserva slots • excesso não é descartado."
		if not s.shelter_built or not s.in_shelter:
			footer.text = "Construa e entre no abrigo para transferir."
		if not withdraw_kind.is_empty():
			footer.text = _withdraw_result if not _withdraw_result.is_empty() else "Retirada: escolha a quantidade e confirme."
			footer.tooltip_text = review_label.text
		elif not deposit_receipt.is_empty():
			footer.text = _deposit_receipt_summary()
			footer.tooltip_text = "\n".join(_deposit_receipt_lines())
	elif active_tab == "craft":
		_refresh_craft()
		footer.text = "DEV · criação grátis • respeita os slots da mochila." if _is_developer_mode() else "Mundo ativo • parado e vulnerável • materiais gastos ao fabricar."
	elif active_tab == "workshop":
		_refresh_workshop()
		footer.size.x = 322
		footer.text = "DEV · reparos grátis, sem abrigo." if _is_developer_mode() else "Modificação se perde se a arma quebrar." if s.in_shelter else "Construa e entre no abrigo para usar a oficina."
	elif active_tab == "shelter":
		_refresh_shelter()
		_refresh_notice()
		modal_title.text = "ABRIGO  /  Compartilhado por toda a equipe"
		footer.text = "Mundo ativo • vulnerável • Role para ver ações • [Esc] voltar"
		if not shelter_buttons.place_bed.disabled:
			footer.text = "Mundo ativo • vulnerável • Colocar cama usa a mira atual • [Esc] sair para mirar"
	elif active_tab == "settings":
		footer.text = "Preferência pessoal • não altera o mapa-múndi."
	elif active_tab == "network":
		_refresh_network()
		footer.text = network_feedback if not network_feedback.is_empty() else "Rede confiável/LAN/VPN • sem relay/NAT • sem migração do anfitrião."
	elif active_tab == "allies":
		_refresh_allies()
		modal_title.text = "ALIADOS NPC  /  Viagens e resgates [J]"
	elif active_tab == "skills":
		_refresh_skills()
		footer.text = "%d XP disponíveis • habilidades do sobrevivente, não modificações da arma." % s.xp
	_refresh_help()
	_refresh_maps()
	_refresh_compass()
	# Live resource/permission changes may disable or remove the focused control.
	# Do not steal focus on ordinary refreshes or when the world/map is active.
	if had_modal_focus and modal.visible:
		var current_focus := get_viewport().gui_get_focus_owner()
		if not Navigation.can_focus(current_focus) or not modal.is_ancestor_of(current_focus):
			if previous_focus is Button and _blocked_actions().has(previous_focus):
				_blocked_action = previous_focus
			_focus_modal(false)
	_refresh_action_help()
