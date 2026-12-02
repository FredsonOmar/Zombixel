extends Node3D
## Native bank-only demo. Does not place the bank in the campaign or change its model.
const Motion = preload("res://codigo/prototipos/banco/bank_revolving_portal.gd")
const MODEL := "res://assets/3d/mapas/environment_3d/institutional_bank/bank_with_stairs.glb"
const MODEL_SHA := "566b5c02c95ae56bef3fcad24a6336ec619017ea86f2afbf5879fbede3d937a0"
const CENTERS := {"left": Vector3(1.62, 0.93, 2.04), "right": Vector3(3.65, 0.93, 2.04)}
var portals: Dictionary = {}
var rotors: Dictionary = {}
var rotor_shapes: Dictionary = {}
var moving_meshes: Dictionary = {}
var fixed_meshes: Array[MeshInstance3D] = []
var source_fixed_transforms: Dictionary = {}
var active_bank_mesh_count := 0
var actor: CharacterBody3D
var actor_shape: CollisionShape3D
var camera: Camera3D
var status: Label
var message := "Aproxime-se e pressione F para atravessar."
var initialized := false
var native_mesh_count := 0
var request_count := 0
var qa_running := false
var camera_target := Vector3(3.05, 1.15, 3.9)
var camera_yaw := 0.22
var camera_pitch := 0.42
var camera_distance := 12.0
var dragging := false
var capture_dir := ""
var capture_enabled := false
var capture_clock := 0.0
var capture_pending := false
var capture_index := 0
var capture_records: Array[Dictionary] = []
var capture_context := ""

func _ready() -> void:
	_setup_input()
	if FileAccess.get_sha256(MODEL) != MODEL_SHA:
		push_error("Banco GLB difere da revisão28 com escada e remoções preservadas.")
		get_tree().quit(1)
		return
	_build_environment()
	if not _build_bank():
		get_tree().quit(1)
		return
	_build_actor()
	_build_ui()
	reset_actor("right", true)
	initialized = true
	get_window().focus_exited.connect(func(): dragging = false)
	if "--qa" in OS.get_cmdline_user_args():
		qa_running = true
		call_deferred("_run_acceptance")

func _setup_input() -> void:
	for pair: Array in [["move_up", KEY_W], ["move_down", KEY_S], ["move_left", KEY_A], ["move_right", KEY_D], ["interact", KEY_F], ["bank_reset", KEY_R], ["bank_pause", KEY_P], ["bank_camera", KEY_C]]:
		if not InputMap.has_action(pair[0]):
			InputMap.add_action(pair[0])
			var key := InputEventKey.new()
			key.physical_keycode = pair[1]
			InputMap.action_add_event(pair[0], key)

func clean_name(value: String) -> String:
	var regex := RegEx.new()
	regex.compile("[^a-z0-9]")
	return regex.sub(value.to_lower(), "", true)

func _build_bank() -> bool:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var error := doc.append_from_file(ProjectSettings.globalize_path(MODEL), state)
	if error != OK:
		push_error("Importação do banco falhou: %s" % error)
		return false
	var model: Node = doc.generate_scene(state)
	if model == null:
		push_error("GLTFDocument não gerou o banco.")
		return false
	add_child(model)
	var all := model.find_children("*", "MeshInstance3D", true, false)
	native_mesh_count = all.size()
	if native_mesh_count != 517:
		push_error("Inventário nativo do banco diverge: %s" % native_mesh_count)
		return false
	for id: String in CENTERS:
		var body := AnimatableBody3D.new()
		body.name = "Rotor_" + id
		body.collision_layer = 1
		body.collision_mask = 2
		# Tick updates this body and collision queries together, not AnimationPlayer.
		body.sync_to_physics = false
		add_child(body)
		body.global_position = CENTERS[id]
		rotors[id] = body
		rotor_shapes[id] = []
		moving_meshes[id] = []
	for item: MeshInstance3D in all:
		var token := clean_name(item.name)
		# Published bank28 already excludes this furniture; reject a regression
		# instead of silently restoring or moving historical assemblies.
		if token in ["receptiondesk", "receptiontop"] or token.begins_with("waitingrightrow"):
			push_error("Mobiliário removido reapareceu no modelo: " + item.name)
			return false
		var moving_id := ""
		for id: String in CENTERS:
			if token.begins_with("23" + id + "rotor") or token.begins_with("23" + id + "centralpole"):
				moving_id = id
		if moving_id != "":
			var original: Transform3D = item.global_transform
			item.reparent(rotors[moving_id], true)
			if not item.global_transform.is_equal_approx(original):
				push_error("Reparent alterou a posição da folha: " + item.name)
				return false
			moving_meshes[moving_id].append(item)
			var shape := CollisionShape3D.new()
			shape.shape = item.mesh.create_convex_shape()
			rotors[moving_id].add_child(shape)
			shape.transform = item.transform
			rotor_shapes[moving_id].append(shape)
		else:
			fixed_meshes.append(item)
			source_fixed_transforms[str(item.name)] = item.global_transform
			var body := StaticBody3D.new()
			body.collision_layer = 1
			body.collision_mask = 2
			item.add_child(body)
			var shape := CollisionShape3D.new()
			shape.shape = item.mesh.create_trimesh_shape()
			body.add_child(shape)
	for id: String in CENTERS:
		if moving_meshes[id].size() != 16:
			push_error("Faltam peças móveis do portal %s: %s" % [id, moving_meshes[id].size()])
			return false
		var controller = Motion.new()
		controller.configure(id, rotors[id], CENTERS[id], 1.0 if id == "right" else -1.0)
		controller.obstruction_probe = _rotation_clear.bind(id)
		portals[id] = controller
	active_bank_mesh_count = fixed_meshes.size() + moving_meshes.left.size() + moving_meshes.right.size()
	if active_bank_mesh_count != 517:
		push_error("Remoção do balcão/cadeiras da direita diverge do inventário autorizado.")
		return false
	return true

