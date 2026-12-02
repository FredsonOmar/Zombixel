extends RefCounted
## Private pure math. Units: metres, seconds; synthetic parameters, not game balance.

static func root_weight(y: float, root_y: float, height: float) -> float:
    assert(is_finite(y) and is_finite(root_y) and is_finite(height) and height > 0.0)
    var t: float = clampf((y - root_y) / height, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

static func bounded(value: Vector2, limit: float) -> Vector2:
    assert(value.is_finite() and is_finite(limit) and limit >= 0.0)
    return value.limit_length(limit)

static func wind_target(time: float, phase: float, amplitude: float, direction: Vector2) -> Vector2:
    assert(is_finite(time) and is_finite(phase) and is_finite(amplitude) and amplitude >= 0.0 and direction.is_finite())
    if amplitude == 0.0 or direction.length_squared() == 0.0:
        return Vector2.ZERO
    # Absolute analytical time; bounded superposition, no accumulated per-frame noise.
    var wave: float = 0.65 * sin(time * 1.7 + phase) + 0.35 * sin(time * 0.61 + phase * 1.3)
    return direction.normalized() * amplitude * wave

static func contact_target(root: Vector3, height: float, actor_foot: Vector3, actor_height: float, radius: float, strength: float) -> Vector2:
    assert(root.is_finite() and actor_foot.is_finite())
    assert(is_finite(height) and is_finite(actor_height) and height > 0.0 and actor_height > 0.0)
    assert(is_finite(radius) and is_finite(strength) and radius > 0.0 and strength >= 0.0)
    var away := Vector2(root.x - actor_foot.x, root.z - actor_foot.z)
    var distance: float = away.length()
    if distance >= radius or strength == 0.0:
        return Vector2.ZERO
    var gap: float = maxf(0.0, maxf(actor_foot.y - (root.y + height), root.y - (actor_foot.y + actor_height)))
    var vertical: float = 1.0 - smoothstep(0.0, 0.25, gap)
    var radial: float = 1.0 - smoothstep(0.0, radius, distance)
    # Smooth through exact center; no unstable normalized zero or arbitrary side flip.
    var soft_core: float = radius * 0.2
    return away / sqrt(away.length_squared() + soft_core * soft_core) * strength * radial * vertical

static func spring_step(offset: Vector2, velocity: Vector2, target: Vector2, omega: float, delta: float, limit: float) -> Dictionary:
    assert(offset.is_finite() and velocity.is_finite() and target.is_finite())
    assert(is_finite(omega) and omega > 0.0 and is_finite(delta) and delta >= 0.0)
    assert(is_finite(limit) and limit >= 0.0)
    if limit == 0.0:
        return {"offset": Vector2.ZERO, "velocity": Vector2.ZERO}
    var goal: Vector2 = bounded(target, limit)
    var error: Vector2 = offset - goal
    var coefficient: Vector2 = velocity + error * omega
    var decay: float = exp(-omega * delta)
    # Exact critically damped solution for a target held over this step.
    var next_offset: Vector2 = goal + (error + coefficient * delta) * decay
    var next_velocity: Vector2 = (velocity - coefficient * omega * delta) * decay
    if next_offset.length() > limit:
        next_offset = bounded(next_offset, limit)
        var normal: Vector2 = next_offset.normalized()
        next_velocity -= normal * maxf(0.0, next_velocity.dot(normal))
    return {"offset": next_offset, "velocity": next_velocity}
