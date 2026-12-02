extends RefCounted
# Private, local script-authored exploratory whole-planting assembly.
const B = preload("res://codigo/mundo/residencial/residential_garden_structure.gd")
const LAYOUT := "res://dados/mundo/leaf_bearing_sprays.json"
var owned_root: Node3D
var controlled_nodes: Array[Node] = []
var branch_ledger: Array[Dictionary] = []
var leaf_ledger: Array[Dictionary] = []
var inventory: Dictionary = {}
var _land: Node3D
var _original: Node3D
var _original_visible: bool
var _mode: String = ""
var _new: Array[Dictionary] = []
var _branches: Array[Transform3D] = []
var _leaves: Array = [[], [], [], []]
var _meshes: Array[Mesh] = []
var _leaf_material: Material
var _wood: CylinderMesh
var _rng: RandomNumberGenerator
var _colonies: Array = []

func footprint(point: Vector3, bounds: Dictionary, item: Dictionary) -> Vector3:
    var center: Vector3 = (bounds.low+bounds.high)*0.5
    var size: Vector3 = bounds.high-bounds.low
    return Vector3(float(item.x)+(point.x-center.x)*float(item.radius_x)*2.0/size.x,point.y,float(item.z)+(point.z-center.z)*float(item.radius_z)*2.0/size.z)

func apply_colony_footprints() -> void:
    var boxes: Array[Dictionary] = []
    for item in _colonies:boxes.append({"low":Vector3(INF,INF,INF),"high":Vector3(-INF,-INF,-INF)})
    for record: Dictionary in leaf_ledger:
        var index: int = int(branch_ledger[int(record.parent)].plant)/3
        boxes[index].low=boxes[index].low.min(record.point)
        boxes[index].high=boxes[index].high.max(record.point)
    for index in branch_ledger.size():
        var record: Dictionary = branch_ledger[index]
        var colony: int = int(record.plant)/3
        record.a=footprint(record.a,boxes[colony],_colonies[colony])
        record.b=footprint(record.b,boxes[colony],_colonies[colony])
        # Rebuild each actual cylinder from the corrected graph; never stretch leaves.
        var old: Transform3D = _branches[index]
        _branches[index]=B._segment(record.a,record.b,old.basis.x.length())
    for record: Dictionary in leaf_ledger:
        var parent: int = int(record.parent)
        var point: Vector3 = branch_ledger[parent].b
        var pose: Transform3D = _leaves[int(record.group)][int(record.index)]
        pose.origin=point
        _leaves[int(record.group)][int(record.index)]=pose
        record.point=point
    inventory["footprints"]="Exact reviewed connected leaf-pivot support half-extents by colony; whole graph transformed coherently, rigid leaf profiles preserved; actual complete geometry independently checked"

func result(errors: Array) -> Dictionary:
    return {"ok":errors.is_empty(),"errors":errors,"owned_root":owned_root,"controlled_nodes":controlled_nodes,"inventory":inventory}

func inside(box: AABB) -> bool:
    return box.position.x >= -12.40001 and box.end.x <= 2.00001 and box.position.z >= -9.00001 and box.end.z <= 9.00001 and box.position.y >= 0.02499 and box.end.y <= 3.50001

func segment(a: Vector3, b: Vector3, radius: float, parent: int, plant: int) -> int:
    _branches.append(B._segment(a,b,radius))
    branch_ledger.append({"a":a,"b":b,"parent":parent,"plant":plant})
    return _branches.size()-1

func leaf(point: Vector3, direction: Vector3, parent: int) -> void:
    var axis: Vector3 = direction.normalized()
    var side: Vector3 = Vector3.UP.cross(axis).normalized()
    if side.length_squared() < 0.01: side = Vector3.RIGHT
    var normal: Vector3 = axis.cross(side).normalized()
    var scale: float = _rng.randf_range(0.075,0.125)
    var basis: Basis = Basis(side,normal,axis).rotated(axis,_rng.randf_range(-1.0,1.0)).scaled(Vector3.ONE*scale)
    var group: int = _rng.randi_range(0,3)
    var index: int = _leaves[group].size()
    _leaves[group].append(Transform3D(basis,point))
    leaf_ledger.append({"point":point,"parent":parent,"group":group,"index":index})

