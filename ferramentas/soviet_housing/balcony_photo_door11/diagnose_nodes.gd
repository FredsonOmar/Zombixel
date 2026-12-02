extends SceneTree
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var scene := (load("res://inspection.tscn") as PackedScene).instantiate()
	root.add_child(scene)
	await process_frame
	var rows := []
	for node in scene.find_children("*","Node3D",true,false):
		if "BalconyDoor_1_left" in str(node.name) or ("balcony_door_1_left_leaf_" in str(node.name) and ("left_stile" in str(node.name) or "hinge_stile" in str(node.name))):
			rows.append({"path":str(node.get_path()),"children":node.get_child_count(),"rotation":str(node.rotation),"position":str(node.global_position)})
	print("BEFORE ",JSON.stringify(rows))
	scene.call("set_door_progress",1.0)
	rows=[]
	for node in scene.find_children("*","Node3D",true,false):
		if "BalconyDoor_1_left" in str(node.name) or ("balcony_door_1_left_leaf_" in str(node.name) and ("left_stile" in str(node.name) or "hinge_stile" in str(node.name))):
			rows.append({"path":str(node.get_path()),"children":node.get_child_count(),"rotation":str(node.rotation),"position":str(node.global_position)})
	print("AFTER ",JSON.stringify(rows))
	quit()
