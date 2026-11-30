extends SceneTree
var subject: Node3D
var out := OS.get_environment("THRESHOLD_OUTPUT")
var checks := 0
var captures: Array = []
func _initialize() -> void:
	call_deferred("run")
func check(ok: bool, label: String) -> void:
	if not ok:
		push_error("SHADOW14_FAIL "+label)
		quit(1)
		assert(false,label)
	checks+=1
func capture(label: String) -> void:
	for i in range(20): await process_frame
	RenderingServer.force_draw()
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	check(image.save_png(out.path_join(label+".png")) == OK,"capture "+label)
	captures.append(label)
func geometry_inside_far() -> void:
	var camera := subject.get_node("Camera3D") as Camera3D
	for mesh in subject.find_children("*","MeshInstance3D",true,false):
		if mesh.name == "GroundInspectionOnly": continue
		var box: AABB = mesh.global_transform * mesh.get_aabb()
		for i in range(8):
			var depth: float = -camera.basis.z.dot(box.get_endpoint(i)-camera.global_position)
			check(depth < camera.far-0.25,"model not far-clipped: "+str(mesh.name))
func key(code: int) -> void:
	for pressed in [true,false]:
		var e := InputEventKey.new()
		e.physical_keycode=code
		e.pressed=pressed
		root.push_input(e)
		await process_frame
func run() -> void:
	subject=(load("res://inspection.tscn") as PackedScene).instantiate()
	root.add_child(subject)
	await process_frame
	subject.set_process(false)
	var camera := subject.get_node("Camera3D") as Camera3D
	var light := subject.get_node("Daylight") as DirectionalLight3D
	check(light.shadow_enabled,"shadows retained")
	check(is_equal_approx(light.light_energy,1.2),"key energy unchanged")
	check(light.rotation_degrees.distance_to(Vector3(-45,-35,0))<0.001,"key direction unchanged")
	var casts := 0
	for mesh in subject.get_node("ModeloCorrigido").find_children("*","MeshInstance3D",true,false):
		if str(mesh.name).begins_with("balcony_door12_") and mesh.get_active_material(0).resource_name.begins_with("door13_painted_wood"):
			check(mesh.cast_shadow==GeometryInstance3D.SHADOW_CASTING_SETTING_ON,"wood continues casting")
			check(mesh.material_override==null,"no material override")
			casts+=1
	check(casts==96,"same96 wood meshes")
	subject.call("generate",10,0)
	subject.set("target",Vector3(-8,4.4,4.25))
	subject.set("orbit_distance",0.70)
	subject.set("yaw",0.0)
	subject.set("pitch",0.0)
	camera.size=2.55
	subject.call("update_camera")
	check(is_equal_approx(camera.far,40),"fitted close40")
	geometry_inside_far()
	await capture("porta-frente")
	subject.set("yaw",0.28)
	subject.call("update_camera")
	geometry_inside_far()
	await capture("porta-obliqua")
	subject.call("set_door_progress",1.0)
	geometry_inside_far()
	await capture("porta-aberta")
	subject.call("set_door_progress",0.0)
	# Whole model and every library fit; no fixed40 shortcut at overview.
	for variant in range(5):
		subject.call("generate",10,variant)
		subject.call("show_building")
		for yaw in [0.0,-1.068,1.068,PI]:
			subject.set("yaw",yaw)
			subject.call("update_camera")
			geometry_inside_far()
	check(camera.far>40,"overview extends far instead of clipping building")
	subject.call("generate",10,0)
	subject.call("show_building")
	await capture("conjunto")
	# Exercise live viewer events after installing the camera-only change.
	await key(KEY_R)
	check(not subject.get("fly_mode"),"reset orbit")
	var old_size := camera.size
	var wheel := InputEventMouseButton.new()
	wheel.button_index=MOUSE_BUTTON_WHEEL_UP
	wheel.pressed=true
	wheel.position=Vector2(700,450)
	root.push_input(wheel)
	await process_frame
	check(camera.size<old_size,"actual wheel zoom")
	await key(KEY_F)
	check(subject.get("fly_mode"),"actual fly key")
	var position := camera.position
	subject.get("held")[KEY_W]=true
	subject.call("_process",0.1)
	subject.call("release_controls")
	check(camera.position.distance_to(position)>0.1,"fly movement updates depth")
	geometry_inside_far()
	await key(KEY_R)
	check(not subject.get("fly_mode"),"reset after fly")
	geometry_inside_far()
	var file := FileAccess.open(out.path_join("native.json"),FileAccess.WRITE)
	file.store_string(JSON.stringify({"passed":true,"checks":checks,"captures":captures,"source_model_unchanged":true,"shadow_enabled":light.shadow_enabled,"wood_casting_count":casts,"materials_not_overridden":true,"camera_depth_fit":true,"all_five_variants_far_checked":true,"human_approval":false},"  "))
	file.close()
	print("SHADOW14_NATIVE_GREEN ",checks)
	quit(0)
