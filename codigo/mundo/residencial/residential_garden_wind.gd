extends RefCounted
## Source-preserving whole-garden visual wind. No physics or actor policy.
const Sprays = preload("res://codigo/mundo/residencial/residential_leaf_bearing_sprays.gd")
const Mixed = preload("res://codigo/mundo/residencial/residential_mixed_leaf_profiles.gd")
const Builder = preload("res://codigo/mundo/residencial/residential_garden_structure.gd")
const Response = preload("res://codigo/mundo/residencial/residential_wind_response.gd")
const SPRAYS_LAYOUT: String = "res://dados/mundo/leaf_bearing_sprays.json"
const MIXED_LAYOUT: String = "res://dados/mundo/mixed_leaf_layout.json"
const ROOT_NAME: String = "ResidentialGardenWind"
# Fixed before native acceptance; never widen this in response to a mismatch.
const POSITION_EPS: float = 0.00001
const PLANT_COUNT: int = 18
const LOW_NAMES: Array[String] = ["Meadow", "BroadLeaves", "RootedStems"]
const RENDER_PROPERTIES: Array[String] = [
    "layers", "cast_shadow", "extra_cull_margin", "lod_bias",
    "ignore_occlusion_culling", "transparency", "material_overlay",
    "visibility_range_begin", "visibility_range_end",
    "visibility_range_begin_margin", "visibility_range_end_margin",
    "visibility_range_fade_mode", "sorting_offset", "sorting_use_aabb_center"
]

var owned_root: Node3D
var controlled_nodes: Array[Node] = []
var inventory: Dictionary = {}
var plant_records: Array[Dictionary] = []
var source_bindings: Array[Dictionary] = []
# Source graph is retained for the parent's independent attachment audit.
var graph: Sprays
var _scene: Node3D
var _land: Node3D
var _mixed: Node3D
var _mode: String = ""
var _prepared: bool = false
var _cleaned: bool = false
var _assembly_transform: Transform3D = Transform3D.IDENTITY
var _context: Array[Dictionary] = []
var _sources: Array[Dictionary] = []
var _upper: Dictionary = {}
var _owned: Array[Dictionary] = []
var _resources: Array[Dictionary] = []
var _resource_ids: Dictionary = {}
var _vertices: Dictionary = {}
var _buckets: Array[Dictionary] = []
var _binding_snapshot: Array[Dictionary] = []
var _plant_snapshot: Array[Dictionary] = []

func _result(errors: Array) -> Dictionary:
    return {"ok": errors.is_empty(), "errors": errors, "owned_root": owned_root,
        "controlled_nodes": controlled_nodes, "inventory": inventory}

func _payload(node: MultiMeshInstance3D) -> PackedFloat32Array:
    # A Dummy retained upload is explicitly not graphical GPU evidence.
    if DisplayServer.get_name() == "headless":
        if not node.has_meta("headless_instance_upload"):
            return PackedFloat32Array()
        var retained: Variant = node.get_meta("headless_instance_upload")
        if retained is PackedFloat32Array:
            return retained
        return PackedFloat32Array()
    return RenderingServer.multimesh_get_buffer(node.multimesh.get_rid())

func _pose(data: PackedFloat32Array, index: int) -> Transform3D:
    var j: int = index * 12
    return Transform3D(Basis(
        Vector3(data[j], data[j + 4], data[j + 8]),
        Vector3(data[j + 1], data[j + 5], data[j + 9]),
        Vector3(data[j + 2], data[j + 6], data[j + 10])),
        Vector3(data[j + 3], data[j + 7], data[j + 11]))

func _properties(object: Object, skip_visibility: bool = false) -> Dictionary:
    var values: Dictionary = {}
    for property: Dictionary in object.get_property_list():
        var key: String = str(property.name)
        if (int(property.usage) & PROPERTY_USAGE_STORAGE) == 0:
            continue
        if skip_visibility and key == "visible":
            continue
        var value: Variant = object.get(key)
        if value is Array or value is Dictionary:
            values[key] = value.duplicate(true)
        else:
            values[key] = value
    return values

func _capture_dependencies(value: Variant) -> void:
    if value is Resource:
        _capture_resource(value as Resource)
    elif value is Array:
        for item: Variant in value:
            _capture_dependencies(item)
    elif value is Dictionary:
        for key: Variant in value:
            _capture_dependencies(value[key])

