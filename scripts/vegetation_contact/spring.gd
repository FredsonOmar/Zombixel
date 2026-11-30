extends RefCounted
## Exact damped hinge equation from the approved isolated response.
static func hinge_step(offset: float, speed: float, target: float, delta: float, omega: float, damping: float) -> Vector2:
    var rate: float = omega * damping
    var frequency: float = omega * sqrt(1.0 - damping * damping)
    var error: float = offset - target
    var b: float = (speed + rate * error) / frequency
    var cosine: float = cos(frequency * delta)
    var sine: float = sin(frequency * delta)
    var decay: float = exp(-rate * delta)
    var y: float = error * cosine + b * sine
    return Vector2(target + y * decay, decay * ((-error * frequency * sine + b * frequency * cosine) - rate * y))
