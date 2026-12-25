extends RefCounted
## Optional material adapter. No extra transparent plane or duplicate
## single-bounce field. The caller owns topology invalidation.
const Echo = preload("res://assets/3d/mapas/colecao_vila_ripple_echo_field.gd")
var texture: ImageTexture
var uploads := 0

func clear(material: ShaderMaterial) -> void:
	if is_instance_valid(material):
		material.set_shader_parameter("echo_active",false)
		material.set_shader_parameter("echo_field",null)

func update(material: ShaderMaterial,field: Echo,origin: Vector2,radius: float,strength: float = 1.0) -> bool:
	if not is_instance_valid(material):
		return false
	if field==null or not field.complete or not origin.is_finite() or not is_finite(radius) or radius<0.0 or not is_finite(strength):
		clear(material)
		return false
	var image := field.make_image(radius,strength)
	if image==null or image.get_width()<2 or image.get_height()<2:
		clear(material)
		return false
	return publish_image(material,image,field.bounds,origin)

# CPU reference for the shader's compact-support envelope and derivative.
static func edge_support(point: Vector2,area: Rect2) -> Vector3:
	if not point.is_finite() or not area.position.is_finite() or not area.size.is_finite() or area.size.x<=0.0 or area.size.y<=0.0:
		return Vector3.ZERO
	var uv := (point-area.position)/area.size
	if uv.x<0.0 or uv.y<0.0 or uv.x>1.0 or uv.y>1.0:
		return Vector3.ZERO
	var width := Vector2(minf(.04,area.size.x*.25),minf(.04,area.size.y*.25))
	var distance := Vector2(minf(uv.x,1.0-uv.x),minf(uv.y,1.0-uv.y))*area.size
	var t := (distance/width).clamp(Vector2.ZERO,Vector2.ONE)
	var fade := t*t*(Vector2(3,3)-2.0*t)
	var grad := 6.0*t*(Vector2.ONE-t)/width*Vector2(signf(.5-uv.x),signf(.5-uv.y))
	return Vector3(fade.x*fade.y,grad.x*fade.y,grad.y*fade.x)

# Monotone nodal derivatives in grid units. A zero or sign-changing
# secant has zero tangent; this avoids overshoot at extrema/dry plateaus.
static func limited_tangent(a: float,b: float) -> float:
	return signf(a)*minf(absf(a),absf(b)) if a*b>0.0 else 0.0

static func reconstruction_image(image: Image) -> Image:
	var out := image.duplicate() as Image
	var w := image.get_width()
	var h := image.get_height()
	for y in range(h):
		for x in range(w):
			var v := image.get_pixel(x,y).r
			var left := v-image.get_pixel(maxi(0,x-1),y).r
			var right := image.get_pixel(mini(w-1,x+1),y).r-v
			var up := v-image.get_pixel(x,maxi(0,y-1)).r
			var down := image.get_pixel(x,mini(h-1,y+1)).r-v
			out.set_pixel(x,y,Color(v,limited_tangent(left,right),limited_tangent(up,down),1.0))
	return out

# Cubic Hermite value and derivative with respect to normalized coordinate.
static func hermite(a: float,b: float,da: float,db: float,t: float) -> Vector2:
	var q := t*t
	var c := q*t
	return Vector2((2.0*c-3.0*q+1.0)*a+(-2.0*c+3.0*q)*b+(c-2.0*q+t)*da+(c-q)*db,(6.0*q-6.0*t)*(a-b)+(3.0*q-4.0*t+1.0)*da+(3.0*q-2.0*t)*db)

# Tensor Hermite with zero mixed derivatives. The limited first derivatives
# put all Bezier control heights inside the four-corner range. Shared
# node tangents ensure C1 across internal cell boundaries.
static func reconstruct_cell(a: Color,b: Color,c: Color,d: Color,f: Vector2) -> Vector3:
	var lo := hermite(a.r,b.r,a.g,b.g,f.x)
	var hi := hermite(c.r,d.r,c.g,d.g,f.x)
	var dz0 := hermite(a.b,b.b,0.0,0.0,f.x)
	var dz1 := hermite(c.b,d.b,0.0,0.0,f.x)
	var value := hermite(lo.x,hi.x,dz0.x,dz1.x,f.y)
	var dx := hermite(lo.y,hi.y,dz0.y,dz1.y,f.y)
	return Vector3(value.x,dx.x,value.y)

static func reconstruct(image: Image,uv: Vector2) -> Vector3:
	var dims := image.get_size()
	var grid := uv.clamp(Vector2.ZERO,Vector2.ONE)*Vector2(dims-Vector2i.ONE)
	var cell := Vector2i(mini(floori(grid.x),dims.x-2),mini(floori(grid.y),dims.y-2))
	return reconstruct_cell(image.get_pixelv(cell),image.get_pixelv(cell+Vector2i.RIGHT),image.get_pixelv(cell+Vector2i.DOWN),image.get_pixelv(cell+Vector2i.ONE),grid-Vector2(cell))

# The same signed texture can hold a sum of multiple certified fields.
func publish_image(material: ShaderMaterial,image: Image,area: Rect2,origin: Vector2) -> bool:
	if not is_instance_valid(material) or image==null or image.get_width()<2 or image.get_height()<2 or not origin.is_finite() or not area.position.is_finite() or not area.size.is_finite() or area.size.x<=0.0 or area.size.y<=0.0:
		clear(material)
		return false
	# R stays the exact signed nodal sum; G/B now store limited tangents.
	image = reconstruction_image(image)
	if texture==null or texture.get_size()!=Vector2(image.get_size()):
		texture = ImageTexture.create_from_image(image)
	else:
		texture.update(image)
	var local := area.position-origin
	material.set_shader_parameter("echo_bounds",Vector4(local.x,local.y,area.size.x,area.size.y))
	material.set_shader_parameter("echo_field",texture)
	material.set_shader_parameter("echo_active",true)
	uploads += 1
	return true
