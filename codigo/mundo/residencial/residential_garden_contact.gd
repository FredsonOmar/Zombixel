extends Node3D
## Compose local contact with the existing wind through owned transient batches.
## Source geometry/materials and the independent wind state are never rewritten.
const Visitor = preload("res://codigo/mundo/residencial/residential_garden_visitor.gd")
const Builder = preload("res://codigo/mundo/residencial/residential_garden_structure.gd")
const STEP := 0.05
const NAME := "ResidentialGardenContact"
var visitor: CharacterBody3D
var active: bool = false
var last_errors: Array[String] = []
var inventory: Dictionary = {}
var _scene: Node3D
var _wind: Node
var _helper: RefCounted
var _plants: Array[Dictionary] = []
var _button: Button
var _view_before: Dictionary = {}
var _help_before: String
var _accumulator: float = 0.0
var _leaf_script: GDScript
var _reported_unsolved: bool = false
var contact_queries: int = 0
var unresolved_contacts: int = 0
var maximum_branch_motion: float = 0.0
var maximum_leaf_bend: float = 0.0
var unresolved_examples: Array[Dictionary] = []
var _contact_message: Label

static func apply(scene: Node3D) -> bool:
    if scene.get("garden_variant") != "Mixed" or scene.get("garden_wind_enabled") != true:
        return false
    var existing: Node = scene.get_node_or_null(NAME)
    if existing != null:
        return existing.get_script() == load("res://codigo/mundo/residencial/residential_garden_contact.gd")
    var node: Node3D = load("res://codigo/mundo/residencial/residential_garden_contact.gd").new()
    node.name = NAME
    scene.add_child(node)
    return node._wind != null

func _ready() -> void:
    _scene = get_parent()
    _wind = _scene.get_node_or_null("ResidentialWindController")
    if _wind == null:
        push_error("Garden contact requires the existing Mixed wind assembly")
        return
    _button = Button.new()
    _button.name = "VisitGarden"
    _button.text = "Visitar jardim [V]"
    _button.position = Vector2(10, 10)
    _button.add_theme_font_size_override("font_size", 12)
    _button.focus_mode = Control.FOCUS_NONE
    _button.pressed.connect(toggle_visit)
    _scene.controls.add_child(_button)
    _contact_message = Label.new()
    _contact_message.position = Vector2(10, 44)
    _contact_message.add_theme_font_size_override("font_size", 11)
    _contact_message.add_theme_color_override("font_color", Color("fff0c4"))
    _contact_message.add_theme_color_override("font_shadow_color", Color.BLACK)
    _contact_message.add_theme_constant_override("shadow_offset_x", 1)
    _contact_message.add_theme_constant_override("shadow_offset_y", 1)
    _contact_message.visible = false
    _scene.controls.add_child(_contact_message)
    set_physics_process(false)

func _unhandled_input(event: InputEvent) -> void:
    if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_V:
        toggle_visit()
        get_viewport().set_input_as_handled()

func toggle_visit() -> void:
    if active:
        stop_visit()
    else:
        start_visit()

func start_visit() -> bool:
    if active:
        return true
    if not is_instance_valid(_wind) or _wind.get_wind_helper() == null:
        push_error("Garden visitor cannot start while wind assembly is stopped")
        return false
    _helper = _wind.get_wind_helper()
    _leaf_script = load("res://codigo/mundo/vegetacao/leaf.gd") as GDScript
    if _leaf_script == null:
        push_error("Garden leaf contact implementation unavailable")
        return false
    if not _prepare_graph():
        return false
    _view_before = {"target": _scene.target, "azimuth": _scene.azimuth, "elevation": _scene.elevation, "view_size": _scene.view_size}
    _help_before = _scene.controls.get_child(0).text
    visitor = Visitor.new()
    visitor.name = "GardenVisitor"
    visitor.position = Vector3(-8.7, 0.025, 8.3)
    _scene.add_child(visitor)
    visitor.camera = _scene.camera
    visitor.moving_enabled = true
    active = true
    _accumulator = 0.0
    _reported_unsolved = false
    _button.text = "Voltar à visão geral [V]"
    _scene.controls.get_child(0).text = "WASD / setas: andar · V: visão geral · arrastar: orbitar · roda: zoom · H: ocultar"
    _scene.view_size = 8.5
    _scene.target = visitor.position + Vector3(0, 0.8, 0)
    _scene.update_camera()
    set_physics_process(true)
    return true

