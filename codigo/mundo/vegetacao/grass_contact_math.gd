extends RefCounted
## Visual grass bending only: no forces/collision changes on the character.
const MAX_ANGLE := 1.25
const OMEGA := 9.0
const REACH := 0.55

static func step(offset: Vector2, velocity: Vector2, target: Vector2, delta: float) -> Array[Vector2]:
    var error: Vector2 = offset - target
    var coefficient: Vector2 = velocity + error * OMEGA
    var decay: float = exp(-OMEGA * delta)
    return [target + (error + coefficient * delta) * decay, (velocity - coefficient * OMEGA * delta) * decay]

static func target(root_: Vector3, tuft_height: float, samples: Array[Dictionary], previous: Vector2) -> Vector2:
    var selected := Vector2.ZERO
    for sample: Dictionary in samples:
        var foot: Vector3 = sample.foot
        var radius: float = float(sample.radius)
        var height_: float = float(sample.height)
        if foot.y + height_ <= root_.y or foot.y >= root_.y + tuft_height:
            continue
        var away := Vector2(root_.x - foot.x, root_.z - foot.z)
        var distance_: float = away.length()
        var direction: Vector2
        if distance_ > 0.00001:
            direction = away / distance_
        else:
            var movement: Vector3 = sample.velocity
            direction = Vector2(movement.x, movement.z).normalized()
            if direction == Vector2.ZERO:
                direction = previous.normalized()
        var weight: float = clampf(1.0 - maxf(0.0, distance_ - radius) / REACH, 0.0, 1.0)
        weight = weight * weight * (3.0 - 2.0 * weight)
        var candidate: Vector2 = direction * MAX_ANGLE * weight
        if candidate.length_squared() > selected.length_squared():
            selected = candidate
    return selected

static func deform(vertex: Vector3, bend: Vector2) -> Vector3:
    # Same circular centerline as the GPU; the entire y=0 plane stays fixed.
    var angle: float = bend.length()
    if angle < 0.00001 or vertex.y <= 0.0:
        return vertex
    var direction: Vector2 = bend / angle
    var theta: float = angle * vertex.y
    var displacement: float = (1.0 - cos(theta)) / angle
    return Vector3(vertex.x + direction.x * displacement, sin(theta) / angle, vertex.z + direction.y * displacement)

static func exclude_capsules(point: Vector3, root_: Vector3, root_bound: float, tuft_height: float, samples: Array[Dictionary]) -> Vector3:
    # All vertices of a tuft use the SAME supporting plane. Thus triangle
    # interiors also stay on the outside, unlike per-vertex sphere projection.
    var nearby: int = 0
    var bottom: float = INF
    for sample: Dictionary in samples:
        var foot: Vector3 = sample.foot
        if root_.y >= foot.y+float(sample.height) or root_.y+tuft_height <= foot.y: continue
        if Vector2(root_.x-foot.x,root_.z-foot.z).length()>float(sample.radius)+tuft_height+root_bound: continue
        nearby += 1
        bottom = minf(bottom,foot.y)
    if nearby>1:
        # One common half-space avoids conflicting sequential projections.
        point.y = minf(point.y,bottom)
        return point
    for sample: Dictionary in samples:
        var foot: Vector3 = sample.foot
        var radius: float = sample.radius
        if root_.y >= foot.y + float(sample.height) or root_.y + tuft_height <= foot.y:
            continue
        var away := Vector2(root_.x-foot.x,root_.z-foot.z)
        if away.length()>radius+tuft_height+root_bound: continue
        var direction: Vector2 = away.normalized()
        var reach: float = maxf(0.0,away.length()-root_bound)
        var normal := Vector3(direction.x*reach,-radius,direction.y*reach).normalized()
        var center: Vector3 = foot+Vector3.UP*radius
        var distance_: float = normal.dot(point-center)
        if distance_ < radius:
            point += normal*(radius-distance_)
    return point
