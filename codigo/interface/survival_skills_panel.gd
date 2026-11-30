extends Panel

var world: Node3D
var xp_label: Label
var buttons: Dictionary = {}
var info_label: Label

func _ready() -> void:
	position = Vector2(12, 88)
	size = Vector2(616, 222)
	var background := StyleBoxFlat.new()
	background.bg_color = Color("#101e19")
	background.border_color = Color("#7d8c6a")
	background.set_border_width_all(1)
	add_theme_stylebox_override("panel", background)
	xp_label = _label(Vector2(12, 5), Vector2(590, 22), 15)
	var trees := {"combat": "COMBATE", "stealth": "FURTIVIDADE", "survival": "SOBREVIVÊNCIA", "workshop": "OFICINA"}
	var column := 0
	for tree in trees:
		var x := 10 + column * 151
		var heading := _label(Vector2(x, 32), Vector2(145, 18), 12)
		heading.text = trees[tree]
		var row := 0
		for suffix in ["_1", "_2", "_special"]:
			var id: String = tree + suffix
			var button := Button.new()
			button.position = Vector2(x, 53 + row * 45)
			button.size = Vector2(143, 41)
			button.focus_mode = Control.FOCUS_NONE
			button.add_theme_font_size_override("font_size", 11)
			for variant in ["normal", "hover", "pressed", "disabled"]:
				var card := StyleBoxFlat.new()
				card.bg_color = Color("#314a3a") if variant == "hover" else Color("#1b2821") if variant == "disabled" else Color("#23382c")
				card.border_color = Color("#748767") if variant != "disabled" else Color("#3c4940")
				card.set_border_width_all(1)
				card.set_corner_radius_all(3)
				button.add_theme_stylebox_override(variant, card)
			button.pressed.connect(func(): _choose(id))
			button.mouse_entered.connect(func(): _describe(id))
			add_child(button)
			buttons[id] = button
			row += 1
		column += 1
	info_label = _label(Vector2(12, 190), Vector2(592, 28), 11)
	info_label.text = "[K] Fechar • MUNDO PAUSADO • Compradas ficam ativas; nenhuma escolha exclui outra."
	visible = false

func _label(at: Vector2, dimensions: Vector2, font_size: int) -> Label:
	var label := Label.new()
	label.position = at
	label.size = dimensions
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", Color("#e8dfc9"))
	add_child(label)
	return label

func _choose(id: String) -> void:
	var definition: Dictionary = world.session.SKILLS[id]
	if str(definition.manual).is_empty():
		world.buy_skill(id)
	else:
		world.study_manual(definition.manual)
	refresh()

func _describe(id: String) -> void:
	var definition: Dictionary = world.session.SKILLS[id]
	info_label.text = definition.description + "  |  [K] Fechar • mundo pausado"

func refresh() -> void:
	var session = world.session
	xp_label.text = "HABILIDADES  •  %d XP disponíveis  •  todos os efeitos são cumulativos" % session.xp
	for id in buttons:
		var button: Button = buttons[id]
		var definition: Dictionary = session.SKILLS[id]
		var owned: bool = session.has_skill(id)
		var manual: String = definition.manual
		var requirement: String = definition.prerequisite
		var locked: bool = not requirement.is_empty() and not session.has_skill(requirement)
		var manual_status := "Manual → estudar" if world.is_home() and not manual.is_empty() and session.stash[manual] > 0 else "Manual → levar à base"
		button.text = definition.title + "\n" + ("ATIVA ✓" if owned else manual_status if not manual.is_empty() else "Requer a anterior" if locked else "%d XP • adquirir" % definition.cost)
		button.tooltip_text = definition.description
		button.disabled = owned or session.permadead or (not manual.is_empty() and (not world.is_home() or session.stash[manual] <= 0)) or (manual.is_empty() and (locked or session.xp < definition.cost))
