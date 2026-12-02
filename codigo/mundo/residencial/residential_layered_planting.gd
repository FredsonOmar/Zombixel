extends RefCounted
# Private candidate: stage as res://ferramentas/reconstruction_candidate.gd and layout likewise.
const DETAIL = preload("res://codigo/mundo/residencial/residential_landscape_detail.gd")
const BUILDER = preload("res://codigo/mundo/residencial/residential_garden_structure.gd")
const LAYOUT = "res://dados/mundo/layered_planting.json"
const ROOT = "ResidentialLayeredPlanting"
const CANOPY_ROOT = "LayeredCanopyBuilderTemporary"
var owned_root: Node3D
var controlled_nodes: Array[Node] = []
var _flags: Array[bool] = []
var _old: Array = []
var _new: Array = []
var _land: Node3D
var _mode := ""
var inventory := {}

func _result(errors: Array) -> Dictionary:
    return {"ok":errors.is_empty(), "errors":errors, "owned_root":owned_root, "controlled_nodes":controlled_nodes, "inventory":inventory}

func _controlled(n: String) -> bool:
    return n.begins_with("GrassBlades") or n.begins_with("HedgeLeaves") or n.begins_with("ShrubLeaves") or n.begins_with("GardenFlower") or n in ["WoodyBranches","ResidentialGardenStructure","ResidentialMediumBotany","GroundcoverLeaves","LeafLitter","WeedStems","DriedSeedheads","WildflowerPetals"]

func _inside(box: AABB) -> bool:
    return box.position.x >= -12.40001 and box.end.x <= 2.00001 and box.position.z >= -9.00001 and box.end.z <= 9.00001 and box.position.y >= 0.02499 and box.end.y <= 3.50001

func _grass_mesh() -> ArrayMesh:
    # Five individually bent ribbons per tuft, each rooted close to origin.
    # The foliage shader does not use UV or tangent-space normal maps.
    var s := SurfaceTool.new()
    s.begin(Mesh.PRIMITIVE_TRIANGLES)
    for blade in 5:
        var a := float(blade)*2.39996
        var d := Vector3(cos(a),0,sin(a))
        var side := Vector3(-d.z,0,d.x)
        var base := d * (0.012*float(blade))
        var h := 0.70 + 0.065*float(blade%4)
        var bend := 0.13+0.025*float(blade%3)
        var p0 := base-side*0.018
        var p1 := base+side*0.018
        var mid := base+d*bend*0.33+Vector3.UP*h*0.55
        var tip := base+d*bend+Vector3.UP*h
        DETAIL._triangle(s,p0,mid-side*0.011,p1,Color(0.86,0.91,0.72))
        DETAIL._triangle(s,p1,mid-side*0.011,mid+side*0.011,Color(0.91,0.95,0.76))
        DETAIL._triangle(s,mid-side*0.011,tip,mid+side*0.011,Color(1.0,1.0,0.85))
    s.generate_normals()
    return s.commit()

func _batch(name_: String, mesh: Mesh, material: Material, poses: Array[Transform3D], colors: Array[Color]) -> void:
    var n: MultiMeshInstance3D = DETAIL._batch(owned_root,name_,mesh,material,poses,colors)
    n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
    _new.append({"node":n,"mesh":mesh,"material":material,"mm":n.multimesh,"buffer":_payload(n).duplicate(),"arrays":mesh.surface_get_arrays(0).duplicate(true)})

