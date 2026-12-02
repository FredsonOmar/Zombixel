extends SceneTree
## Resource integration checks; CPU upload metadata in headless, renderer buffers otherwise.
const SCENE := "res://cenas/prototipos/residential_quality.tscn"
const MIXED := "ResidentialLandscape/ResidentialMixedLeafProfiles"
const SPRAYS := "ResidentialLandscape/ResidentialLeafBearingSprays"
const PROFILES := "res://dados/mundo/mixed_leaf_profiles.json"
const LAYOUT := "res://dados/mundo/mixed_leaf_layout.json"
const HELPER := "res://codigo/mundo/residencial/residential_mixed_leaf_profiles.gd"
const MAPS: Array[String] = ["res://assets/residential_quality/plants/periwinkle_plant/textures/periwinkle_plant_albedo_alpha_1k.png", "res://assets/residential_quality/plants/periwinkle_plant/textures/periwinkle_plant_nor_gl_1k.jpg", "res://assets/residential_quality/plants/periwinkle_plant/textures/periwinkle_plant_arm_1k.jpg"]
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
    if DisplayServer.get_name()=="headless": return n.get_meta("headless_instance_upload",PackedFloat32Array())
    return RenderingServer.multimesh_get_buffer(n.multimesh.get_rid())
func pose_at(data: PackedFloat32Array, i: int, stride: int) -> Transform3D:
    var j: int = i*stride
    return Transform3D(Basis(Vector3(data[j],data[j+4],data[j+8]),Vector3(data[j+1],data[j+5],data[j+9]),Vector3(data[j+2],data[j+6],data[j+10])),Vector3(data[j+3],data[j+7],data[j+11]))
func material_content(value: Material) -> Dictionary:
    if value==null: return {}
    var result: Dictionary = {"class":value.get_class()}
    for property: Dictionary in value.get_property_list():
        var key: String = str(property.name)
        if (int(property.usage)&PROPERTY_USAGE_STORAGE)==0 or key in ["resource_name","resource_local_to_scene"]: continue
        var stored: Variant = value.get(key)
        if stored is Shader: result[key]=stored.code
        elif stored is Texture2D: result[key]=[stored.get_class(),stored.resource_path,stored.get_size()]
        elif stored is Resource: result[key]=[stored.get_class(),stored.resource_path]
        else: result[key]=stored
    return result
func snapshot(n: Node, identity: bool) -> Array:
    var r: Array = [str(n.name),n.get_class()]
    if identity: r.append(n.get_instance_id())
    if n is Node3D: r.append_array([n.transform,n.visible])
    if n is MultiMeshInstance3D and n.multimesh!=null and n.multimesh.mesh!=null:
        r.append_array([n.multimesh.instance_count,n.multimesh.visible_instance_count,payload(n),n.multimesh.mesh.get_aabb(),material_content(n.material_override)])
        for surface in n.multimesh.mesh.get_surface_count(): r.append_array([var_to_bytes(n.multimesh.mesh.surface_get_arrays(surface)),material_content(n.multimesh.mesh.surface_get_material(surface))])
        if identity: r.append_array([n.multimesh,n.multimesh.mesh,n.material_override])
    for child: Node in n.get_children(): r.append(snapshot(child,identity))
    return r
func blocked(box: AABB) -> bool:
    var rect: Rect2 = Rect2(box.position.x,box.position.z,box.size.x,box.size.z)
    return rect.intersects(Rect2(-12.4,9.0,18.05,1.3)) or rect.intersects(Rect2(4.35,2.0,1.3,7.65)) or rect.intersects(Rect2(8,9,7,5)) or rect.intersects(Rect2(2,-9,11,11)) or rect.intersects(Rect2(8,2,7,7))
func colony(p: Vector3, colonies: Array) -> int:
    var best: int = -1
    var distance: float = INF
    for i in colonies.size():
        var c: Dictionary = colonies[i]
        var q: Vector2 = Vector2((p.x-float(c.x))/float(c.radius_x),(p.z-float(c.z))/float(c.radius_z))
        if q.length_squared()<distance: distance=q.length_squared();best=i
    return best
