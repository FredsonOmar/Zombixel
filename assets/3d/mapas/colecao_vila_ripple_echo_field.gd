extends RefCounted
## Incremental CPU cache for second-order echoes. Single reflections remain
## in the existing shader; this field contains only two-bounce paths.
## Wet topology and wall changes require a new begin() call.
const Bounce = preload("res://assets/3d/mapas/colecao_vila_ripple_multibounce.gd")
const MAX_SIDE := 25
const MAX_POINTS_PER_STEP := 8
const MAX_HEIGHT := .012
const MAX_SLOPE := .45
var bounds := Rect2()
var size := Vector2i.ZERO
var cells: Array = []
var cursor := 0
var queries := 0
var complete := false
var _center := Vector2.ZERO
var _walls: Array = []
var _wet: Callable

func begin(center: Vector2,area: Rect2,dimensions: Vector2i,walls: Array,wet: Callable) -> bool:
	cells.clear()
	cursor = 0
	queries = 0
	complete = false
	_wet = Callable()
	if not center.is_finite() or not area.position.is_finite() or not area.size.is_finite() or area.size.x<=0.0 or area.size.y<=0.0 or area.size.length()>1.4 or not wet.is_valid():
		return false
	if dimensions.x<2 or dimensions.y<2 or dimensions.x>MAX_SIDE or dimensions.y>MAX_SIDE:
		return false
	_center = center
	bounds = area
	size = dimensions
	_walls = Bounce.prepare(walls)
	if _walls.size()<2:
		return false
	_wet = wet
	cells.resize(size.x*size.y)
	return true

func _position(index: int) -> Vector2:
	var uv := Vector2(float(index%size.x)/float(size.x-1),float(floori(float(index)/float(size.x)))/float(size.y-1))
	return bounds.position+uv*bounds.size

func advance(budget: int = MAX_POINTS_PER_STEP) -> int:
	if not _wet.is_valid() or complete:
		return 0
	var count := mini(clampi(budget,0,MAX_POINTS_PER_STEP),cells.size()-cursor)
	for j in range(count):
		var point := _position(cursor)
		var trace := Bounce.trace(_center,point,Bounce.MAX_PATH,_walls,_wet)
		queries += int(trace.queries)
		var echoes := PackedVector3Array()
		for path in trace.paths:
			if path.walls.size()==2:
				var points: PackedVector2Array = path.points
				var arrival := float(path.length)-points[-1].distance_to(points[-2])
				echoes.append(Vector3(path.length,path.gain,arrival))
		cells[cursor] = echoes
		cursor += 1
	complete = cursor==cells.size()
	if complete:
		_wet = Callable()
	return count

func _height(index: int,radius: float) -> float:
	var h := 0.0
	var echoes: PackedVector3Array = cells[index]
	for echo in echoes:
		if radius<echo.z:
			continue
		var a := (echo.x-radius)/.014
		var b := (echo.x-radius+.027)/.019
		h += .005*echo.y*(exp(-a*a)-.58*exp(-b*b))
	return h

# Bilinear signed height and analytic derivative of the interpolated field.
# No water queries during evaluation or texture updates.
func evaluate(point: Vector2,radius: float,strength: float = 1.0) -> Vector3:
	if not complete or not point.is_finite() or not is_finite(radius) or radius<0.0 or not is_finite(strength):
		return Vector3.ZERO
	var uv := (point-bounds.position)/bounds.size
	if uv.x<0.0 or uv.x>1.0 or uv.y<0.0 or uv.y>1.0:
		return Vector3.ZERO
	var grid := uv*Vector2(size-Vector2i.ONE)
	var x := mini(floori(grid.x),size.x-2)
	var y := mini(floori(grid.y),size.y-2)
	var t := grid-Vector2(x,y)
	var i := y*size.x+x
	var a := _height(i,radius)
	var b := _height(i+1,radius)
	var c := _height(i+size.x,radius)
	var d := _height(i+size.x+1,radius)
	var gain := clampf(strength,0.0,1.0)
	var height := lerpf(lerpf(a,b,t.x),lerpf(c,d,t.x),t.y)*gain
	var slope := Vector2(lerpf(b-a,d-c,t.y)*float(size.x-1)/bounds.size.x,lerpf(c-a,d-b,t.x)*float(size.y-1)/bounds.size.y)*gain
	slope = slope.limit_length(MAX_SLOPE)
	return Vector3(clampf(height,-MAX_HEIGHT,MAX_HEIGHT),slope.x,slope.y)

# Float data image for a future composite shader. R=height, G/B=slopes.
# Do not publish incomplete topology.
func make_image(radius: float,strength: float = 1.0) -> Image:
	if not complete or not is_finite(radius) or radius<0.0:
		return null
	var image := Image.create_empty(size.x,size.y,false,Image.FORMAT_RGBAF)
	for i in range(cells.size()):
		var v := evaluate(_position(i),radius,strength)
		image.set_pixel(i%size.x,floori(float(i)/float(size.x)),Color(v.x,v.y,v.z,1.0))
	return image
