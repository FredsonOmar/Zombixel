extends Node3D
## Instancie o GLB importado no Godot. Defina a semente e o ID antes de adicionar
## ao mundo para manter a composição quando o prédio sair e voltar por streaming.

const TYPES := ["abrir", "aberta", "correr", "madeira"]
const SLOT_COUNT := 8

@export var semente_da_geracao: int = 0
@export var id_do_predio: String = ""

func _ready() -> void:
	var variants := get_node_or_null("VariantesDeSacada") as Node3D
	if variants == null:
		push_error("O bloco residencial foi importado sem as variações de sacada.")
		return
	var rng := RandomNumberGenerator.new()
	if semente_da_geracao == 0:
		rng.randomize()
	else:
		rng.seed = ("%d:%s:sacadas" % [semente_da_geracao, id_do_predio]).hash()

	var selection: Array[int] = []
	for slot in range(SLOT_COUNT):
		selection.append(slot if slot < TYPES.size() else rng.randi_range(0, TYPES.size() - 1))
	for i in range(selection.size() - 1, 0, -1):
		var j := rng.randi_range(0, i)
		var value := selection[i]
		selection[i] = selection[j]
		selection[j] = value

	var replacements: Array[Node3D] = []
	for slot in range(SLOT_COUNT):
		var original := get_node_or_null("SacadaSlot%d" % slot) as Node3D
		var choice := variants.get_node_or_null("Sacada%dTipo%d" % [slot, selection[slot]]) as Node3D
		if original == null or choice == null:
			push_error("Sacada %d sem modelo compatível no bloco residencial." % slot)
			return
		replacements.append(choice)

	for slot in range(SLOT_COUNT):
		var label := "SacadaSlot%d" % slot
		var original := get_node(label)
		original.free()
		var replacement := replacements[slot]
		variants.remove_child(replacement)
		replacement.name = label
		replacement.set_meta("tipo_de_sacada", TYPES[selection[slot]])
		add_child(replacement)
	variants.free()