func _rotation_clear(proposed: float, id: String) -> bool:
	var pose := Transform3D(Basis(Vector3.UP, proposed), CENTERS[id])
	for shape: CollisionShape3D in rotor_shapes[id]:
		var query := PhysicsShapeQueryParameters3D.new()
		query.shape = shape.shape
		query.transform = pose * shape.transform
		query.margin = 0.0
		# Layer2 actors, layer4 explicitly registered loose obstructions.
		# Known bank shell is fixed and geometrically checked separately.
		query.collision_mask = 6
		query.exclude = [rotors[id].get_rid()]
		if not get_world_3d().direct_space_state.intersect_shape(query, 1).is_empty():
			return false
	return true

func _build_actor() -> void:
	actor = CharacterBody3D.new()
	actor.name = "CapsulaDoProjeto"
	actor.collision_layer = 2
	actor.collision_mask = 1
	actor.safe_margin = 0.001
	actor.floor_snap_length = 0.1
	add_child(actor)
	actor_shape = CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.24
	capsule.height = 0.8
	actor_shape.shape = capsule
	actor_shape.position.y = 0.4
	actor.add_child(actor_shape)
	var visual := MeshInstance3D.new()
	var mesh := CapsuleMesh.new()
	mesh.radius = 0.24
	mesh.height = 0.8
	visual.mesh = mesh
	visual.position.y = 0.4
	var material := StandardMaterial3D.new()
	material.albedo_color = Color("f2ae35")
	material.roughness = 0.75
	visual.material_override = material
	actor.add_child(visual)

func _build_environment() -> void:
	var world := WorldEnvironment.new()
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color("c9d2d7")
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color.WHITE
	environment.ambient_light_energy = 0.7
	world.environment = environment
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-45, -25, 0)
	sun.light_energy = 1.15
	sun.shadow_enabled = true
	add_child(sun)
	camera = Camera3D.new()
	camera.fov = 48
	camera.near = 0.03
	camera.far = 100
	add_child(camera)
	camera.current = true
	_update_camera()

func _build_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var panel := PanelContainer.new()
	panel.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	panel.offset_left = 16
	panel.offset_right = -16
	panel.offset_top = 12
	layer.add_child(panel)
	var box := VBoxContainer.new()
	panel.add_child(box)
	var title := Label.new()
	title.text = "BANCO · portas e escada externa — cena de teste Godot"
	box.add_child(title)
	var help := Label.new()
	help.text = "WASD: aproximar · F: passagem guiada · P: pausar/retomar · R: reiniciar · C: câmera · arrasto direito/roda: visão"
	help.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(help)
	status = Label.new()
	status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(status)
	var buttons := HBoxContainer.new()
	box.add_child(buttons)
	for pair: Array in [["Atravessar (F)", request_nearest], ["Pausar/retomar", toggle_pause], ["Reiniciar na entrada", reset_actor.bind("right", true)], ["Reiniciar dentro/saída", reset_actor.bind("left", false)], ["Câmera geral/detalhe", toggle_camera]]:
		var button := Button.new()
		button.text = pair[0]
		button.focus_mode = Control.FOCUS_NONE
		button.pressed.connect(pair[1])
		buttons.add_child(button)
	var bottom := Label.new()
	bottom.text = "Cápsula física do projeto: raio0,24m/altura0,80m · reset reposiciona explicitamente · sem campanha, detector ou certificação"
	bottom.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	bottom.offset_top = -32
	bottom.offset_left = 16
	bottom.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	layer.add_child(bottom)