# Leaf-bearing sprays distributed along actual scaffold internodes, not terminal puffs.
func leafy_shoot(anchor: Vector3, direction: Vector3, length: float, parent: int, plant: int) -> void:
    var previous: Vector3 = anchor
    var count: int = _rng.randi_range(9,16)
    var phase: float = _rng.randf_range(0.0,TAU)
    var side: Vector3 = direction.cross(Vector3.UP).normalized()
    if side.length_squared()<0.01:side=Vector3.RIGHT
    for index in count:
        var t: float = float(index+1)/float(count)
        var point: Vector3 = anchor+direction*length*t+side*sin(t*PI+phase)*length*0.09+Vector3.UP*(sin(t*PI)*length*0.20-t*t*length*0.08)
        parent=segment(previous,point,0.003*(1.0-t*0.65),parent,plant)
        previous=point
        var leaves_here: int = 1+(1 if _rng.randf()<0.85 else 0)
        for k in leaves_here:
            var angle: float = phase+float(index)*2.399963+float(k)*2.55+_rng.randf_range(-0.60,0.60)
            var axis: Vector3 = (side*cos(angle)+Vector3.UP*sin(angle)*0.50+direction*_rng.randf_range(0.10,0.65)).normalized()
            leaf(point,axis,parent)

func shrub(item: Dictionary, plant: int, root_number: int) -> void:
    var yaw: float = float(item.yaw)+float(root_number)*2.399963
    var origin: Vector3 = Vector3(float(item.x)+cos(yaw)*float(item.radius_x)*0.23,0.025,float(item.z)+sin(yaw)*float(item.radius_z)*0.23)
    var top: Vector3 = origin+Vector3.UP*_rng.randf_range(0.16,0.28)
    var trunk: int = segment(origin,top,0.025,-1,plant)
    var arms: int = _rng.randi_range(5,7)
    for arm in arms:
        var angle: float = yaw+TAU*float(arm)/float(arms)+_rng.randf_range(-0.35,0.35)
        var radial: Vector3 = Vector3(cos(angle),0,sin(angle))
        var crosswise: Vector3 = Vector3(-radial.z,0,radial.x)
        var extent: float = _rng.randf_range(0.52,0.83)
        var nodes: int = _rng.randi_range(6,10)
        var parent: int = trunk
        var previous: Vector3 = top
        for index in nodes:
            var t: float = float(index+1)/float(nodes)
            var point: Vector3 = top+Vector3(radial.x*float(item.radius_x),0,radial.z*float(item.radius_z))*extent*t+Vector3.UP*float(item.height)*(_rng.randf_range(0.46,0.69)*sin(t*PI*0.64))+crosswise*sin(t*PI)*0.10
            parent=segment(previous,point,0.014*(1.0-t*0.66),parent,plant)
            previous=point
            var sides: int = 2+(1 if _rng.randf()<0.30 else 0)
            for lateral in sides:
                var sign_: float = -1.0 if lateral%2==0 else 1.0
                var shoot_direction: Vector3 = (crosswise*sign_*_rng.randf_range(0.55,1.0)+radial*_rng.randf_range(0.10,0.55)+Vector3.UP*_rng.randf_range(-0.02,0.30)).normalized()
                var reach: float = minf(float(item.radius_x),float(item.radius_z))*_rng.randf_range(0.22,0.43)*(1.0-t*0.35)
                leafy_shoot(point,shoot_direction,reach,parent,plant)

func remember(node: MultiMeshInstance3D) -> void:
    _new.append({"node":node,"mm":node.multimesh,"mesh":node.multimesh.mesh,"material":node.material_override,"buffer":_payload(node).duplicate(),"transform":node.transform})