func inspect(scene: Node3D, holder: Node3D, profiles: Dictionary, layout: Dictionary) -> Array[String]:
    var errors: Array[String] = []
    var original: Node3D = scene.get_node_or_null(SPRAYS) as Node3D
    if original==null: return ["missing retained Sprays root"]
    var expected: Dictionary = {"RetainedLeaves_0":6025,"RetainedLeaves_1":6229,"RetainedLeaves_2":6130,"RetainedLeaves_3":6132,"GreenLeaves_0":5675,"GreenLeaves_1":5741,"GreenLeaves_2":5634,"GreenLeaves_3":5808,"BodyBranches":26508,"Meadow":7196,"BroadLeaves":5500,"RootedStems":1100}
    var batches: Array[Node] = holder.find_children("*","MultiMeshInstance3D",true,false)
    if batches.size()!=12: errors.append("expected exactly twelve batches")
    for item: Node in batches:
        var n: MultiMeshInstance3D = item as MultiMeshInstance3D
        var label: String = str(n.name)
        var m: MultiMesh = n.multimesh
        if not expected.has(label) or m==null or m.mesh==null or n.material_override==null:
            errors.append("invalid batch "+label);continue
        if m.instance_count!=int(expected[label]) or m.visible_instance_count!=-1 or not n.is_visible_in_tree(): errors.append("count/visibility "+label)
        var data: PackedFloat32Array = payload(n)
        var stride: int = 12+(4 if m.use_colors else 0)+(4 if m.use_custom_data else 0)
        if data.size()!=m.instance_count*stride: errors.append("upload size "+label);continue
        var rel: Transform3D = scene.global_transform.affine_inverse()*n.global_transform
        for i in m.instance_count:
            var pose: Transform3D = pose_at(data,i,stride)
            var bounds: AABB = rel*pose*m.mesh.get_aabb()
            if not pose.is_finite() or pose.basis.determinant()<=0.0 or bounds.position.x < -12.40001 or bounds.end.x > 2.00001 or bounds.position.z < -9.00001 or bounds.end.z > 9.00001 or bounds.position.y < 0.02499 or bounds.end.y > 3.50001 or blocked(bounds): errors.append("whole geometry bounds "+label);break
    for label: String in ["BodyBranches","Meadow","BroadLeaves","RootedStems"]:
        var a: MultiMeshInstance3D = original.get_node_or_null(label) as MultiMeshInstance3D
        var b: MultiMeshInstance3D = holder.get_node_or_null(label) as MultiMeshInstance3D
        if a==null or b==null: errors.append("missing protected "+label);continue
        if a.multimesh!=b.multimesh or a.material_override!=b.material_override or a.global_transform!=b.global_transform: errors.append("protected identity/pose "+label)
    var source_tex: Texture2D = load(MAPS[0]) as Texture2D
    var image: Image = source_tex.get_image() if source_tex!=null else null
    if image!=null and image.is_compressed() and image.decompress()!=OK: image=null
    if image==null: errors.append("source image unavailable")
    var map_fields: Array[String] = ["albedo_texture","normal_texture","roughness_texture"]
    for group in 4:
        var old: MultiMeshInstance3D = original.get_node_or_null("BodyLeaves_%d"%group) as MultiMeshInstance3D
        var retained: MultiMeshInstance3D = holder.get_node_or_null("RetainedLeaves_%d"%group) as MultiMeshInstance3D
        var green: MultiMeshInstance3D = holder.get_node_or_null("GreenLeaves_%d"%group) as MultiMeshInstance3D
        if old==null or retained==null or green==null or old.multimesh==null or retained.multimesh==null or green.multimesh==null or green.multimesh.mesh==null: errors.append("missing group %d"%group);continue
        if retained.multimesh.mesh!=old.multimesh.mesh or retained.material_override!=old.material_override: errors.append("retained geometry/material %d"%group)
        var old_data: PackedFloat32Array = payload(old)
        var old_stride: int = 12+(4 if old.multimesh.use_colors else 0)+(4 if old.multimesh.use_custom_data else 0)
        var partition: Array = [[],[]]
        if old_data.size()!=old.multimesh.instance_count*old_stride: errors.append("source upload %d"%group);continue
        var original_rel: Transform3D = scene.global_transform.affine_inverse()*old.global_transform
        for i in old.multimesh.instance_count:
            var pose: Transform3D = original_rel*pose_at(old_data,i,old_stride)
            var side: int = 1 if colony(pose.origin,layout.colonies) in [0,3,5] else 0
            partition[side].append(pose)
        for side in 2:
            var node: MultiMeshInstance3D = green if side==1 else retained
            var actual: PackedFloat32Array = payload(node)
            var stride: int = 12+(4 if node.multimesh.use_colors else 0)+(4 if node.multimesh.use_custom_data else 0)
            var wanted: Array = partition[side]
            if node.multimesh.instance_count!=wanted.size() or actual.size()!=wanted.size()*stride: errors.append("partition size %d/%d"%[group,side]);continue
            var rel: Transform3D = scene.global_transform.affine_inverse()*node.global_transform
            for i in wanted.size():
                if rel*pose_at(actual,i,stride)!=wanted[i]: errors.append("partition pose %d/%d"%[group,side]);break
        var mat: BaseMaterial3D = green.material_override as BaseMaterial3D
        var original_mat: BaseMaterial3D = old.material_override as BaseMaterial3D
        if mat==null or original_mat==null: errors.append("missing leaf material");continue
        for index in 3:
            var texture: Texture2D = mat.get(map_fields[index]) as Texture2D
            if texture==null or texture.resource_path!=MAPS[index]: errors.append("map binding %d/%d"%[group,index])
        var before: Dictionary = material_content(original_mat)
        var after: Dictionary = material_content(mat)
        for key: String in map_fields: before.erase(key);after.erase(key)
        if before!=after: errors.append("undeclared material change %d"%group)
        if green.multimesh.mesh.get_surface_count()!=1: errors.append("leaf surface count %d"%group);continue
        var arrays: Array = green.multimesh.mesh.surface_get_arrays(0)
        var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
        var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
        if uv.is_empty() or uv.size()!=vertices.size(): errors.append("leaf UV count %d"%group);continue
        var profile: Dictionary = profiles.profiles[group]
        for point: Vector2 in uv:
            var x: int = clampi(int(point.x*1024),0,1023)
            var y: int = clampi(int(point.y*1024),0,1023)
            if x<int(profile.bbox_pixels[0]) or x>int(profile.bbox_pixels[2]) or y<int(profile.bbox_pixels[1]) or y>int(profile.bbox_pixels[3]) or image==null or image.get_pixel(x,y).a<200.0/255.0: errors.append("source UV/alpha %d"%group);break
    if not holder.find_children("*","CollisionObject3D",true,false).is_empty() or not holder.find_children("*","Light3D",true,false).is_empty() or not holder.find_children("*","Camera3D",true,false).is_empty(): errors.append("unexpected collision/light/camera")
    return errors
