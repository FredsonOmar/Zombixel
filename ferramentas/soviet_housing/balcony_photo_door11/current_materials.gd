extends SceneTree
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var s := (load("res://inspection.tscn") as PackedScene).instantiate()
	root.add_child(s)
	await process_frame
	for mesh in s.get_node("ModeloCorrigido").find_children("*","MeshInstance3D",true,false):
		if str(mesh.name).begins_with("balcony_door11_1_left"):
			var mat = mesh.get_active_material(0)
			print(mesh.name," MAT ",mat.resource_name," COLOR ",mat.albedo_color," TEXTURE ",mat.albedo_texture)
	quit(0)
