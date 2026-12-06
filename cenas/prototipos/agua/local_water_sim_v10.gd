extends RefCounted
## Local damped shallow-water wave field with a prescribed obstacle-aware current.
## One shared texture per body: R height (m), G/B slopes, A advected foam.
const NX := 40
const NZ := 80
const DX := 0.2
const DT := 1.0 / 30.0
const C := 1.35
var texture: ImageTexture
var _image: Image
var _height := PackedFloat32Array()
var _velocity := PackedFloat32Array()
var _foam := PackedFloat32Array()
var _next_height := PackedFloat32Array()
var _next_velocity := PackedFloat32Array()
var _next_foam := PackedFloat32Array()
var _solid := PackedByteArray()
var _ux := PackedFloat32Array()
var _uz := PackedFloat32Array()
var _depth := PackedFloat32Array()
var _variable_depth := false
var _accum := 0.0
var _time := 0.0
var _bounds: Rect2
var _obstacle: Vector2
var _radius: float

func _init(bounds: Rect2, obstacle: Vector2, radius: float, variable_depth: bool = false) -> void:
	_variable_depth = variable_depth
	_bounds = bounds
	_obstacle = obstacle
	_radius = radius
	# Grid storage is allocated once; double buffers are swapped each fixed step.
	_height.resize(NX*NZ)
	_velocity.resize(NX*NZ)
	_foam.resize(NX*NZ)
	_next_height.resize(NX*NZ)
	_next_velocity.resize(NX*NZ)
	_next_foam.resize(NX*NZ)
	_ux.resize(NX*NZ)
	_uz.resize(NX*NZ)
	_depth.resize(NX*NZ)
	_solid.resize(NX*NZ)
	_image = Image.create_empty(NX,NZ,false,Image.FORMAT_RGBAF)
	for z in range(NZ):
		for x in range(NX):
			var i := z*NX+x
			var p := _point(x,z)
			var local := p-_bounds.get_center()
			var deep := smoothstep(0.0,2.25,maxf(0.0,3.85-absf(local.x)))
			_depth[i] = lerpf(0.0825,0.6725,deep) if _variable_depth else C*C/9.81
			var d := p-_obstacle
			var r2 := d.length_squared()
			_solid[i] = int(r2 < radius*radius or x == 0 or x == NX-1 or z == 0 or z == NZ-1)
			if _solid[i] != 0:
				continue
			# Potential-flow approximation about a circular cylinder.
			var factor := radius*radius/maxf(r2*r2,0.0001)
			_ux[i] = -0.42*2.0*d.x*d.y*factor
			_uz[i] = 0.42*(1.0+factor*(d.x*d.x-d.y*d.y))
			if _variable_depth:
				var profile := lerpf(0.22,1.0,deep)
				_ux[i] *= profile
				_uz[i] *= profile
	_publish()
	texture = ImageTexture.create_from_image(_image)

func _point(x: int,z: int) -> Vector2:
	return _bounds.position + Vector2((x+0.5)*DX,(z+0.5)*DX)

func _sample(a: PackedFloat32Array,x: float,z: float) -> float:
	x = clampf(x,0.0,NX-1.001)
	z = clampf(z,0.0,NZ-1.001)
	var ix := int(x)
	var iz := int(z)
	var fx := x-ix
	var fz := z-iz
	var i := iz*NX+ix
	return lerpf(lerpf(a[i],a[i+1],fx),lerpf(a[i+NX],a[i+NX+1],fx),fz)

func _neighbor(a: PackedFloat32Array,i: int,j: int) -> float:
	return a[i] if _solid[j] != 0 else a[j]

func impact(p: Vector2,strength: float = 1.0) -> void:
	var center := (p-_bounds.position)/DX
	var r := int(ceil(0.9/DX))+1
	var cx := int(center.x)
	var cz := int(center.y)
	for z in range(maxi(1,cz-r),mini(NZ-1,cz+r+1)):
		for x in range(maxi(1,cx-r),mini(NX-1,cx+r+1)):
			var i := z*NX+x
			if _solid[i] != 0:
				continue
			var d := _point(x,z).distance_to(p)
			if d < 0.9:
				_velocity[i] += exp(-d*d/0.095)*0.55*strength
				_foam[i] = minf(1.0,_foam[i]+exp(-d*d/0.065)*0.22*strength)