func _capture_resource(resource: Resource) -> void:
    if resource == null or _resource_ids.has(resource.get_instance_id()):
        return
    _resource_ids[resource.get_instance_id()] = true
    var record: Dictionary = {"resource": resource, "properties": _properties(resource)}
    if resource is Mesh:
        var mesh: Mesh = resource as Mesh
        var arrays: Array = []
        var surface_materials: Array[Material] = []
        var primitives: Array[int] = []
        var blends: Array = []
        for surface: int in mesh.get_surface_count():
            arrays.append(mesh.surface_get_arrays(surface).duplicate(true))
            surface_materials.append(mesh.surface_get_material(surface))
            primitives.append(int(RenderingServer.mesh_get_surface(mesh.get_rid(),surface).get("primitive",-1)))
            blends.append(mesh.surface_get_blend_shape_arrays(surface).duplicate(true))
        record["arrays"] = arrays
        record["surface_materials"] = surface_materials
        record["primitives"] = primitives
        record["blends"] = blends
        record["aabb"] = mesh.get_aabb()
        _capture_dependencies(surface_materials)
    _resources.append(record)
    _capture_dependencies(record.properties)

func _remember_source(node: MultiMeshInstance3D, low: bool) -> Dictionary:
    var record: Dictionary = {"node": node, "mm": node.multimesh,
        "mesh": node.multimesh.mesh, "material": node.material_override,
        "buffer": _payload(node).duplicate(), "parent": node.get_parent(),
        "properties": _properties(node, true), "mm_properties": _properties(node.multimesh),
        "transform": node.transform, "visible": node.visible,
        "visible_in_tree": node.is_visible_in_tree(), "low": low,
        "scene_transform": _scene.global_transform.affine_inverse() * node.global_transform}
    _sources.append(record)
    _capture_resource(node.multimesh.mesh)
    _capture_resource(node.material_override)
    _capture_resource(node.material_overlay)
    return record

func _reset_storage() -> void:
    inventory.clear()
    controlled_nodes.clear()
    plant_records.clear()
    source_bindings.clear()
    _context.clear()
    _sources.clear()
    _upper.clear()
    _owned.clear()
    _resources.clear()
    _resource_ids.clear()
    _vertices.clear()
    _buckets.clear()
    _binding_snapshot.clear()
    _plant_snapshot.clear()
    graph = null
    _cleaned = false
    _mode = ""

func _dispose_owned() -> void:
    for record: Dictionary in plant_records:
        var response: Response = record.response
        response.wind = false
        response.proximity = false
        response.release()
    if is_instance_valid(owned_root):
        var parent: Node = owned_root.get_parent()
        if parent != null:
            parent.remove_child(owned_root)
        owned_root.free()
    owned_root = null
    plant_records.clear()
    source_bindings.clear()
    controlled_nodes.clear()
    _owned.clear()
    _binding_snapshot.clear()
    _plant_snapshot.clear()
    _buckets.clear()
    _prepared = false

func _fail(message: String) -> Dictionary:
    # Preparation never changes any source property, even on failure.
    _dispose_owned()
    _cleaned = true
    _mode = "arestored"
    return _result([message])

