extends RefCounted
## Exact distance for capsule axis versus the complete source triangles.
## Includes face interiors; testing only vertices would miss crossings.
static func point_triangle(p: Vector3, a: Vector3, b: Vector3, c: Vector3) -> Vector3:
    var ab: Vector3 = b - a
    var ac: Vector3 = c - a
    var ap: Vector3 = p - a
    var d1: float = ab.dot(ap)
    var d2: float = ac.dot(ap)
    if d1 <= 0.0 and d2 <= 0.0:
        return a
    var bp: Vector3 = p - b
    var d3: float = ab.dot(bp)
    var d4: float = ac.dot(bp)
    if d3 >= 0.0 and d4 <= d3:
        return b
    var vc: float = d1 * d4 - d3 * d2
    if vc <= 0.0 and d1 >= 0.0 and d3 <= 0.0:
        return a + ab * (d1 / (d1 - d3))
    var cp: Vector3 = p - c
    var d5: float = ab.dot(cp)
    var d6: float = ac.dot(cp)
    if d6 >= 0.0 and d5 <= d6:
        return c
    var vb: float = d5 * d2 - d1 * d6
    if vb <= 0.0 and d2 >= 0.0 and d6 <= 0.0:
        return a + ac * (d2 / (d2 - d6))
    var va: float = d3 * d6 - d5 * d4
    if va <= 0.0 and d4 - d3 >= 0.0 and d5 - d6 >= 0.0:
        return b + (c - b) * ((d4 - d3) / ((d4 - d3) + (d5 - d6)))
    var denominator: float = 1.0 / (va + vb + vc)
    return a + ab * (vb * denominator) + ac * (vc * denominator)

static func segment_triangle(p: Vector3, q: Vector3, a: Vector3, b: Vector3, c: Vector3) -> float:
    var direction: Vector3 = q - p
    var e1: Vector3 = b - a
    var e2: Vector3 = c - a
    var h: Vector3 = direction.cross(e2)
    var determinant: float = e1.dot(h)
    if absf(determinant) > 1.0e-12:
        var inverse: float = 1.0 / determinant
        var s: Vector3 = p - a
        var u: float = inverse * s.dot(h)
        var cross_: Vector3 = s.cross(e1)
        var v: float = inverse * direction.dot(cross_)
        var t: float = inverse * e2.dot(cross_)
        if u >= 0.0 and u <= 1.0 and v >= 0.0 and u + v <= 1.0 and t >= 0.0 and t <= 1.0:
            return 0.0
    var distance_: float = minf(p.distance_to(point_triangle(p, a, b, c)), q.distance_to(point_triangle(q, a, b, c)))
    for edge: PackedVector3Array in [PackedVector3Array([a, b]), PackedVector3Array([b, c]), PackedVector3Array([c, a])]:
        var pair: PackedVector3Array = Geometry3D.get_closest_points_between_segments(p, q, edge[0], edge[1])
        distance_ = minf(distance_, pair[0].distance_to(pair[1]))
    return distance_

# When the caller only needs a threshold comparison, the first face below it is enough.
static func clearance(vertices: PackedVector3Array, indices: PackedInt32Array, foot: Vector3, radius: float, height_: float, stop_below: float = -INF) -> float:
    var p: Vector3 = foot + Vector3.UP * radius
    var q: Vector3 = foot + Vector3.UP * (height_ - radius)
    var gap: float = INF
    for face in range(0, indices.size(), 3):
        gap = minf(gap, segment_triangle(p, q, vertices[indices[face]], vertices[indices[face + 1]], vertices[indices[face + 2]]) - radius)
        if gap < stop_below:
            return gap
    return gap
