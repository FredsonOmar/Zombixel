extends RefCounted
## Image-source approximation for specular reflection off a straight,
## explicitly supplied rigid wall. Soft/dry shores are not reflectors.
## Coordinates are metres in the horizontal water plane.
const MAX_RADIUS := .45
const MIN_STRENGTH := .001
const EPS := .00001

static func prepare(center: Vector2,a: Vector2,b: Vector2,reflectivity: float) -> Dictionary:
	if not center.is_finite() or not a.is_finite() or not b.is_finite() or not is_finite(reflectivity):
		return {}
	var axis := b-a
	if axis.length_squared()<EPS*EPS or reflectivity<MIN_STRENGTH:
		return {}
	axis = axis.normalized()
	var normal := Vector2(-axis.y,axis.x)
	var distance := (center-a).dot(normal)
	if absf(distance)<EPS or absf(distance)>MAX_RADIUS:
		return {}
	normal *= signf(distance)
	distance = absf(distance)
	return {"image":center-2.0*normal*distance,"a":a,"b":b,"normal":normal,"reflectivity":clampf(reflectivity,0.0,.85),"distance":distance}

## Returns the path length and amplitude multiplier, or zero gain if the
## specular path misses the finite wall or lies on its dry side.
static func sample(point: Vector2,source: Dictionary,radius: float) -> Vector2:
	if source.is_empty() or not point.is_finite() or not is_finite(radius) or radius<0.0:
		return Vector2.ZERO
	var a: Vector2 = source.a
	var b: Vector2 = source.b
	var normal: Vector2 = source.normal
	var image: Vector2 = source.image
	var side := (point-a).dot(normal)
	if side < -EPS:
		return Vector2.ZERO
	var path := point-image
	var length := path.length()
	if length<EPS or length>MAX_RADIUS+.04 or radius+EPS<float(source.distance):
		return Vector2.ZERO
	var denom := path.dot(normal)
	if denom<EPS:
		return Vector2.ZERO
	var t := (a-image).dot(normal)/denom
	if t<0.0 or t>1.0+EPS:
		return Vector2.ZERO
	var hit := image+path*t
	var axis := b-a
	var u := (hit-a).dot(axis)/axis.length_squared()
	if u<0.0 or u>1.0:
		return Vector2.ZERO
	# Taper at the ends to avoid a sudden bright edge in the approximation.
	var end_distance := minf(u,1.0-u)*axis.length()
	var end_gain := smoothstep(0.0,.025,end_distance)
	var gain := float(source.reflectivity)*end_gain*exp(-2.0*length)
	return Vector2(length,gain)
