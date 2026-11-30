extends RefCounted
const B = preload("res://codigo/mundo/residential_garden_structure.gd")
const PROFILES := "res://assets/residential_quality/mixed_leaf_profiles.json"
const LAYOUT := "res://assets/residential_quality/mixed_leaf_layout.json"
var owned_root: Node3D
var controlled_nodes: Array[Node] = []
var inventory: Dictionary = {}
var _original: Node3D
var _land: Node3D
var _visible: bool
var _mode: String = ""
var _new: Array[Dictionary] = []
func result(errors: Array) -> Dictionary:
    return {"ok":errors.is_empty(),"errors":errors,"owned_root":owned_root,"controlled_nodes":controlled_nodes,"inventory":inventory}
func remember(node: MultiMeshInstance3D) -> void:
    _new.append({"node":node,"mm":node.multimesh,"mesh":node.multimesh.mesh,"material":node.material_override,"buffer":_payload(node).duplicate(),"transform":node.transform})
func pose_at(data: PackedFloat32Array,i: int) -> Transform3D:
    var j: int = i*12
    return Transform3D(Basis(Vector3(data[j],data[j+4],data[j+8]),Vector3(data[j+1],data[j+5],data[j+9]),Vector3(data[j+2],data[j+6],data[j+10])),Vector3(data[j+3],data[j+7],data[j+11]))
func nearest_colony(point: Vector3, colonies: Array) -> int:
    var nearest: int = -1
    var distance: float = INF
    for i in colonies.size():
        var item: Dictionary = colonies[i]
        var q: Vector2 = Vector2((point.x-float(item.x))/float(item.radius_x),(point.z-float(item.z))/float(item.radius_z))
        if q.length_squared()<distance:distance=q.length_squared();nearest=i
    return nearest
func prepare(scene: Node3D) -> Dictionary:
    if scene==null or not is_instance_valid(scene) or not scene.is_inside_tree() or owned_root!=null:return result(["Fresh live currentSprays scene required"])
    _original=scene.get_node_or_null("ResidentialLandscape/ResidentialLeafBearingSprays") as Node3D
    _land=scene.get_node_or_null("ResidentialLandscape") as Node3D
    if _original==null or _land==null or not _original.is_visible_in_tree():return result(["IntegratedSprays active root required"])
    var profiles: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(PROFILES))
    var layout: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(LAYOUT))
    if profiles.profiles.size()!=4 or layout.colonies.size()!=6:return result(["Exact source profiles/layout required"])
    var material: BaseMaterial3D = (_original.get_node("BodyLeaves_0") as MultiMeshInstance3D).material_override.duplicate() as BaseMaterial3D
    material.albedo_texture=load("res://assets/residential_quality/plants/periwinkle_plant/textures/periwinkle_plant_albedo_alpha_1k.png")
    material.normal_texture=load("res://assets/residential_quality/plants/periwinkle_plant/textures/periwinkle_plant_nor_gl_1k.jpg")
    material.roughness_texture=load("res://assets/residential_quality/plants/periwinkle_plant/textures/periwinkle_plant_arm_1k.jpg")
    if material.albedo_texture==null or material.normal_texture==null or material.roughness_texture==null:return result(["Verified local map set unavailable"])
    var rel: Transform3D = scene.global_transform.affine_inverse()*_land.global_transform
    owned_root=Node3D.new();owned_root.name="ResidentialMixedLeafProfiles";owned_root.transform=rel.affine_inverse()
    var swapped: int = 0
    var retained: int = 0
    var exact_pose_subsets: bool = true
    for source: MultiMeshInstance3D in _original.get_children():
        var relative: Transform3D = scene.global_transform.affine_inverse()*source.global_transform
        if not str(source.name).begins_with("BodyLeaves_"):
            var copy: MultiMeshInstance3D = MultiMeshInstance3D.new()
            copy.name=source.name;copy.multimesh=source.multimesh;copy.material_override=source.material_override;copy.transform=relative;copy.gi_mode=source.gi_mode
            if DisplayServer.get_name()=="headless":copy.set_meta("headless_instance_upload",source.get_meta("headless_instance_upload",PackedFloat32Array()))
            owned_root.add_child(copy);remember(copy)
            continue
        var group: int = int(str(source.name).trim_prefix("BodyLeaves_"))
        var old_poses: Array[Transform3D] = []
        var green_poses: Array[Transform3D] = []
        var data: PackedFloat32Array = _payload(source)
        if source.multimesh.use_colors or source.multimesh.use_custom_data or data.size()!=source.multimesh.instance_count*12:return fail("Expected actual transform-only source leaf buffer")
        for i in source.multimesh.instance_count:
            var pose: Transform3D = relative*pose_at(data,i)
            if nearest_colony(pose.origin,layout.colonies) in [0,3,5]:green_poses.append(pose)
            else:old_poses.append(pose)
        if old_poses.is_empty() or green_poses.is_empty():return fail("Both coherent leaf-source cohorts required")
        var old: MultiMeshInstance3D = B._batch(owned_root,"RetainedLeaves_%d"%group,source.multimesh.mesh,old_poses,source.material_override)
        var green: MultiMeshInstance3D = B._batch(owned_root,"GreenLeaves_%d"%group,B._leaf_mesh(profiles.profiles[group],material),green_poses,material)
        remember(old);remember(green);swapped+=green_poses.size();retained+=old_poses.size()
        exact_pose_subsets=exact_pose_subsets and old_poses.size()+green_poses.size()==source.multimesh.instance_count
    inventory={"green_leaf_instances":swapped,"retained_pale_leaf_instances":retained,"all_leaf_instances":swapped+retained,"batches":_new.size(),"source_pose_partition_complete":exact_pose_subsets,"source_method":"Actual photographed local greenleaf UV/silhouette/map set in selected coherent macrocolonies; no tint or source recoloring; generic authored shrub, not real species morphology"}
    if swapped+retained!=47374 or not exact_pose_subsets:return fail("Complete original leaf-pose inventory mismatch")
    controlled_nodes=[_original];_visible=_original.visible;_mode="a"
    return result([])
