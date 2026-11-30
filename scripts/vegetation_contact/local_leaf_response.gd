extends RefCounted
const Response = preload("res://scripts/vegetation_contact/spring.gd")
## Approved local attachment inertia; no random/index phase.
static func step(state: PackedFloat32Array, velocity: Vector3, acceleration: Vector3, exposure: float, length_: float, direction: Vector3, delta: float) -> PackedFloat32Array:
    var gain: float = (0.16 + 0.84 * pow(exposure, 0.7)) * clampf(length_ / 0.16, 0.50, 1.6)
    var normal_: float = (-acceleration.z * 0.065 - velocity.z * 0.32) * gain
    var flap: float = clampf(normal_, -0.66, 0.66)
    var side_: Vector3 = Vector3(-direction.y, direction.x, 0.0)
    var sweep: float = clampf((-acceleration.dot(side_) * 0.035 - velocity.dot(side_) * 0.18 + normal_ * direction.x * 0.42) * gain, -0.38, 0.38)
    var lag: float = 0.02 + length_ * 0.8 + absf(direction.y) * 0.1
    var alpha_: float = 1.0 - exp(-delta / lag)
    flap = state[4] + (flap - state[4]) * alpha_
    sweep = state[5] + (sweep - state[5]) * alpha_
    var omega: float = maxf(4.3, clampf(1.25 / length_, 4.7, 14.0) * (0.45 + 1.25 * absf(direction.x)))
    var damping: float = 0.28 + 0.02 * absf(direction.y)
    var p: Vector2 = Response.hinge_step(state[0], state[1], flap * 2.2, delta, omega, damping)
    var r: Vector2 = Response.hinge_step(state[2], state[3], sweep * 1.4, delta, omega * 0.77, damping + 0.10)
    p.x = clampf(p.x, -0.98, 0.98)
    r.x = clampf(r.x, -0.50, 0.50)
    if absf(p.x) >= 0.98 and p.x * p.y > 0.0:
        p.y = 0.0
    if absf(r.x) >= 0.50 and r.x * r.y > 0.0:
        r.y = 0.0
    return PackedFloat32Array([p.x, p.y, r.x, r.y, flap, sweep])
