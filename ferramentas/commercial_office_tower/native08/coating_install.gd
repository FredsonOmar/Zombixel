extends RefCounted

static func install(meshes: Array[MeshInstance3D], shader: Shader) -> Dictionary:
    var records: Array[Dictionary] = []
    var materials: Dictionary = {}
    for node: MeshInstance3D in meshes:
        for surface: int in range(node.mesh.get_surface_count()):
            var old := node.get_active_material(surface) as StandardMaterial3D
            if old == null or not old.resource_name.ends_with("_finish"):
                continue
            if not ("FacadePier" in old.resource_name or "FacadeRidge" in old.resource_name or "FacadeTrim" in old.resource_name):
                continue
            var key: int = old.get_instance_id()
            if not materials.has(key):
                var mat := ShaderMaterial.new()
                mat.shader = shader
                mat.resource_name = old.resource_name + "_nativeUV"
                mat.set_shader_parameter("coat_color", old.albedo_texture)
                mat.set_shader_parameter("coat_normal", old.normal_texture)
                mat.set_shader_parameter("coat_roughness", old.roughness_texture)
                mat.set_shader_parameter("coat_tint", old.albedo_color)
                mat.set_shader_parameter("coat_roughness_factor", old.roughness)
                mat.set_shader_parameter("coat_normal_strength", old.normal_scale)
                mat.set_shader_parameter("coat_specular", old.metallic_specular)
                materials[key] = {"material":mat, "original":old}
            records.append({"node":node, "surface":surface, "old_override":node.get_surface_override_material(surface), "original":old, "candidate":materials[key]["material"]})
    return {"records":records, "materials":materials}

static func apply(records: Array[Dictionary], mode: String) -> void:
    for record: Dictionary in records:
        var node := record["node"] as MeshInstance3D
        var material := record["candidate"] as ShaderMaterial
        material.set_shader_parameter("correct_data_uv", mode != "wrong")
        material.set_shader_parameter("unlit_color_control", mode.begins_with("color"))
        if mode == "color-wrong":
            material.set_shader_parameter("correct_data_uv", false)
        node.set_surface_override_material(int(record["surface"]), record["old_override"] if mode == "original" else material)