func prepare(scene: Node3D) -> Dictionary:
    if scene == null or not is_instance_valid(scene) or not scene.is_inside_tree():
        return _result(["A live source scene is required"])
    if _prepared or is_instance_valid(owned_root):
        return _result(["Assembly already prepared; clean up before preparing again"])
    _reset_storage()
    _scene = scene
    _land = scene.get_node_or_null("ResidentialLandscape") as Node3D
    _mixed = scene.get_node_or_null("ResidentialLandscape/ResidentialMixedLeafProfiles") as Node3D
    if _land == null or _mixed == null or not _mixed.is_visible_in_tree():
        return _fail("Visible current Mixed garden required")
    if not scene.find_children(ROOT_NAME, "", true, false).is_empty():
        return _fail("Owned assembly name conflict")
    var relative: Transform3D = scene.global_transform.affine_inverse() * _land.global_transform
    if not relative.is_finite() or absf(relative.basis.determinant()) < 0.000001:
        return _fail("Invalid/singular landscape transform")
    _assembly_transform = relative.affine_inverse()
    for context_node: Node3D in [scene, _land, _mixed]:
        _context.append({"node": context_node, "parent": context_node.get_parent(),
            "transform": context_node.transform, "visible": context_node.visible,
            "global_transform": context_node.global_transform})
    var sprays_value: Variant = JSON.parse_string(FileAccess.get_file_as_string(SPRAYS_LAYOUT))
    var mixed_value: Variant = JSON.parse_string(FileAccess.get_file_as_string(MIXED_LAYOUT))
    if not sprays_value is Dictionary or not mixed_value is Dictionary:
        return _fail("Source layout dictionaries missing")
    var sprays_layout: Dictionary = sprays_value
    var mixed_layout: Dictionary = mixed_value
    if not sprays_layout.get("colonies") is Array or not mixed_layout.get("colonies") is Array:
        return _fail("Source colony arrays missing")
    var colonies: Array = sprays_layout.colonies
    var mixed_colonies: Array = mixed_layout.colonies
    if colonies.size() != 6 or mixed_colonies.size() != 6 or int(sprays_layout.get("roots_per_colony", 0)) != 3:
        return _fail("Exactly six colonies with three rooted source plants each required")
    if not sprays_layout.has("seed"):
        return _fail("Original Sprays seed missing")
    for item: Variant in colonies:
        if not item is Dictionary:
            return _fail("Invalid Sprays colony")
        for key: String in ["x", "z", "radius_x", "radius_z", "height", "yaw"]:
            if not item.has(key) or not is_finite(float(item[key])):
                return _fail("Incomplete/nonfinite Sprays colony")
        if float(item.radius_x) <= 0.0 or float(item.radius_z) <= 0.0 or float(item.height) <= 0.0:
            return _fail("Nonpositive source colony extent")
    for item: Variant in mixed_colonies:
        if not item is Dictionary:
            return _fail("Invalid Mixed colony")
        for key: String in ["x", "z", "radius_x", "radius_z"]:
            if not item.has(key) or not is_finite(float(item[key])):
                return _fail("Incomplete/nonfinite Mixed colony")
        if float(item.radius_x) <= 0.0 or float(item.radius_z) <= 0.0:
            return _fail("Nonpositive Mixed classification extent")
    var upper_names: Array[String] = ["BodyBranches"]
    for group: int in 4:
        upper_names.append("RetainedLeaves_%d" % group)
        upper_names.append("GreenLeaves_%d" % group)
    if _mixed.get_child_count() != upper_names.size() + LOW_NAMES.size():
        return _fail("Unexpected Mixed child inventory; refusing partial coverage")
    for label: String in upper_names + LOW_NAMES:
        var node: MultiMeshInstance3D = _mixed.get_node_or_null(NodePath(label)) as MultiMeshInstance3D
        if node == null or node.multimesh == null or node.multimesh.mesh == null:
            return _fail("Missing Mixed source batch: " + label)
        var low: bool = label in LOW_NAMES
        var mm: MultiMesh = node.multimesh
        var stride: int = 12 + (4 if mm.use_colors else 0) + (4 if mm.use_custom_data else 0)
        if mm.transform_format != MultiMesh.TRANSFORM_3D or mm.instance_count <= 0:
            return _fail("Invalid source MultiMesh: " + label)
        var data: PackedFloat32Array = _payload(node)
        if data.size() != mm.instance_count * stride:
            return _fail("Actual source instance payload missing/malformed: " + label)
        if not low and (stride != 12 or not node.is_visible_in_tree()):
            return _fail("Upper source must be visible transform-only geometry: " + label)
        if not low and mm.visible_instance_count != -1 and mm.visible_instance_count != mm.instance_count:
            return _fail("Upper source has partial instance visibility: " + label)
        var source: Dictionary = _remember_source(node, low)
        if not low:
            _upper[label] = source
            controlled_nodes.append(node)
    # Reproduce the COMPLETE graph in its original RNG call order before partitioning.
    graph = Sprays.new()
    graph._colonies = colonies
    graph._rng = RandomNumberGenerator.new()
    graph._rng.seed = int(sprays_layout.seed)
    for colony: int in colonies.size():
        for root_number: int in 3:
            graph.shrub(colonies[colony], colony * 3 + root_number, root_number)
    graph.apply_colony_footprints()
    owned_root = Node3D.new()
    owned_root.name = ROOT_NAME
    owned_root.transform = _assembly_transform
    var roots: Dictionary = {}
    for index: int in graph.branch_ledger.size():
        var branch: Dictionary = graph.branch_ledger[index]
        var plant_id: int = int(branch.plant)
        var parent_index: int = int(branch.parent)
        if plant_id < 0 or plant_id >= PLANT_COUNT or parent_index >= index or parent_index < -1:
            return _fail("Invalid original branch identity/parent")
        if parent_index == -1:
            if roots.has(plant_id):
                return _fail("Duplicate graph root identity")
            roots[plant_id] = branch.a
        elif int(graph.branch_ledger[parent_index].plant) != plant_id:
            return _fail("Original branch crosses a plant identity")
    if roots.size() != PLANT_COUNT:
        return _fail("Complete eighteen-root graph required")
    for plant_id: int in PLANT_COUNT:
        var root_scene: Vector3 = roots[plant_id]
        var plant: Node3D = Node3D.new()
        plant.name = "SourcePlant_%02d" % plant_id
        plant.position = root_scene
        owned_root.add_child(plant)
        var response: Response = Response.new()
        plant_records.append({"root": plant, "root_scene": root_scene,
            "source_plant_id": plant_id, "height": 0.0, "response": response,
            "phase_seconds": float(plant_id) * 0.371,
            "branch_segments": 0, "leaf_instances": 0})
        _buckets.append({})
    var branches: Dictionary = _upper["BodyBranches"]
    if branches.mm.instance_count != graph.branch_ledger.size() or graph._branches.size() != graph.branch_ledger.size():
        return _fail("Actual branch count differs from complete graph")
    for index: int in graph.branch_ledger.size():
        var branch: Dictionary = graph.branch_ledger[index]
        var error: String = _stage(branches, index, graph._branches[index], int(branch.plant),
            "branch", index, int(branch.parent), -1, -1)
        if not error.is_empty():
            return _fail(error)
    # Ledger order is global generation order; each group's index is its own native order.
    var leaf_by_group: Array = [[], [], [], []]
    for ledger_index: int in graph.leaf_ledger.size():
        var leaf: Dictionary = graph.leaf_ledger[ledger_index]
        var group: int = int(leaf.group)
        var parent_index: int = int(leaf.parent)
        if group < 0 or group >= 4 or parent_index < 0 or parent_index >= graph.branch_ledger.size():
            return _fail("Invalid source leaf ledger")
        if int(leaf.index) != leaf_by_group[group].size():
            return _fail("Original leaf group/index order mismatch")
        leaf_by_group[group].append(ledger_index)
    var classifier: Mixed = Mixed.new()
    var measured_leaves: int = 0
    for group: int in 4:
        if leaf_by_group[group].size() != graph._leaves[group].size():
            return _fail("Incomplete source group ledger")
        # Independent cursors reproduce Mixed.prepare's per-group coherent partition.
        var cursors: Dictionary = {"Retained": 0, "Green": 0}
        for group_index: int in graph._leaves[group].size():
            var expected: Transform3D = graph._leaves[group][group_index]
            var cohort: String = "Green" if classifier.nearest_colony(expected.origin, mixed_colonies) in [0, 3, 5] else "Retained"
            var source: Dictionary = _upper["%sLeaves_%d" % [cohort, group]]
            var source_index: int = int(cursors[cohort])
            var ledger_index: int = int(leaf_by_group[group][group_index])
            var leaf: Dictionary = graph.leaf_ledger[ledger_index]
            var plant_id: int = int(graph.branch_ledger[int(leaf.parent)].plant)
            var error: String = _stage(source, source_index, expected, plant_id, "leaf",
                ledger_index, int(leaf.parent), group, group_index)
            if not error.is_empty():
                return _fail(error)
            cursors[cohort] = source_index + 1
            measured_leaves += 1
        for cohort: String in ["Retained", "Green"]:
            var source: Dictionary = _upper["%sLeaves_%d" % [cohort, group]]
            if int(cursors[cohort]) != source.mm.instance_count:
                return _fail("Unmapped or overmapped actual leaf cohort: %s/%d" % [cohort, group])
    if measured_leaves != graph.leaf_ledger.size():
        return _fail("Complete leaf graph/source coverage mismatch")
    var build_error: String = _build_batches()
    if not build_error.is_empty():
        return _fail(build_error)
    _binding_snapshot.assign(source_bindings.duplicate(true))
    _plant_snapshot.assign(plant_records.duplicate(true))
    inventory = {"plants": plant_records.size(), "roots": roots.size(), "colonies": colonies.size(),
        "branch_segments": graph.branch_ledger.size(), "leaf_instances": measured_leaves,
        "upper_source_batches": _upper.size(), "owned_batches": _owned.size(),
        "bindings": source_bindings.size(), "low_batches_untouched": LOW_NAMES.duplicate(),
        "position_epsilon_scene_units": POSITION_EPS,
        "readback": "retained CPU upload only; NOT GPU evidence" if DisplayServer.get_name() == "headless" else "RenderingServer native MultiMesh buffer",
        "phase_mechanism": "controller.elapsed = source_plant_id * 0.371 seconds at zero; original equation unchanged",
        "motion": "shared root-affine visual wind only; no actor/contact or physical-force policy",
        "performance_tested": false,
        "integration_scope": "residential Mixed wind; installed revision verified by transfer receipt"}
    _prepared = true
    _mode = "a"
    _reset_responses()
    return audit("a")