func _physics_process(delta: float) -> void:
	if not initialized:
		return
	var controlled := false
	for id: String in portals:
		if portals[id].actor != null:
			controlled = true
		portals[id].tick(delta)
	if not controlled:
		var input := Input.get_vector("move_left", "move_right", "move_up", "move_down")
		actor.velocity.x = input.x * 1.5
		actor.velocity.z = input.y * 1.5
		actor.velocity.y -= 9.8 * delta
		actor.move_and_slide()
	status.text = "%s\nENTRY/direita: %s %.0f%% · EXIT/esquerda: %s %.0f%%" % [message, portals.right.phase, portals.right.progress * 100.0, portals.left.phase, portals.left.progress * 100.0]
	for id: String in portals:
		if portals[id].actor != null:
			status.text += " · " + portals[id].notice
	if capture_enabled and not capture_pending:
		capture_clock += delta
		if capture_clock >= 0.1:
			capture_clock -= 0.1
			capture_pending = true
			call_deferred("_capture_frame")

func request_nearest() -> bool:
	request_count += 1
	for id: String in portals:
		if portals[id].actor != null:
			message = "Passagem já em andamento."
			return false
	var chosen := "right" if actor.global_position.distance_to(CENTERS.right) < actor.global_position.distance_to(CENTERS.left) else "left"
	var accepted: bool = portals[chosen].request_passage(actor)
	message = portals[chosen].notice
	return accepted

func toggle_pause() -> void:
	for id: String in portals:
		if portals[id].actor != null:
			portals[id].set_paused(not portals[id].paused)
			message = portals[id].notice
			return
	message = "Nenhuma passagem em andamento."

func reset_actor(id: String = "right", outside: bool = true) -> void:
	for portal: Variant in portals.values():
		portal.reset()
	actor.global_position = CENTERS[id] + Vector3(0, 0.003, 1.1 if outside else -1.1)
	actor.velocity = Vector3.ZERO
	message = "Reset explícito: cápsula reposicionada; pressione F."

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("interact"):
		request_nearest()
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("bank_pause"):
		toggle_pause()
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("bank_reset"):
		reset_actor()
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("bank_camera"):
		toggle_camera()
		get_viewport().set_input_as_handled()
	elif event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_RIGHT:
			dragging = event.pressed
		elif event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			camera_distance = clampf(camera_distance * (0.9 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 1.1), 2.0, 40.0)
			_update_camera()
	elif event is InputEventMouseMotion and dragging:
		camera_yaw -= event.relative.x * 0.008
		camera_pitch = clampf(camera_pitch + event.relative.y * 0.006, -0.05, 1.25)
		_update_camera()

func _input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_RIGHT and not event.pressed:
		dragging = false

func toggle_camera() -> void:
	if camera_distance < 15.0:
		camera_target = Vector3(0, 1.7, -0.4)
		camera_distance = 29.0
		camera_pitch = 0.4
	else:
		camera_target = Vector3(3.05, 1.15, 3.9)
		camera_distance = 12.0
		camera_pitch = 0.42
	_update_camera()

func _update_camera() -> void:
	camera.position = camera_target + Vector3(sin(camera_yaw) * cos(camera_pitch), sin(camera_pitch), cos(camera_yaw) * cos(camera_pitch)) * camera_distance
	camera.look_at(camera_target)

func _capture_frame() -> void:
	await RenderingServer.frame_post_draw
	if capture_enabled:
		var path := capture_dir.path_join("frame_%05d.png" % capture_index)
		var image := get_viewport().get_texture().get_image()
		var error := image.save_png(path)
		if error != OK:
			push_error("Falha ao gravar captura nativa: %s" % error)
			get_tree().quit(1)
			return
		capture_records.append({"file": path, "sha256": FileAccess.get_sha256(path), "width": image.get_width(), "height": image.get_height(), "context": capture_context, "phase_right": portals.right.phase, "progress_right": portals.right.progress, "phase_left": portals.left.phase, "progress_left": portals.left.progress, "actor": [actor.position.x, actor.position.y, actor.position.z]})
		capture_index += 1
	capture_pending = false

func _run_acceptance() -> void:
	var acceptance = load("res://codigo/prototipos/banco/bank_portal_acceptance.gd").new()
	await acceptance.run(self)
