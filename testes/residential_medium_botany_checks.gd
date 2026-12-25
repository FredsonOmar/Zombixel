extends SceneTree
## Resource/CPU checks in headless; graphical transfer parity is a separate gate.
const SCENE := "res://cenas/prototipos/residential_quality.tscn"
const HELPER := "res://codigo/mundo/residencial/residential_medium_botany.gd"
const CONFIG := "res://dados/mundo/medium_botanical_layer.json"
const ROOT_PATH := "ResidentialLandscape/ResidentialMediumBotany"
var checks: int = 0
var failures: int = 0
func _initialize() -> void:call_deferred("run")
func check(ok: bool, label: String) -> void:
    checks+=1
    if not ok:failures+=1
    print(("PASS " if ok else "FAIL ")+label)
func snapshot(node: Node) -> Array:
    var row: Array = [node.get_instance_id(),node.name,node.get_parent().get_instance_id() if node.get_parent() else 0]
    if node is Node3D:row.append_array([node.transform,node.visible])
    if node is MultiMeshInstance3D:
        var mm: MultiMesh = node.multimesh
        row.append_array([mm,node.material_override,mm.mesh,mm.instance_count,mm.visible_instance_count])
        row.append(node.get_meta("headless_instance_upload",null) if DisplayServer.get_name()=="headless" else RenderingServer.multimesh_get_buffer(mm.get_rid()))
    if node is MeshInstance3D:row.append_array([node.mesh,node.material_override])
    var result: Array = [row]
    for child: Node in node.get_children():result.append_array(snapshot(child))
    return result
func inspect(scene: Node3D, holder: Node3D) -> Dictionary:
    var errors: Array[String] = []
    var leaves: int = 0
    var stems: int = 0
    var low: Vector3 = Vector3(INF,INF,INF)
    var high: Vector3 = Vector3(-INF,-INF,-INF)
    if holder.get_children().size()!=5:errors.append("Expected exactly five visible batches")
    for child: Node in holder.get_children():
        if not child is MultiMeshInstance3D:errors.append("Non-batch child");continue
        var node: MultiMeshInstance3D = child as MultiMeshInstance3D
        var mm: MultiMesh = node.multimesh
        if mm==null or mm.mesh==null or node.material_override==null or not node.is_visible_in_tree() or node.gi_mode!=GeometryInstance3D.GI_MODE_DISABLED:errors.append("Invalid batch bindings/visibility/GI");continue
        var data: PackedFloat32Array = node.get_meta("headless_instance_upload",PackedFloat32Array()) if DisplayServer.get_name()=="headless" else RenderingServer.multimesh_get_buffer(mm.get_rid())
        if mm.transform_format!=MultiMesh.TRANSFORM_3D or mm.use_colors or mm.use_custom_data or data.size()!=mm.instance_count*12:errors.append("Incomplete exact instance data");continue
        var relative: Transform3D = scene.global_transform.affine_inverse()*node.global_transform
        for index in mm.instance_count:
            var at: int = index*12
            var pose: Transform3D = Transform3D(Basis(Vector3(data[at],data[at+4],data[at+8]),Vector3(data[at+1],data[at+5],data[at+9]),Vector3(data[at+2],data[at+6],data[at+10])),Vector3(data[at+3],data[at+7],data[at+11]))
            var bound: AABB = relative*pose*mm.mesh.get_aabb()
            if not pose.is_finite() or pose.basis.determinant()<=0.0:errors.append("Invalid transform")
            low=low.min(bound.position);high=high.max(bound.end)
        if node.name=="Stems":stems+=mm.instance_count
        else:
            leaves+=mm.instance_count
            var mat: StandardMaterial3D = node.material_override as StandardMaterial3D
            if mat==null or mat.albedo_texture==null or mat.albedo_texture.resource_path!="res://assets/residential_quality/plants/searsia_lucida/textures/searsia_lucida_albedo_alpha_1k.png" or mat.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED or mat.cull_mode!=BaseMaterial3D.CULL_DISABLED:errors.append("Incorrect existing traced leaf material")
            if mm.mesh.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV].size()<100:errors.append("Incorrect traced leaf geometry")
    if leaves!=1792 or stems!=896:errors.append("Exact authored instance counts differ")
    if low.x < -12.4 or high.x > 2.0 or low.z < -9.0 or high.z > 9.0 or low.y < 0.025 or high.y > 1.15:errors.append("Actual mesh bounds leave garden/height envelope")
    return {"ok":errors.is_empty(),"errors":errors,"leaves":leaves,"stem_segments":stems,"low":low,"high":high}
