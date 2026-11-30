extends CanvasLayer

var world: Node3D
var clock_label: Label
var needs_label: Label
var gear_label: Label
var bag_label: Label
var bag_panel: Panel
var notice_label: Label
var help_label: Label
var home_panel: Panel
var home_stock: Label
var rest_button: Button
var repair_melee_button: Button
var repair_gun_button: Button
var upgrade_button: Button
var destination_buttons: Array[Button] = []
var health_bar: ProgressBar
var food_bar: ProgressBar
var water_bar: ProgressBar
var pause_panel: Panel
var campaign_label: Label

func _style(color: Color, border := Color("#526558")) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = color
	style.border_color = border
	style.set_border_width_all(1)
	style.set_corner_radius_all(3)
	return style

func _panel(parent: Node, at: Vector2, dimensions: Vector2) -> Panel:
	var panel := Panel.new()
	panel.position = at
	panel.size = dimensions
	panel.add_theme_stylebox_override("panel", _style(Color(0.055, 0.075, 0.065, 0.96)))
	parent.add_child(panel)
	return panel

func _label(parent: Node, at: Vector2, dimensions: Vector2, size_value := 13) -> Label:
	var label := Label.new()
	label.position = at
	label.size = dimensions
	label.add_theme_font_size_override("font_size", size_value)
	label.add_theme_color_override("font_color", Color("#e8dfc9"))
	parent.add_child(label)
	return label

func _button(parent: Node, at: Vector2, dimensions: Vector2, text: String, action: Callable) -> Button:
	var button := Button.new()
	button.position = at
	button.size = dimensions
	button.text = text
	button.focus_mode = Control.FOCUS_NONE
	button.add_theme_font_size_override("font_size", 12)
	button.add_theme_color_override("font_color", Color("#eee5ce"))
	button.add_theme_stylebox_override("normal", _style(Color("#263c32")))
	button.add_theme_stylebox_override("hover", _style(Color("#3a5646"), Color("#d0bd87")))
	button.add_theme_stylebox_override("pressed", _style(Color("#17271f")))
	button.pressed.connect(action)
	parent.add_child(button)
	return button

func _bar(at: Vector2, color: Color) -> ProgressBar:
	var bar := ProgressBar.new()
	bar.position = at
	bar.show_percentage = false
	bar.add_theme_stylebox_override("background", _style(Color("#252c28"), Color("#252c28")))
	bar.add_theme_stylebox_override("fill", _style(color, color))
	add_child(bar)
	bar.size = Vector2(126, 5)
	return bar

func _ready() -> void:
	layer = 2
	_panel(self, Vector2(8, 6), Vector2(624, 80))
	needs_label = _label(self, Vector2(16, 9), Vector2(420, 20))
	health_bar = _bar(Vector2(16, 31), Color("#bd755e"))
	food_bar = _bar(Vector2(157, 31), Color("#b8a362"))
	water_bar = _bar(Vector2(298, 31), Color("#739da3"))
	gear_label = _label(self, Vector2(16, 43), Vector2(425, 20), 12)
	campaign_label = _label(self, Vector2(16, 64), Vector2(604, 18), 11)
	clock_label = _label(self, Vector2(435, 10), Vector2(186, 52), 12)
	clock_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	bag_panel = _panel(self, Vector2(492, 96), Vector2(140, 133))
	bag_label = _label(self, Vector2(501, 101), Vector2(125, 123), 11)
	var bottom := _panel(self, Vector2(8, 316), Vector2(624, 38))
	bottom.mouse_filter = Control.MOUSE_FILTER_IGNORE
	help_label = _label(self, Vector2(16, 319), Vector2(610, 34), 11)
	notice_label = _label(self, Vector2(36, 282), Vector2(568, 29), 13)
	notice_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	notice_label.add_theme_color_override("font_color", Color("#ffe1a0"))
	notice_label.add_theme_constant_override("outline_size", 5)
	notice_label.add_theme_color_override("font_outline_color", Color("#111c18"))
	home_panel = _panel(self, Vector2(44, 93), Vector2(552, 214))
	var title := _label(home_panel, Vector2(12, 6), Vector2(525, 22), 16)
	title.text = "ABRIGO  /  Um mundo contínuo lá fora"
	home_stock = _label(home_panel, Vector2(12, 32), Vector2(528, 42), 12)
	destination_buttons.append(_button(home_panel, Vector2(12, 73), Vector2(172, 38), "[Enter] Sair pela porta\nExplorar a pé", func(): world.start_outing()))
	var area_info := _label(home_panel, Vector2(196, 73), Vector2(340, 38), 11)
	area_info.text = "Residencial: comida/água • baixo–médio\nClínica: remédios • alto / Industrial: sucata • alto"
	var freedom := _label(home_panel, Vector2(12, 115), Vector2(530, 18), 11)
	freedom.text = "[K] Habilidades / estudar manuais entregues • infecção NÃO para no abrigo."
	rest_button = _button(home_panel, Vector2(12, 138), Vector2(172, 27), "[T] Descansar", func(): world.toggle_rest())
	_button(home_panel, Vector2(190, 138), Vector2(172, 27), "[F5] Salvar abrigo", func(): world.manual_save())
	_button(home_panel, Vector2(368, 138), Vector2(172, 27), "[F9] Carregar salvo", func(): world.manual_load())
	repair_melee_button = _button(home_panel, Vector2(12, 174), Vector2(172, 27), "Reparar pé de cabra • 2 suc.", func(): world.repair("melee"))
	repair_gun_button = _button(home_panel, Vector2(190, 174), Vector2(172, 27), "Reparar pistola • 2 suc.", func(): world.repair("firearm"))
	upgrade_button = _button(home_panel, Vector2(368, 174), Vector2(172, 27), "Melhorar recarga • 4 suc.", func(): world.upgrade())
	pause_panel = _panel(self, Vector2(130, 124), Vector2(380, 110))
	var pause_text := _label(pause_panel, Vector2(14, 10), Vector2(352, 90), 15)
	pause_text.text = "PAUSADO\n[Esc] Continuar\nO tempo e os infectados estão parados."
	pause_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	pause_panel.visible = false

