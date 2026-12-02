extends SceneTree
## Native input, actual moving glass, fixed leaves, seven variants and restart.
var subject: Node3D
var out := OS.get_environment("WINDOW16_OUTPUT")
var checks := 0
var images: Array[String] = []
var started := 0
func _initialize() -> void:
	started=Time.get_ticks_msec()
	call_deferred("run")
func _process(_delta: float) -> bool:
	if Time.get_ticks_msec()-started>120000:
		push_error("WINDOW16 watchdog")
		quit(1)
	return false
func check(ok: bool, message: String) -> void:
	if not ok:
		push_error("WINDOW16_FAIL "+message)
		quit(1)
		assert(false,message)
	checks+=1
func capture(name: String) -> void:
	for i in range(12):await process_frame
	RenderingServer.force_draw()
	await RenderingServer.frame_post_draw
	var path := out.path_join(name+".png")
	check(root.get_texture().get_image().save_png(path)==OK,"capture "+name)
	images.append(path)
func key(code: int) -> void:
	for pressed in [true,false]:
		var e := InputEventKey.new()
		e.physical_keycode=code
		e.pressed=pressed
		root.push_input(e)
		await process_frame
func click(button: Button) -> void:
	for pressed in [true,false]:
		var e := InputEventMouseButton.new()
		e.position=button.get_global_rect().get_center()
		e.button_index=MOUSE_BUTTON_LEFT
		e.pressed=pressed
		root.push_input(e)
		await process_frame
func fixed_signature() -> Dictionary:
	var result := {}
	var moving := {}
	for record in subject.get("window_records"):moving[record["node"]]=true
	for mesh in subject.find_children("*","MeshInstance3D",true,false):
		var cursor: Node = mesh
		var moves := false
		while cursor!=null:
			if moving.has(cursor):moves=true;break
			cursor=cursor.get_parent()
		if not moves:result[str(mesh.get_path())]=mesh.global_transform
	return result
func glass_of(pivot: Node3D) -> MeshInstance3D:
	for mesh in pivot.find_children("*","MeshInstance3D",true,false):
		if mesh.get_active_material(0).resource_name=="glass_blue_gray":return mesh
	return null
func view() -> void:
	subject.set("target",Vector3(-8,4.58,5.0))
	subject.set("orbit_distance",6.0)
	subject.set("yaw",0.28)
	subject.set("pitch",0.08)
	subject.get_node("Camera3D").size=3.0
	subject.call("update_camera")
