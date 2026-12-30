extends MultiMeshInstance3D
## Resident patch. Only nearby or recovering tufts receive CPU spring updates.
const Motion = preload("res://codigo/mundo/vegetacao/grass_contact_math.gd")
const Planting = preload("res://codigo/mundo/residencial/residential_layered_planting.gd")
const CELL := 2.0
const GrassClumps = preload("res://assets/residential_quality/plants/grass_medium_02/grass_medium_02_1k.gltf")
static var clumps: Array[Mesh] = []
var detail: MultiMeshInstance3D
var _detail_slots := {}

func _understory() -> void:
    if clumps.is_empty():
        var source := GrassClumps.instantiate()
        for child in source.find_children("*", "MeshInstance3D", true, false):
            clumps.append(child.mesh)
        source.free()
        clumps.sort_custom(func(a: Mesh, b: Mesh) -> bool: return a.surface_get_arrays(0)[Mesh.ARRAY_INDEX].size() < b.surface_get_arrays(0)[Mesh.ARRAY_INDEX].size())
    var kind := posmod(floori(poses[0].origin.x * 0.17 + poses[0].origin.z * 0.13), 2)
    var mat := ShaderMaterial.new()
    mat.shader = preload("res://assets/shaders/grass_understory.gdshader")
    mat.set_shader_parameter("pigment", preload("res://assets/residential_quality/plants/grass_medium_02/textures/grass_medium_02_albedo_alpha_1k.png"))
    mat.set_shader_parameter("relief", preload("res://assets/residential_quality/plants/grass_medium_02/textures/grass_medium_02_nor_gl_1k.jpg"))
    mat.set_shader_parameter("arm", preload("res://assets/residential_quality/plants/grass_medium_02/textures/grass_medium_02_arm_1k.jpg"))
    var box := clumps[kind].get_aabb()
    var width := maxf(box.size.x, box.size.z)
    mat.set_shader_parameter("blade_scale", Vector3(0.78 / width, 0.48 / box.size.y, 0.78 / width))
    mat.set_shader_parameter("root_bound", 0.63)
    # Break each 128 m field into tight groups for frustum and distance culling.
    var groups := {}
    for i in poses.size():
        var root := poses[i].origin
        var cover := sin(root.x * 0.43) * cos(root.z * 0.53)
        if i % 3 == 2 and cover < 0.25:
            continue
        var cell := Vector2i(floori(root.x / 12.0), floori(root.z / 12.0))
        if not groups.has(cell):
            groups[cell] = []
        groups[cell].append(i)
    for indices: Array in groups.values():
        var mm := MultiMesh.new()
        mm.transform_format = MultiMesh.TRANSFORM_3D
        mm.use_custom_data = true
        mm.mesh = clumps[kind]
        mm.instance_count = indices.size()
        var bounds := AABB(poses[indices[0]].origin, Vector3.ZERO)
        for j in indices.size():
            var index: int = indices[j]
            mm.set_instance_transform(j, poses[index])
            _detail_slots[index] = [mm,j]
            bounds = bounds.expand(poses[index].origin)
        mm.custom_aabb = bounds.grow(1.5)
        var batch := MultiMeshInstance3D.new()
        batch.name = "CapimMedio"
        batch.multimesh = mm
        batch.visibility_range_end = 48.0
        batch.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
        batch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        batch.material_override = mat
        add_child(batch)
        detail = batch

func set_weather(state: Vector3) -> void:
    material_override.set_shader_parameter("weather", state)
    detail.material_override.set_shader_parameter("weather", state)

func _sync_detail(i: int) -> void:
    if not _detail_slots.has(i):
        return
    var slot: Array = _detail_slots[i]
    var offset := i * 20 + 16
    slot[0].set_instance_custom_data(slot[1],Color(_payload[offset],_payload[offset+1],_payload[offset+2],0.0))

var poses: Array[Transform3D] = []
var colors: Array[Color] = []
var offsets: Array[Vector2] = []
var velocities: Array[Vector2] = []
var _cells: Dictionary = {}
var _active: Dictionary = {}
var steps: int = 0
var peak_angle: float = 0.0
var changed_tufts: int = 0
var _payload := PackedFloat32Array()
var _capsules_cleared := false
var _contact_samples: Array[Dictionary] = []
var _root_bound: float = 0.0
var _compression: Array[float] = []
var anchor_conflicts: int = 0
var _root_edges: Array[PackedVector3Array] = []