func _stage(source: Dictionary, source_index: int, expected: Transform3D, plant_id: int,
        kind: String, graph_index: int, parent_branch_index: int, group: int, group_index: int) -> String:
    var src_node: MultiMeshInstance3D = source.node
    if source_index < 0 or source_index >= src_node.multimesh.instance_count:
        return "Source cursor out of range: " + str(src_node.name)
    var native_pose: Transform3D = _pose(source.buffer, source_index)
    var scene_pose: Transform3D = source.scene_transform * native_pose
    if not scene_pose.is_finite() or scene_pose.basis != expected.basis or scene_pose.origin.distance_to(expected.origin) > POSITION_EPS:
        return "Actual source pose differs from graph: %s/%d" % [src_node.name, source_index]
    var plant_record: Dictionary = plant_records[plant_id]
    var local_pose: Transform3D = scene_pose
    local_pose.origin -= Vector3(plant_record.root_scene)
    var label: String = str(src_node.name)
    var buckets: Dictionary = _buckets[plant_id]
    if not buckets.has(label):
        var typed_poses: Array[Transform3D] = []
        var pending: Array[Dictionary] = []
        buckets[label] = {"source": source, "poses": typed_poses, "pending": pending}
    var bucket: Dictionary = buckets[label]
    var owned_index: int = bucket.poses.size()
    bucket.poses.append(local_pose)
    bucket.pending.append({"src_node": src_node, "src_index": source_index,
        "owned_node": null, "owned_index": owned_index, "type": kind, "plant_id": plant_id,
        "graph_index": graph_index, "parent_branch_index": parent_branch_index,
        "source_group": group, "source_group_index": group_index,
        "source_pose": scene_pose, "local_pose": local_pose})
    var count_key: String = "branch_segments" if kind == "branch" else "leaf_instances"
    plant_record[count_key] = int(plant_record[count_key]) + 1
    return ""

