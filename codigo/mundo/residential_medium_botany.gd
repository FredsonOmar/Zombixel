extends RefCounted
# Offline A/B/A candidate. Requires copied res://assets/residential_quality/medium_botanical_layer.json.
# Reuses local traced Searsia leaf geometry and maps; this is not a scan.
const Builder = preload("res://codigo/mundo/residential_garden_structure.gd")
const LAYOUT := "res://assets/residential_quality/medium_botanical_layer.json"
const ROOT_NAME := "ResidentialMediumBotany"
var owned_root: Node3D
var controlled_nodes: Array[Node] = []
var mode := ""
var _landscape: Node3D
var _expected: Array = []

func prepare(scene: Node3D) -> Dictionary:
    var errors: Array = []
    if scene == null or not is_instance_valid(scene) or not scene.is_inside_tree() or owned_root != null:
        return {"ok":false,"errors":["A live scene and unprepared helper are required"]}
    var found: Array[Node] = scene.find_children("ResidentialLandscape", "", true, false)
    if found.size() != 1 or not found[0] is Node3D or scene.find_child(ROOT_NAME,true,false) != null:
        return {"ok":false,"errors":["Landscape missing/ambiguous or candidate root already exists"]}
    _landscape = found[0] as Node3D
    var rel: Transform3D = scene.global_transform.affine_inverse() * _landscape.global_transform
    if absf(rel.basis.determinant()) < 0.001:
        return {"ok":false,"errors":["Singular landscape transform"]}
    var layout: Variant = JSON.parse_string(FileAccess.get_file_as_string(LAYOUT)) if FileAccess.file_exists(LAYOUT) else null
    var source: Variant = JSON.parse_string(FileAccess.get_file_as_string(Builder.LAYOUT))
    if not layout is Dictionary or not layout.get("colonies") is Array or layout.colonies.size() != 16 or not source is Dictionary or source.get("leaf_profiles",{}).get("profiles",[]).size() != 4:
        return {"ok":false,"errors":["Invalid candidate layout or local leaf profiles"]}
    var albedo: Texture2D = load(Builder.ALPHA) as Texture2D
    var normal: Texture2D = load(Builder.NORMAL) as Texture2D
    var arm: Texture2D = load(Builder.ARM) as Texture2D
    var provider_scene: PackedScene = load("res://assets/residential_quality/plants/searsia_lucida/searsia_lucida_1k.gltf") as PackedScene
    if albedo == null or normal == null or arm == null or provider_scene == null:
        return {"ok":false,"errors":["Local textures or bark source unavailable"]}
    var provider: Node = provider_scene.instantiate()
    var bark_source: Node = provider.find_child("searsia_lucida_a_LOD0", true, false)
    if not bark_source is MeshInstance3D or (bark_source as MeshInstance3D).mesh == null:
        provider.free()
        return {"ok":false,"errors":["Missing bark source mesh"]}
    var bark: Material = (bark_source as MeshInstance3D).get_active_material(0)
    provider.free()
    if bark == null:
        return {"ok":false,"errors":["Missing bark material"]}
    var mat := StandardMaterial3D.new()
    mat.albedo_texture = albedo
    mat.transparency = BaseMaterial3D.TRANSPARENCY_DISABLED
    mat.cull_mode = BaseMaterial3D.CULL_DISABLED
    mat.normal_enabled = true
    mat.normal_texture = normal
    mat.roughness_texture = arm
    mat.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
    mat.roughness = 1.0
    var meshes: Array[ArrayMesh] = []
    for profile: Dictionary in source.leaf_profiles.profiles:
        meshes.append(Builder._leaf_mesh(profile,mat))
    var stem_mesh := CylinderMesh.new()
    stem_mesh.top_radius = 0.65
    stem_mesh.bottom_radius = 1.0
    stem_mesh.height = 1.0
    stem_mesh.radial_segments = 6
    stem_mesh.material = bark
    owned_root = Node3D.new()
    owned_root.name = ROOT_NAME
    # B attaches this root to landscape; coordinates below are scene-local.
    owned_root.transform = rel.affine_inverse()
    var leaf_poses: Array = [[],[],[],[]]
    var stems: Array[Transform3D] = []
    var rng := RandomNumberGenerator.new()
    rng.seed = int(layout.seed)
    for i in layout.colonies.size():
        var colony: Dictionary = layout.colonies[i]
        var origin := Vector3(float(colony.x),float(layout.ground_y),float(colony.z))
        if origin.x < -11.1 or origin.x > 0.7 or origin.z < -7.7 or origin.z > 7.7:
            errors.append("Colony outside conservative extent: %d" % i)
            break
        # Seven asymmetrical arching shoots. Each is a branched stem with
        # alternating opposite leaves, not a cloud or footprint-fit rosette.
        for shoot in 7:
            var angle: float = float(colony.yaw) + float(shoot)*TAU/7.0 + rng.randf_range(-0.16,0.16)
            var direction := Vector3(cos(angle),0,sin(angle))
            var side := Vector3(-direction.z,0,direction.x)
            var length: float = rng.randf_range(0.65,1.03)
            var height: float = rng.randf_range(0.48,0.82)
            var previous: Vector3 = origin + Vector3.UP*0.025
            for k in 8:
                var t: float = float(k+1)/8.0
                var point: Vector3 = origin + direction*(length*t) + Vector3.UP*(0.04+height*sin(t*PI*0.70))
                stems.append(Builder._segment(previous,point,0.008*(1.0-0.60*t)))
                previous = point
                for sign_value in [-1.0,1.0]:
                    var sign_f: float = float(sign_value)
                    var axis: Vector3 = (side*sign_f*0.78 + direction*0.35 + Vector3.UP*(0.23-0.18*t)).normalized()
                    var lateral: Vector3 = Vector3.UP.cross(axis).normalized()
                    var face_normal: Vector3 = axis.cross(lateral).normalized()
                    var leaf_size: float = rng.randf_range(0.18,0.25)*(1.0-0.32*t)
                    var leaf_basis := Basis(lateral*leaf_size,face_normal*leaf_size,axis*leaf_size)
                    leaf_poses[(i+shoot+k+(0 if sign_f < 0 else 1))%4].append(Transform3D(leaf_basis,point))
    if not errors.is_empty():
        owned_root.free()
        owned_root = null
        return {"ok":false,"errors":errors}
    for group in 4:
        var poses: Array[Transform3D] = []
        poses.assign(leaf_poses[group])
        var batch: MultiMeshInstance3D = Builder._batch(owned_root,"Leaves_%d" % group,meshes[group],poses,mat)
        _expected.append({"node":batch,"mesh":meshes[group],"material":mat,"count":poses.size(),"data":batch.multimesh.buffer.duplicate()})
    var branches: MultiMeshInstance3D = Builder._batch(owned_root,"Stems",stem_mesh,stems,bark)
    _expected.append({"node":branches,"mesh":stem_mesh,"material":bark,"count":stems.size(),"data":branches.multimesh.buffer.duplicate()})
    mode = "a"
    return {"ok":true,"errors":[],"owned_root":owned_root,"controlled_nodes":controlled_nodes,"colonies":16,"leaves":1792,"stem_segments":896}