func configure(source_poses: Array[Transform3D], source_colors: Array[Color]) -> void:
    assert(source_poses.size() == source_colors.size() and not source_poses.is_empty())
    poses.assign(source_poses)
    colors.assign(source_colors)
    var mm := MultiMesh.new()
    mm.transform_format = MultiMesh.TRANSFORM_3D
    mm.use_colors = true
    mm.use_custom_data = true
    mm.mesh = Planting.new()._grass_mesh()
    var vertices: PackedVector3Array = mm.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
    for vertex in vertices:
        if vertex.y == 0.0:
            _root_bound = maxf(_root_bound,Vector2(vertex.x,vertex.z).length())
    for face in range(0,vertices.size(),3):
        var edge := PackedVector3Array()
        for corner in 3:
            if vertices[face+corner].y==0.0: edge.append(vertices[face+corner])
        if edge.size()==2: _root_edges.append(edge)
    mm.instance_count = poses.size()
    _payload.resize(poses.size() * 20)
    var low := Vector3(INF, INF, INF)
    var high := Vector3(-INF, -INF, -INF)
    for i in poses.size():
        offsets.append(Vector2.ZERO)
        velocities.append(Vector2.ZERO)
        _compression.append(0.0)
        for row in 3:
            for col in 3:
                _payload[i * 20 + row * 4 + col] = poses[i].basis[col][row]
            _payload[i * 20 + row * 4 + 3] = poses[i].origin[row]
        var color_: Color = colors[i]
        for channel in 4:
            _payload[i * 20 + 12 + channel] = color_[channel]
        var key := Vector2i(floori(poses[i].origin.x / CELL), floori(poses[i].origin.z / CELL))
        if not _cells.has(key):
            _cells[key] = []
        _cells[key].append(i)
        var box: AABB = poses[i] * mm.mesh.get_aabb()
        low = low.min(box.position - Vector3.ONE)
        high = high.max(box.end + Vector3.ONE)
    mm.buffer = _payload
    mm.custom_aabb = AABB(low, high - low)
    multimesh = mm
    var material := ShaderMaterial.new()
    material.shader = preload("res://assets/shaders/grass_contact.gdshader")
    material.set_shader_parameter("root_bound",_root_bound)
    material_override = material
    gi_mode = GeometryInstance3D.GI_MODE_DISABLED
    custom_aabb = mm.custom_aabb
    _understory()
    _capsules_cleared = false
    if DisplayServer.get_name() == "headless":
        set_meta("headless_instance_upload", _payload.duplicate())

func _sync_capsules(samples: Array[Dictionary]) -> void:
    if _capsules_cleared and samples.is_empty():
        return
    _contact_samples.assign(samples)
    var feet := PackedVector4Array()
    var heights := PackedFloat32Array()
    for i in 8:
        if i < samples.size():
            var foot: Vector3 = samples[i].foot
            feet.append(Vector4(foot.x,foot.y,foot.z,float(samples[i].radius)))
            heights.append(float(samples[i].height))
        else:
            feet.append(Vector4.ZERO)
            heights.append(0.0)
    material_override.set_shader_parameter("capsule_count",samples.size())
    material_override.set_shader_parameter("capsule_feet",feet)
    material_override.set_shader_parameter("capsule_heights",heights)
    detail.material_override.set_shader_parameter("capsule_count",samples.size())
    detail.material_override.set_shader_parameter("capsule_feet",feet)
    detail.material_override.set_shader_parameter("capsule_heights",heights)
    _capsules_cleared = samples.is_empty()

