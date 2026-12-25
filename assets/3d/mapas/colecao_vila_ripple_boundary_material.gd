extends RefCounted
## V67: explicit boundary material response for the cosmetic reflection adapter.
## Coefficients are artistic defaults, not measured material constants.
## Dry/soft shores are absorbing, never inferred to be rigid walls.
const Reflection = preload("res://assets/3d/mapas/colecao_vila_ripple_reflection.gd")
const MATERIALS := {
	"concrete":Vector2(.82,.12),
	"stone":Vector2(.66,.28),
	"wood":Vector2(.48,.36),
	"earth":Vector2(.0,1.0),
	"vegetation":Vector2(.0,1.0)
}
const MAX_GAIN := .85
const PATH_STEP := .025
const MAX_PATH_SAMPLES := 40

# x is the amplitude coefficient, y controls loss of coherent reflection
# at oblique incidence. The remaining energy is absorbed or scattered.
static func response(material: String,incidence_cos: float) -> Vector2:
	if not is_finite(incidence_cos):
		return Vector2(0,1)
	var properties: Vector2 = MATERIALS.get(material,Vector2(0,1))
	var incidence := clampf(incidence_cos,0.0,1.0)
	var amplitude := clampf(properties.x*(1.0-properties.y*(1.0-incidence)),0.0,MAX_GAIN)
	return Vector2(amplitude,1.0-amplitude*amplitude)

static func prepare(center: Vector2,a: Vector2,b: Vector2,material: String) -> Dictionary:
	var properties: Vector2 = MATERIALS.get(material,Vector2.ZERO)
	var wall := Reflection.prepare(center,a,b,properties.x)
	if not wall.is_empty():
		wall["material"] = material
		wall["center"] = center
	return wall

# Optional wet-path verification checks BOTH legs of the specular path.
# Do not count the barrier itself as water. The caller supplies actual
# wetness/depth and loaded-chunk policy, not a generic ground-moisture value.
static func sample(point: Vector2,wall: Dictionary,radius: float,wet_at: Callable) -> Vector2:
	if wall.is_empty() or not wall.has("material") or not wet_at.is_valid():
		return Vector2.ZERO
	var reflected := Reflection.sample(point,wall,radius)
	if reflected.y<=0.0:
		return Vector2.ZERO
	var path: Vector2 = point-Vector2(wall.image)
	var normal: Vector2 = wall.normal
	var hit: Vector2 = Vector2(wall.image)+path*((Vector2(wall.a)-Vector2(wall.image)).dot(normal)/path.dot(normal))
	var incident: Vector2 = hit-Vector2(wall.center)
	var outgoing := point-hit
	var count_a := maxi(1,ceili(incident.length()/PATH_STEP))
	var count_b := maxi(1,ceili(outgoing.length()/PATH_STEP))
	if count_a+count_b+2>MAX_PATH_SAMPLES:
		return Vector2.ZERO
	if not bool(wet_at.call(wall.center)) or not bool(wet_at.call(point)):
		return Vector2.ZERO
	for i in range(count_a):
		if not bool(wet_at.call(Vector2(wall.center)+incident*((float(i)+.5)/float(count_a)))):
			return Vector2.ZERO
	for i in range(count_b):
		if not bool(wet_at.call(hit+outgoing*((float(i)+.5)/float(count_b)))):
			return Vector2.ZERO
	var properties: Vector2 = MATERIALS.get(String(wall.material),Vector2.ZERO)
	var coefficient := response(String(wall.material),absf(path.normalized().dot(normal))).x
	return Vector2(reflected.x,reflected.y*coefficient/maxf(properties.x,.00001))
