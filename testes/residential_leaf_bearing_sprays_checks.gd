extends SceneTree
## Headless reads CPU upload metadata, graphical reads RenderingServer buffers.
const SCENE = "res://cenas/prototipos/residential_quality.tscn"
const ROOT_PATH = "ResidentialLandscape/ResidentialLeafBearingSprays"
var passed: Array[String] = []
var failed: Array[String] = []
func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
    (passed if ok else failed).append(label)
    print(("PASS " if ok else "FAIL ") + label)
func finish() -> void:
    await process_frame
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
func inspect(scene: Node3D, holder: Node3D) -> Dictionary:
    var errors: Array[String] = []
    var totals: Dictionary = {"Meadow":7196,"BroadLeaves":5500,"RootedStems":1100,"BodyLeaves_0":0,"BodyLeaves_1":0,"BodyLeaves_2":0,"BodyLeaves_3":0,"BodyBranches":26508}
    var leaves: int = 0
    var roots: int = 0
    var batches: Array[Node] = holder.find_children("*","MultiMeshInstance3D",true,false)
    for item: Node in batches:
        var n: MultiMeshInstance3D = item as MultiMeshInstance3D
        var m: MultiMesh = n.multimesh
        var label: String = str(n.name)
        if not totals.has(label) or m==null or m.mesh==null or n.material_override==null or not n.is_visible_in_tree() or n.gi_mode!=GeometryInstance3D.GI_MODE_DISABLED:
            errors.append("invalid batch "+label);continue
        if label.begins_with("BodyLeaves_"):
            leaves+=m.instance_count
            var mat: BaseMaterial3D = n.material_override as BaseMaterial3D
            if mat==null or not mat.normal_enabled or mat.albedo_texture==null or mat.albedo_texture.resource_path!="res://assets/residential_quality/plants/searsia_lucida/textures/searsia_lucida_albedo_alpha_1k.png" or mat.normal_texture==null or mat.roughness_texture==null or mat.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED or mat.cull_mode!=BaseMaterial3D.CULL_DISABLED:errors.append("traced opaque leaf PBR "+label)
        elif m.instance_count!=int(totals[label]):errors.append("exact count "+label)
        if label in ["Meadow","BroadLeaves","RootedStems"]:
            var retained: MultiMeshInstance3D = scene.get_node("ResidentialLandscape/ResidentialLayeredPlanting/"+label) as MultiMeshInstance3D
            if retained.multimesh!=m or retained.material_override!=n.material_override or retained.global_transform!=n.global_transform:errors.append("low source identity "+label)
        var data: PackedFloat32Array = payload(n)
        var stride: int = 12+(4 if m.use_colors else 0)+(4 if m.use_custom_data else 0)
        if data.size()!=m.instance_count*stride or m.visible_instance_count!=-1:errors.append("complete upload "+label);continue
        var rel: Transform3D = scene.global_transform.affine_inverse()*n.global_transform
        for index in m.instance_count:
            var pose: Transform3D = pose_at(data,index,stride)
            var bounds: AABB = rel*pose*m.mesh.get_aabb()
            if not pose.is_finite() or pose.basis.determinant()<=0.0 or bounds.position.x < -12.40001 or bounds.end.x > 2.00001 or bounds.position.z < -9.00001 or bounds.end.z > 9.00001 or bounds.position.y < 0.02499 or bounds.end.y > 3.50001 or blocked(bounds):errors.append("actual whole geometry bound "+label);break
            if label=="BodyBranches":
                var base: Vector3 = rel*(pose.origin-pose.basis.y*0.5)
                if absf(base.y-0.025)<0.00001:roots+=1
    if batches.size()!=8 or leaves!=47374 or roots!=18:errors.append("eight batches,47374leaves,18rooted stems: "+str([batches.size(),leaves,roots]))
    if not holder.find_children("*","CollisionObject3D",true,false).is_empty() or not holder.find_children("*","Light3D",true,false).is_empty() or not holder.find_children("*","Camera3D",true,false).is_empty():errors.append("unexpected gameplay/light/camera nodes")
    return {"errors":errors,"snapshot":snapshot(holder,false)}