func run() -> void:
    var packed: PackedScene = load(SCENE) as PackedScene
    var scene: Node3D = packed.instantiate() as Node3D
    # Static resource/pose contract. Default live wind is covered independently.
    scene.set("garden_wind_enabled",false)
    root.add_child(scene)
    await process_frame
    var holder: Node3D = scene.get_node_or_null(MIXED) as Node3D
    var default_ok: bool = holder!=null and holder.is_visible_in_tree() and scene.get("garden_variant")=="Mixed"
    check(default_ok,"default residential scene applies visible Mixed garden")
    if not default_ok: scene.free();finish();return
    check(holder.get_meta("mixed_leaf_profiles_complete",false)==true,"canonical completion marker")
    var pv: Variant = JSON.parse_string(FileAccess.get_file_as_string(PROFILES))
    var lv: Variant = JSON.parse_string(FileAccess.get_file_as_string(LAYOUT))
    var sources_ok: bool = pv is Dictionary and lv is Dictionary and pv.get("profiles") is Array and pv.profiles.size()==4 and lv.get("colonies") is Array and lv.colonies.size()==6
    check(sources_ok,"four source profiles and six colony layout available")
    if not sources_ok: scene.free();finish();return
    check(FileAccess.get_sha256(PROFILES)=="fde08a7207b57777973e061c1bb30d6e2f385ccbc08822c383cf8acd8949ac80" and FileAccess.get_sha256(LAYOUT)=="839654c6edae0d9cc3f834aa79005b01b3f950665c64e6b78a7ce3e1ed6838f6","exact reviewed profile and layout bytes")
    var builder: GDScript = load("res://codigo/mundo/residencial/residential_garden_structure.gd") as GDScript
    var geometry_ok: bool = builder!=null
    if geometry_ok:
        for i in 4:
            var n: MultiMeshInstance3D = holder.get_node_or_null("GreenLeaves_%d"%i) as MultiMeshInstance3D
            if n==null or n.multimesh==null or n.multimesh.mesh==null: geometry_ok=false;continue
            var reference: Mesh = builder._leaf_mesh(pv.profiles[i],n.material_override)
            if reference==null or reference.get_surface_count()!=1 or n.multimesh.mesh.get_surface_count()!=1 or var_to_bytes(reference.surface_get_arrays(0))!=var_to_bytes(n.multimesh.mesh.surface_get_arrays(0)): geometry_ok=false
    check(geometry_ok,"green geometry exactly matches four reviewed profile constructions")
    var errors: Array[String] = inspect(scene,holder,pv,lv)
    for detail: String in errors: print("MIXED DETAIL ",detail)
    check(errors.is_empty(),"exact batches poses source maps UV material and whole bounds")
    var sprays: Node3D = scene.get_node_or_null(SPRAYS) as Node3D
    check(sprays!=null and not sprays.visible,"original Sprays retained locally hidden")
    var prior: Node3D = scene.get_node_or_null("ResidentialLandscape/ResidentialLayeredPlanting") as Node3D
    check(prior!=null and not prior.visible and prior.get_node("LayeredCanopyBuilderTemporary").get_child_count()==20,"twenty original canopies retained hidden")
    var grass_count: int = 0
    var grass_ok: bool = true
    for i in 6:
        var grass: MultiMeshInstance3D = scene.get_node_or_null("ResidentialLandscape/GrassBlades%d"%i) as MultiMeshInstance3D
        if grass==null or grass.multimesh==null: grass_ok=false;continue
        grass_count+=grass.multimesh.instance_count
        if grass.visible: grass_ok=false
    check(grass_ok and grass_count==90000,"six original grass batches retained hidden")
    var before: Array = snapshot(scene,true)
    var script: GDScript = load(HELPER) as GDScript
    check(script!=null,"canonical helper available")
    if script==null: scene.free();finish();return
    check(script.apply(scene) and script.apply(scene) and snapshot(scene,true)==before,"repeat apply preserves exact identities and payload")
    var helper: RefCounted = script.new()
    var invalid: Dictionary = helper.prepare(null)
    check(not bool(invalid.get("ok",true)) and not invalid.get("errors",[]).is_empty() and snapshot(scene,true)==before,"invalid preparation explicit nonmutating")
    check(ProjectSettings.get_setting("application/run/main_scene")=="res://cenas/principal/expedition_campaign.tscn" and scene.is_processing_unhandled_input() and scene.get_node("ResidentialInspectionCamera").projection==Camera3D.PROJECTION_ORTHOGONAL and scene.get_node_or_null("ResidentialSite")!=null and scene.get_node_or_null("DetailedResidence")!=null and scene.get_node_or_null("ResidentialLandscape/Streetlamp")!=null and not scene.find_children("*","WorldEnvironment",true,false).is_empty(),"campaign input camera house site lamp environment retained")
    var content: Array = snapshot(holder,false)
    scene.free()
    var rebuilt: Node3D = packed.instantiate() as Node3D
    rebuilt.set("garden_wind_enabled",false)
    root.add_child(rebuilt)
    await process_frame
    var again: Node3D = rebuilt.get_node_or_null(MIXED) as Node3D
    check(again!=null and snapshot(again,false)==content,"independent rebuild exact content")
    rebuilt.free()
    for variant: String in ["Original","Layered","Sprays"]:
        var other: Node3D = packed.instantiate() as Node3D
        other.set("garden_variant",variant)
        root.add_child(other)
        await process_frame
        var old_mixed: Node3D = other.get_node_or_null(MIXED) as Node3D
        var old_sprays: Node3D = other.get_node_or_null(SPRAYS) as Node3D
        var layered: Node3D = other.get_node_or_null("ResidentialLandscape/ResidentialLayeredPlanting") as Node3D
        var ok: bool = old_mixed==null
        if variant=="Original": ok=ok and old_sprays==null and layered==null and other.get_node("ResidentialLandscape/ResidentialGardenStructure").visible and other.get_node("ResidentialLandscape/ResidentialMediumBotany").visible
        elif variant=="Layered": ok=ok and old_sprays==null and layered!=null and layered.visible
        else: ok=ok and old_sprays!=null and old_sprays.visible and layered!=null and not layered.visible
        check(ok,variant+" inspector variant retained selectable")
        other.free()
    finish()
