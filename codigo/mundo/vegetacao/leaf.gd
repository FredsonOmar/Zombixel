extends RefCounted
## Own surface, actual source PBR material; never mutates the shared leaf mesh.
const Local = preload("res://codigo/mundo/vegetacao/local_leaf_response.gd")
const Blade = preload("res://codigo/mundo/vegetacao/blade_response.gd")
const Surface = preload("res://codigo/mundo/vegetacao/surface_contact.gd")
const CANONICAL := Basis(Vector3.RIGHT, Vector3.BACK, Vector3.DOWN)
const MARGIN := 0.0008
const MAX_BEND := 1.35
var node: MeshInstance3D
var _source: Mesh
var _material: Material
var _arrays: Array
var _rest := PackedVector3Array()
var _indices := PackedInt32Array()
var _blade := Blade.new()
var _hinge := PackedFloat32Array([0, 0, 0, 0, 0, 0])
var _prior_position := Vector3.ZERO
var _prior_velocity := Vector3.ZERO
var _world_pose := Transform3D.IDENTITY
var _length: float = 1.0
var _world_length: float = 0.1
var _support: float = 0.1
var _exposure: float = 0.0
var _contact_side: float = 0.0
var _winding: float = 1.0
var _mesh := ArrayMesh.new()

func setup(source_mesh: Mesh, material: Material, parent: Node3D, source_world_pose: Transform3D) -> bool:
    if source_mesh == null or source_mesh.get_surface_count() != 1 or not source_world_pose.is_finite():
        return false
    _source = source_mesh
    _material = material
    _arrays = source_mesh.surface_get_arrays(0).duplicate(true)
    var vertices: PackedVector3Array = _arrays[Mesh.ARRAY_VERTEX]
    if vertices.is_empty():
        return false
    var source_indices: Variant = _arrays[Mesh.ARRAY_INDEX]
    if source_indices is PackedInt32Array and not source_indices.is_empty():
        _indices = source_indices.duplicate()
    else:
        for i in vertices.size():
            _indices.append(i)
    if _indices.size() % 3 != 0:
        return false
    _length = 0.0
    _support = 0.0
    for vertex: Vector3 in vertices:
        _rest.append(CANONICAL.inverse() * vertex)
        _length = maxf(_length, vertex.z)
        _support = maxf(_support, (source_world_pose.basis * vertex).length())
    if _length <= 0.0:
        return false
    _world_length = (source_world_pose.basis * Vector3(0, 0, _length)).length()
    var normals: PackedVector3Array = _arrays[Mesh.ARRAY_NORMAL]
    var a: int = _indices[0]
    var b: int = _indices[1]
    var c: int = _indices[2]
    _winding = signf((vertices[b] - vertices[a]).cross(vertices[c] - vertices[a]).dot(normals[a]))
    if _winding == 0.0:
        return false
    _world_pose = source_world_pose
    _prior_position = source_world_pose.origin
    node = MeshInstance3D.new()
    node.name = "ContactLeaf"
    node.mesh = source_mesh
    node.material_override = material
    node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
    parent.add_child(node)
    node.global_transform = source_world_pose
    return true

func _vertices(bend: float) -> PackedVector3Array:
    var saved: float = _blade.state[0]
    _blade.state[0] = bend
    var deformed: PackedVector3Array = _blade.deform(_rest, _length)
    _blade.state[0] = saved
    var out := PackedVector3Array()
    var hinge: Basis = Basis(Vector3.RIGHT, _hinge[0]) * Basis(Vector3.UP, _hinge[2])
    for vertex: Vector3 in deformed:
        out.append(hinge * (CANONICAL * vertex))
    return out

func _gap(bend: float, foot: Vector3, radius: float, height_: float, stop_below: float = -INF) -> float:
    var axis: Vector3 = Vector3(foot.x, clampf(_world_pose.origin.y, foot.y + radius, foot.y + height_ - radius), foot.z)
    var lower: float = _world_pose.origin.distance_to(axis) - radius - _support
    if lower >= MARGIN:
        return lower
    var points := PackedVector3Array()
    for vertex: Vector3 in _vertices(bend):
        points.append(_world_pose * vertex)
    return Surface.clearance(points, _indices, foot, radius, height_, stop_below)