func advance(delta: float, samples: Array[Dictionary]) -> void:
    if delta <= 0.0 or not is_finite(delta):
        return
    assert(samples.size() <= 8, "Grass capsule uniform capacity exceeded")
    _sync_capsules(samples)
    var local_samples: Array[Dictionary] = []
    for sample: Dictionary in samples:
        var converted: Dictionary = sample.duplicate()
        converted.foot = to_local(sample.foot)
        converted.velocity = global_basis.inverse() * Vector3(sample.velocity)
        local_samples.append(converted)
        var foot: Vector3 = converted.foot
        var center := Vector2i(floori(foot.x / CELL), floori(foot.z / CELL))
        var reach: int = ceili((float(sample.radius) + Motion.REACH + 0.15) / CELL)
        for x in range(center.x - reach, center.x + reach + 1):
            for z in range(center.y - reach, center.y + reach + 1):
                for i: int in _cells.get(Vector2i(x, z), []):
                    _active[i] = true
    var touched: int = 0
    anchor_conflicts = 0
    var updated := false
    var decay := exp(-Motion.OMEGA * delta) if not _active.is_empty() else 1.0
    for i: int in _active.keys():
        var target_: Vector2 = Motion.target(poses[i].origin, poses[i].basis.y.length() * 0.9, local_samples, offsets[i])
        var next: Array[Vector2] = Motion.step(offsets[i], velocities[i], target_, delta)
        var previous_offset := offsets[i]
        offsets[i] = next[0]
        velocities[i] = next[1]
        var world_pose: Transform3D = global_transform * poses[i]
        for sample: Dictionary in samples:
            var foot: Vector3 = sample.foot
            var radius: float = sample.radius
            if world_pose.origin.y <= foot.y or world_pose.origin.y >= foot.y+float(sample.height): continue
            if Vector2(world_pose.origin.x-foot.x,world_pose.origin.z-foot.z).length() > radius+_root_bound*2.0: continue
            for edge in _root_edges:
                var pair: PackedVector3Array = Geometry3D.get_closest_points_between_segments(foot+Vector3.UP*radius,foot+Vector3.UP*(float(sample.height)-radius),world_pose*edge[0],world_pose*edge[1])
                if pair[0].distance_to(pair[1]) < radius-0.000001:
                    anchor_conflicts += 1
                    break
        var tip: Vector3 = world_pose * Motion.deform(Vector3(0,0.8,0),offsets[i])
        var bound: float = _root_bound*maxf(world_pose.basis.x.length(),world_pose.basis.z.length())
        var constrained: Vector3 = Motion.exclude_capsules(tip,world_pose.origin,bound,world_pose.basis.y.length()*0.9,_contact_samples)
        var height_: float = tip.y-world_pose.origin.y
        var compressed: float = clampf((tip.y-constrained.y)/maxf(height_,0.00001),0.0,1.0)
        _compression[i] = maxf(compressed,_compression[i] * decay)
        if _compression[i]<0.00001: _compression[i]=0.0
        if target_ == Vector2.ZERO and next[0].length_squared() < 0.0000000001 and next[1].length_squared() < 0.0000000001 and _compression[i]==0.0:
            offsets[i] = Vector2.ZERO
            velocities[i] = Vector2.ZERO
            _active.erase(i)
        var angle := offsets[i].length()
        peak_angle = maxf(peak_angle, angle)
        if angle > 0.001 or _compression[i]>0.001:
            touched += 1
        # Nearby cells also include stationary tufts. Only upload changed bends or compression.
        if offsets[i] == previous_offset and _compression[i] == _payload[i * 20 + 18]:
            continue
        updated = true
        var local_direction: Vector3 = poses[i].basis.orthonormalized().inverse() * Vector3(offsets[i].x, 0.0, offsets[i].y)
        _payload[i * 20 + 16] = local_direction.x
        _payload[i * 20 + 17] = local_direction.z
        _payload[i * 20 + 18] = _compression[i]
        _sync_detail(i)
    if updated:
        multimesh.buffer = _payload
        if DisplayServer.get_name() == "headless":
            set_meta("headless_instance_upload", _payload.duplicate())
    changed_tufts = touched
    steps += 1

func reset_contact() -> void:
    _sync_capsules([])
    anchor_conflicts = 0
    for i in poses.size():
        offsets[i] = Vector2.ZERO
        velocities[i] = Vector2.ZERO
        _payload[i * 20 + 16] = 0.0
        _payload[i * 20 + 17] = 0.0
        _payload[i * 20 + 18] = 0.0
        _compression[i] = 0.0
        _sync_detail(i)
    multimesh.buffer = _payload
    if DisplayServer.get_name() == "headless":
        set_meta("headless_instance_upload", _payload.duplicate())
    _active.clear()
    changed_tufts = 0
    peak_angle = 0.0

func rendered_vertex(index: int, vertex: Vector3) -> Vector3:
    var bend := Vector2(_payload[index * 20 + 16], _payload[index * 20 + 17])
    var local_point: Vector3 = Motion.deform(vertex,bend)
    local_point.y *= 1.0-_payload[index * 20 + 18]
    var point: Vector3 = global_transform * (poses[index] * local_point)
    if vertex.y <= 0.0: return point
    var world_pose: Transform3D = global_transform * poses[index]
    var width: float = maxf(world_pose.basis.x.length(),world_pose.basis.z.length())
    return Motion.exclude_capsules(point,world_pose.origin,_root_bound*width,world_pose.basis.y.length()*0.9,_contact_samples)
