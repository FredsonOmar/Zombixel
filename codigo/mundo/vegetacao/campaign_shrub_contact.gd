extends Node3D
## Existing connected-wood/local-leaf solver adapted to real campaign capsules.
## The source residential controller and its visitor remain unchanged.
const Builder = preload("res://codigo/mundo/residencial/residential_garden_structure.gd")
const RenderProperties = preload("res://codigo/mundo/residencial/residential_garden_wind.gd").RENDER_PROPERTIES
const CONTACT_HYSTERESIS := 0.05 # Local metres, applied only after the reach check.
var template_id:int=-1
var plant:Dictionary={}
var contact_queries:int=0
var unresolved_contacts:int=0
var maximum_branch_motion:float=0.0
var maximum_leaf_bend:float=0.0
var unresolved_examples:Array[Dictionary]=[]
var last_errors:Array[String]=[]
var _reported_unsolved:bool=false
var _leaf_script = preload("res://codigo/mundo/vegetacao/leaf.gd")
var contact_radius:float=0.24
var contact_height:float=0.8
var contact_foot:Vector3=Vector3.ZERO
var last_sample:Dictionary={}

const Weather = preload("res://codigo/mundo/vegetacao/foliage_weather.gd")
var weather_materials := {}
var sight := {}

func configure(template:Dictionary) -> void:
    var bounds := AABB()
    template_id=int(template.id)
    plant={"source":{"root":self,"source_plant_id":template_id},"edges":[],"leaves":[],"buckets":{},"root":null,"angle":[],"speed":[],"points":[],"rotation":[],"active_leaves":{},"radius":template.radius}
    var sources:Dictionary={}
    for key:String in template.buckets:
        var source:Dictionary=template.buckets[key]
        var poses:Array[Transform3D]=[]
        poses.assign(source.poses)
        if not weather_materials.has(source.material):
            weather_materials[source.material] = Weather.canopy(source.material, global_position)
        var node: MultiMeshInstance3D = Builder._batch(self,key,source.mesh,poses,weather_materials[source.material])
        node.extra_cull_margin = 0.25
        if not template.has("sight_bounds"):
            var mesh_box: AABB = source.mesh.get_aabb()
            for pose in poses:
                var part := pose * mesh_box
                bounds = bounds.merge(part) if bounds.has_surface() else part
        sources[key]=node.get_instance_id()
        plant.buckets[node.get_instance_id()]={"source":node,"poses":poses,"current":[],"copy":null,"visible":true}
    if not template.has("sight_bounds"):
        template.sight_bounds = bounds.grow(0.06)
    sight = {"shrub": self, "bounds": template.sight_bounds, "fade": 0.0}
    for source:Dictionary in template.edges:
        var edge:Dictionary=source.duplicate(true)
        var bucket:Dictionary=plant.buckets[sources[source.bucket]]
        edge.binding={"local_pose":source.local_pose,"owned_node":bucket.source,"owned_index":source.index}
        plant.edges.append(edge)
        plant.angle.append(Vector3.ZERO)
        plant.speed.append(Vector3.ZERO)
        plant.points.append(Vector3(edge.b))
        plant.rotation.append(Basis.IDENTITY)
    for source:Dictionary in template.leaves:
        var bucket:Dictionary=plant.buckets[sources[source.bucket]]
        plant.leaves.append({"parent":source.parent,"source_pose":source.source_pose,"binding":{"local_pose":source.source_pose,"owned_node":bucket.source,"owned_index":source.index}})

func advance_samples(delta:float,samples:Array[Dictionary]) -> void:
    if delta<=0.0:return
    var previous_id: String = last_sample.get("id", "")
    var previous_index := -1
    var previous_edge_distance := INF
    var nearest_edge := INF
    var selected_index := -1
    for i in samples.size():
        var sample: Dictionary = samples[i]
        var p: Vector3 = to_local(sample.foot)
        var edge_distance: float = Vector2(p.x, p.z).length() - float(sample.radius)
        if edge_distance > float(plant.radius) + 0.2:
            continue
        if edge_distance < nearest_edge:
            nearest_edge = edge_distance
            selected_index = i
        if not previous_id.is_empty() and sample.get("id", "") == previous_id:
            previous_index = i
            previous_edge_distance = edge_distance
    # Prefer the same survivor, but always use this tick's capsule and position.
    if previous_index >= 0 and previous_edge_distance <= nearest_edge + CONTACT_HYSTERESIS:
        selected_index = previous_index
    var near_ := selected_index >= 0
    if not near_:
        last_sample.clear()
        if not is_instance_valid(plant.root):
            return
    else:
        if not is_instance_valid(plant.root):
            _activate_plant(plant)
        var selected: Dictionary = samples[selected_index]
        contact_foot=selected.foot
        contact_radius=float(selected.radius)
        contact_height=float(selected.height)
        last_sample=selected.duplicate()
    _advance_plant(plant,delta,to_local(contact_foot),near_)

func promoted_leaves() -> int:return plant.active_leaves.size()

func connectivity_error() -> float:
    var error_:float=0.0
    for i in plant.edges.size():
        var edge:Dictionary=plant.edges[i]
        var p:int=int(edge.parent)
        var a:Vector3=edge.a if p<0 else plant.points[p]
        error_=maxf(error_,absf(a.distance_to(plant.points[i])-Vector3(edge.a).distance_to(edge.b)))
    return error_

func _exit_tree() -> void:
    if plant.is_empty():return
    for leaf:RefCounted in plant.active_leaves.values():leaf.release()
    plant.active_leaves.clear()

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
        for property: String in RenderProperties:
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
        var axis_: Vector3 = Vector3(foot.x, clampf(point.y, foot.y + contact_radius, foot.y + contact_height - contact_radius), foot.z)
        var away: Vector3 = point - axis_
        if away.length() >= contact_radius + 0.012 or away.length_squared() < 0.00000001:
            continue
        var wanted: Vector3 = axis_ + away.normalized() * (contact_radius + 0.016)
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
                axis_ = Vector3(foot.x, clampf(point.y, foot.y + contact_radius, foot.y + contact_height - contact_radius), foot.z)
                if point.distance_to(axis_) >= contact_radius + 0.012:
                    break
                wanted = axis_ + (point - axis_).normalized() * (contact_radius + 0.016)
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
            var axis_: Vector3 = Vector3(foot.x, clampf(old_end.y, foot.y + contact_radius, foot.y + contact_height - contact_radius), foot.z)
            var away: Vector3 = old_end - axis_
            var distance_: float = away.length()
            if distance_ < contact_radius + 0.14 and distance_ > 0.000001:
                var normal_: Vector3 = (parent_rotation * (Vector3(edge.b) - Vector3(edge.a))).normalized().cross(away / distance_)
                if normal_.length_squared() > 0.0001:
                    var segment_weight: float = clampf(Vector3(edge.a).distance_to(edge.b) / 0.15, 0.0, 1.0)
                    target_ = normal_.normalized() * clampf((contact_radius + 0.14 - distance_) / 0.14, 0.0, 1.0) * 0.28 * segment_weight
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
        var world_axis: Vector3 = Vector3(contact_foot.x, clampf(world_pose.origin.y, contact_foot.y + contact_radius, contact_foot.y + contact_height - contact_radius), contact_foot.z)
        var close_: bool = present and world_pose.origin.distance_to(world_axis) < contact_radius + source_pose.basis.z.length() * 1.4 + 0.035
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
            var result: Dictionary = leaf.advance(delta, world_pose, contact_foot, contact_radius, contact_height, present)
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