func stop_visit() -> void:
    set_physics_process(false)
    active = false
    _accumulator = 0.0
    for plant: Dictionary in _plants:
        _restore_plant(plant)
    _plants.clear()
    _helper = null
    if is_instance_valid(visitor):
        visitor.moving_enabled = false
        visitor.free()
    visitor = null
    if is_instance_valid(_scene) and _scene.is_inside_tree() and not _view_before.is_empty():
        for key: String in _view_before:
            _scene.set(key, _view_before[key])
        _scene.update_camera()
        if is_instance_valid(_scene.controls) and _scene.controls.get_child_count() > 0:
            _scene.controls.get_child(0).text = _help_before
    if is_instance_valid(_button):
        _button.text = "Visitar jardim [V]"
    if is_instance_valid(_contact_message):
        _contact_message.visible = false
    _view_before.clear()

func _prepare_graph() -> bool:
    _plants.clear()
    var global_to_local: Dictionary = {}
    for source: Dictionary in _helper.plant_records:
        _plants.append({"source": source, "edges": [], "leaves": [], "buckets": {}, "root": null, "angle": [], "speed": [], "points": [], "rotation": [], "active_leaves": {}, "radius": 0.0})
    for global_index: int in _helper.graph.branch_ledger.size():
        var edge: Dictionary = _helper.graph.branch_ledger[global_index]
        var plant: Dictionary = _plants[int(edge.plant)]
        var local_index: int = plant.edges.size()
        global_to_local[global_index] = local_index
        var parent_index: int = -1 if int(edge.parent) < 0 else int(global_to_local[int(edge.parent)])
        var root_scene: Vector3 = plant.source.root_scene
        plant.edges.append({"a": Vector3(edge.a) - root_scene, "b": Vector3(edge.b) - root_scene, "parent": parent_index, "children": []})
        if parent_index >= 0:
            plant.edges[parent_index].children.append(local_index)
        plant.angle.append(Vector3.ZERO)
        plant.speed.append(Vector3.ZERO)
        plant.points.append(Vector3(edge.b) - root_scene)
        plant.rotation.append(Basis.IDENTITY)
    for binding: Dictionary in _helper.source_bindings:
        var plant: Dictionary = _plants[int(binding.plant_id)]
        var source_node: MultiMeshInstance3D = binding.owned_node
        var key: int = source_node.get_instance_id()
        if not plant.buckets.has(key):
            var poses: Array[Transform3D] = []
            poses.resize(source_node.multimesh.instance_count)
            plant.buckets[key] = {"source": source_node, "poses": poses, "current": [], "copy": null, "visible": source_node.visible}
        var bucket: Dictionary = plant.buckets[key]
        bucket.poses[int(binding.owned_index)] = binding.local_pose
        plant.radius = maxf(float(plant.radius), Vector3(binding.local_pose.origin).length() + 0.25)
        if binding.type == "branch":
            plant.edges[int(global_to_local[int(binding.graph_index)])]["binding"] = binding
        else:
            plant.leaves.append({"binding": binding, "parent": int(global_to_local[int(binding.parent_branch_index)]), "source_pose": binding.local_pose})
    inventory = {"plants": _plants.size(), "branches": _helper.graph.branch_ledger.size(), "leaves": _helper.graph.leaf_ledger.size(), "low_batches_untouched": ["Meadow", "BroadLeaves", "RootedStems"], "source_resources_unchanged": true, "scope": "actual Mixed upper foliage, lazy nearby plant copies; unidirectional visual contact"}
    return _plants.size() == 18

func _activate_plant(plant: Dictionary) -> void:
    var parent: Node3D = plant.source.root
    var root_ := Node3D.new()
    root_.name = "LocalContact"
    parent.add_child(root_)
    plant.root = root_
    for key: int in plant.buckets:
        var bucket: Dictionary = plant.buckets[key]
        var source: MultiMeshInstance3D = bucket.source
        bucket.copy = Builder._batch(root_, str(source.name), source.multimesh.mesh, bucket.poses, source.material_override)
        for property: String in _helper.RENDER_PROPERTIES:
            bucket.copy.set(property, source.get(property))
        bucket.copy.extra_cull_margin = 1.5
        bucket.current = bucket.poses.duplicate()
        source.visible = false

func _restore_plant(plant: Dictionary) -> void:
    for leaf: RefCounted in plant.active_leaves.values():
        leaf.release()
    plant.active_leaves.clear()
    for bucket: Dictionary in plant.buckets.values():
        if is_instance_valid(bucket.source):
            bucket.source.visible = bool(bucket.visible)
        bucket.copy = null
    if is_instance_valid(plant.root):
        plant.root.free()
    plant.root = null
    for index: int in plant.edges.size():
        plant.angle[index] = Vector3.ZERO
        plant.speed[index] = Vector3.ZERO
        plant.points[index] = Vector3(plant.edges[index].b)
        plant.rotation[index] = Basis.IDENTITY