func _mesh_points(mesh: Mesh) -> PackedVector3Array:
    var identity: int = mesh.get_instance_id()
    if _vertices.has(identity):
        return _vertices[identity]
    var points: PackedVector3Array = PackedVector3Array()
    for surface: int in mesh.get_surface_count():
        var arrays: Array = mesh.surface_get_arrays(surface)
        var vertices: Variant = arrays[Mesh.ARRAY_VERTEX]
        if vertices is PackedVector3Array:
            points.append_array(vertices)
    _vertices[identity] = points
    return points

func _build_batches() -> String:
    for record: Dictionary in plant_records:
        var plant_id: int = int(record.source_plant_id)
        var plant: Node3D = record.root
        var buckets: Dictionary = _buckets[plant_id]
        var height: float = 0.0
        for label: String in buckets:
            var bucket: Dictionary = buckets[label]
            var source: Dictionary = bucket.source
            var src_node: MultiMeshInstance3D = source.node
            var mesh: Mesh = source.mesh
            var poses: Array[Transform3D] = []
            poses.assign(bucket.poses)
            var node: MultiMeshInstance3D = Builder._batch(plant, label, mesh, poses, source.material)
            for property: Dictionary in src_node.get_property_list():
                var key: String = str(property.name)
                if key in RENDER_PROPERTIES or key.begins_with("instance_shader_parameters/"):
                    node.set(key, src_node.get(key))
            node.visible = true
            node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
            node.multimesh.visible_instance_count = node.multimesh.instance_count
            var data: PackedFloat32Array = _payload(node)
            if data.size() != poses.size() * 12:
                return "Owned native upload missing: %d/%s" % [plant_id, label]
            var points: PackedVector3Array = _mesh_points(mesh)
            if points.is_empty():
                return "Source mesh has no auditable vertex arrays: " + label
            var low: Vector3 = Vector3(INF, INF, INF)
            var high: Vector3 = Vector3(-INF, -INF, -INF)
            for index: int in poses.size():
                var actual: Transform3D = _pose(data, index)
                var binding: Dictionary = bucket.pending[index]
                var source_pose: Transform3D = binding.source_pose
                var root_scene: Vector3 = record.root_scene
                if actual.basis != source_pose.basis or (actual.origin + root_scene).distance_to(source_pose.origin) > POSITION_EPS:
                    return "Root-relative native equivalence failed: %d/%s/%d" % [plant_id, label, index]
                for vertex: Vector3 in points:
                    var point: Vector3 = actual * vertex
                    low = low.min(point)
                    high = high.max(point)
                binding.owned_node = node
                source_bindings.append(binding)
            var bounds: AABB = AABB(low, high - low)
            node.multimesh.custom_aabb = bounds
            node.custom_aabb = bounds
            height = maxf(height, bounds.end.y)
            _owned.append({"node": node, "mm": node.multimesh, "mesh": mesh,
                "material": node.material_override, "buffer": data.duplicate(),
                "properties": _properties(node), "mm_properties": _properties(node.multimesh),
                "transform": node.transform, "parent": plant, "bounds": bounds})
        if int(record.branch_segments) <= 0 or int(record.leaf_instances) <= 0 or not is_finite(height) or height <= 0.0:
            return "Incomplete or nonfinite complete-plant geometry: " + str(plant_id)
        record.height = height
    return ""