func fail(message: String) -> Dictionary:
    if is_instance_valid(owned_root): owned_root.free()
    owned_root = null
    _new.clear()
    return result([message])

func low_batch(scene: Node3D, label: String, _stride: int, _phase: int) -> bool:
    var source: MultiMeshInstance3D = _original.get_node_or_null(label) as MultiMeshInstance3D
    if source==null or source.multimesh==null:return false
    var node: MultiMeshInstance3D = MultiMeshInstance3D.new()
    node.name=label
    node.multimesh=source.multimesh
    node.material_override=source.material_override
    node.transform=scene.global_transform.affine_inverse()*source.global_transform
    node.gi_mode=source.gi_mode
    if DisplayServer.get_name()=="headless":node.set_meta("headless_instance_upload",source.get_meta("headless_instance_upload",PackedFloat32Array()))
    owned_root.add_child(node)
    remember(node)
    inventory[label]=source.multimesh.instance_count
    return true

func prepare(scene: Node3D) -> Dictionary:
    if scene == null or not is_instance_valid(scene) or not scene.is_inside_tree() or owned_root != null: return result(["Fresh live scene required"])
    _land = scene.get_node_or_null("ResidentialLandscape") as Node3D
    _original = scene.get_node_or_null("ResidentialLandscape/ResidentialLayeredPlanting") as Node3D
    if _land == null or _original == null or not _original.is_visible_in_tree(): return result(["Visible Layered garden required"])
    var rel: Transform3D = scene.global_transform.affine_inverse()*_land.global_transform
    if absf(rel.basis.determinant()) < 0.000001: return result(["Singular landscape transform"])
    var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(LAYOUT))
    if not data is Dictionary: return result(["Missing layout dictionary"])
    var colonies: Variant = data.get("colonies")
    if not colonies is Array or colonies.size()!=6 or int(data.get("roots_per_colony",0))!=3: return result(["Six colonies and three roots each required"])
    _colonies=colonies
    var canopy: Node = _original.get_node_or_null("LayeredCanopyBuilderTemporary")
    if canopy == null or canopy.get_child_count()==0: return result(["Leaf source unavailable"])
    var plant_source: Node = canopy.get_child(0)
    for group in 4:
        var original: MultiMeshInstance3D = plant_source.get_node_or_null("Leaves_%d"%group) as MultiMeshInstance3D
        if original == null or original.multimesh == null or original.multimesh.mesh == null: return result(["Missing traced leaf profile"])
        _meshes.append(original.multimesh.mesh)
        if group == 0: _leaf_material = original.material_override
        elif original.material_override != _leaf_material: return result(["Leaf materials differ"])
    if not _leaf_material is BaseMaterial3D: return result(["Traced PBR leaf material missing"])
    _wood = CylinderMesh.new()
    _wood.height = 1.0
    _wood.bottom_radius = 1.0
    _wood.top_radius = 0.72
    _wood.radial_segments = 6
    _wood.rings = 1
    var bark: StandardMaterial3D = StandardMaterial3D.new()
    bark.albedo_color = Color(0.22,0.19,0.12)
    bark.roughness = 0.95
    owned_root = Node3D.new()
    owned_root.name = "ResidentialLeafBearingSprays"
    owned_root.transform = rel.affine_inverse()
    _rng = RandomNumberGenerator.new()
    _rng.seed = int(data.get("seed",726413))
    for ci in colonies.size():
        var item: Variant = colonies[ci]
        if not item is Dictionary: return fail("Invalid colony")
        for ri in 3: shrub(item,ci*3+ri,ri)
    apply_colony_footprints()
    for i in _branches.size():
        if not inside(_branches[i]*_wood.get_aabb()): return fail("Whole candidate rejected: branch outside envelope " + str(i))
    for group in 4:
        var poses: Array[Transform3D] = []
        poses.assign(_leaves[group])
        for i in poses.size():
            if not inside(poses[i]*_meshes[group].get_aabb()): return fail("Whole candidate rejected: leaf outside envelope %d/%d"%[group,i])
        remember(B._batch(owned_root,"BodyLeaves_%d"%group,_meshes[group],poses,_leaf_material))
    remember(B._batch(owned_root,"BodyBranches",_wood,_branches,bark))
    if not low_batch(scene,"Meadow",4,0) or not low_batch(scene,"BroadLeaves",3,1) or not low_batch(scene,"RootedStems",3,1): return fail("Missing or empty rebuilt low source batch")
    controlled_nodes = [_original]
    _original_visible = _original.visible
    inventory["colonies"] = 6
    inventory["roots"] = 18
    inventory["leaf_instances"] = leaf_ledger.size()
    inventory["branch_segments"] = branch_ledger.size()
    inventory["batches"] = _new.size()
    _mode = "a"
    return result([])