func run() -> void:
    var packed: PackedScene = load(SCENE) as PackedScene
    var scene: Node3D = packed.instantiate() as Node3D
    scene.set("garden_variant","Sprays")
    root.add_child(scene)
    await process_frame
    var holder: Node3D = scene.get_node_or_null(ROOT_PATH) as Node3D
    check(holder!=null and holder.is_visible_in_tree() and scene.get("garden_variant")=="Sprays","selected Sprays scene applies visible retained garden")
    if holder==null:scene.free();finish();return
    check(holder.get_meta("leaf_sprays_complete",false)==true,"canonical completion marker")
    var layout: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://dados/mundo/leaf_bearing_sprays.json"))
    var layout_ok: bool = layout is Dictionary and layout.get("colonies") is Array and layout.colonies.size()==6 and int(layout.get("roots_per_colony",0))==3
    if layout_ok:
        for item: Variant in layout.colonies:
            if not item is Dictionary or not item.has_all(["id","x","z","radius_x","radius_z","height","yaw"]):layout_ok=false;break
            for key: String in ["x","z","radius_x","radius_z","height","yaw"]:
                if typeof(item[key]) not in [TYPE_INT,TYPE_FLOAT] or not is_finite(float(item[key])):layout_ok=false
    check(layout_ok,"finite six-colony eighteen-root fixed layout")
    var measured: Dictionary = inspect(scene,holder)
    for detail: String in measured.errors:print("SPRAY DETAIL ",detail)
    check(measured.errors.is_empty(),"complete real native geometry, exact counts, low source identity and whole garden bounds")
    var prior: Node3D = scene.get_node("ResidentialLandscape/ResidentialLayeredPlanting") as Node3D
    check(not prior.visible and not prior.is_visible_in_tree() and prior.get_node("LayeredCanopyBuilderTemporary").get_child_count()==20,"twenty prior canopies retained hidden without deletion")
    var old_grass: int = 0
    var grass_ok: bool = true
    for i in 6:
        var batch: MultiMeshInstance3D = scene.get_node("ResidentialLandscape/GrassBlades%d"%i) as MultiMeshInstance3D
        old_grass+=batch.multimesh.instance_count
        if batch.visible:grass_ok=false
    check(grass_ok and old_grass==90000,"all original90000grass retained hidden")
    var before: Array = snapshot(scene,true)
    var script: GDScript = load("res://codigo/mundo/residencial/residential_leaf_bearing_sprays.gd") as GDScript
    check(script.apply(scene) and script.apply(scene) and snapshot(scene,true)==before,"repeat apply retains exact tree/resource identities and buffers")
    check(ProjectSettings.get_setting("application/run/main_scene")=="res://cenas/principal/expedition_campaign.tscn" and scene.is_processing_unhandled_input() and scene.get_node("ResidentialInspectionCamera").projection==Camera3D.PROJECTION_ORTHOGONAL and scene.get_node_or_null("ResidentialSite")!=null and scene.get_node_or_null("DetailedResidence")!=null and scene.get_node_or_null("ResidentialLandscape/Streetlamp")!=null and not scene.find_children("*","WorldEnvironment",true,false).is_empty(),"campaign,input,orthographic camera,house,site,lamp,environment retained")
    var bad: RefCounted = script.new()
    var invalid: Dictionary = bad.prepare(null)
    check(not bool(invalid.get("ok",true)) and not invalid.get("errors",[]).is_empty() and snapshot(scene,true)==before,"invalid preparation explicit and nonmutating")
    before.clear()
    scene.queue_free()
    await process_frame
    var rebuilt: Node3D = packed.instantiate() as Node3D
    rebuilt.set("garden_variant","Sprays")
    root.add_child(rebuilt)
    await process_frame
    var again: Node3D = rebuilt.get_node(ROOT_PATH) as Node3D
    check(inspect(rebuilt,again).snapshot==measured.snapshot,"independent selected Sprays rebuild exact content")
    rebuilt.queue_free()
    await process_frame
    var layered: Node3D = packed.instantiate() as Node3D
    layered.set("garden_variant","Layered")
    root.add_child(layered)
    await process_frame
    check(layered.get_node_or_null(ROOT_PATH)==null and layered.get_node("ResidentialLandscape/ResidentialLayeredPlanting").visible,"Layered inspector variant retained selectable")
    layered.queue_free()
    await process_frame
    var original: Node3D = packed.instantiate() as Node3D
    original.set("garden_variant","Original")
    root.add_child(original)
    await process_frame
    check(original.get_node_or_null(ROOT_PATH)==null and original.get_node_or_null("ResidentialLandscape/ResidentialLayeredPlanting")==null and original.get_node("ResidentialLandscape/ResidentialGardenStructure").visible and original.get_node("ResidentialLandscape/ResidentialMediumBotany").visible,"Original inspector variant retained selectable")
    current_scene = original
    call_deferred("finish")
