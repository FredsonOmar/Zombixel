extends RefCounted
const Spring = preload("res://scripts/vegetation_contact/spring.gd")
const SEGMENTS := 32
var state := PackedFloat64Array([0, 0, 0, 0, 0, 0])

func advance(acceleration: float, delta: float) -> void:
    var target: float = clampf(-acceleration * 0.045, -0.7, 0.7)
    var bend: Vector2 = Spring.hinge_step(state[0], state[1], target, delta, 7.4, 0.25)
    var mode: Vector2 = Spring.hinge_step(state[2], state[3], target * 0.32, delta, 12.0, 0.30)
    var twist: Vector2 = Spring.hinge_step(state[4], state[5], target * 0.28, delta, 9.0, 0.32)
    state = PackedFloat64Array([bend.x, bend.y, mode.x, mode.y, twist.x, twist.y])

func curve(length_: float) -> Dictionary:
    var points := PackedVector3Array([Vector3.ZERO])
    var headings := PackedFloat32Array()
    for i in SEGMENTS:
        var t: float = float(i) / float(SEGMENTS - 1)
        var heading: float = state[0] * pow(t, 1.35) + state[2] * sin(PI * t)
        headings.append(heading)
        points.append(points[-1] + Vector3(0.0, cos(heading), sin(heading)) * (length_ / SEGMENTS))
    return {"points": points, "headings": headings}

func deform(rest: PackedVector3Array, length_: float) -> PackedVector3Array:
    if state[0] == 0.0 and state[2] == 0.0 and state[4] == 0.0:
        return rest.duplicate()
    var data: Dictionary = curve(length_)
    var out := PackedVector3Array()
    for vertex: Vector3 in rest:
        if vertex.y <= length_ / SEGMENTS:
            out.append(vertex)
            continue
        var t: float = clampf(vertex.y / length_, 0.0, 1.0)
        var f: float = t * SEGMENTS
        var index: int = mini(SEGMENTS - 1, int(f))
        var center: Vector3 = data.points[index].lerp(data.points[index + 1], f - index)
        var offset: Vector3 = Basis(Vector3.UP, state[4] * t * t) * Vector3(vertex.x, 0.0, vertex.z)
        out.append(center + Basis(Vector3.RIGHT, data.headings[index]) * offset)
    return out

func reset() -> void:
    state.fill(0.0)