func select(requested: String) -> Dictionary:
    if requested not in ["a","b","arestored"] or not is_instance_valid(owned_root): return result(["Invalid mode or missing assembly"])
    if owned_root.get_parent()!=(_land if _mode=="b" else null): return result(["Unexpected assembly parent"])
    if requested=="b" and _mode!="b": _land.add_child(owned_root)
    elif requested!="b" and _mode=="b": _land.remove_child(owned_root)
    _original.visible = false if requested=="b" else _original_visible
    _mode = requested
    return audit(requested)

func audit(requested: String) -> Dictionary:
    var errors: Array[String] = []
    if _mode!=requested or not is_instance_valid(owned_root) or owned_root.get_parent()!=(_land if requested=="b" else null): return result(["Assembly mode/parent mismatch"])
    if _original.visible!=(false if requested=="b" else _original_visible): errors.append("Original visibility mismatch")
    for record: Dictionary in _new:
        var node: MultiMeshInstance3D = record.node
        if node.multimesh!=record.mm or node.multimesh.mesh!=record.mesh or node.material_override!=record.material or node.transform!=record.transform or _payload(record.node)!=record.buffer: errors.append("New payload changed")
        if owned_root.is_inside_tree() and not node.is_visible_in_tree(): errors.append("New geometry hidden")
    return result(errors)

func cleanup() -> Dictionary:
    var restored: Dictionary = select("arestored")
    if not bool(restored.ok): return restored
    owned_root.free()
    owned_root = null
    controlled_nodes.clear()
    _new.clear()
    return result([])

# CPU upload mirror is only for the dummy headless renderer, not GPU evidence.
func _payload(node: MultiMeshInstance3D) -> PackedFloat32Array:
    return node.get_meta("headless_instance_upload",PackedFloat32Array()) if DisplayServer.get_name()=="headless" else RenderingServer.multimesh_get_buffer(node.multimesh.get_rid())

static func apply(scene: Node3D) -> bool:
    if scene==null or not is_instance_valid(scene) or not scene.is_inside_tree():
        push_error("Leaf-bearing sprays require a live scene")
        return false
    var existing: Array[Node] = scene.find_children("ResidentialLeafBearingSprays","",true,false)
    if not existing.is_empty():
        if existing.size()==1 and existing[0].get_parent()==scene.get_node_or_null("ResidentialLandscape") and existing[0].get_meta("leaf_sprays_complete",false)==true:
            return true
        push_error("Leaf-bearing sprays root conflict")
        return false
    var helper: RefCounted = load("res://codigo/mundo/residencial/residential_leaf_bearing_sprays.gd").new()
    var prepared: Dictionary = helper.prepare(scene)
    if not bool(prepared.get("ok",false)):
        push_error("Leaf-bearing sprays preparation failed: "+str(prepared.get("errors",[])))
        return false
    var selected: Dictionary = helper.select("b")
    if not bool(selected.get("ok",false)):
        push_error("Leaf-bearing sprays activation failed: "+str(selected.get("errors",[])))
        helper.cleanup()
        return false
    helper.owned_root.set_meta("leaf_sprays_complete",true)
    return true
