@tool
extends EditorScenePostImport

const Building = preload("res://codigo/mundo/bloco_residencial_sovietico.gd")

func _post_import(scene: Node) -> Object:
	var building := scene as Node3D
	if building != null and not building.has_node("SacadaSlot0"):
		building = scene.get_node_or_null("BlocoResidencialSovietico") as Node3D
	if building == null or not building.has_node("SacadaSlot0"):
		push_error("O GLB não contém a estrutura do bloco residencial.")
		return null
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	state.handle_binary_image = GLTFState.HANDLE_BINARY_IMAGE_MODE_EMBED_AS_UNCOMPRESSED
	var err := document.append_from_file(get_source_file(), state)
	if err != OK:
		push_error("Falha ao ler o GLB do bloco residencial: " + error_string(err))
		return null
	var scenes: Array = state.json.get("scenes", [])
	if scenes.size() != 2 or scenes[1].get("name", "") != "VariantesDeSacada":
		push_error("O GLB não contém a cena de variações de sacada.")
		return null
	state.root_nodes = PackedInt32Array(scenes[1].nodes)
	var bank_scene := document.generate_scene(state) as Node3D
	var variants := bank_scene if bank_scene != null and bank_scene.name == "VariantesDeSacada" else (
		bank_scene.get_node_or_null("VariantesDeSacada") as Node3D if bank_scene != null else null)
	if variants == null or variants.get_child_count() != 32:
		push_error("O GLB não contém quatro tipos para cada uma das oito sacadas.")
		if bank_scene != null:
			bank_scene.free()
		return null
	if variants != bank_scene:
		bank_scene.remove_child(variants)
		bank_scene.free()
	variants.visible = false
	if building != scene:
		scene.remove_child(building)
		for child in building.get_children():
			_set_scene_owner(child, building)
	building.add_child(variants)
	_set_scene_owner(variants, building)
	building.set_script(Building)
	return building

func _set_scene_owner(node: Node, scene: Node) -> void:
	node.owner = scene
	for child in node.get_children():
		_set_scene_owner(child, scene)