func refresh() -> void:
	var s = world.session
	var health: int = world.player.health
	needs_label.text = "SAÚDE %03d         COMIDA %03d%%       ÁGUA %03d%%" % [health, s.hunger, s.thirst]
	health_bar.value = health
	food_bar.value = s.hunger
	water_bar.value = s.thirst
	var infection_text: String = "INFECÇÃO %.1f%%" % s.infection if s.infection > 0 else "IMUNE %.1f dias" % (s.immunity_minutes / 1440.0) if s.immunity_minutes > 0 else "Sem infecção"
	campaign_label.text = "VIGOR %03d/%03d • XP %d • %s • [M] Mapa ativo / [K] Habilidades pausa" % [world.stamina, world.stamina_limit(), s.xp, infection_text]
	campaign_label.add_theme_color_override("font_color", Color("#f3a585") if s.infection > 0 else Color("#d3d8b5"))
	gear_label.text = "PISTOLA %d/4 + %d  |  %s  |  ARMAS %d / %d%%" % [world.magazine, world.ammo_count(), "RECARGA %.1fs" % world.reload_remaining if world.reload_remaining > 0 else "PRONTA", s.firearm_durability, s.melee_durability]
	var minutes := int(s.minute)
	var until_dark: String = "NOITE • infectados atentos" if s.is_night() else "ESCURECER EM %d min" % s.minutes_until_dark()
	clock_label.text = "%02d:%02d  •  %s\n%s\n%s" % [minutes / 60, minutes % 60, "ABRIGO" if world.is_home() else world.district_name(), until_dark, world.conditions_text()]
	bag_label.text = "MOCHILA %d/%d\n[1] Comida       %d\n[2] Água            %d\n[3] Remédios    %d\nSucata %d • Balas %d" % [s.bag_count(), s.capacity, s.inventory.food, s.inventory.water, s.inventory.medicine, s.inventory.scrap, s.inventory.ammo]
	var manuals := 0
	for kind in ["manual_combat", "manual_stealth", "manual_survival", "manual_workshop"]:
		manuals += int(s.inventory[kind])
	bag_label.text += "\n[4] Cura rara %d\nManuais %d • levar à base" % [s.inventory.cure, manuals]
	home_stock.text = "DEPÓSITO   Comida %d  •  Água %d  •  Remédios %d  •  Sucata %d  •  Balas %d\nSaída %02d  |  Manuseio %d  |  [1/2/3] Consumir do depósito" % [s.stash.food, s.stash.water, s.stash.medicine, s.stash.scrap, s.stash.ammo, s.expedition, s.handling_level]
	home_panel.visible = world.is_home() and not world.finished and not world.simulation_paused()
	bag_panel.visible = not world.is_home()
	bag_label.visible = not world.is_home()
	notice_label.visible = not world.is_home() and not world.finished
	pause_panel.visible = world.paused
	rest_button.text = "[T] Parar descanso" if s.resting else "[T] Descansar (+saúde/tempo)"
	upgrade_button.text = "Manuseio aprimorado ✓" if s.handling_level > 0 else "Melhorar recarga • 4 suc."
	var repair_cost := 1 if s.has_skill("workshop_special") else 2
	repair_melee_button.text = "Reparar pé de cabra • %d suc." % repair_cost
	repair_gun_button.text = "Reparar pistola • %d suc." % repair_cost
	repair_melee_button.disabled = s.melee_durability >= 100 or s.stash.scrap < repair_cost
	repair_gun_button.disabled = s.firearm_durability >= 100 or s.stash.scrap < repair_cost
	upgrade_button.disabled = s.handling_level > 0 or s.stash.scrap < 4
	help_label.text = "WASD mover • Shift correr • Ctrl agachar • Mouse tiro • Espaço golpe • R recarga • F pegar / voltar\n[Q] Esquiva • [E] Execução/disputa • [1/2/3/4] Consumir • [M] Mapa • [K] Habilidades • Esc pausa"
	if world.is_home():
		help_label.text = "[1/2/3] Consumir do depósito • Cada saída leva até 4 balas de reserva • [Esc] Pausa\n" + notice_label.text
	if world.finished:
		help_label.text = ("[F5] Registrar encerramento • [N] Confirmar outra partida (duas vezes)" if s.permadead else "[Enter] Retornar ao abrigo • XP, depósito e infecção são mantidos") + "\n" + notice_label.text