func advance(delta: float, world_pose: Transform3D, actor_foot: Vector3, radius: float, height_: float, present: bool) -> Dictionary:
    assert(delta > 0.0 and delta <= 0.1)
    var velocity: Vector3 = (world_pose.origin - _prior_position) / delta
    var acceleration: Vector3 = (velocity - _prior_velocity) / delta
    _prior_position = world_pose.origin
    _prior_velocity = velocity
    _world_pose = world_pose
    var orientation: Basis = world_pose.basis.orthonormalized()
    var inverse_orientation := orientation.inverse()
    var local_velocity: Vector3 = CANONICAL.inverse() * (inverse_orientation * velocity)
    var local_acceleration: Vector3 = CANONICAL.inverse() * (inverse_orientation * acceleration)
    var gap: float = _gap(_blade.state[0], actor_foot, radius, height_) if present else INF
    if present and gap < 0.15:
        _exposure = maxf(_exposure, clampf(1.0 - gap / 0.15, 0.0, 1.0))
    _hinge = Local.step(_hinge, local_velocity, local_acceleration, _exposure, _world_length, Vector3.UP, delta)
    if absf(_blade.state[0]) > 0.55 or absf(_blade.state[1]) > 2.0:
        _blade.state[1] *= exp(-12.0 * delta)
    _blade.advance(local_acceleration.z * (0.16 + 0.84 * _exposure), delta)
    _blade.state[0] = clampf(_blade.state[0], -MAX_BEND, MAX_BEND)
    var selected: float = _blade.state[0]
    var solved: bool = true
    if present:
        gap = _gap(selected, actor_foot, radius, height_)
        if gap < MARGIN:
            if _contact_side == 0.0:
                # Source-normal side selected only on the first contact in this episode.
                var normal_: Vector3 = orientation.y
                _contact_side = 1.0 if normal_.dot(world_pose.origin - actor_foot - Vector3.UP * clampf(world_pose.origin.y - actor_foot.y, radius, height_ - radius)) < 0.0 else -1.0
            solved = false
            var lower: float = selected
            for i in range(1, 17):
                var upper: float = lerpf(selected, _contact_side * MAX_BEND, float(i) / 16.0)
                if _gap(upper, actor_foot, radius, height_, MARGIN) >= MARGIN:
                    for search: int in 12:
                        var middle: float = (lower + upper) * 0.5
                        if _gap(middle, actor_foot, radius, height_, MARGIN) >= MARGIN:
                            upper = middle
                        else:
                            lower = middle
                    selected = upper
                    solved = true
                    break
                lower = upper
            if not solved:
                # The arbitrary 3D garden orientation can make the initial
                # source-normal guess infeasible. Change side only after an
                # actual failed surface search, never from frame/index noise.
                lower = selected
                var alternative_side: float = -_contact_side
                for i in range(1, 17):
                    var upper: float = lerpf(selected, alternative_side * MAX_BEND, float(i) / 16.0)
                    if _gap(upper, actor_foot, radius, height_, MARGIN) >= MARGIN:
                        for search: int in 12:
                            var middle: float = (lower + upper) * 0.5
                            if _gap(middle, actor_foot, radius, height_, MARGIN) >= MARGIN:
                                upper = middle
                            else:
                                lower = middle
                        selected = upper
                        _contact_side = alternative_side
                        solved = true
                        break
                    lower = upper
            if not solved:
                # A generic garden leaf can point inward in any azimuth. A
                # blade-only pitch is insufficient even with a free base;
                # project the existing petiole DOFs too, without detaching it.
                var saved_hinge: PackedFloat32Array = _hinge.duplicate()
                for magnitude: float in [0.20, 0.40, 0.65, 0.90, 1.15, 1.35]:
                    for candidate: Vector2 in [Vector2(0, magnitude), Vector2(0, -magnitude), Vector2(magnitude, 0), Vector2(-magnitude, 0), Vector2(magnitude, magnitude), Vector2(magnitude, -magnitude), Vector2(-magnitude, magnitude), Vector2(-magnitude, -magnitude)]:
                        _hinge[0] = candidate.x
                        _hinge[2] = candidate.y
                        var candidate_gap: float = _gap(selected, actor_foot, radius, height_, MARGIN)
                        if candidate_gap >= MARGIN:
                            _hinge[1] = 0.0
                            _hinge[3] = 0.0
                            solved = true
                            break
                    if solved:
                        break
                if not solved:
                    _hinge = saved_hinge
            if solved:
                _blade.state[0] = selected
                _blade.state[1] = 0.0
            else:
                # Keep bounded visible deformation, but expose true infeasibility.
                _blade.state[0] = _contact_side * MAX_BEND
                selected = _blade.state[0]
            gap = _gap(selected, actor_foot, radius, height_)
    elif settled():
        _contact_side = 0.0
    _upload(_vertices(selected))
    node.global_transform = world_pose
    var axis: Vector3 = Vector3(actor_foot.x, clampf(world_pose.origin.y, actor_foot.y + radius, actor_foot.y + height_ - radius), actor_foot.z)
    return {"ok": solved and (not present or gap >= MARGIN - 0.00002), "gap": gap, "contact": present and gap <= MARGIN + 0.00002, "bend": selected, "hinge": _hinge[0], "base_gap": world_pose.origin.distance_to(axis) - radius}

