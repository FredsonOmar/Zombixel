extends Node3D

var model: Node3D
var camera: Camera3D
var glass: Array[Dictionary] = []
var all_meshes: Array[MeshInstance3D] = []
var selected_material: ShaderMaterial
var mode_label: Label
var floor_select: OptionButton
var view_buttons: Dictionary = {}
var original_button: Button
var new_button: Button
var reset_button: Button
var panel: PanelContainer
var target := Vector3(0, 19.5, 0)
var orbit_yaw: float = 0.0
var orbit_pitch: float = 0.0
var distance: float = 100.0
var dragging: bool = false
var current_view: String = "overview"
var new_glass: bool = true
var checks: Array[Dictionary] = []
var captures: Array[Dictionary] = []
var qa_out: String = ""
var initial_geometry: Dictionary = {}
var original_bindings: Dictionary = {}

func _ready() -> void:
    var packed := load("res://model.glb") as PackedScene
    if packed == null:
        push_error("Commercial tower GLB did not load")
        get_tree().quit(1)
        return
    model = packed.instantiate() as Node3D
    add_child(model)
    selected_material = load("res://facade_glass.tres") as ShaderMaterial
    if selected_material == null:
        push_error("Native glass material did not load")
        get_tree().quit(1)
        return
    _collect(model)
    _world()
    _ui()
    apply_glass(true)
    set_view("overview")
    for arg: String in OS.get_cmdline_user_args():
        if arg.begins_with("--out="):
            qa_out = arg.trim_prefix("--out=")
    for _i: int in range(16):
        await get_tree().process_frame
    print("COMMERCIAL_NATIVE_READY selected_batches=", glass.size(), " renderer=", RenderingServer.get_current_rendering_method())
    if not qa_out.is_empty():
        await _qa()

func _collect(node: Node) -> void:
    if node is MeshInstance3D:
        var mesh_node := node as MeshInstance3D
        all_meshes.append(mesh_node)
        var hasher := HashingContext.new()
        hasher.start(HashingContext.HASH_SHA256)
        var bindings: Array[int] = []
        for surface: int in range(mesh_node.mesh.get_surface_count()):
            hasher.update(var_to_bytes(mesh_node.mesh.surface_get_arrays(surface)))
            var material := mesh_node.get_active_material(surface)
            bindings.append(material.get_instance_id() if material != null else 0)
            if material != null and str(material.resource_name) in ["FacadeGlass", "CornerGlass"]:
                glass.append({"node":mesh_node, "surface":surface, "original":material, "old_override":mesh_node.get_surface_override_material(surface)})
        initial_geometry[str(mesh_node.get_path())] = hasher.finish().hex_encode()
        original_bindings[str(mesh_node.get_path())] = bindings
    for child: Node in node.get_children():
        _collect(child)

func _world() -> void:
    var environment := Environment.new()
    var sky := Sky.new()
    var sky_material := ProceduralSkyMaterial.new()
    sky_material.sky_top_color = Color(0.48, 0.66, 0.82)
    sky_material.sky_horizon_color = Color(0.86, 0.90, 0.92)
    sky_material.ground_bottom_color = Color(0.30, 0.32, 0.33)
    sky_material.ground_horizon_color = Color(0.65, 0.68, 0.69)
    sky.sky_material = sky_material
    environment.sky = sky
    environment.background_mode = Environment.BG_COLOR
    environment.background_color = Color(0.77, 0.83, 0.86)
    environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
    environment.ambient_light_energy = 0.65
    environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
    environment.tonemap_mode = Environment.TONE_MAPPER_ACES
    var world := WorldEnvironment.new()
    world.environment = environment
    add_child(world)
    var sun := DirectionalLight3D.new()
    add_child(sun)
    sun.rotation_degrees = Vector3(-58, -35, 0)
    sun.light_color = Color(1.0, 0.95, 0.87)
    sun.light_energy = 2.3
    sun.shadow_enabled = true
    sun.directional_shadow_max_distance = 150.0
    camera = Camera3D.new()
    add_child(camera)
    camera.fov = 42.0
    camera.near = 0.04
    camera.far = 400.0
    camera.current = true
    get_viewport().msaa_3d = Viewport.MSAA_4X

