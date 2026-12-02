extends SceneTree
## Headless reads CPU upload metadata, graphical reads RenderingServer buffers.
const SCENE = "res://cenas/prototipos/residential_quality.tscn"
const ROOT_PATH = "ResidentialLandscape/ResidentialLayeredPlanting"
var passed: Array[String] = []
var failed: Array[String] = []
func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
    (passed if ok else failed).append(label)
    print(("PASS " if ok else "FAIL ") + label)
func finish() -> void:
    print("RESULT ", JSON.stringify({"passed":passed,"failed":failed,"kind":"resource"}))
    quit(0 if failed.is_empty() else 1)
func payload(n: MultiMeshInstance3D) -> PackedFloat32Array:
    return n.get_meta("headless_instance_upload",PackedFloat32Array()) if DisplayServer.get_name()=="headless" else RenderingServer.multimesh_get_buffer(n.multimesh.get_rid())
func material_content(value: Material) -> Dictionary:
    if value == null: return {}
    var result: Dictionary = {"class":value.get_class()}
    for property: Dictionary in value.get_property_list():
        var key: String = str(property.name)
        if (int(property.usage) & PROPERTY_USAGE_STORAGE) == 0 or key in ["resource_name","resource_local_to_scene"]: continue
        var stored: Variant = value.get(key)
        if stored is Shader: result[key] = stored.code
        elif stored is Texture2D: result[key] = [stored.get_class(),stored.resource_path,stored.get_size()]
        elif stored is Resource: result[key] = [stored.get_class(),stored.resource_path]
        else: result[key] = stored
    return result
func pose_at(data: PackedFloat32Array, index: int, stride: int) -> Transform3D:
    var j: int = index * stride
    return Transform3D(Basis(Vector3(data[j],data[j+4],data[j+8]),Vector3(data[j+1],data[j+5],data[j+9]),Vector3(data[j+2],data[j+6],data[j+10])),Vector3(data[j+3],data[j+7],data[j+11]))
func blocked(box: AABB) -> bool:
    var rect: Rect2 = Rect2(box.position.x,box.position.z,box.size.x,box.size.z)
    return rect.intersects(Rect2(-12.4,9.0,18.05,1.3)) or rect.intersects(Rect2(4.35,2.0,1.3,7.65)) or rect.intersects(Rect2(8,9,7,5)) or rect.intersects(Rect2(2,-9,11,11)) or rect.intersects(Rect2(8,2,7,7))
func snapshot(n: Node, identity: bool) -> Array:
    var r: Array = [str(n.name),n.get_class()]
    if identity: r.append(n.get_instance_id())
    if n is Node3D: r.append_array([n.transform,n.visible])
    if n is MultiMeshInstance3D and n.multimesh != null:
        r.append_array([n.multimesh.instance_count,n.multimesh.visible_instance_count,payload(n),n.multimesh.mesh.get_aabb()])
        r.append(material_content(n.material_override))
        for surface in n.multimesh.mesh.get_surface_count():
            r.append_array([var_to_bytes(n.multimesh.mesh.surface_get_arrays(surface)),material_content(n.multimesh.mesh.surface_get_material(surface))])
        if identity: r.append_array([n.multimesh,n.multimesh.mesh,n.material_override])
    for c: Node in n.get_children(): r.append(snapshot(c,identity))
    return r
func controlled(s: String) -> bool:
    return s.begins_with("GrassBlades") or s.begins_with("HedgeLeaves") or s.begins_with("ShrubLeaves") or s.begins_with("GardenFlower") or s in ["WoodyBranches","ResidentialGardenStructure","ResidentialMediumBotany","GroundcoverLeaves","LeafLitter","WeedStems","DriedSeedheads","WildflowerPetals"]
