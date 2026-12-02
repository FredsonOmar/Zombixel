extends SceneTree

const MAIN_SCENE := "res://cenas/prototipos/survival_prototype.tscn"
const TREE_CENTER := Vector3(-12.4, 0.0, -4.3)

func _initialize() -> void:
	call_deferred("_export_models")

func _export_models() -> void:
	var output_dir := OS.get_environment("MODEL_PREVIEW_EXPORT_DIR")
	if output_dir.is_empty():
		push_error("MODEL_PREVIEW_EXPORT_DIR is required")
		quit(1)
		return
	var dir_error := DirAccess.make_dir_recursive_absolute(output_dir)
	if dir_error != OK and dir_error != ERR_ALREADY_EXISTS:
		push_error("Could not create export directory: %s" % dir_error)
		quit(1)
		return
	var packed := load(MAIN_SCENE) as PackedScene
	if packed == null:
		push_error("Could not load %s" % MAIN_SCENE)
		quit(1)
		return
	var world := packed.instantiate()
	root.add_child(world)
	await process_frame
	var models: Array[Dictionary] = []
	var sedan := world.find_child("AbandonedSedan", true, false) as Node3D
	if sedan == null:
		push_error("Could not find AbandonedSedan")
		quit(1)
		return
	models.append({"slug": "sedan", "label": "Sedã abandonado", "source": sedan})
	var tree := _build_tree_model(world)
	if tree == null:
		push_error("Could not collect the generated tree meshes")
		quit(1)
		return
	models.append({"slug": "tree", "label": "Árvore", "source": tree})
	var bottle_item: Node = world.find_child("Loot_Água", true, false)
	var bottle := bottle_item.find_child("Bottle", true, false) as Node3D if bottle_item else null
	if bottle == null:
		push_error("Could not find the water-bottle mesh")
		quit(1)
		return
	models.append({"slug": "water-bottle", "label": "Garrafa de água", "source": bottle})
	var can_item: Node = world.find_child("Loot_Enlatado", true, false)
	var can := can_item.find_child("Supply", true, false) as Node3D if can_item else null
	if can == null:
		push_error("Could not find the supply-can mesh")
		quit(1)
		return
	models.append({"slug": "supply-can", "label": "Lata de suprimentos", "source": can})
	var failed := false
	for entry: Dictionary in models:
		if not _export_model(entry, output_dir):
			failed = true
	tree.free()
	world.queue_free()
	await process_frame
	quit(1 if failed else 0)

func _build_tree_model(world: Node) -> Node3D:
	var tree := Node3D.new()
	tree.name = "Tree"
	for child in world.get_children():
		if child is MeshInstance3D:
			var offset: Vector3 = child.global_position - TREE_CENTER
			if Vector2(offset.x, offset.z).length() <= 1.5:
				var mesh_copy := child.duplicate() as MeshInstance3D
				mesh_copy.position = offset
				tree.add_child(mesh_copy)
	return tree if tree.get_child_count() > 0 else null

func _export_model(entry: Dictionary, output_dir: String) -> bool:
	var source := entry["source"] as Node3D
	if source == null:
		push_error("Missing source node for %s" % entry["slug"])
		return false
	var model := source.duplicate() as Node3D
	model.name = str(entry["label"]).replace(" ", "_")
	model.position = Vector3.ZERO
	root.add_child(model)
	var document := GLTFDocument.new()
	document.root_node_mode = GLTFDocument.ROOT_NODE_MODE_KEEP_ROOT
	var state := GLTFState.new()
	state.scene_name = str(entry["label"])
	var result := document.append_from_scene(model, state)
	var output_path := output_dir.path_join("%s.glb" % entry["slug"])
	if result == OK:
		result = document.write_to_filesystem(state, output_path)
	if result != OK:
		push_error("Could not export %s: %s" % [entry["slug"], result])
	else:
		print("MODEL_GLB|", entry["slug"], "|", output_path, "|", state.get_nodes().size(), " nodes | ", state.get_meshes().size(), " meshes")
	model.queue_free()
	return result == OK