func _ui() -> void:
    var layer := CanvasLayer.new()
    add_child(layer)
    panel = PanelContainer.new()
    layer.add_child(panel)
    panel.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
    panel.offset_left = 12
    panel.offset_right = -12
    panel.offset_top = 12
    var margin := MarginContainer.new()
    for key: String in ["margin_left", "margin_right", "margin_top", "margin_bottom"]:
        margin.add_theme_constant_override(key, 10)
    panel.add_child(margin)
    var column := VBoxContainer.new()
    margin.add_child(column)
    var title := Label.new()
    title.text = "Edifício comercial — inspeção isolada no Godot"
    title.add_theme_font_size_override("font_size", 19)
    column.add_child(title)
    var row := HFlowContainer.new()
    column.add_child(row)
    var titles: Dictionary = {"overview":"Prédio inteiro", "glass":"Vidro", "corner":"Fachada", "lobby":"Lobby", "office":"Escritório", "stairs":"Escada", "roof":"Cobertura"}
    for id: String in titles:
        var button := Button.new()
        button.text = titles[id]
        button.pressed.connect(set_view.bind(id))
        row.add_child(button)
        view_buttons[id] = button
    floor_select = OptionButton.new()
    for floor_number: int in range(10):
        floor_select.add_item("Térreo" if floor_number == 0 else "Andar " + str(floor_number), floor_number)
    floor_select.select(1)
    floor_select.item_selected.connect(_floor_changed)
    row.add_child(floor_select)
    var optical := HFlowContainer.new()
    column.add_child(optical)
    original_button = Button.new()
    original_button.text = "Vidro original do GLB"
    original_button.pressed.connect(apply_glass.bind(false))
    optical.add_child(original_button)
    new_button = Button.new()
    new_button.text = "Novo material nativo"
    new_button.pressed.connect(apply_glass.bind(true))
    optical.add_child(new_button)
    reset_button = Button.new()
    reset_button.text = "Restaurar câmera"
    reset_button.pressed.connect(_reset_camera)
    optical.add_child(reset_button)
    mode_label = Label.new()
    mode_label.add_theme_font_size_override("font_size", 13)
    column.add_child(mode_label)
    var help := Label.new()
    layer.add_child(help)
    help.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
    help.offset_left = 14
    help.offset_top = -51
    help.offset_bottom = -10
    help.text = "Arraste: orbitar · roda: zoom · botão direito: deslocar · Restaurar câmera: reiniciar\nCena separada. Sem colisões/campanha; material nativo externo, GLB04 preservado."
    help.add_theme_font_size_override("font_size", 13)
    help.add_theme_color_override("font_color", Color(0.10, 0.16, 0.20))
    help.add_theme_color_override("font_outline_color", Color(0.92, 0.95, 0.97))
    help.add_theme_constant_override("outline_size", 3)

func _floor_changed(_index: int) -> void:
    set_view("stairs" if current_view == "stairs" else "office")

func _reset_camera() -> void:
    set_view(current_view)

func apply_glass(enabled: bool) -> void:
    new_glass = enabled
    for record: Dictionary in glass:
        var mesh_node := record["node"] as MeshInstance3D
        mesh_node.set_surface_override_material(int(record["surface"]), selected_material if enabled else record["old_override"])
    if mode_label != null:
        mode_label.text = ("Novo vidro nativo — aproximação artística; sem refração traçada" if enabled else "Vidro original importado do GLB04")