## Continuous moving contact, sampled at a fixed cadence by the caller.
## A pressure dipole displaces water forward and leaves a trough behind.
func moving_contact(p: Vector2, velocity: Vector2, radius: float, dt: float) -> void:
	var speed := velocity.length()
	if speed < 0.05 or radius <= 0.0:
		return
	var direction := velocity / speed
	var radius_cells := int(ceil((radius+0.75)/DX))
	var center := (p-_bounds.position)/DX
	var cx := int(center.x)
	var cz := int(center.y)
	for z in range(maxi(1,cz-radius_cells),mini(NZ-1,cz+radius_cells+1)):
		for x in range(maxi(1,cx-radius_cells),mini(NX-1,cx+radius_cells+1)):
			var i := z*NX+x
			if _solid[i] != 0:
				continue
			var offset := _point(x,z)-p
			var along := offset.dot(direction)
			var across := absf(offset.cross(direction))
			var front := along-radius*0.7
			var back := along+radius*0.7
			var spread := maxf(radius*radius*0.9,0.018)
			var push := exp(-(front*front+across*across)/spread)
			var pull := exp(-(back*back+across*across)/spread)
			_velocity[i] = clampf(_velocity[i]+(push-pull)*minf(speed,2.5)*1.1*dt,-0.8,0.8)
			var rim := offset.length()-radius
			var foam := exp(-rim*rim/0.022)*minf(speed,2.5)*dt*0.62
			_foam[i] = clampf(_foam[i]+foam,0.0,1.0)

func advance(delta: float) -> void:
	_accum = minf(_accum+delta,DT*4.0)
	var changed := false
	while _accum >= DT:
		_step()
		_accum -= DT
		changed = true
	if changed:
		_publish()
		texture.update(_image)

func _step() -> void:
	_time += DT
	for z in range(1,NZ-1):
		for x in range(1,NX-1):
			var i := z*NX+x
			if _solid[i] != 0:
				_next_height[i] = 0.0
				_next_velocity[i] = 0.0
				_next_foam[i] = 0.0
				continue
			var h := _height[i]
			var lap := (_neighbor(_height,i,i-1)+_neighbor(_height,i,i+1)+_neighbor(_height,i,i-NX)+_neighbor(_height,i,i+NX)-4.0*h)/(DX*DX)
			var acceleration := C*C*lap
			if _variable_depth:
				# Conservative face flux div(g*h*grad eta), no flux through solids.
				acceleration = 0.0
				for j: int in [i-1,i+1,i-NX,i+NX]:
					if _solid[j] == 0:
						acceleration += 9.81*0.5*(_depth[i]+_depth[j])*(_height[j]-h)/(DX*DX)
			var back_x := x-_ux[i]*DT/DX
			var back_z := z-_uz[i]*DT/DX
			var d := _point(x,z)-_obstacle
			var wake := 0.0
			var foam_source := 0.0
			if d.y > 0.0 and d.y < 3.8:
				var offset := absf(d.x)-(_radius+0.19*d.y)
				var band := exp(-offset*offset/0.09-d.y*0.57)
				var pulse := sin(_time*7.0-d.y*5.0+signf(d.x)*1.8)
				wake = band*pulse*0.25
				foam_source = band*maxf(0.0,pulse)*0.34
			var edge := minf(minf(x,NX-1-x),minf(z,NZ-1-z))
			var damping := 0.8+3.5*(1.0-smoothstep(1.0,6.0,edge))
			var v := (_sample(_velocity,back_x,back_z)+(acceleration+wake)*DT)*exp(-damping*DT)
			_next_velocity[i] = clampf(v,-0.8,0.8)
			_next_height[i] = clampf(_sample(_height,back_x,back_z)+v*DT,-0.12,0.12)
			_next_foam[i] = clampf(_sample(_foam,back_x,back_z)*exp(-0.48*DT)+foam_source*DT,0.0,1.0)
	var old_h := _height
	_height = _next_height
	_next_height = old_h
	var old_v := _velocity
	_velocity = _next_velocity
	_next_velocity = old_v
	var old_f := _foam
	_foam = _next_foam
	_next_foam = old_f

func _publish() -> void:
	for z in range(NZ):
		for x in range(NX):
			var i := z*NX+x
			var sx := 0.0
			var sz := 0.0
			if x > 0 and x < NX-1 and z > 0 and z < NZ-1 and _solid[i] == 0:
				sx = (_neighbor(_height,i,i+1)-_neighbor(_height,i,i-1))/(2.0*DX)
				sz = (_neighbor(_height,i,i+NX)-_neighbor(_height,i,i-NX))/(2.0*DX)
			_image.set_pixel(x,z,Color(_height[i],sx,sz,_foam[i]))

func diagnostics() -> Dictionary:
	var peak := 0.0
	var energy := 0.0
	var foam := 0.0
	var solid_peak := 0.0
	for i in range(NX*NZ):
		peak = maxf(peak,absf(_height[i]))
		energy += _height[i]*_height[i]+_velocity[i]*_velocity[i]
		foam += _foam[i]
		if _solid[i] != 0:
			solid_peak = maxf(solid_peak,absf(_height[i]))
	return {"peak":peak,"energy":energy,"foam":foam,"solid_peak":solid_peak}

func depth_diagnostics() -> Dictionary:
	var center := int(NZ/2)*NX+int(NX/2)
	var shore := int(NZ/2)*NX+2
	return {"center_depth":_depth[center],"shore_depth":_depth[shore],"center_speed":Vector2(_ux[center],_uz[center]).length(),"shore_speed":Vector2(_ux[shore],_uz[shore]).length(),"cfl":sqrt(9.81*0.6725)*DT/DX}