func inspect(scene: Node3D, holder: Node3D) -> Dictionary:
    var errors: Array[String] = []
    var totals := {"Meadow":0,"BroadLeaves":0,"RootedStems":0,"Leaves":0,"Branches":0}
    var batches: Array[Node] = holder.find_children("*","MultiMeshInstance3D",true,false)
    for item: Node in batches:
        var n: MultiMeshInstance3D = item as MultiMeshInstance3D
        var m: MultiMesh = n.multimesh
        if m == null or m.mesh == null or n.material_override == null or not n.is_visible_in_tree() or n.gi_mode != GeometryInstance3D.GI_MODE_DISABLED:
            errors.append("batch binding/visibility/GI " + str(n.name)); continue
        var category: String = str(n.name)
        if category.begins_with("Leaves_"): category = "Leaves"
        if not totals.has(category): errors.append("unknown batch " + category); continue
        totals[category] += m.instance_count
        if category in ["Meadow","BroadLeaves"]:
            var foliage: ShaderMaterial = n.material_override as ShaderMaterial
            if foliage == null or foliage.shader == null or foliage.shader.code != load("res://codigo/mundo/residencial/residential_landscape_detail.gd")._foliage_material().shader.code: errors.append("existing foliage shader mismatch")
        if category == "Leaves":
            var material: StandardMaterial3D = n.material_override as StandardMaterial3D
            if material == null or material.albedo_texture == null or material.albedo_texture.resource_path != "res://assets/residential_quality/plants/searsia_lucida/textures/searsia_lucida_albedo_alpha_1k.png" or not material.normal_enabled or material.normal_texture == null or material.roughness_texture == null or material.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED or material.cull_mode != BaseMaterial3D.CULL_DISABLED: errors.append("traced leaf PBR mismatch")
        var d: PackedFloat32Array = payload(n)
        var stride: int = 12 + (4 if m.use_colors else 0) + (4 if m.use_custom_data else 0)
        if m.transform_format != MultiMesh.TRANSFORM_3D or d.size() != m.instance_count * stride:
            errors.append("incomplete upload " + str(n.name)); continue
        var rel: Transform3D = scene.global_transform.affine_inverse()*n.global_transform
        for i in m.instance_count:
            var pose: Transform3D = pose_at(d,i,stride)
            var box: AABB = rel*pose*m.mesh.get_aabb()
            if not pose.is_finite() or pose.basis.determinant() <= 0.0 or box.position.x < -12.40001 or box.end.x > 2.00001 or box.position.z < -9.00001 or box.end.z > 9.00001 or box.position.y < 0.02499 or box.end.y > 3.50001 or blocked(box):
                errors.append("invalid or outside garden " + str(n.name)); break
            if category == "Meadow" and absf((rel*pose).origin.y-0.026)>0.00001: errors.append("meadow root height")
            if category == "RootedStems":
                var base: Vector3 = rel*(pose.origin-pose.basis.y*0.5)
                if absf(base.y-0.026)>0.00001: errors.append("forb rooted stem height")
    var canopy: Node = holder.get_node_or_null("LayeredCanopyBuilderTemporary")
    if canopy == null or canopy.get_child_count() != 20: errors.append("canopy plants")
    elif canopy is Node3D:
        for plant: Node3D in canopy.get_children():
            var branch: MultiMeshInstance3D = plant.get_node_or_null("Branches") as MultiMeshInstance3D
            if not plant.get_meta("authored_canopy",false) or plant.get_meta("species","") != "searsia_lucida" or branch == null or branch.multimesh == null: errors.append("canopy identity/root binding"); continue
            var data: PackedFloat32Array = payload(branch)
            if data.size()<12: errors.append("canopy root upload"); continue
            var root_pose: Transform3D = pose_at(data,0,12)
            var root_point: Vector3 = (scene.global_transform.affine_inverse()*branch.global_transform)*(root_pose.origin-root_pose.basis.y*0.5)
            if absf(root_point.y-0.025)>0.00001: errors.append("mature canopy rooted trunk")
    if batches.size()!=103 or totals != {"Meadow":7196,"BroadLeaves":5500,"RootedStems":1100,"Leaves":25520,"Branches":720}: errors.append("exact inventory " + str(totals))
    if not holder.find_children("*","CollisionObject3D",true,false).is_empty() or not holder.find_children("*","CollisionShape3D",true,false).is_empty() or not holder.find_children("*","Light3D",true,false).is_empty() or not holder.find_children("*","Camera3D",true,false).is_empty(): errors.append("unexpected physics/light/camera")
    return {"errors":errors,"snapshot":snapshot(holder,false)}