func _physics_process(delta: float) -> void:
    if not active or not is_instance_valid(visitor):
        return
    if not is_instance_valid(_wind) or _wind.get_wind_helper() != _helper:
        stop_visit()
        return
    _accumulator += delta
    while _accumulator >= STEP:
        _accumulator -= STEP
        advance_contact(STEP)
    _scene.target = visitor.position + Vector3(0, 0.8, 0)
    _scene.update_camera()

func advance_contact(delta: float) -> void:
    if not active or not is_instance_valid(visitor):
        return
    var failures_before: int = unresolved_contacts
    for plant: Dictionary in _plants:
        var parent: Node3D = plant.source.root
        var local_foot: Vector3 = parent.to_local(visitor.global_position)
        var near_: bool = Vector2(local_foot.x, local_foot.z).length() <= float(plant.radius) + Visitor.RADIUS + 0.2
        if not is_instance_valid(plant.root):
            if not near_:
                continue
            _activate_plant(plant)
        _advance_plant(plant, delta, local_foot, near_)
    _contact_message.visible = unresolved_contacts > failures_before
    _contact_message.text = "Contato parcial: uma folha não conseguiu liberar o corpo nesta posição."

func _critical(position_: Vector3, speed_: Vector3, target_: Vector3, delta: float) -> Array[Vector3]:
    var omega: float = 3.2
    var error: Vector3 = position_ - target_
    var coefficient: Vector3 = speed_ + error * omega
    var decay: float = exp(-omega * delta)
    return [target_ + (error + coefficient * delta) * decay, (speed_ - coefficient * omega * delta) * decay]

func _basis(vector: Vector3) -> Basis:
    var length_: float = vector.length()
    return Basis(vector / length_, length_) if length_ > 0.00000001 else Basis.IDENTITY

func _update_subtree(plant: Dictionary, start: int) -> void:
    var stack: Array[int] = [start]
    while not stack.is_empty():
        var index: int = stack.pop_back()
        var edge: Dictionary = plant.edges[index]
        var p: int = int(edge.parent)
        var a: Vector3 = edge.a if p < 0 else plant.points[p]
        var parent_rotation: Basis = Basis.IDENTITY if p < 0 else plant.rotation[p]
        plant.rotation[index] = parent_rotation * _basis(plant.angle[index])
        plant.points[index] = a + plant.rotation[index] * (Vector3(edge.b) - Vector3(edge.a))
        for child: int in edge.children:
            stack.append(child)

func _project_attachments(plant: Dictionary, foot: Vector3) -> void:
    # The blade cannot free its fixed base by bending. Transfer this residual
    # through connected wood ancestors, never by translating a detached leaf.
    var visited: Dictionary = {}
    for leaf_record: Dictionary in plant.leaves:
        var tip: int = int(leaf_record.parent)
        if visited.has(tip):
            continue
        visited[tip] = true
        var point: Vector3 = plant.points[tip]
        var axis_: Vector3 = Vector3(foot.x, clampf(point.y, foot.y + Visitor.RADIUS, foot.y + Visitor.HEIGHT - Visitor.RADIUS), foot.z)
        var away: Vector3 = point - axis_
        if away.length() >= Visitor.RADIUS + 0.012 or away.length_squared() < 0.00000001:
            continue
        var wanted: Vector3 = axis_ + away.normalized() * (Visitor.RADIUS + 0.016)
        var joint: int = tip
        for iteration: int in 14:
            if joint < 0 or int(plant.edges[joint].parent) < 0:
                break
            var p: int = int(plant.edges[joint].parent)
            var pivot: Vector3 = plant.points[p]
            var actual: Vector3 = Vector3(plant.points[tip]) - pivot
            var desired: Vector3 = wanted - pivot
            var cross_: Vector3 = actual.cross(desired)
            if actual.length_squared() > 0.00000001 and desired.length_squared() > 0.00000001 and cross_.length_squared() > 0.000000000001:
                var turn: float = minf(0.12, atan2(cross_.length(), actual.dot(desired)))
                var world_rotation: Basis = Basis(cross_.normalized(), turn)
                var parent_rotation: Basis = plant.rotation[p]
                var local_rotation: Basis = parent_rotation.transposed() * world_rotation * parent_rotation * _basis(plant.angle[joint])
                var quaternion: Quaternion = local_rotation.get_rotation_quaternion().normalized()
                plant.angle[joint] = quaternion.get_axis() * minf(0.8, quaternion.get_angle())
                plant.speed[joint] = Vector3.ZERO
                _update_subtree(plant, joint)
                point = plant.points[tip]
                axis_ = Vector3(foot.x, clampf(point.y, foot.y + Visitor.RADIUS, foot.y + Visitor.HEIGHT - Visitor.RADIUS), foot.z)
                if point.distance_to(axis_) >= Visitor.RADIUS + 0.012:
                    break
                wanted = axis_ + (point - axis_).normalized() * (Visitor.RADIUS + 0.016)
            joint = p