func run() -> void:
	subject=(load("res://inspection.tscn") as PackedScene).instantiate()
	root.add_child(subject)
	for i in range(8):await process_frame
	check(subject.get("library").size()==7,"seven libraries, old five retained")
	check((subject.get("variant_menu") as OptionButton).item_count==8,"seven options plus random")
	for control_name in ["seed_input","apply_button","random_button","variant_menu","status_label","door_button","window_button"]:
		check(root.get_visible_rect().encloses((subject.get(control_name) as Control).get_global_rect()),"control fits "+control_name)
	for variant in [5,6]:
		subject.call("generate",10,variant)
		subject.set_process(false)
		var records: Array=subject.get("window_records")
		check(records.size()==16,"two moving leaves per balcony")
		check(not subject.get("window_button").disabled,"window action enabled")
		var fixed := fixed_signature()
		var glasses: Array[MeshInstance3D]=[]
		var centers: Array[Vector3]=[]
		for record in records:
			var glass := glass_of(record["node"])
			check(glass!=null,"glass attached to moving leaf")
			glasses.append(glass)
			centers.append(glass.to_global(glass.get_aabb().get_center()))
		view()
		await capture("%d-fechada" % variant)
		await click(subject.get("window_button"))
		await create_timer(0.20).timeout
		check(float(subject.get("window_progress"))>0 and float(subject.get("window_progress"))<1,"intermediate action progress")
		await create_timer(0.65).timeout
		check(is_equal_approx(subject.get("window_progress"),1.0),"open endpoint")
		for i in range(records.size()):
			var record: Dictionary=records[i]
			var pivot := record["node"] as Node3D
			var center := glasses[i].to_global(glasses[i].get_aabb().get_center())
			check(center.distance_to(centers[i])>0.45,"visible glass actually moved")
			if variant==5:
				check(absf(pivot.position.x-(record["base"].x+float(record["slide"])))<0.00001,"slider full lateral course")
				check(absf(center.z-centers[i].z)<0.00001,"slider stays on track depth")
			else:
				check(absf(pivot.rotation.y-float(record["angle"]))<0.00001,"casement reaches outward angle")
				check(center.z>centers[i].z+0.45,"actual pane moves toward outside +Z")
		check(fixed_signature()==fixed,"fixed side leaves,frame,panels and building remain fixed")
		await capture("%d-aberta" % variant)
		await key(KEY_J)
		await create_timer(0.85).timeout
		check(not subject.get("window_open") and is_zero_approx(subject.get("window_progress")),"J closes")
		for i in range(glasses.size()):check(glasses[i].to_global(glasses[i].get_aabb().get_center()).distance_to(centers[i])<0.00001,"closed glass returns")
		await key(KEY_J)
		await create_timer(0.20).timeout
		await key(KEY_J)
		await create_timer(0.85).timeout
		check(not subject.get("window_open") and is_zero_approx(subject.get("window_progress")),"rapid reversal does not leave competing tween")
		await key(KEY_J)
		await create_timer(0.85).timeout
		subject.call("generate",10,variant)
		check(subject.get("window_records").size()==16 and is_equal_approx(subject.get("window_progress"),1.0),"regeneration rebinds moving leaves preserving open state")
		for record in subject.get("window_records"):
			check(is_instance_valid(record["node"]),"new instance bound, not freed old node")
		subject.call("toggle_windows")
		await create_timer(0.85).timeout
		check(is_zero_approx(subject.get("window_progress")),"close after rebind")
	# Old variants remain usable and do not pretend to have this new mechanism.
	for variant in range(5):
		subject.call("generate",10,variant)
		check(subject.get("window_records").is_empty(),"old variant unchanged")
		check(subject.get("window_button").disabled,"no false window action on old variant")
	subject.call("generate",4242)
	var reference: Array=subject.get("selection").duplicate()
	subject.call("generate",4242)
	check(subject.get("selection")==reference,"same seed reproducible")
	var inventory := {}
	var example_seed := -1
	for seed_value in range(64):
		subject.call("generate",seed_value)
		var selected: Array=subject.get("selection")
		for id in selected:inventory[id]=true
		if example_seed<0 and selected.has("glazed_slide4") and selected.has("glazed_outward2"):example_seed=seed_value
		var index := 0
		for unit in subject.get_node("SacadasVariaveis").get_children():
			check(unit.position==Vector3(-8 if index%2==0 else 8,.55+(index/2+1)*2.7,0),"slot transform preserved")
			index+=1
	check(inventory.size()==7,"all seven types reachable")
	check(example_seed>=0,"example seed contains both new types")
	subject.call("generate",example_seed)
	var selected: Array=subject.get("selection").duplicate()
	for i in range(12):await process_frame
	check(subject.get("selection")==selected,"no per-frame reroll")
	subject.call("show_building")
	await capture("mistura-sete-tipos")
	# No retained open state after a scene restart.
	subject.queue_free()
	await process_frame
	subject=(load("res://inspection.tscn") as PackedScene).instantiate()
	root.add_child(subject)
	await process_frame
	check(not subject.get("window_open") and is_zero_approx(subject.get("window_progress")),"restart closes windows")
	check(not subject.get("door_open"),"existing doors restart closed")
	var report := {"passed":true,"checks":checks,"images":images,"seven_variants":true,"real_viewport_mouse_and_keyboard":true,"actual_glass_moved":true,"fixed_side_leaves_checked":true,"example_seed":example_seed,"example_selection":selected,"campaign_integration":false,"human_approval":false}
	var file := FileAccess.open(out.path_join("native-windows.json"),FileAccess.WRITE)
	file.store_string(JSON.stringify(report,"  "));file.close()
	print("WINDOW16_NATIVE_GREEN ",JSON.stringify(report))
	quit(0)