func run() -> void:
    var packed: PackedScene = load(SCENE) as PackedScene
    var scene: Node3D = packed.instantiate() as Node3D
    var property_found := false
    for p: Dictionary in scene.get_property_list():
        if p.name == "garden_variant": property_found = true
    scene.set("garden_variant","Layered")
    root.add_child(scene)
    await process_frame
    var holder: Node3D = scene.get_node_or_null(ROOT_PATH) as Node3D
    check(property_found and holder != null and holder.is_visible_in_tree(),"selected Layered scene applies visible retained garden")
    if not property_found or holder == null:
        scene.free(); finish(); return
    check(scene.get("garden_variant")=="Layered" and holder.get_meta("layered_planting_complete",false)==true,"Layered selector and completion marker")
    var layout: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://dados/mundo/layered_planting.json"))
    var layout_ok: bool = layout is Dictionary and layout.get("plants") is Array and layout.plants.size()==20
    if layout_ok:
        for plant: Variant in layout.plants:
            if not plant is Dictionary or not plant.has_all(["x","z","height","yaw"]): layout_ok=false; break
            for key: String in ["x","z","height","yaw"]:
                if typeof(plant[key]) not in [TYPE_INT,TYPE_FLOAT] or not is_finite(float(plant[key])): layout_ok=false
    check(layout_ok,"finite twenty-plant layout")
    var result: Dictionary = inspect(scene,holder)
    for error: String in result.errors: print("LAYERED DETAIL ",error)
    check(result.errors.is_empty(),"103 actual batches, complete upload, exact counts and garden bounds")
    var land: Node = scene.get_node("ResidentialLandscape")
    var controlled_count := 0
    var all_hidden := true
    for child: Node in land.get_children():
        if child is Node3D and controlled(str(child.name)):
            controlled_count += 1
            if child.visible: all_hidden=false
    check(controlled_count==23 and all_hidden,"all 23 controlled original nodes retained and locally hidden")
    var grass_count := 0
    var grass_ok := true
    for i in 6:
        var grass: MultiMeshInstance3D = land.get_node_or_null("GrassBlades%d"%i) as MultiMeshInstance3D
        if grass == null or grass.visible or grass.multimesh == null: grass_ok=false
        else: grass_count += grass.multimesh.instance_count
    check(grass_ok and grass_count==90000,"six original grass batches and 90000 instances retained hidden")
    var before: Array = snapshot(scene,true)
    var helper: GDScript = load("res://codigo/mundo/residencial/residential_layered_planting.gd") as GDScript
    var first: bool = helper.apply(scene)
    var second: bool = helper.apply(scene)
    check(first and second and snapshot(scene,true)==before,"repeat apply preserves complete tree and resource identities")
    check(scene.get_node_or_null("ResidentialInspectionCamera") is Camera3D and scene.get_node_or_null("ResidentialLandscape") != null,"camera and landscape remain available")
    check(ProjectSettings.get_setting("application/run/main_scene")=="res://cenas/principal/expedition_campaign.tscn" and scene.is_processing_unhandled_input() and scene.get_node("ResidentialInspectionCamera").projection==Camera3D.PROJECTION_ORTHOGONAL and scene.get_node_or_null("ResidentialSite")!=null and scene.get_node_or_null("DetailedResidence")!=null and scene.get_node_or_null("ResidentialLandscape/Streetlamp")!=null and not scene.find_children("*","WorldEnvironment",true,false).is_empty() and not scene.find_children("*","DirectionalLight3D",true,false).is_empty(),"campaign, input, house, site, streetlamp, orthographic camera and daylight environment retained")
    scene.free()
    var rebuilt: Node3D = packed.instantiate() as Node3D
    rebuilt.set("garden_variant","Layered")
    root.add_child(rebuilt)
    await process_frame
    var again: Node3D = rebuilt.get_node_or_null(ROOT_PATH) as Node3D
    check(again != null and inspect(rebuilt,again).snapshot == result.snapshot,"independent rebuild has matching actual payload fingerprint")
    rebuilt.free()
    var original: Node3D = packed.instantiate() as Node3D
    original.set("garden_variant","Original")
    root.add_child(original)
    await process_frame
    check(original.get_node_or_null(ROOT_PATH)==null and original.get_node("ResidentialLandscape/ResidentialGardenStructure").visible and original.get_node("ResidentialLandscape/ResidentialMediumBotany").visible,"Original variant retains prior garden")
    var unprepared: RefCounted = helper.new()
    var original_snapshot: Array = snapshot(original,true)
    var invalid: Dictionary = unprepared.prepare(null)
    check(not bool(invalid.get("ok",true)) and not invalid.get("errors",[]).is_empty() and snapshot(original,true)==original_snapshot,"invalid preparation fails explicitly without scene mutation")
    original.free()
    finish()