func set_view(view: String) -> void:
    current_view = view
    dragging = false
    var floor_number: int = floor_select.get_selected_id()
    var y: float = 0.0 if floor_number == 0 else 6.0 + (floor_number - 1) * 3.6
    var pos := Vector3(74, 42, 90)
    target = Vector3(0, 19.5, 0)
    match view:
        "glass":
            pos = Vector3(8, 19, 19)
            target = Vector3(5, 18.4, 12)
        "corner":
            pos = Vector3(25, 20, 28)
            target = Vector3(10.2, 18, 11)
        "lobby":
            pos = Vector3(22, 20, 24)
            target = Vector3(0, 1, -0.5)
        "office":
            pos = Vector3(23, y + 23, 26)
            target = Vector3(0, y + 1, 0)
        "stairs":
            pos = Vector3(-8.9, y + 6.8, -10.8)
            target = Vector3(-9, y + 1.3, -4.2)
        "roof":
            pos = Vector3(31, 64.4, 36)
            target = Vector3(0, 39.1, 0)
    for mesh_node: MeshInstance3D in all_meshes:
        var visible_mesh: bool = true
        var n: String = str(mesh_node.name)
        if view in ["lobby", "office", "stairs"]:
            var prefix: String = "Floor_%02d_" % (0 if view == "lobby" else floor_number)
            visible_mesh = n.begins_with(prefix)
            if n.ends_with("Glass"):
                visible_mesh = false
        if view == "roof":
            visible_mesh = n.begins_with("Roof") or n.begins_with("Floor_08_") or n.begins_with("Floor_09_")
        mesh_node.visible = visible_mesh
    var offset: Vector3 = pos - target
    distance = offset.length()
    orbit_yaw = atan2(offset.x, offset.z)
    orbit_pitch = asin(offset.y / distance)
    _camera_update()

func _camera_update() -> void:
    camera.position = target + Vector3(sin(orbit_yaw) * cos(orbit_pitch), sin(orbit_pitch), cos(orbit_yaw) * cos(orbit_pitch)) * distance
    camera.look_at(target)

func _unhandled_input(event: InputEvent) -> void:
    if event is InputEventMouseButton:
        var button := event as InputEventMouseButton
        if button.button_index == MOUSE_BUTTON_LEFT:
            dragging = button.pressed
        if button.pressed and button.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
            distance = clampf(distance * (0.88 if button.button_index == MOUSE_BUTTON_WHEEL_UP else 1.12), 0.5, 300)
            _camera_update()
    if event is InputEventMouseMotion:
        var motion := event as InputEventMouseMotion
        if dragging:
            orbit_yaw -= motion.relative.x * 0.006
            orbit_pitch = clampf(orbit_pitch + motion.relative.y * 0.006, -1.45, 1.45)
            _camera_update()
        if motion.button_mask & MOUSE_BUTTON_MASK_RIGHT:
            target += (-camera.global_basis.x * motion.relative.x + camera.global_basis.y * motion.relative.y) * distance * 0.001
            _camera_update()

func _check(condition: bool, label: String) -> void:
    checks.append({"name":label, "passed":condition})
    if not condition:
        push_error("Native inspection check failed: " + label)

func _click(button: Button) -> void:
    var p: Vector2 = button.get_global_rect().get_center()
    for pressed: bool in [true, false]:
        var event := InputEventMouseButton.new()
        event.position = p
        event.button_index = MOUSE_BUTTON_LEFT
        event.pressed = pressed
        get_viewport().push_input(event, true)
        await get_tree().process_frame

func _capture(label: String) -> void:
    for _i: int in range(8):
        await get_tree().process_frame
    await RenderingServer.frame_post_draw
    var image: Image = get_viewport().get_texture().get_image()
    var path: String = qa_out.path_join(label + ".png")
    var error: Error = image.save_png(path)
    _check(error == OK, "capture saved " + label)
    captures.append({"name":label, "path":path, "sha256":FileAccess.get_sha256(path), "width":image.get_width(), "height":image.get_height(), "camera":var_to_str(camera.transform)})