func _reset_responses() -> void:
    for record: Dictionary in plant_records:
        var response: Response = record.response
        response.reset_state()
        var plant: Node3D = record.root
        # setup is deliberately deferred until the first B attachment.
        plant.basis = Basis.IDENTITY
        response.elapsed = float(record.phase_seconds)
        response.wind = _mode == "b"
        response.proximity = false

func _root_errors() -> Array[String]:
    var errors: Array[String] = []
    if not is_instance_valid(owned_root) or not is_instance_valid(_land):
        errors.append("Owned root/landscape unavailable")
        return errors
    var active: bool = _mode == "b"
    if owned_root.get_parent() != (_land if active else null) or owned_root.transform != _assembly_transform:
        errors.append("Assembly parent/compensation changed")
    if owned_root.is_inside_tree() != active or (active and not owned_root.is_visible_in_tree()):
        errors.append("Assembly render contribution mismatch")
    for record: Dictionary in plant_records:
        var plant: Node3D = record.root
        var response: Response = record.response
        if not is_instance_valid(plant):
            errors.append("Owned plant freed")
            continue
        if plant.get_parent() != owned_root or plant.position != Vector3(record.root_scene):
            errors.append("Original plant root changed: " + str(record.source_plant_id))
        if active:
            var expected: Basis = Basis(Vector3.RIGHT,
                Vector3(response.offset.x / float(record.height), 1.0, response.offset.y / float(record.height)), Vector3.BACK)
            if response.target != plant or not response.wind or response.proximity:
                errors.append("Invalid wind-only controller binding")
            if not response.offset.is_finite() or not response.velocity.is_finite() or not is_finite(response.elapsed):
                errors.append("Nonfinite response state")
            if response.offset.length() > float(record.height) * 0.18 or plant.basis != expected:
                errors.append("Unbounded or foreign plant-root basis")
            if (_scene.global_transform.affine_inverse() * plant.global_transform).origin.distance_to(Vector3(record.root_scene)) > POSITION_EPS:
                errors.append("Scene-space root moved")
        elif plant.basis != Basis.IDENTITY or response.offset != Vector2.ZERO or response.velocity != Vector2.ZERO:
            errors.append("Nonzero plant outside B")
    return errors

func select(mode: String) -> Dictionary:
    if mode not in ["a", "b", "arestored"] or not _prepared:
        return _result(["Invalid mode or unprepared assembly"])
    var before: Dictionary = audit(_mode)
    if not bool(before.ok):
        return before
    if mode == _mode:
        return before
    if mode == "b":
        _land.add_child(owned_root)
        _mode = "b"
        for record: Dictionary in plant_records:
            var response: Response = record.response
            var plant: Node3D = record.root
            response.setup(plant, float(record.height))
        _reset_responses()
        for record: Dictionary in _sources:
            if not bool(record.low):
                var node: MultiMeshInstance3D = record.node
                node.visible = false
    else:
        _mode = mode
        _reset_responses()
        if owned_root.get_parent() == _land:
            _land.remove_child(owned_root)
        for record: Dictionary in _sources:
            if not bool(record.low):
                var node: MultiMeshInstance3D = record.node
                node.visible = bool(record.visible)
    return audit(mode)

func zero() -> Dictionary:
    if not _prepared:
        return _result(["Cannot zero an unprepared assembly"])
    _reset_responses()
    return audit(_mode)

