extends "res://base.gd"

func _qa() -> void:
    var source: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://source-uv.json"))
    var result: Array[Dictionary] = []
    var seen: Dictionary = {}
    for mesh_node: MeshInstance3D in all_meshes:
        if not source.has(str(mesh_node.name)):
            continue
        var label: String = str(mesh_node.name)
        if seen.has(label):
            continue
        seen[label] = true
        var vertices: Dictionary = {}
        for record: Array in source[label]:
            var key: String = "%.5f,%.5f,%.5f" % [record[0], record[1], record[2]]
            if not vertices.has(key):
                vertices[key] = []
            vertices[key].append(record)
        var arrays: Array = mesh_node.mesh.surface_get_arrays(0)
        var positions: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
        var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
        var uv2: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV2]
        var native_arrays: Dictionary = {"positions":[],"uv":[],"uv2":[],"normals":[],"tangents":[],"indices":[]}
        for p: Vector3 in positions:
            native_arrays["positions"].append([p.x,p.y,p.z])
        for p: Vector2 in uv:
            native_arrays["uv"].append([p.x,p.y])
        for p: Vector2 in uv2:
            native_arrays["uv2"].append([p.x,p.y])
        for p: Vector3 in arrays[Mesh.ARRAY_NORMAL]:
            native_arrays["normals"].append([p.x,p.y,p.z])
        for p: float in arrays[Mesh.ARRAY_TANGENT]:
            native_arrays["tangents"].append(p)
        for p: int in arrays[Mesh.ARRAY_INDEX]:
            native_arrays["indices"].append(p)
        var arrays_file := FileAccess.open(qa_out.path_join(label + "-arrays.json"), FileAccess.WRITE)
        arrays_file.store_string(JSON.stringify(native_arrays))
        arrays_file.close()
        var direct: float = 0.0
        var swapped: float = 0.0
        var direct_flip: float = 0.0
        var swapped_flip: float = 0.0
        var missing: int = 0
        for i: int in range(positions.size()):
            var pos: Vector3 = positions[i]
            var key: String = "%.5f,%.5f,%.5f" % [pos.x, pos.y, pos.z]
            if not vertices.has(key):
                missing += 1
                continue
            var best_d: float = INF
            var best_s: float = INF
            var best_df: float = INF
            var best_sf: float = INF
            for record: Array in vertices[key]:
                var a := Vector2(record[3], record[4])
                var b := Vector2(record[5], record[6])
                best_d = minf(best_d, maxf(uv[i].distance_to(a), uv2[i].distance_to(b)))
                best_s = minf(best_s, maxf(uv[i].distance_to(b), uv2[i].distance_to(a)))
                a.y = 1.0 - a.y
                b.y = 1.0 - b.y
                best_df = minf(best_df, maxf(uv[i].distance_to(a), uv2[i].distance_to(b)))
                best_sf = minf(best_sf, maxf(uv[i].distance_to(b), uv2[i].distance_to(a)))
            direct = maxf(direct, best_d)
            swapped = maxf(swapped, best_s)
            direct_flip = maxf(direct_flip, best_df)
            swapped_flip = maxf(swapped_flip, best_sf)
        var material := mesh_node.get_active_material(0) as StandardMaterial3D
        result.append({"mesh":label,"vertices":positions.size(),"missing_position_matches":missing,"uv_size":uv.size(),"uv2_size":uv2.size(),"direct_max":direct,"swapped_max":swapped,"direct_flipped_v_max":direct_flip,"swapped_flipped_v_max":swapped_flip,"material":material.resource_name,"albedo":var_to_str(material.albedo_color),"normal_scale":material.normal_scale,"roughness":material.roughness,"specular":material.metallic_specular,"uv1_scale":var_to_str(material.uv1_scale),"uv2_scale":var_to_str(material.uv2_scale),"normal_texture":material.normal_texture.resource_path,"color_texture":material.albedo_texture.resource_path,"roughness_texture":material.roughness_texture.resource_path,"roughness_channel":material.roughness_texture_channel})
    var file := FileAccess.open(qa_out.path_join("uv-probe.json"), FileAccess.WRITE)
    file.store_string(JSON.stringify({"meshes":result,"renderer":RenderingServer.get_current_rendering_method()},"  "))
    file.close()
    print("COATING UV PROBE ", result.size())
    get_tree().quit(0 if result.size() == 9 else 1)