func _qa() -> void:
    _check(glass.size() == 20, "exact twenty selected glass batches")
    _check(all_meshes.size() == 254, "exact imported mesh instance inventory")
    _check(RenderingServer.get_current_rendering_method() == "forward_plus", "actual Forward Plus renderer")
    var view_box := Rect2(Vector2.ZERO, get_viewport().get_visible_rect().size)
    for button: Button in [original_button, new_button, reset_button]:
        _check(view_box.encloses(button.get_global_rect()), "visible control " + button.text)
    for view: String in ["overview", "glass", "corner"]:
        await _click(view_buttons[view])
        _check(current_view == view, "real view button " + view)
        await _click(original_button)
        _check(not new_glass, "real original glass button " + view)
        await _capture(view + "-original")
        var original_camera: Transform3D = camera.transform
        await _click(new_button)
        _check(new_glass, "real new glass button " + view)
        _check(camera.transform == original_camera, "camera exact A B " + view)
        await _capture(view + "-new")
        await _click(original_button)
        _check(camera.transform == original_camera, "camera exact restoration " + view)
        await _capture(view + "-restored")
    await _click(new_button)
    for view: String in ["lobby", "office", "stairs", "roof"]:
        await _click(view_buttons[view])
        await _capture(view + "-new")
    await _click(view_buttons["overview"])
    var old_position: Vector3 = camera.position
    var mouse := InputEventMouseButton.new()
    mouse.position = Vector2(700, 450)
    mouse.button_index = MOUSE_BUTTON_LEFT
    mouse.pressed = true
    get_viewport().push_input(mouse, true)
    var motion := InputEventMouseMotion.new()
    motion.position = Vector2(760, 470)
    motion.relative = Vector2(60, 20)
    motion.button_mask = MOUSE_BUTTON_MASK_LEFT
    get_viewport().push_input(motion, true)
    mouse.pressed = false
    get_viewport().push_input(mouse, true)
    await get_tree().process_frame
    _check(camera.position != old_position and not dragging, "native orbit and mouse release")
    var old_distance: float = distance
    mouse.button_index = MOUSE_BUTTON_WHEEL_UP
    mouse.pressed = true
    get_viewport().push_input(mouse, true)
    await get_tree().process_frame
    _check(distance < old_distance, "native wheel zoom")
    await _click(reset_button)
    _check(camera.position == old_position, "real camera reset")
    for floor_number: int in range(10):
        floor_select.select(floor_number)
        await _click(view_buttons["office"])
        _check(is_equal_approx(target.y, (0.0 if floor_number == 0 else 6.0 + (floor_number - 1) * 3.6) + 1.0), "selected floor routes to view " + str(floor_number))
    apply_glass(false)
    for mesh_node: MeshInstance3D in all_meshes:
        var key: String = str(mesh_node.get_path())
        var hasher := HashingContext.new()
        hasher.start(HashingContext.HASH_SHA256)
        var bindings: Array[int] = []
        for surface: int in range(mesh_node.mesh.get_surface_count()):
            hasher.update(var_to_bytes(mesh_node.mesh.surface_get_arrays(surface)))
            var material := mesh_node.get_active_material(surface)
            bindings.append(material.get_instance_id() if material != null else 0)
        _check(initial_geometry[key] == hasher.finish().hex_encode(), "native geometry preserved " + key)
        _check(original_bindings[key] == bindings, "exact material binding restored " + key)
    var failures: int = 0
    for item: Dictionary in checks:
        if not item["passed"]:
            failures += 1
    var report: Dictionary = {"checks":checks, "count":checks.size(), "failures":failures, "captures":captures, "selected_batches":glass.size(), "mesh_instances":all_meshes.size(), "renderer":RenderingServer.get_current_rendering_method(), "engine":Engine.get_version_info(), "model_path":"res://model.glb", "native_material_path":"res://facade_glass.tres", "gameplay_integration":false}
    var file := FileAccess.open(qa_out.path_join("native-report.json"), FileAccess.WRITE)
    file.store_string(JSON.stringify(report, "  "))
    file.close()
    print("COMMERCIAL NATIVE CHECKS ", checks.size(), " failures=", failures)
    get_tree().quit(0 if failures == 0 else 1)