func run() -> void:
    var packed: PackedScene = load(SCENE) as PackedScene
    var scene: Node3D = packed.instantiate() as Node3D
    scene.set("garden_variant", "Original")
    root.add_child(scene)
    await process_frame
    RenderingServer.force_draw()
    var holder: Node3D = scene.get_node_or_null(ROOT_PATH) as Node3D
    check(holder!=null and holder.is_visible_in_tree(),"canonical residential scene applies the new medium botanical layer")
    if holder==null:
        scene.free()
        print("RESIDENTIAL MEDIUM BOTANY CHECKS: %d | FAILURES: %d"%[checks,failures]);quit(1);return
    check(holder.get_meta("medium_botany_complete",false)==true,"canonical root has completed construction marker")
    var layout: Variant = JSON.parse_string(FileAccess.get_file_as_string(CONFIG))
    check(layout is Dictionary and layout.get("colonies") is Array and layout.colonies.size()==16,"exact sixteen-colony authored configuration present")
    var result: Dictionary = inspect(scene,holder)
    for error: String in result.errors:print("MEDIUM BOTANY DETAIL ",error)
    check(bool(result.ok),"actual geometry counts, complete bounds, resource bindings and visible batches match proposal")
    var grass_total: int = 0
    var original_grass_ok: bool = true
    for index in 6:
        var grass: MultiMeshInstance3D = scene.get_node_or_null("ResidentialLandscape/GrassBlades%d"%index) as MultiMeshInstance3D
        if grass==null or not grass.is_visible_in_tree() or grass.multimesh==null:original_grass_ok=false
        else:grass_total+=grass.multimesh.instance_count
    check(original_grass_ok and grass_total==90000,"all six original grass batches remain visible with ninety thousand instances")
    check(scene.get_node("ResidentialLandscape/ResidentialGardenStructure").visible and not scene.get_node("ResidentialBotany").visible,"integrated lobed crowns stay visible and retired botany stays hidden")
    var script: GDScript = load(HELPER) as GDScript
    check(script!=null and script.has_method("apply"),"canonical static apply helper is available")
    var before: Array = snapshot(scene)
    var first: bool = script.apply(scene)
    var second: bool = script.apply(scene)
    check(first and second and scene.find_children("ResidentialMediumBotany","",true,false).size()==1 and scene.get_node(ROOT_PATH)==holder and snapshot(scene)==before,"repeated application preserves exact scene/resource identities without duplication")
    before.clear()
    scene.queue_free()
    await process_frame
    var rebuilt: Node3D = packed.instantiate() as Node3D
    rebuilt.set("garden_variant", "Original")
    root.add_child(rebuilt)
    await process_frame
    RenderingServer.force_draw()
    var other: Node3D = rebuilt.get_node_or_null(ROOT_PATH) as Node3D
    var rebuilt_ok: bool = other!=null
    if rebuilt_ok:
        var again: Dictionary = inspect(rebuilt,other)
        rebuilt_ok=bool(again.ok) and again.leaves==result.leaves and again.stem_segments==result.stem_segments and again.low==result.low and again.high==result.high
    check(rebuilt_ok,"independent canonical rebuild preserves exact authored counts and geometry bounds")
    current_scene = rebuilt
    call_deferred("finish")

func finish() -> void:
    await process_frame
    print("RESIDENTIAL MEDIUM BOTANY CHECKS: %d | FAILURES: %d"%[checks,failures])
    quit(1 if failures else 0)
