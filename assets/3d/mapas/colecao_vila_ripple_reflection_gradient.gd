extends RefCounted
## Analytic gain gradient for finite-wall image-source reflection.
## The caller still applies the conservative water mask.
const Reflection = preload("res://assets/3d/mapas/colecao_vila_ripple_reflection.gd")

# x = path length, y = amplitude gain, zw = gradient of amplitude gain.
static func sample(point: Vector2,wall: Dictionary,radius: float) -> Vector4:
	var base := Reflection.sample(point,wall,radius)
	if base.y<=0.0:
		return Vector4.ZERO
	var path: Vector2 = point-Vector2(wall.image)
	var normal: Vector2 = wall.normal
	var length := base.x
	var direction := path/length
	var denominator := path.dot(normal)
	var t := (Vector2(wall.a)-Vector2(wall.image)).dot(normal)/denominator
	var segment: Vector2 = wall.b-wall.a
	var tangent := segment.normalized()
	var hit: Vector2 = Vector2(wall.image)+path*t
	var along := (hit-Vector2(wall.a)).dot(tangent)
	var end_distance := minf(along,segment.length()-along)
	var end_gradient := (t*tangent-normal*(t*path.dot(tangent)/denominator))
	if along>segment.length()*.5:
		end_gradient = -end_gradient
	var end_phase := clampf(end_distance/.025,0.0,1.0)
	var taper := end_phase*end_phase*(3.0-2.0*end_phase)
	var taper_gradient := end_gradient*(6.0*end_phase*(1.0-end_phase)/.025)
	var loss := clampf(float(wall.get("oblique_loss",0.0)),0.0,1.0)
	var cosine := clampf(direction.dot(normal),0.0,1.0)
	var coherent := 1.0-loss*(1.0-cosine)
	var coherent_gradient := (normal-direction*cosine)*(loss/length)
	var attenuation := float(wall.reflectivity)*exp(-2.0*length)
	var gain := base.y*coherent
	var gradient := attenuation*(taper_gradient*coherent+taper*coherent_gradient)-2.0*gain*direction
	return Vector4(length,gain,gradient.x,gradient.y)