func _advance_plant(plant: Dictionary, delta: float, foot: Vector3, present: bool) -> void:
    var parent: Node3D = plant.source.root
    var settled_: bool = true
    for index: int in plant.edges.size():
        var edge: Dictionary = plant.edges[index]
        var p: int = int(edge.parent)
        var a: Vector3 = edge.a if p < 0 else plant.points[p]
        var parent_rotation: Basis = Basis.IDENTITY if p < 0 else plant.rotation[p]
        var old_end: Vector3 = plant.points[index]
        var target_: Vector3 = Vector3.ZERO
        if p >= 0 and present:
            var axis_: Vector3 = Vector3(foot.x, clampf(old_end.y, foot.y + Visitor.RADIUS, foot.y + Visitor.HEIGHT - Visitor.RADIUS), foot.z)
            var away: Vector3 = old_end - axis_
            var distance_: float = away.length()
            if distance_ < Visitor.RADIUS + 0.14 and distance_ > 0.000001:
                var normal_: Vector3 = (parent_rotation * (Vector3(edge.b) - Vector3(edge.a))).normalized().cross(away / distance_)
                if normal_.length_squared() > 0.0001:
                    var segment_weight: float = clampf(Vector3(edge.a).distance_to(edge.b) / 0.15, 0.0, 1.0)
                    target_ = normal_.normalized() * clampf((Visitor.RADIUS + 0.14 - distance_) / 0.14, 0.0, 1.0) * 0.28 * segment_weight
        var next: Array[Vector3] = _critical(plant.angle[index], plant.speed[index], target_, delta)
        plant.angle[index] = next[0]
        plant.speed[index] = next[1]
        var rotation_: Basis = parent_rotation * _basis(next[0])
        var b: Vector3 = a + rotation_ * (Vector3(edge.b) - Vector3(edge.a))
        plant.points[index] = b
        plant.rotation[index] = rotation_
        settled_ = settled_ and next[0].length() < 0.00001 and next[1].length() < 0.00001
        maximum_branch_motion = maxf(maximum_branch_motion, b.distance_to(edge.b))
    if present:
        _project_attachments(plant, foot)
    for index: int in plant.edges.size():
        var edge: Dictionary = plant.edges[index]
        var p: int = int(edge.parent)
        var a: Vector3 = edge.a if p < 0 else plant.points[p]
        var rotation_: Basis = plant.rotation[index]
        maximum_branch_motion = maxf(maximum_branch_motion, Vector3(plant.points[index]).distance_to(edge.b))
        var binding: Dictionary = edge.binding
        var pose: Transform3D = binding.local_pose
        pose = Transform3D(rotation_, a - rotation_ * Vector3(edge.a)) * pose
        var bucket: Dictionary = plant.buckets[binding.owned_node.get_instance_id()]
        bucket.current[int(binding.owned_index)] = pose
    for index: int in plant.leaves.size():
        var leaf_record: Dictionary = plant.leaves[index]
        var binding: Dictionary = leaf_record.binding
        var p: int = int(leaf_record.parent)
        var source_pose: Transform3D = leaf_record.source_pose
        var pose: Transform3D = Transform3D(plant.rotation[p] * source_pose.basis, plant.points[p])
        var world_pose: Transform3D = parent.global_transform * pose
        var world_axis: Vector3 = Vector3(visitor.global_position.x, clampf(world_pose.origin.y, visitor.global_position.y + Visitor.RADIUS, visitor.global_position.y + Visitor.HEIGHT - Visitor.RADIUS), visitor.global_position.z)
        var close_: bool = present and world_pose.origin.distance_to(world_axis) < Visitor.RADIUS + source_pose.basis.z.length() * 1.4 + 0.035
        var bucket: Dictionary = plant.buckets[binding.owned_node.get_instance_id()]
        if close_ and not plant.active_leaves.has(index):
            var leaf: RefCounted = _leaf_script.new()
            if not leaf.setup(bucket.source.multimesh.mesh, bucket.source.material_override, plant.root, world_pose):
                push_error("Could not bind the actual garden leaf surface")
                leaf.release()
            else:
                plant.active_leaves[index] = leaf
        if plant.active_leaves.has(index):
            var leaf: RefCounted = plant.active_leaves[index]
            var result: Dictionary = leaf.advance(delta, world_pose, visitor.global_position, Visitor.RADIUS, Visitor.HEIGHT, present)
            contact_queries += 1
            if not bool(result.ok):
                unresolved_contacts += 1
                if unresolved_examples.size() < 12:
                    unresolved_examples.append({"plant": plant.source.source_plant_id, "leaf": index, "gap": result.gap, "base_gap": result.base_gap, "bend": result.bend})
                if not _reported_unsolved:
                    _reported_unsolved = true
                    last_errors.append("A leaf surface has no solution within its bounded bend; unrestricted paths do not guarantee complete clearance")
                    push_warning(last_errors[-1])
            maximum_leaf_bend = maxf(maximum_leaf_bend, absf(float(result.bend)))
            if not close_ and leaf.settled():
                leaf.release()
                plant.active_leaves.erase(index)
            else:
                pose.basis = Basis(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)
                settled_ = false
        bucket.current[int(binding.owned_index)] = pose
    for bucket: Dictionary in plant.buckets.values():
        var data := PackedFloat32Array()
        data.resize(bucket.current.size() * 12)
        for index: int in bucket.current.size():
            var pose: Transform3D = bucket.current[index]
            for row: int in 3:
                for col: int in 3:
                    data[index * 12 + row * 4 + col] = pose.basis[col][row]
                data[index * 12 + row * 4 + 3] = pose.origin[row]
        bucket.copy.multimesh.buffer = data
        bucket.buffer = data
        if DisplayServer.get_name() == "headless":
            bucket.copy.set_meta("headless_instance_upload", data)
    if not present and settled_:
        _restore_plant(plant)

