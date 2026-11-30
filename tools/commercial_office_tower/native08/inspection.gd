extends "res://base.gd"

const Coating = preload("res://coating_install.gd")
var coat_records: Array[Dictionary] = []
var coat_materials: Dictionary = {}
var coat_mode: String = "correct"
var coat_original_button: Button
var coat_correct_button: Button
var coat_wrong_button: Button
var coat_status: Label

func _ready() -> void:
    await super._ready()
    if coat_records.is_empty():
        _install_coating()

func _install_coating() -> void:
    var installed: Dictionary = Coating.install(all_meshes, load("res://coating.gdshader") as Shader)
    coat_records.assign(installed["records"])
    coat_materials = installed["materials"]
    var column := mode_label.get_parent() as VBoxContainer
    var row := HFlowContainer.new()
    column.add_child(row)
    coat_original_button = Button.new()
    coat_original_button.text = "Revestimento importado"
    coat_original_button.pressed.connect(_apply_coating.bind("original"))
    row.add_child(coat_original_button)
    coat_wrong_button = Button.new()
    coat_wrong_button.text = "Controle UV incorreta"
    coat_wrong_button.pressed.connect(_apply_coating.bind("wrong"))
    row.add_child(coat_wrong_button)
    coat_correct_button = Button.new()
    coat_correct_button.text = "Revestimento UV corrigida"
    coat_correct_button.pressed.connect(_apply_coating.bind("correct"))
    row.add_child(coat_correct_button)
    coat_status = Label.new()
    coat_status.add_theme_font_size_override("font_size", 13)
    column.add_child(coat_status)
    _apply_coating("correct")
    print("COMMERCIAL_COATING_READY batches=", coat_records.size(), " materials=", coat_materials.size())

func _apply_coating(mode: String) -> void:
    coat_mode = mode
    Coating.apply(coat_records, mode)
    if coat_status != null:
        coat_status.text = "Mapeamento: " + mode + " · mesmos mapas/fatores, sem mudar o GLB ou geometria"

func _qa() -> void:
    _install_coating()
    _check(coat_records.size() == 33, "exact thirty three coating surface instances")
    _check(coat_materials.size() == 9, "exact nine coating materials")
    for key: int in coat_materials:
        var record: Dictionary = coat_materials[key]
        var mat := record["material"] as ShaderMaterial
        var old := record["original"] as StandardMaterial3D
        _check(mat.get_shader_parameter("coat_color") == old.albedo_texture, "same coat albedo identity " + old.resource_name)
        _check(mat.get_shader_parameter("coat_normal") == old.normal_texture, "same coat normal identity " + old.resource_name)
        _check(mat.get_shader_parameter("coat_roughness") == old.roughness_texture, "same coat roughness identity " + old.resource_name)
        _check(mat.get_shader_parameter("coat_tint") == old.albedo_color, "same coat tint " + old.resource_name)
        _check(mat.get_shader_parameter("coat_roughness_factor") == old.roughness, "same coat roughness factor " + old.resource_name)
        _check(mat.get_shader_parameter("coat_normal_strength") == old.normal_scale, "same coat normal strength " + old.resource_name)
    var view_box := Rect2(Vector2.ZERO, get_viewport().get_visible_rect().size)
    for button: Button in [coat_original_button, coat_wrong_button, coat_correct_button]:
        _check(view_box.encloses(button.get_global_rect()), "coat control fits " + button.text)
    for view: String in ["overview", "glass", "corner", "roof"]:
        await _click(view_buttons[view])
        var fixed_camera: Transform3D = camera.transform
        await _click(coat_original_button)
        await _capture("coat-" + view + "-original")
        await _click(coat_wrong_button)
        _check(coat_mode == "wrong", "real wrong UV control " + view)
        _check(camera.transform == fixed_camera, "coat wrong same camera " + view)
        await _capture("coat-" + view + "-wrong")
        await _click(coat_correct_button)
        _check(coat_mode == "correct", "real corrected UV control " + view)
        _check(camera.transform == fixed_camera, "coat corrected same camera " + view)
        await _capture("coat-" + view + "-correct")
        _apply_coating("color-wrong")
        await _capture("coat-" + view + "-color-wrong")
        _apply_coating("color-correct")
        await _capture("coat-" + view + "-color-correct")
        await _click(coat_correct_button)
        await _capture("coat-" + view + "-correct-repeat")
        await _click(coat_original_button)
        await _capture("coat-" + view + "-restored")
    # Preserve native material/image readback separate from the screenshots.
    var readback: Array[Dictionary] = []
    var image_dir: String = qa_out.path_join("native-maps")
    DirAccess.make_dir_recursive_absolute(image_dir)
    for key: int in coat_materials:
        var old := coat_materials[key]["original"] as StandardMaterial3D

        var paths: Dictionary = {}
        for map_name: String in ["albedo", "normal", "roughness"]:
            var texture: Texture2D = old.albedo_texture if map_name == "albedo" else (old.normal_texture if map_name == "normal" else old.roughness_texture)
            var image: Image = texture.get_image()
            if image.is_compressed():
                _check(image.decompress() == OK, "native image decompressed " + map_name)
            var path: String = image_dir.path_join(old.resource_name + "-" + map_name + ".png")
            _check(image.save_png(path) == OK, "native image readback " + old.resource_name + " " + map_name)
            paths[map_name] = {"path":path,"sha256":FileAccess.get_sha256(path),"size":var_to_str(image.get_size())}
        readback.append({"material":old.resource_name,"maps":paths})
    var output := FileAccess.open(qa_out.path_join("native-map-readback.json"), FileAccess.WRITE)
    output.store_string(JSON.stringify(readback,"  "))
    output.close()
    _apply_coating("original")
    # Retain07's full UI/geometry/resource-restoration checks on unchanged imports.
    await super._qa()
