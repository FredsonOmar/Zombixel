extends SceneTree
## Real input/open-progress/close/restart and preservation; GPU captures separate from art approval.
var subject: Node3D
var checks := 0
var images: Array[String] = []
var out := OS.get_environment("DOOR_OUTPUT")
var begun := 0

func _initialize() -> void:
	begun = Time.get_ticks_msec()
	call_deferred("run")

func _process(_delta: float) -> bool:
	if Time.get_ticks_msec()-begun > 90000:
		push_error("Door test watchdog")
		quit(1)
	return false

func check(ok: bool, message: String) -> void:
	if not ok:
		push_error("FAIL " + message)
		quit(1)
		assert(false,message)
	checks += 1

func wait_seconds(seconds: float) -> void:
	await create_timer(seconds).timeout

func click(button: Button) -> void:
	for pressed in [true,false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.position = button.get_global_rect().get_center()
		event.pressed = pressed
		root.push_input(event)
		await process_frame

func key_p() -> void:
	for pressed in [true,false]:
		var event := InputEventKey.new()
		event.physical_keycode = KEY_P
		event.pressed = pressed
		root.push_input(event)
		await process_frame

func snapshot() -> Dictionary:
	var result := {}
	for mesh in subject.get_node("ModeloCorrigido").find_children("*","MeshInstance3D",true,false):
		if str(mesh.name).contains("_leaf_"):
			continue
		result[str(mesh.get_path())] = mesh.global_transform
	return result

func capture(label: String) -> void:
	for frame in range(12):await process_frame
	RenderingServer.force_draw()
	await RenderingServer.frame_post_draw
	var path := out.path_join(label+".png")
	check(root.get_texture().get_image().save_png(path)==OK,"capture "+label)
	images.append(path)

func close_view() -> void:
	subject.set("target",Vector3(-8,4.4,4.65))
	subject.set("orbit_distance",7.0)
	subject.set("yaw",0.32)
	subject.set("pitch",0.08)
	(subject.get_node("Camera3D") as Camera3D).size = 3.5
	subject.call("update_camera")

func run() -> void:
	subject = (load("res://inspection.tscn") as PackedScene).instantiate()
	root.add_child(subject)
	for frame in range(8):await process_frame
	var hinges: Array = subject.get("door_hinges")
	check(hinges.size()==8,"all eight door hinges imported")
	var button := subject.get("door_button") as Button
	check(root.get_visible_rect().encloses(button.get_global_rect()),"door button fits real window")
	for name in ["seed_input","variant_menu","apply_button","random_button","status_label"]:
		check(root.get_visible_rect().encloses((subject.get(name) as Control).get_global_rect()),"existing control fits "+name)
	var fixed := snapshot()
	var glass_centers: Array[Vector3] = []
	var glass_nodes: Array[MeshInstance3D] = []
	for hinge in hinges:
		var glass := hinge.find_child("*upper_glass*",true,false) as MeshInstance3D
		check(glass != null,"active photo door has upper glass")
		glass_nodes.append(glass)
		glass_centers.append(glass.to_global(glass.get_aabb().get_center()))
	subject.call("generate",10,0)
	close_view()
	await capture("sacada-porta-fechada")
	await click(button)
	await wait_seconds(0.22)
	var progress := float(subject.get("door_progress"))
	check(progress>0.0 and progress<1.0,"real click produces intermediate opening")
	await wait_seconds(0.65)
	for hinge in hinges:check(absf(hinge.rotation.y+PI*0.5)<0.0001,"leaf reaches inward90deg")
	for index in range(8):
		var moved := glass_nodes[index].to_global(glass_nodes[index].get_aabb().get_center())
		check(moved.distance_to(glass_centers[index]) > 0.3,"actual visible leaf geometry moves")
		check(moved.z < glass_centers[index].z - 0.25,"actual glass geometry moves inward")
	check(snapshot()==fixed,"fixed shell/frame unchanged on opening")
	await capture("sacada-porta-aberta")
	# Inspect the full-height passage behind the rail without inventing an interior.
	subject.set("target",Vector3(-8,4.4,4.45))
	subject.set("orbit_distance",2.0)
	subject.set("yaw",0.0)
	subject.set("pitch",0.0)
	(subject.get_node("Camera3D") as Camera3D).size = 2.7
	subject.call("update_camera")
	await capture("porta-aberta-detalhe")
	await key_p()
	await wait_seconds(0.85)
	for hinge in hinges:check(absf(hinge.rotation.y)<0.0001,"key closes leaf")
	check(not subject.get("door_open"),"closed action state")
	await key_p()
	await wait_seconds(0.85)
	for hinge in hinges:check(absf(hinge.rotation.y+PI*0.5)<0.0001,"key reopens after close")
	var first: Array = subject.get("selection").duplicate()
	subject.call("generate",10,0)
	check(subject.get("selection")==first,"seed rebuild stable")
	check(subject.get("door_progress")==1.0,"balcony generation leaves door state intact")
	for variant in range(5):
		subject.call("generate",10,variant)
		check(subject.get("selection").size()==8,"variant retains eight balconies")
		check(subject.get("door_hinges").size()==8,"variant retains eight doors")
	check(snapshot()==fixed,"fixed shell unchanged through variants and cycles")
	subject.call("generate",12)
	subject.call("show_building")
	(subject.get_node("Camera3D") as Camera3D).size=24
	subject.set("yaw",0.25)
	subject.set("pitch",0.12)
	subject.call("update_camera")
	await capture("fachada-portas-abertas")
	subject.queue_free()
	await process_frame
	subject = (load("res://inspection.tscn") as PackedScene).instantiate()
	root.add_child(subject)
	await process_frame
	check(not subject.get("door_open") and subject.get("door_progress")==0.0,"scene restart resets doors closed")
	var result := {"passed":true,"checks":checks,"images":images,"actual_mouse_and_keyboard_input":true,"door_count":8,"inward_degrees":90,"all_five_variants":true,"campaign_integration":false,"human_approval":false}
	var file := FileAccess.open(out.path_join("door-validation.json"),FileAccess.WRITE)
	file.store_string(JSON.stringify(result,"  "));file.close()
	print("BALCONY_DOORS_NATIVE_RESULT ",JSON.stringify(result))
	quit(0)