func advance(delta: float) -> Dictionary:
    if not _prepared or _mode != "b":
        return _result(["Wind advance requires active B"])
    if not is_finite(delta) or delta < 0.0:
        return _result(["Wind delta must be finite and nonnegative"])
    var errors: Array[String] = _root_errors()
    if not errors.is_empty():
        return _result(errors)
    for record: Dictionary in plant_records:
        var response: Response = record.response
        if not is_finite(response.elapsed + delta):
            return _result(["Wind time overflow"])
    for record: Dictionary in plant_records:
        var response: Response = record.response
        response.advance(delta, Vector3.ZERO, false)
    # No per-frame geometry writes, contact input, implicit process or camera changes.
    return _result(_root_errors())

func _source_errors(mode: String) -> Array[String]:
    var errors: Array[String] = []
    for record: Dictionary in _context:
        var node: Node3D = record.node
        if not is_instance_valid(node):
            errors.append("Source context node freed")
            continue
        if node.get_parent() != record.parent or node.transform != record.transform or node.visible != bool(record.visible) or node.global_transform != record.global_transform:
            errors.append("Source scene/landscape/Mixed context changed")
    for record: Dictionary in _sources:
        var node: MultiMeshInstance3D = record.node
        if not is_instance_valid(node):
            errors.append("Original source node freed")
            continue
        var expected_visible: bool = bool(record.visible) if bool(record.low) or mode != "b" else false
        var expected_tree_visible: bool = bool(record.visible_in_tree) if bool(record.low) or mode != "b" else false
        if not node.is_inside_tree() or node.visible != expected_visible or node.is_visible_in_tree() != expected_tree_visible:
            errors.append("Source visibility changed: " + str(node.name))
        if node.get_parent() != record.parent or node.transform != record.transform or _properties(node, true) != record.properties:
            errors.append("Source node/material/transform changed: " + str(node.name))
        if node.multimesh != record.mm or node.multimesh == null:
            errors.append("Original MultiMesh identity changed: " + str(node.name))
            continue
        if node.multimesh.mesh != record.mesh or node.material_override != record.material or _properties(node.multimesh) != record.mm_properties or _payload(node) != record.buffer:
            errors.append("Original native buffer/resource changed: " + str(node.name))
        if is_instance_valid(_scene) and (_scene.global_transform.affine_inverse() * node.global_transform) != record.scene_transform:
            errors.append("Source scene-space pose changed: " + str(node.name))
    return errors

func _resource_errors() -> Array[String]:
    var errors: Array[String] = []
    for record: Dictionary in _resources:
        var resource: Resource = record.resource
        if not is_instance_valid(resource):
            errors.append("Shared source resource freed")
            continue
        if _properties(resource) != record.properties:
            errors.append("Shared source resource properties changed: " + resource.get_class())
        if resource is Mesh:
            var mesh: Mesh = resource as Mesh
            if mesh.get_surface_count() != record.arrays.size() or mesh.get_aabb() != record.aabb:
                errors.append("Shared source mesh surface inventory/bounds changed")
                continue
            for surface: int in mesh.get_surface_count():
                if mesh.surface_get_arrays(surface) != record.arrays[surface] or mesh.surface_get_material(surface) != record.surface_materials[surface] or int(RenderingServer.mesh_get_surface(mesh.get_rid(),surface).get("primitive",-1)) != int(record.primitives[surface]) or mesh.surface_get_blend_shape_arrays(surface) != record.blends[surface]:
                    errors.append("Shared source vertices/UVs/normals/tangents/material changed")
    return errors