func audit_contact() -> Dictionary:
    var errors: Array[String] = []
    if not active:
        return {"ok": true, "active": false, "errors": errors}
    errors.append_array(_helper._source_errors("b"))
    errors.append_array(_helper._resource_errors())
    errors.append_array(_helper._root_errors())
    errors.append_array(_helper._coverage_errors())
    var copied: int = 0
    var promoted: int = 0
    var hidden_owned: Dictionary = {}
    for plant: Dictionary in _plants:
        if not is_instance_valid(plant.root):
            continue
        copied += 1
        promoted += plant.active_leaves.size()
        for bucket: Dictionary in plant.buckets.values():
            hidden_owned[bucket.source.get_instance_id()] = true
            if bucket.source.visible or bucket.copy.multimesh.mesh != bucket.source.multimesh.mesh or bucket.copy.material_override != bucket.source.material_override:
                errors.append("Contact source visibility/resource ownership changed")
            if bucket.has("buffer") and _helper._payload(bucket.copy) != bucket.buffer:
                errors.append("Contact native instance upload differs from the integrated pose")
        for index: int in plant.edges.size():
            var edge: Dictionary = plant.edges[index]
            var p: int = int(edge.parent)
            var a: Vector3 = edge.a if p < 0 else plant.points[p]
            if absf(a.distance_to(plant.points[index]) - Vector3(edge.a).distance_to(edge.b)) > 0.00001:
                errors.append("Connected branch length changed")
    for record: Dictionary in _helper._owned:
        var node: MultiMeshInstance3D = record.node
        var expected_properties: Dictionary = record.properties.duplicate()
        expected_properties["visible"] = false if hidden_owned.has(node.get_instance_id()) else bool(record.properties.visible)
        if _helper._properties(node) != expected_properties or node.multimesh != record.mm or _helper._payload(node) != record.buffer or _helper._properties(node.multimesh) != record.mm_properties:
            errors.append("Wind-owned geometry changed outside the delegated visibility field")
    return {"ok": errors.is_empty(), "active": active, "errors": errors, "plants": _plants.size(), "copied_plants": copied, "promoted_leaves": promoted, "contact_queries": contact_queries, "unresolved_contacts": unresolved_contacts, "unresolved_examples": unresolved_examples, "maximum_branch_motion": maximum_branch_motion, "maximum_leaf_bend": maximum_leaf_bend}

func _exit_tree() -> void:
    # Siblings can already be exiting: only restore owned visibility, no audits.
    set_physics_process(false)
    active = false
    for plant: Dictionary in _plants:
        for bucket: Dictionary in plant.buckets.values():
            if is_instance_valid(bucket.source):
                bucket.source.visible = bool(bucket.visible)
    _plants.clear()
    _helper = null
