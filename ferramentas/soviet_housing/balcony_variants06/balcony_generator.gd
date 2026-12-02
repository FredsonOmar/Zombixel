extends "res://inspection_free.gd"
## Isolated inspection: coherent variant per slot, never per frame.
const VARIANT_IDS := ["open_rail", "glazed_smooth", "glazed_siding", "glazed_aged"]
const VARIANT_LABELS := ["Aberta / guarda-corpo", "Envidraçada / painel liso", "Envidraçada / frisos", "Envidraçada / bege envelhecido"]
var current_seed: int = 1
var selection: Array[String] = []
var balcony_root: Node3D
var seed_input: SpinBox
var variant_menu: OptionButton
var random_button: Button
var apply_button: Button
var status_label: Label
var library: Array[PackedScene] = []

func _ready() -> void:
	for id in VARIANT_IDS:
		var packed := load("res://%s.glb" % id) as PackedScene
		assert(packed != null, "Missing balcony variant " + id)
		library.append(packed)
	balcony_root = Node3D.new()
	balcony_root.name = "SacadasVariaveis"
	add_child(balcony_root)
	build_controls()
	var initial_rng := RandomNumberGenerator.new()
	initial_rng.randomize()
	generate(initial_rng.randi_range(0, 2147483646))
	super._ready()

func build_controls() -> void:
	var layer := CanvasLayer.new()
	layer.name = "GenerationControls"
	add_child(layer)
	var panel := PanelContainer.new()
	panel.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	panel.offset_top = -54
	layer.add_child(panel)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	panel.add_child(row)
	var label := Label.new()
	label.text = "  Semente:"
	row.add_child(label)
	seed_input = SpinBox.new()
	seed_input.min_value = 0
	seed_input.max_value = 2147483647
	seed_input.step = 1
	seed_input.custom_minimum_size.x = 140
	row.add_child(seed_input)
	apply_button = Button.new()
	apply_button.text = "Gerar com esta semente"
	apply_button.pressed.connect(func(): generate(int(seed_input.value)))
	row.add_child(apply_button)
	random_button = Button.new()
	random_button.text = "Novo sorteio (N)"
	random_button.pressed.connect(next_seed)
	row.add_child(random_button)
	variant_menu = OptionButton.new()
	variant_menu.add_item("Mistura aleatória")
	for label_text in VARIANT_LABELS:
		variant_menu.add_item(label_text)
	variant_menu.item_selected.connect(func(index: int): generate(current_seed, index - 1))
	row.add_child(variant_menu)
	status_label = Label.new()
	row.add_child(status_label)

func generate(seed_value: int, forced_variant: int = -1) -> void:
	assert(forced_variant >= -1 and forced_variant < VARIANT_IDS.size())
	current_seed = seed_value
	seed_input.value = seed_value
	variant_menu.select(forced_variant + 1)
	for child in balcony_root.get_children():
		balcony_root.remove_child(child)
		child.free()
	selection.clear()
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	for floor_number in range(1, 5):
		for center in [-8.0, 8.0]:
			var choice: int = forced_variant if forced_variant >= 0 else rng.randi_range(0, VARIANT_IDS.size() - 1)
			var unit := library[choice].instantiate() as Node3D
			assert(unit != null)
			unit.name = "Sacada_%d_%s" % [floor_number, "esquerda" if center < 0 else "direita"]
			unit.position = Vector3(center, .55 + floor_number * 2.7, 0)
			unit.set_meta("variant_id", VARIANT_IDS[choice])
			balcony_root.add_child(unit)
			selection.append(VARIANT_IDS[choice])
	status_label.text = "8 sacadas | exterior em revisão"

func next_seed() -> void:
	generate((current_seed + 1) % 2147483647)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_N:
		next_seed()
		get_viewport().set_input_as_handled()
		return
	super._unhandled_input(event)