func prepare(scene: Node3D) -> Dictionary:
    if scene == null or not is_instance_valid(scene) or not scene.is_inside_tree() or owned_root != null:
        return _result(["Live scene and unprepared helper required"])
    _land = scene.get_node_or_null("ResidentialLandscape") as Node3D
    if _land == null or _land.get_node_or_null(ROOT) != null:
        return _result(["Missing landscape or conflicting root"])
    var rel: Transform3D = scene.global_transform.affine_inverse() * _land.global_transform
    if absf(rel.basis.determinant()) < 0.00001:
        return _result(["Singular landscape transform"])
    var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(LAYOUT)) if FileAccess.file_exists(LAYOUT) else null
    if not data is Dictionary or not data.get("plants") is Array or data.plants.is_empty():
        return _result(["Missing or invalid staged layout"])
    for child: Node in _land.get_children():
        if child is Node3D and _controlled(str(child.name)):
            controlled_nodes.append(child)
            _flags.append(child.visible)
            var nodes: Array[Node] = [child]
            nodes.append_array(child.find_children("*","MultiMeshInstance3D",true,false))
            for node: Node in nodes:
                if node is MultiMeshInstance3D and node.multimesh != null:
                    _old.append({"node":node,"mm":node.multimesh,"mesh":node.multimesh.mesh,"buffer":_payload(node).duplicate()})
    if controlled_nodes.is_empty():
        return _result(["No controlled vegetation found"])
    owned_root = Node3D.new()
    owned_root.name = ROOT
    owned_root.transform = rel.affine_inverse()
    var rng := RandomNumberGenerator.new()
    rng.seed = int(data.seed)
    var mat: Material = DETAIL._foliage_material()
    var grass: Mesh = _grass_mesh()
    var leaf: Mesh = DETAIL._leaf_mesh(1)
    var stem := CylinderMesh.new()
    stem.top_radius = 0.6
    stem.bottom_radius = 1.0
    stem.height = 1.0
    stem.radial_segments = 6
    var bark := StandardMaterial3D.new()
    bark.albedo_color = Color(0.24,0.22,0.15)
    bark.roughness = 0.95
    var gp: Array[Transform3D] = []
    var gc: Array[Color] = []
    var lp: Array[Transform3D] = []
    var lc: Array[Color] = []
    var sp: Array[Transform3D] = []
    var sc: Array[Color] = []
    # Whole meadow: varying width/height across a shared but irregular field,
    # with shorter, still planted organic clearings rather than exposed rings.
    for i in int(data.meadow_samples):
        var x := rng.randf_range(-12.08,1.68)
        var z := rng.randf_range(-8.68,8.67)
        var relief := 0.5+0.5*sin(x*0.71+sin(z*0.37)*1.4)*cos(z*0.39+x*0.18)
        var h := rng.randf_range(0.21,0.51)*(0.74+0.50*relief)
        var b := Basis(Vector3.UP,rng.randf_range(0,TAU)).scaled(Vector3(rng.randf_range(0.8,1.5),h,rng.randf_range(0.8,1.5)))
        var pose := Transform3D(b,Vector3(x,float(data.ground_y),z))
        if _inside(pose * grass.get_aabb()):
            gp.append(pose)
            gc.append(Color(0.31,0.38,0.19).lerp(Color(0.47,0.44,0.24),rng.randf_range(0.0,0.7))*rng.randf_range(0.85,1.12))
    # Upright mixed forbs: branched leaves emerge from a rooted stem.
    for i in int(data.forb_samples):
        var x := rng.randf_range(-11.9,1.45)
        var z := rng.randf_range(-8.48,8.45)
        var base := Vector3(x,float(data.ground_y),z)
        var height := rng.randf_range(0.28,0.68)
        var top := base+Vector3.UP*height
        var st := BUILDER._segment(base,top,0.006)
        if not _inside(st * stem.get_aabb()): continue
        var temp: Array[Transform3D] = []
        for j in 5:
            var angle := float(j)*2.39996+rng.randf_range(-0.3,0.3)
            var axis := (Vector3(cos(angle),0.22,sin(angle))).normalized()
            var side := Vector3.UP.cross(axis).normalized()
            var normal := axis.cross(side).normalized()
            var size := rng.randf_range(0.12,0.22)
            temp.append(Transform3D(Basis(side*size,normal*size,axis*size),base+Vector3.UP*(height*(0.22+0.14*j))))
        var valid := true
        for p: Transform3D in temp:
            if not _inside(p * leaf.get_aabb()): valid = false
        if not valid: continue
        sp.append(st); sc.append(Color.WHITE)
        for p: Transform3D in temp:
            lp.append(p); lc.append(Color(0.25,0.37,0.16)*rng.randf_range(0.85,1.18))
    if gp.is_empty() or lp.is_empty() or sp.is_empty():
        owned_root.free(); owned_root = null
        return _result(["Empty generated batch"])
    _batch("Meadow",grass,mat,gp,gc)
    _batch("BroadLeaves",leaf,mat,lp,lc)
    _batch("RootedStems",stem,bark,sp,sc)
    inventory = {"meadow_tufts":gp.size(),"blades_per_tuft":5,"leaf_instances":lp.size(),"stem_segments":sp.size(),"shrub_sites":0,"forb_samples":int(data.forb_samples),"ground_y":float(data.ground_y)}
    # Build hidden, detach and adopt; never call production apply.
    var built: Dictionary = BUILDER._build(scene, LAYOUT, CANOPY_ROOT)
    if not built.ok:
        owned_root.free(); owned_root = null
        return _result(built.errors)
    var canopy: Node3D = built.root
    _land.remove_child(canopy)
    canopy.visible = true
    # Both builder poses and owned_root include inverse(rel); cancel one.
    for plant: Node3D in canopy.get_children():
        plant.transform = rel * plant.transform
    owned_root.add_child(canopy)
    var leaf_total := 0
    var branch_total := 0
    for record: Dictionary in built.records:
        leaf_total += int(record.leaf_count)
        branch_total += int(record.branch_count)
        var plant: Node3D = record.node
        for node: Node in record.batches:
            var batch := node as MultiMeshInstance3D
            var mesh: Mesh = batch.multimesh.mesh
            # Reject the entire candidate rather than disconnecting branches.
            for i in batch.multimesh.instance_count:
                var scene_pose: Transform3D = plant.transform * batch.transform * _instance_pose(batch,i)
                if not _inside(scene_pose * mesh.get_aabb()):
                    var error: String = "Canopy plant outside bounds: " + str(plant.name)
                    owned_root.free(); owned_root = null
                    return _result([error])
            _new.append({"node":batch,"mesh":mesh,"material":batch.material_override,"mm":batch.multimesh,"buffer":_payload(batch).duplicate(),"arrays":mesh.surface_get_arrays(0).duplicate(true)})
    inventory["canopy_plants"] = built.records.size()
    inventory["canopy_leaves"] = leaf_total
    inventory["canopy_branch_segments"] = branch_total
    inventory["canopy_batches"] = built.records.size() * 5
    _mode = "a"
    return _result([])