func select(requested: String) -> Dictionary:
    if owned_root == null or not is_instance_valid(owned_root) or not is_instance_valid(_landscape) or requested not in ["a","b","arestored"]:
        return {"ok":false,"errors":["Invalid selection or unprepared helper"]}
    if requested == "b":
        if owned_root.get_parent() == null:
            _landscape.add_child(owned_root)
        elif owned_root.get_parent() != _landscape:
            return {"ok":false,"errors":["Candidate root has unexpected parent"]}
    elif owned_root.get_parent() != null:
        if owned_root.get_parent() != _landscape:
            return {"ok":false,"errors":["Candidate root has unexpected parent"]}
        _landscape.remove_child(owned_root)
    mode = requested
    return {"ok":true,"errors":[]}

func audit(requested: String) -> Dictionary:
    var errors: Array = []
    if owned_root == null or not is_instance_valid(owned_root) or requested != mode:
        return {"ok":false,"errors":["Mode mismatch or missing candidate"]}
    if (owned_root.get_parent() == _landscape) != (requested == "b"):
        errors.append("Candidate attachment mismatch")
    if DisplayServer.get_name() == "headless":
        errors.append("Graphical RenderingServer payload required; no CPU substitute")
    for record: Dictionary in _expected:
        var node: MultiMeshInstance3D = record.node
        var mm: MultiMesh = node.multimesh
        if mm == null or mm.mesh != record.mesh or node.material_override != record.material or mm.instance_count != record.count:
            errors.append("Candidate binding/count mismatch: " + str(node.name))
            continue
        if requested == "b" and not node.is_visible_in_tree():
            errors.append("Candidate batch not actually visible: " + str(node.name))
        if DisplayServer.get_name() != "headless":
            var actual: PackedFloat32Array = RenderingServer.multimesh_get_buffer(mm.get_rid())
            if actual != record.data:
                errors.append("Native MultiMesh payload differs: " + str(node.name))
    return {"ok":errors.is_empty(),"errors":errors,"batches":_expected.size(),"colonies":16,"leaves":1792,"stem_segments":896,"native_payload_checked":DisplayServer.get_name() != "headless"}

func cleanup() -> Dictionary:
    if owned_root == null or not is_instance_valid(owned_root):
        return {"ok":false,"errors":["Candidate missing"]}
    if owned_root.get_parent() != null and owned_root.get_parent() != _landscape:
        return {"ok":false,"errors":["Refusing to remove unexpectedly reparented root"]}
    owned_root.free()
    owned_root = null
    _expected.clear()
    mode = ""
    return {"ok":true,"errors":[]}

# Production entry: same builder as reviewed candidate; only namespace/lifecycle differ.
static func apply(scene: Node3D) -> bool:
    if scene == null or not is_instance_valid(scene) or not scene.is_inside_tree():
        push_error("Medium botany requires a live residential scene")
        return false
    var existing: Array[Node] = scene.find_children(ROOT_NAME,"",true,false)
    if not existing.is_empty():
        if existing.size()==1 and existing[0].get_parent()==scene.get_node_or_null("ResidentialLandscape") and existing[0].get_meta("medium_botany_complete",false)==true:
            return true
        push_error("Medium botany root conflict")
        return false
    var helper: RefCounted = load("res://codigo/mundo/residential_medium_botany.gd").new()
    var prepared: Dictionary = helper.prepare(scene)
    if not bool(prepared.get("ok",false)):
        push_error("Medium botany preparation failed: "+str(prepared.get("errors",[])))
        return false
    var selected: Dictionary = helper.select("b")
    if not bool(selected.get("ok",false)):
        push_error("Medium botany attachment failed: "+str(selected.get("errors",[])))
        helper.cleanup()
        return false
    helper.owned_root.set_meta("medium_botany_complete",true)
    return true
