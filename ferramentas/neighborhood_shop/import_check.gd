extends SceneTree
## Isolated GLB resource audit, not a gameplay test or visual acceptance.

func _initialize() -> void:
	call_deferred("run")

func fail(message: String) -> void:
	push_error(message)
	quit(1)

func run() -> void:
	var path := OS.get_environment("SHOP_GLB")
	var report_path := OS.get_environment("SHOP_IMPORT_REPORT")
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(path, state) != OK:
		fail("Shop GLB import failed")
		return
	var model := doc.generate_scene(state) as Node3D
	if model == null:
		fail("Shop GLB scene is null")
		return
	var meshes := 0
	var triangles := 0
	var surfaces := 0
	for child in model.find_children("*", "MeshInstance3D", true, false):
		var mesh := child as MeshInstance3D
		meshes += 1
		for surface in range(mesh.mesh.get_surface_count()):
			var arrays := mesh.mesh.surface_get_arrays(surface)
			triangles += arrays[Mesh.ARRAY_INDEX].size() / 3
			surfaces += 1
			if mesh.mesh.surface_get_material(surface) == null:
				fail("Missing imported shop surface material")
				model.free()
				return
	if meshes != 10 or triangles != 2212 or surfaces != 10:
		fail("Unexpected shop inventory: %s / %s / %s" % [meshes, triangles, surfaces])
		model.free()
		return
	var report := {"engine": Engine.get_version_info().string, "meshes": meshes, "triangles": triangles, "surfaces": surfaces, "resource_checks": surfaces + 4, "errors": [], "visual_acceptance": false}
	var file := FileAccess.open(report_path, FileAccess.WRITE)
	if file == null:
		fail("Cannot write shop import report")
		model.free()
		return
	file.store_string(JSON.stringify(report, "\t"))
	file.close()
	model.free()
	print("SHOP IMPORT RESULT " + JSON.stringify(report))
	quit(0)
