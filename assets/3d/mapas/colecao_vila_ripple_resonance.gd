extends RefCounted
## Linear, one-dimensional gravity-wave modes in an explicitly certified
## shallow rectangular corridor. No persistent energy without excitation.
## This cosmetic reference assumes uniform depth and rigid parallel ends.
const Boundary = preload("res://assets/3d/mapas/colecao_vila_ripple_boundary_material.gd")
const G := 9.81
const MODES := 3
const MAX_HEIGHT := .012
const MAX_SLOPE := .45
const MAX_WET_SAMPLES := 625
const MAX_TIME := 60.0

static func prepare(origin: Vector2,axis: Vector2,width: float,span: float,depth: float,left: String,right: String,wet: Callable) -> Dictionary:
	if not origin.is_finite() or not axis.is_finite() or axis.length()<.0001 or not is_finite(width) or not is_finite(span) or not is_finite(depth) or width<.10 or width>.60 or span<.05 or span>.60 or depth<.005 or depth>.25 or not wet.is_valid():
		return {}
	var reflectivity := Boundary.response(left,1.0).x*Boundary.response(right,1.0).x
	if reflectivity<=.001:
		return {}
	var normal := axis.normalized()
	var tangent := Vector2(-normal.y,normal.x)
	var nx := ceili(width/.025)
	var ny := ceili(span/.025)
	for x in range(nx):
		for y in range(ny):
			var point := origin+normal*(width*(float(x)+.5)/float(nx))+tangent*(span*((float(y)+.5)/float(ny)-.5))
			if not bool(wet.call(point)):
				return {}
	var modes := []
	for n in range(1,MODES+1):
		var k := PI*float(n)/width
		var omega := sqrt(G*k*tanh(k*depth))
		# Amplitude after a round trip is the product of wall coefficients.
		var gamma := maxf(.08,-log(reflectivity)*(omega/k)/(2.0*width)+.15)
		modes.append(Vector3(k,omega,gamma))
	return {"origin":origin,"axis":normal,"tangent":tangent,"width":width,"span":span,"depth":depth,"modes":modes,"samples":nx*ny}

# q'' + 2 gamma q' + omega^2 q = forcing*cos(drive*time).
# Exact underdamped solution from q(0)=0, q'(0)=impulse.
static func oscillator(mode: Vector3,time: float,impulse: float,forcing: float = 0.0,drive: float = 0.0) -> Vector2:
	if not mode.is_finite() or not is_finite(time) or not is_finite(impulse) or not is_finite(forcing) or not is_finite(drive) or time<0.0 or time>MAX_TIME or drive<0.0:
		return Vector2.ZERO
	var omega := mode.y
	var gamma := mode.z
	if omega<=gamma or gamma<=0.0:
		return Vector2.ZERO
	var wd := sqrt(omega*omega-gamma*gamma)
	var mismatch := omega*omega-drive*drive
	var damping := 2.0*gamma*drive
	var denominator := mismatch*mismatch+damping*damping
	var a := forcing*mismatch/maxf(denominator,.00000001)
	var b := forcing*damping/maxf(denominator,.00000001)
	var c := -a
	var d := (impulse-b*drive+gamma*c)/wd
	var transient := exp(-gamma*time)
	var co := cos(wd*time)
	var si := sin(wd*time)
	var state := c*co+d*si
	return Vector2(a*cos(drive*time)+b*sin(drive*time)+transient*state,-a*drive*sin(drive*time)+b*drive*cos(drive*time)+transient*(-gamma*state+wd*(-c*si+d*co)))

# x = signed height; yz = spatial gradient. The zero mode is excluded so
# the integral of each spatial mode vanishes (no net added water volume).
static func evaluate(point: Vector2,basin: Dictionary,time: float,excitation: float,impulse: float,forcing: float = 0.0,drive: float = 0.0) -> Vector3:
	if basin.is_empty() or not point.is_finite() or not is_finite(excitation) or not is_finite(impulse) or not is_finite(forcing):
		return Vector3.ZERO
	var relative := point-Vector2(basin.origin)
	var x := relative.dot(basin.axis)
	var y := relative.dot(basin.tangent)
	if x<0.0 or x>float(basin.width) or absf(y)>float(basin.span)*.5:
		return Vector3.ZERO
	var source := clampf(excitation,0.0,float(basin.width))
	var h := 0.0
	var slope := 0.0
	for mode in basin.modes:
		var projection := cos(mode.x*source)/float(MODES)
		var q := oscillator(mode,time,clampf(impulse,-.1,.1)*projection,clampf(forcing,-.1,.1)*projection,drive).x
		q = clampf(q,-MAX_HEIGHT/float(MODES),MAX_HEIGHT/float(MODES))
		h += q*cos(mode.x*x)
		slope -= q*mode.x*sin(mode.x*x)
	var gradient := Vector2(basin.axis)*clampf(slope,-MAX_SLOPE,MAX_SLOPE)
	return Vector3(h,gradient.x,gradient.y)