func _upload(vertices: PackedVector3Array) -> void:
    var arrays: Array = _arrays.duplicate(true)
    var normals := PackedVector3Array()
    normals.resize(vertices.size())
    var tangents := PackedFloat32Array()
    tangents.resize(vertices.size() * 4)
    var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
    var tangent_vectors: Array[Vector3] = []
    tangent_vectors.resize(vertices.size())
    tangent_vectors.fill(Vector3.ZERO)
    var bitangent_vectors: Array[Vector3] = tangent_vectors.duplicate()
    for face: int in range(0, _indices.size(), 3):
        var a: int = _indices[face]
        var b: int = _indices[face + 1]
        var c: int = _indices[face + 2]
        var e1: Vector3 = vertices[b] - vertices[a]
        var e2: Vector3 = vertices[c] - vertices[a]
        var normal_: Vector3 = e1.cross(e2) * _winding
        var u1: Vector2 = uv[b] - uv[a]
        var u2: Vector2 = uv[c] - uv[a]
        var determinant: float = u1.x * u2.y - u1.y * u2.x
        var tangent := Vector3.RIGHT
        var bitangent := Vector3.BACK
        if absf(determinant) > 0.0000000001:
            tangent = (e1 * u2.y - e2 * u1.y) / determinant
            bitangent = (e2 * u1.x - e1 * u2.x) / determinant
        for index: int in [a, b, c]:
            normals[index] += normal_
            tangent_vectors[index] += tangent
            bitangent_vectors[index] += bitangent
    for i in vertices.size():
        normals[i] = normals[i].normalized()
        var tangent: Vector3 = (tangent_vectors[i] - normals[i] * normals[i].dot(tangent_vectors[i])).normalized()
        if tangent.length_squared() < 0.5:
            tangent = normals[i].cross(Vector3.UP).normalized()
            if tangent.length_squared() < 0.5:
                tangent = normals[i].cross(Vector3.RIGHT).normalized()
        tangents[i * 4] = tangent.x
        tangents[i * 4 + 1] = tangent.y
        tangents[i * 4 + 2] = tangent.z
        tangents[i * 4 + 3] = -1.0 if normals[i].cross(tangent).dot(bitangent_vectors[i]) < 0.0 else 1.0
        assert(vertices[i].is_finite() and normals[i].is_finite() and tangent.is_finite())
    arrays[Mesh.ARRAY_VERTEX] = vertices
    arrays[Mesh.ARRAY_NORMAL] = normals
    arrays[Mesh.ARRAY_TANGENT] = tangents
    _mesh.clear_surfaces()
    _mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
    _mesh.surface_set_material(0, _source.surface_get_material(0))
    node.mesh = _mesh

func settled() -> bool:
    for value in _blade.state:
        if absf(value) > 0.0001:
            return false
    for value in _hinge:
        if absf(value) > 0.0001:
            return false
    return true

func reset() -> void:
    _blade.reset()
    _hinge.fill(0.0)
    _prior_velocity = Vector3.ZERO
    _contact_side = 0.0
    if is_instance_valid(node):
        node.mesh = _source

func release() -> void:
    if is_instance_valid(node):
        node.free()
    node = null
