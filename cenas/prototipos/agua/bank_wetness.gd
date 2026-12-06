extends RefCounted
## Persistent wetness on two banks: longitudinal coordinate and height above datum.
## Red = retained moisture, green = short-lived surface film.
const NZ := 80
const NH := 24
const MIN_H := -0.12
const MAX_H := 0.60
const DRY_RATE := 0.085
const FILM_RATE := 0.65
var texture: ImageTexture
var _image: Image
var _wet := PackedFloat32Array()
var _film := PackedFloat32Array()
var _origin: Vector2
var _level := -0.3475
var _datum := -0.3475
var _rain := 0.0
var _hits := 0

func _init(origin: Vector2) -> void:
	_origin = origin
	_wet.resize(NZ*NH*2)
	_film.resize(NZ*NH*2)
	_image = Image.create_empty(NZ,NH*2,false,Image.FORMAT_RGF)
	for side in range(2):
		for y in range(NH):
			var h := _height(y)
			for z in range(NZ):
				var i := _index(side,y,z)
				_wet[i] = 1.0-smoothstep(0.02,0.22,h)
				_film[i] = 1.0-smoothstep(-0.01,0.05,h)
	_publish()
	texture = ImageTexture.create_from_image(_image)

func _index(side: int,y: int,z: int) -> int:
	return (side*NH+y)*NZ+z

func _height(y: int) -> float:
	return lerpf(MIN_H,MAX_H,(float(y)+0.5)/NH)

func set_level(level: float) -> void:
	_level = level

func set_rain(amount: float) -> void:
	_rain = clampf(amount,0,1)

func deposit(at: Vector3, strength: float = 0.8) -> void:
	var local := Vector2(at.x,at.z)-_origin
	if absf(local.x)<3.50 or absf(local.x)>5.0 or absf(local.y)>8.0:
		return
	var side := 0 if local.x<0 else 1
	var zc := int((local.y+8.0)/16.0*NZ)
	var yc := int((at.y-_datum-MIN_H)/(MAX_H-MIN_H)*NH)
	if yc<0 or yc>=NH:
		return
	_hits+=1
	for y in range(maxi(0,yc-3),mini(NH,yc+4)):
		for z in range(maxi(0,zc-3),mini(NZ,zc+4)):
			var weight := exp(-float((z-zc)*(z-zc)+(y-yc)*(y-yc))*0.29)*strength
			var i := _index(side,y,z)
			_wet[i] = 1.0-(1.0-_wet[i])*(1.0-weight)
			_film[i] = maxf(_film[i],weight)

func advance(dt: float, left_wave: PackedFloat32Array, right_wave: PackedFloat32Array, publish: bool = true) -> void:
	var dry := exp(-DRY_RATE*dt)
	var drain := exp(-FILM_RATE*dt)
	for side in range(2):
		var wave := left_wave if side==0 else right_wave
		for z in range(NZ):
			var surge := wave[z] if wave.size()==NZ else 0.0
			var waterline := _level-_datum+surge
			for y in range(NH):
				var i := _index(side,y,z)
				var h := _height(y)
				var contact := 1.0-smoothstep(waterline-0.01,waterline+0.045,h)
				var rain := _rain*0.25
				_wet[i] = clampf(maxf(contact,_wet[i]*dry+(1.0-_wet[i])*rain*dt),0,1)
				_film[i] = clampf(maxf(contact,_film[i]*drain+(1.0-_film[i])*rain*0.45*dt),0,1)
	if publish:
		flush_texture()

func _publish() -> void:
	for y in range(NH*2):
		for z in range(NZ):
			var i := y*NZ+z
			_image.set_pixel(z,y,Color(_wet[i],_film[i],0,1))

func flush_texture() -> void:
	_publish()
	texture.update(_image)

func sample(side: int,z: int,height: float) -> Vector2:
	var y := clampi(int((height-MIN_H)/(MAX_H-MIN_H)*NH),0,NH-1)
	var i := _index(side,y,clampi(z,0,NZ-1))
	return Vector2(_wet[i],_film[i])

func diagnostics() -> Dictionary:
	return {"hits":_hits,"level":_level,"sample":sample(1,40,0.30)}

func export_map(path: String) -> Error:
	_publish()
	var img := _image.duplicate() as Image
	img.convert(Image.FORMAT_RGB8)
	img.resize(NZ*10,NH*2*10,Image.INTERPOLATE_NEAREST)
	return img.save_png(path)