func _coverage_errors() -> Array[String]:
    var errors: Array[String] = []
    var source_seen: Dictionary = {}
    var owned_seen: Dictionary = {}
    var expected_count: int = 0
    for label: String in _upper:
        var source: Dictionary = _upper[label]
        var node: MultiMeshInstance3D = source.node
        var seen: Array[int] = []
        seen.resize(node.multimesh.instance_count)
        seen.fill(0)
        source_seen[node.get_instance_id()] = seen
        expected_count += seen.size()
    for record: Dictionary in _owned:
        var node: MultiMeshInstance3D = record.node
        var seen: Array[int] = []
        seen.resize(node.multimesh.instance_count)
        seen.fill(0)
        owned_seen[node.get_instance_id()] = seen
    if source_bindings.size() != expected_count or source_bindings != _binding_snapshot:
        errors.append("Public instance bindings changed or coverage total differs")
    for binding: Dictionary in source_bindings:
        var src: MultiMeshInstance3D = binding.src_node
        var dst: MultiMeshInstance3D = binding.owned_node
        if not is_instance_valid(src) or not is_instance_valid(dst):
            errors.append("Binding node unavailable")
            continue
        var src_id: int = src.get_instance_id()
        var dst_id: int = dst.get_instance_id()
        var src_index: int = int(binding.src_index)
        var dst_index: int = int(binding.owned_index)
        if not source_seen.has(src_id) or not owned_seen.has(dst_id):
            errors.append("Binding outside owned/source upper inventory")
            continue
        var src_bits: Array[int] = source_seen[src_id]
        var dst_bits: Array[int] = owned_seen[dst_id]
        if src_index < 0 or src_index >= src_bits.size() or dst_index < 0 or dst_index >= dst_bits.size():
            errors.append("Binding index out of range")
            continue
        if src_bits[src_index] != 0 or dst_bits[dst_index] != 0:
            errors.append("Duplicate source/owned instance binding")
        src_bits[src_index] = 1
        dst_bits[dst_index] = 1
        source_seen[src_id] = src_bits
        owned_seen[dst_id] = dst_bits
        var plant_id: int = int(binding.plant_id)
        if plant_id < 0 or plant_id >= plant_records.size():
            errors.append("Binding plant identity out of range")
            continue
        if dst.get_parent() != plant_records[plant_id].root or src.multimesh.mesh != dst.multimesh.mesh or src.material_override != dst.material_override:
            errors.append("Binding lost original plant/resource identity")
    for bits: Array in source_seen.values():
        if bits.count(1) != bits.size():
            errors.append("Unmapped original upper instances")
    for bits: Array in owned_seen.values():
        if bits.count(1) != bits.size():
            errors.append("Unmapped owned upper instances")
    return errors

func audit(mode: String) -> Dictionary:
    if mode not in ["a", "b", "arestored"] or mode != _mode:
        return _result(["Audit mode mismatch"])
    if not _prepared and not (_cleaned and mode == "arestored"):
        return _result(["Assembly not prepared"])
    var errors: Array[String] = _source_errors(mode)
    errors.append_array(_resource_errors())
    if not _prepared:
        return _result(errors)
    errors.append_array(_root_errors())
    if plant_records.size() != PLANT_COUNT or plant_records != _plant_snapshot:
        errors.append("Public plant records changed/incomplete")
    for record: Dictionary in _owned:
        var node: MultiMeshInstance3D = record.node
        if not is_instance_valid(node):
            errors.append("Owned batch freed")
            continue
        if node.multimesh != record.mm or node.multimesh == null:
            errors.append("Owned MultiMesh identity changed")
            continue
        if node.get_parent() != record.parent or node.transform != record.transform or _properties(node) != record.properties:
            errors.append("Owned instance-node state changed")
        if node.multimesh.mesh != record.mesh or node.material_override != record.material or _properties(node.multimesh) != record.mm_properties or _payload(node) != record.buffer:
            errors.append("Owned native buffer/resource/array changed")
        if node.gi_mode != GeometryInstance3D.GI_MODE_DISABLED or node.multimesh.visible_instance_count != node.multimesh.instance_count:
            errors.append("Owned GI or full instance visibility mismatch")
        if node.multimesh.custom_aabb != record.bounds or node.custom_aabb != record.bounds:
            errors.append("Owned exact rest bounds changed")
        if node.is_inside_tree() != (mode == "b") or (node.is_inside_tree() and node.is_visible_in_tree()) != (mode == "b"):
            errors.append("Owned batch render contribution mismatch")
    # Avoid dereferencing externally replaced/freed MultiMeshes in the coverage pass.
    if errors.is_empty():
        errors.append_array(_coverage_errors())
    return _result(errors)

func cleanup() -> Dictionary:
    if _cleaned and not _prepared and not is_instance_valid(owned_root):
        return audit("arestored")
    var errors: Array[String] = []
    if _prepared:
        var before: Dictionary = audit(_mode)
        errors.append_array(before.errors)
    # Rollback is not conditional on audit success. Restore only owned visibility writes.
    for record: Dictionary in _sources:
        if bool(record.low):
            continue
        var node: MultiMeshInstance3D = record.node
        if is_instance_valid(node):
            node.visible = bool(record.visible)
        else:
            errors.append("Cannot restore a freed original upper node")
    _dispose_owned()
    _cleaned = true
    _mode = "arestored"
    errors.append_array(_source_errors("arestored"))
    errors.append_array(_resource_errors())
    return _result(errors)