func select(requested: String) -> Dictionary:
    if requested not in ["a","b","arestored"] or not is_instance_valid(owned_root) or not is_instance_valid(_land):
        return _result(["Invalid state"])
    if owned_root.get_parent() != (_land if _mode == "b" else null):
        return _result(["Unexpected candidate attachment"])
    if requested == "b" and _mode != "b":
        _land.add_child(owned_root)
    elif requested != "b" and _mode == "b":
        _land.remove_child(owned_root)
    for i in controlled_nodes.size():
        controlled_nodes[i].visible = false if requested == "b" else _flags[i]
    _mode = requested
    return _result([])

func audit(requested: String) -> Dictionary:
    var errors: Array = []
    if requested != _mode or not is_instance_valid(owned_root) or not is_instance_valid(_land):
        return _result(["Invalid audit state"])
    if owned_root.get_parent() != (_land if requested == "b" else null): errors.append("Incorrect candidate attachment")
    for i in controlled_nodes.size():
        if not is_instance_valid(controlled_nodes[i]) or controlled_nodes[i].visible != (false if requested == "b" else _flags[i]): errors.append("Original visibility changed")
    for rec: Dictionary in _old:
        if not is_instance_valid(rec.node) or rec.node.multimesh != rec.mm or rec.mm.mesh != rec.mesh or _payload(rec.node) != rec.buffer:
            errors.append("Original MultiMesh data changed")
    for rec: Dictionary in _new:
        if not is_instance_valid(rec.node) or not owned_root.is_ancestor_of(rec.node) or rec.node.multimesh != rec.mm or rec.mm.mesh != rec.mesh or rec.node.material_override != rec.material or rec.mesh.surface_get_arrays(0) != rec.arrays or _payload(rec.node) != rec.buffer:
            errors.append("Candidate batch changed")
    return _result(errors)

func cleanup() -> Dictionary:
    if not is_instance_valid(owned_root): return _result(["Not prepared"])
    var result := select("arestored")
    if not result.ok: return result
    owned_root.free()
    owned_root = null
    controlled_nodes.clear()
    _old.clear(); _new.clear(); _flags.clear()
    _mode = ""
    return _result([])

# CPU metadata is the authored upload in headless, not GPU readback.
func _payload(node: MultiMeshInstance3D) -> PackedFloat32Array:
    return node.get_meta("headless_instance_upload",PackedFloat32Array()) if DisplayServer.get_name()=="headless" else RenderingServer.multimesh_get_buffer(node.multimesh.get_rid())

func _instance_pose(node: MultiMeshInstance3D, index: int) -> Transform3D:
    if DisplayServer.get_name() != "headless": return node.multimesh.get_instance_transform(index)
    var data: PackedFloat32Array = _payload(node)
    var stride: int = 12 + (4 if node.multimesh.use_colors else 0) + (4 if node.multimesh.use_custom_data else 0)
    var j: int = index * stride
    return Transform3D(Basis(Vector3(data[j],data[j+4],data[j+8]),Vector3(data[j+1],data[j+5],data[j+9]),Vector3(data[j+2],data[j+6],data[j+10])),Vector3(data[j+3],data[j+7],data[j+11]))

static func apply(scene: Node3D) -> bool:
    if scene == null or not is_instance_valid(scene) or not scene.is_inside_tree():
        push_error("Layered planting requires a live scene")
        return false
    var existing: Array[Node] = scene.find_children(ROOT,"",true,false)
    if not existing.is_empty():
        if existing.size()==1 and existing[0].get_parent()==scene.get_node_or_null("ResidentialLandscape") and existing[0].get_meta("layered_planting_complete",false)==true:
            return true
        push_error("Layered planting root conflict")
        return false
    var helper: RefCounted = load("res://codigo/mundo/residencial/residential_layered_planting.gd").new()
    var prepared: Dictionary = helper.prepare(scene)
    if not bool(prepared.get("ok",false)):
        push_error("Layered planting preparation failed: "+str(prepared.get("errors",[])))
        return false
    var selected: Dictionary = helper.select("b")
    if not bool(selected.get("ok",false)):
        push_error("Layered planting selection failed: "+str(selected.get("errors",[])))
        helper.cleanup()
        return false
    helper.owned_root.set_meta("layered_planting_complete",true)
    return true