func select(mode: String) -> Dictionary:
    if mode not in ["a","b","arestored"] or not is_instance_valid(owned_root):return result(["Invalid mode/root"])
    if owned_root.get_parent()!=(_land if _mode=="b" else null):return result(["Unexpected root parent"])
    if mode=="b" and _mode!="b":_land.add_child(owned_root)
    elif mode!="b" and _mode=="b":_land.remove_child(owned_root)
    _original.visible=false if mode=="b" else _visible;_mode=mode
    return audit(mode)
func audit(mode: String) -> Dictionary:
    var errors: Array[String] = []
    if mode!=_mode or not is_instance_valid(owned_root) or owned_root.get_parent()!=(_land if mode=="b" else null):return result(["Mode/parent mismatch"])
    if _original.visible!=(false if mode=="b" else _visible):errors.append("Original root visibility mismatch")
    for record: Dictionary in _new:
        var n: MultiMeshInstance3D = record.node
        if n.multimesh!=record.mm or n.multimesh.mesh!=record.mesh or n.material_override!=record.material or n.transform!=record.transform or _payload(record.node)!=record.buffer:errors.append("Owned resource/buffer mutation")
    return result(errors)
func cleanup() -> Dictionary:
    var restored: Dictionary = select("arestored")
    if not restored.ok:return restored
    owned_root.free();owned_root=null;controlled_nodes.clear();_new.clear()
    return result([])

# The dummy renderer retains upload intent only; graphical audits keep real readback.
func _payload(node: MultiMeshInstance3D) -> PackedFloat32Array:
    return node.get_meta("headless_instance_upload",PackedFloat32Array()) if DisplayServer.get_name()=="headless" else RenderingServer.multimesh_get_buffer(node.multimesh.get_rid())
func fail(message: String) -> Dictionary:
    if is_instance_valid(owned_root):owned_root.free()
    owned_root=null
    _new.clear()
    return result([message])
static func apply(scene: Node3D) -> bool:
    if scene==null or not is_instance_valid(scene) or not scene.is_inside_tree():
        push_error("Mixed leaf profiles require a live scene")
        return false
    var existing: Array[Node] = scene.find_children("ResidentialMixedLeafProfiles","",true,false)
    if not existing.is_empty():
        if existing.size()==1 and existing[0].get_parent()==scene.get_node_or_null("ResidentialLandscape") and existing[0].get_meta("mixed_leaf_profiles_complete",false)==true:
            return true
        push_error("Mixed leaf profiles root conflict")
        return false
    var helper: RefCounted = load("res://codigo/mundo/residential_mixed_leaf_profiles.gd").new()
    var prepared: Dictionary = helper.prepare(scene)
    if not bool(prepared.get("ok",false)):
        push_error("Mixed leaf profiles preparation failed: "+str(prepared.get("errors",[])))
        return false
    var selected: Dictionary = helper.select("b")
    if not bool(selected.get("ok",false)):
        push_error("Mixed leaf profiles activation failed: "+str(selected.get("errors",[])))
        helper.cleanup()
        return false
    helper.owned_root.set_meta("mixed_leaf_profiles_complete",true)
    return true
