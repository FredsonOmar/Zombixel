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
var _foam_transport := false
var _foam_source_enabled := true
var _foam_decay_enabled := true
var _foam_diffusion_enabled := true
var _foam_flux_x := PackedFloat32Array()
var _foam_flux_z := PackedFloat32Array()
var _foam_source := PackedFloat32Array()
var _foam_decay_local := PackedFloat32Array()
var _vortex_x := PackedFloat32Array()
var _vortex_z := PackedFloat32Array()
var _vortex_phase := PackedFloat32Array()
var _foam_faces_x := PackedInt32Array()
var _foam_faces_z := PackedInt32Array()
var _face_base_x := PackedFloat32Array()
var _face_base_z := PackedFloat32Array()
var _face_sin_x := PackedFloat32Array()
var _face_cos_x := PackedFloat32Array()
var _face_sin_z := PackedFloat32Array()
var _face_cos_z := PackedFloat32Array()
var _phase_sin := PackedFloat32Array()
var _phase_cos := PackedFloat32Array()
const FOAM_DIFFUSION := 0.0025
const FOAM_MAX_SPEED := 0.9
const FOAM_DIFFUSION_WEIGHT := FOAM_DIFFUSION*DT/(DX*DX)

var _active := PackedInt32Array()
var _back := PackedInt32Array()
var _fx := PackedFloat32Array()
var _fz := PackedFloat32Array()
var _west := PackedFloat32Array()
var _east := PackedFloat32Array()
var _north := PackedFloat32Array()
var _south := PackedFloat32Array()
var _damp := PackedFloat32Array()
var _wake := PackedFloat32Array()
var _phase := PackedFloat32Array()
const FOAM_DECAY := 0.9841273200552851
var _accum := 0.0
var _time := 0.0
var _bounds: Rect2
var _obstacle: Vector2
var _radius: float
var _level_offset := 0.0
var _rocks: Array[Vector4] = [] # x,z,equivalent radius,top elevation relative to mean water
var _rock_cells := PackedByteArray()
var _rock_wake := PackedFloat32Array()
var _rock_phase := PackedFloat32Array()
var _rock_foam := PackedFloat32Array()

func _init(bounds: Rect2, obstacle: Vector2, radius: float, variable_depth: bool = false, foam_transport: bool = false, rocks: Array[Vector4] = []) -> void:
	_rocks = rocks.duplicate()
	_foam_transport = foam_transport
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
	_rebuild_grid()
	_publish()
	texture = ImageTexture.create_from_image(_image)

# Rebuild cached geometry only when the externally prescribed water stage changes.
func _rebuild_grid() -> void:
	_active.clear()
	_foam_faces_x.clear()
	_foam_faces_z.clear()
	_ux.fill(0.0)
	_uz.fill(0.0)
	_wake.fill(0.0)
	_phase.fill(0.0)
	_foam_flux_x.fill(0.0)
	_foam_flux_z.fill(0.0)
	_rock_cells.fill(0)
	_rock_wake.fill(0.0)
	_rock_phase.fill(0.0)
	_rock_foam.fill(0.0)
	for z in range(NZ):
		for x in range(NX):
			var i := z*NX+x
			var p := _point(x,z)
			var local := p-_bounds.get_center()
			var deep := smoothstep(0.0,2.25,maxf(0.0,3.85-absf(local.x)))
			_depth[i] = lerpf(0.0825,0.6725,deep) if _variable_depth else C*C/9.81
			_depth[i] += _level_offset
			var d := p-_obstacle
			var r2 := d.length_squared()
			_solid[i] = int(r2 < _radius*_radius or _depth[i] < 0.025 or x == 0 or x == NX-1 or z == 0 or z == NZ-1)
			if _solid[i] != 0:
				continue
			# Potential-flow approximation about a circular cylinder.
			var factor := _radius*_radius/maxf(r2*r2,0.0001)
			_ux[i] = -0.42*2.0*d.x*d.y*factor
			_uz[i] = 0.42*(1.0+factor*(d.x*d.x-d.y*d.y))
			if _variable_depth:
				var profile := clampf(lerpf(0.22,1.0,deep)*sqrt(maxf(_depth[i],0.025)/lerpf(0.0825,0.6725,deep)),0.08,1.30)
				_ux[i] *= profile
				_uz[i] *= profile
	if not _rocks.is_empty():
		_prepare_rocks()
	_prepare_stencil()
	if _foam_transport:
		_prepare_foam_transport()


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

func advance(delta: float, publish: bool = true) -> void:
	_accum = minf(_accum+delta,DT*4.0)
	var changed := false
	while _accum >= DT:
		_step()
		_accum -= DT
		changed = true
	if changed and publish:
		flush_texture()

func flush_texture() -> void:
	_publish()
	texture.update(_image)

# Static bathymetry, obstacle and current: cache all per-cell constants once.
func _prepare_stencil() -> void:
	_back.resize(NX*NZ)
	_fx.resize(NX*NZ)
	_fz.resize(NX*NZ)
	_west.resize(NX*NZ)
	_east.resize(NX*NZ)
	_north.resize(NX*NZ)
	_south.resize(NX*NZ)
	_damp.resize(NX*NZ)
	_wake.resize(NX*NZ)
	_phase.resize(NX*NZ)
	for z in range(1,NZ-1):
		for x in range(1,NX-1):
			var i := z*NX+x
			if _solid[i] != 0:
				continue
			_active.append(i)
			var bx := clampf(x-_ux[i]*DT/DX,0.0,NX-1.001)
			var bz := clampf(z-_uz[i]*DT/DX,0.0,NZ-1.001)
			_back[i] = int(bz)*NX+int(bx)
			_fx[i] = bx-int(bx)
			_fz[i] = bz-int(bz)
			_west[i] = _face(i,i-1)
			_east[i] = _face(i,i+1)
			_north[i] = _face(i,i-NX)
			_south[i] = _face(i,i+NX)
			var d := _point(x,z)-_obstacle
			if d.y > 0.0 and d.y < 3.8:
				var offset := absf(d.x)-(_radius+0.19*d.y)
				_wake[i] = exp(-offset*offset/0.09-d.y*0.57)
				_phase[i] = -d.y*5.0+signf(d.x)*1.8
			if not _rocks.is_empty():
				# Add wave forcing as complex amplitudes at the existing frequency.
				var a := Vector2(cos(_phase[i]),sin(_phase[i]))*_wake[i]
				a += Vector2(cos(_rock_phase[i]),sin(_rock_phase[i]))*_rock_wake[i]
				_wake[i] = minf(a.length(),1.2)
				_phase[i] = a.angle()
				# No interpolation into a solid on the upstream path.
				var back := _back[i]
				if _solid[back] or _solid[back+1] or _solid[back+NX] or _solid[back+NX+1]:
					_back[i] = i
					_fx[i] = 0.0
					_fz[i] = 0.0
			var edge := minf(minf(x,NX-1-x),minf(z,NZ-1-z))
			_damp[i] = exp(-(0.8+3.5*(1.0-smoothstep(1.0,6.0,edge)))*DT)

func _face(i: int,j: int) -> float:
	if _solid[j] != 0:
		return 0.0
	return (9.81*0.5*(_depth[i]+_depth[j]) if _variable_depth else C*C)/(DX*DX)

func _step() -> void:
	_time += DT
	for i: int in _active:
		var h := _height[i]
		var acceleration := _west[i]*(_height[i-1]-h)+_east[i]*(_height[i+1]-h)+_north[i]*(_height[i-NX]-h)+_south[i]*(_height[i+NX]-h)
		var b := _back[i]
		var fx := _fx[i]
		var fz := _fz[i]
		var v_adv := lerpf(lerpf(_velocity[b],_velocity[b+1],fx),lerpf(_velocity[b+NX],_velocity[b+NX+1],fx),fz)
		var h_adv := lerpf(lerpf(_height[b],_height[b+1],fx),lerpf(_height[b+NX],_height[b+NX+1],fx),fz)
		var f_adv := 0.0
		if not _foam_transport:
			f_adv = lerpf(lerpf(_foam[b],_foam[b+1],fx),lerpf(_foam[b+NX],_foam[b+NX+1],fx),fz)
		var pulse := sin(_time*7.0+_phase[i])*_wake[i]
		var v := (v_adv+(acceleration+pulse*0.25)*DT)*_damp[i]
		_next_velocity[i] = clampf(v,-0.8,0.8)
		_next_height[i] = clampf(h_adv+v*DT,-0.12,0.12)
		if not _foam_transport:
			_next_foam[i] = clampf(f_adv*FOAM_DECAY+maxf(0.0,pulse)*0.34*DT,0.0,1.0)
	var old_h := _height
	_height = _next_height
	_next_height = old_h
	var old_v := _velocity
	_velocity = _next_velocity
	_next_velocity = old_v
	if _foam_transport:
		_step_foam_transport()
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
	return {"center_depth":_depth[center],"shore_depth":_depth[shore],"center_speed":Vector2(_ux[center],_uz[center]).length(),"shore_speed":Vector2(_ux[shore],_uz[shore]).length(),"cfl":sqrt(9.81*maxf(0.025,0.6725+_level_offset))*DT/DX}

# Finite-volume foam transport. Equal/opposite flux across shared faces ensures
# conservation before bubble decay and explicit source terms. Impermeable solid faces.
# Wake perturbation is prescribed, not a Navier-Stokes turbulence solution.
func _prepare_foam_transport() -> void:
	_foam_flux_x.resize(NX*NZ)
	_foam_flux_z.resize(NX*NZ)
	_foam_source.resize(NX*NZ)
	_foam_decay_local.resize(NX*NZ)
	_vortex_x.resize(NX*NZ)
	_vortex_z.resize(NX*NZ)
	_vortex_phase.resize(NX*NZ)
	_face_base_x.resize(NX*NZ)
	_face_base_z.resize(NX*NZ)
	_face_sin_x.resize(NX*NZ)
	_face_cos_x.resize(NX*NZ)
	_face_sin_z.resize(NX*NZ)
	_face_cos_z.resize(NX*NZ)
	_phase_sin.resize(NX*NZ)
	_phase_cos.resize(NX*NZ)
	for i: int in _active:
		var x := i%NX
		var z := int(i/NX)
		var p := _point(x,z)
		var d := p-_obstacle
		var r := maxf(_radius,0.15)
		var downstream := maxf(0.0,d.y-r)
		var wake_width := r+0.22*downstream
		var across := d.x/maxf(wake_width,0.1)
		var envelope := smoothstep(0.0,0.4,downstream)*exp(-downstream/3.3-across*across*0.75)
		# Bounded alternating lateral wake; downstream phase follows convection.
		_vortex_x[i] = 0.16*envelope
		_vortex_z[i] = 0.09*envelope*clampf(across,-1.0,1.0)
		_vortex_phase[i] = -downstream*3.4
		_phase_sin[i] = sin(_vortex_phase[i])
		_phase_cos[i] = cos(_vortex_phase[i])
		var rim := absf(d.length()-r)
		var shear := exp(-rim*rim/0.045)*smoothstep(0.0,0.7,absf(d.x)/r)
		var bank := maxf(0.0,3.8-absf((p-_bounds.get_center()).x))
		var boundary_shear := exp(-bank*bank/0.045)*0.009
		_foam_source[i] = shear*0.085+envelope*0.023+boundary_shear
		if not _rocks.is_empty():
			_foam_source[i] += _rock_foam[i]
			var a := Vector2(_phase_cos[i],_phase_sin[i])*_vortex_x[i]
			a += Vector2(cos(_rock_phase[i]),sin(_rock_phase[i]))*_rock_wake[i]*0.12
			_vortex_x[i] = minf(a.length(),0.18)
			_vortex_phase[i] = a.angle()
			_phase_sin[i] = sin(_vortex_phase[i])
			_phase_cos[i] = cos(_vortex_phase[i])
		_foam_decay_local[i] = exp(-lerpf(0.48,0.85,clampf((0.67-_depth[i])/0.6,0.0,1.0))*DT)

	# Face coefficients and phase offsets are invariant. Only two trig evaluations per step.
	for i: int in _active:
		var e := i+1
		var n := i+NX
		var scale := 0.5*DT/DX
		if _solid[e] == 0:
			_foam_faces_x.append(i)
			_face_base_x[i] = (_ux[i]+_ux[e])*scale
			_face_sin_x[i] = (_vortex_x[i]*_phase_cos[i]+_vortex_x[e]*_phase_cos[e])*scale
			_face_cos_x[i] = (_vortex_x[i]*_phase_sin[i]+_vortex_x[e]*_phase_sin[e])*scale
		if _solid[n] == 0:
			_foam_faces_z.append(i)
			_face_base_z[i] = (_uz[i]+_uz[n])*scale
			_face_cos_z[i] = (_vortex_z[i]*_phase_cos[i]+_vortex_z[n]*_phase_cos[n])*scale
			_face_sin_z[i] = -(_vortex_z[i]*_phase_sin[i]+_vortex_z[n]*_phase_sin[n])*scale

func _step_foam_transport() -> void:
	var sn := sin(_time*2.1)
	var cs := cos(_time*2.1)
	var limit := FOAM_MAX_SPEED*DT/DX
	var diffusion := FOAM_DIFFUSION_WEIGHT if _foam_diffusion_enabled else 0.0
	for i: int in _foam_faces_x:
		var u := clampf(_face_base_x[i]+_face_sin_x[i]*sn+_face_cos_x[i]*cs,-limit,limit)
		var f := _foam[i]
		var other := _foam[i+1]
		_foam_flux_x[i] = u*(f if u>=0.0 else other)+diffusion*(f-other)
	for i: int in _foam_faces_z:
		var u := clampf(_face_base_z[i]+_face_sin_z[i]*sn+_face_cos_z[i]*cs,-limit,limit)
		var f := _foam[i]
		var other := _foam[i+NX]
		_foam_flux_z[i] = u*(f if u>=0.0 else other)+diffusion*(f-other)
	for i: int in _active:
		var amount := _foam[i]+_foam_flux_x[i-1]-_foam_flux_x[i]+_foam_flux_z[i-NX]-_foam_flux_z[i]
		if _foam_source_enabled:
			var pulse := 0.5+0.5*(sn*_phase_cos[i]+cs*_phase_sin[i])
			var burst := 0.12+0.88*pulse*pulse*pulse
			amount+=_foam_source[i]*burst*(1.0-clampf(amount,0.0,1.0))*DT
		if _foam_decay_enabled:
			amount *= _foam_decay_local[i]
		_next_foam[i] = clampf(amount,0.0,1.0)

# Test-only: pulse of passive tracer, with sources/decay disabled. Report
# conserved mass, centroid and variance in world metres, plus solid contamination.
func seed_foam_tracer(p: Vector2) -> void:
	_foam.fill(0.0)
	_next_foam.fill(0.0)
	_foam_source_enabled = false
	_foam_decay_enabled = false
	for i: int in _active:
		var d := _point(i%NX,int(i/NX))-p
		_foam[i] = 0.35*exp(-d.length_squared()/0.18)

func enable_tracer_decay() -> void:
	_foam_decay_enabled = true

func foam_diagnostics() -> Dictionary:
	var mass := 0.0
	var center := Vector2.ZERO
	var solid_mass := 0.0
	var peak := 0.0
	for i in range(NX*NZ):
		var f := _foam[i]
		if _solid[i] != 0:
			solid_mass += f
		else:
			mass += f
			center += _point(i%NX,int(i/NX))*f
			peak = maxf(peak,f)
	center /= maxf(mass,0.000001)
	var variance := 0.0
	for i: int in _active:
		var d := _point(i%NX,int(i/NX))-center
		variance += _foam[i]*d.length_squared()
	return {"mass":mass*DX*DX,"center":center,"variance":variance/maxf(mass,0.000001),"solid_mass":solid_mass,"peak":peak}

# Rasterize the actual preview rocks into the depth/current field once.
# A rounded footprint is a sub-grid approximation, not a resolved mesh CFD.
func _prepare_rocks() -> void:
	_rock_cells.resize(NX*NZ)
	_rock_wake.resize(NX*NZ)
	_rock_phase.resize(NX*NZ)
	_rock_foam.resize(NX*NZ)
	for z in range(1,NZ-1):
		for x in range(1,NX-1):
			var i := z*NX+x
			if _solid[i] != 0:
				continue
			var p := _point(x,z)
			var h := _depth[i]
			var base_speed := maxf(0.06,_uz[i])
			var change := Vector2.ZERO
			var wave := Vector2.ZERO
			var source := 0.0
			for rock: Vector4 in _rocks:
				var d := p-Vector2(rock.x,rock.y)
				var r := maxf(rock.z,0.07)
				var distance := d.length()
				if distance > 2.0:
					continue
				# Raised bed inside the footprint. Emergent cells become impermeable.
				if distance < r:
					var cap := sqrt(maxf(0.0,1.0-distance*distance/(r*r)))
					var local_depth := h-(h+rock.w-_level_offset)*cap
					_depth[i] = minf(_depth[i],maxf(0.015,local_depth))
					if local_depth < 0.035:
						_solid[i] = 1
						_rock_cells[i] = 1
				var effective := r*clampf((h+rock.w-_level_offset)/maxf(h,0.04),0.05,1.0)
				var r2 := maxf(d.length_squared(),r*r)
				var f := effective*effective/(r2*r2)
				change += base_speed*Vector2(-2.0*d.x*d.y*f,(d.x*d.x-d.y*d.y)*f)
				var downstream := d.y-r
				if downstream > 0.0 and downstream < 1.65:
					var width := r+0.24*downstream
					var across := d.x/maxf(width,0.1)
					var strength := smoothstep(0.0,0.20,downstream)*exp(-downstream/0.72-across*across)
					var phase := -downstream*7.0+rock.x*2.7+rock.y*1.1
					var amplitude := strength*clampf(base_speed/0.20,0.25,1.0)*0.42
					wave += Vector2(cos(phase),sin(phase))*amplitude
					source += strength*0.055
				var rim := exp(-((distance-r)/0.15)*((distance-r)/0.15))
				source += rim*clampf(base_speed/0.25,0.0,1.0)*0.072
			if _solid[i] != 0:
				_ux[i]=0.0
				_uz[i]=0.0
				continue
			var flow := Vector2(_ux[i],_uz[i])+change.limit_length(0.26)
			flow *= clampf(_depth[i]/maxf(h,0.04),0.28,1.0)
			flow=flow.limit_length(0.85)
			_ux[i]=flow.x
			_uz[i]=flow.y
			_rock_wake[i]=minf(wave.length(),0.7)
			_rock_phase[i]=wave.angle()
			_rock_foam[i]=minf(source,0.12)

func rock_diagnostics(regions: Array[Vector4] = []) -> Dictionary:
	var probes := _rocks if regions.is_empty() else regions
	var solid_rocks := 0
	var foam_near := 0.0
	var peak_near := 0.0
	var speed := 0.0
	var lateral := 0.0
	var count := 0
	var solid_faces := 0
	for i in range(NX*NZ):
		if not _rock_cells.is_empty() and _rock_cells[i] != 0:
			solid_rocks += 1
		if _solid[i] != 0:
			continue
		var p := _point(i%NX,int(i/NX))
		for rock: Vector4 in probes:
			if p.distance_to(Vector2(rock.x,rock.y)) < 0.8:
				foam_near += _foam[i]
				peak_near = maxf(peak_near,absf(_height[i]))
				speed = maxf(speed,Vector2(_ux[i],_uz[i]).length())
				lateral = maxf(lateral,absf(_ux[i]))
				count += 1
				break
	for i: int in _foam_faces_x:
		if _solid[i] or _solid[i+1]:
			solid_faces += 1
	for i: int in _foam_faces_z:
		if _solid[i] or _solid[i+NX]:
			solid_faces += 1
	return {"rocks":_rocks.size(),"rock_solid_cells":solid_rocks,"near_cells":count,"near_foam":foam_near,"near_peak_m":peak_near,"near_max_speed":speed,"near_max_lateral":lateral,"invalid_faces":solid_faces}

func export_current(path: String) -> Error:
	var img := Image.create_empty(NX,NZ,false,Image.FORMAT_RGB8)
	for z in range(NZ):
		for x in range(NX):
			var i := z*NX+x
			var c := Color(0.06,0.06,0.06) if _solid[i] != 0 else Color(clampf(0.5+_ux[i]*1.8,0,1),clampf(_uz[i]/0.65,0,1),clampf(_depth[i]/0.67,0,1))
			if not _rock_cells.is_empty() and _rock_cells[i] != 0:
				c=Color(1.0,0.25,0.05)
			img.set_pixel(x,z,c)
	img.resize(NX*12,NZ*12,Image.INTERPOLATE_NEAREST)
	return img.save_png(path)

# Sample the first fluid cell from each wall for the wetness boundary condition.
func bank_wave(side: int) -> PackedFloat32Array:
	var result := PackedFloat32Array()
	result.resize(NZ)
	for z in range(1,NZ-1):
		for offset in range(1,5):
			var x := offset if side==0 else NX-1-offset
			var i := z*NX+x
			if _solid[i]==0:
				result[z]=_height[i]
				break
	return result

# External stage forcing, not a volume-conserving flood solver. Preserve state
# in cells that remain wet; initialize newly wet cells and clear newly dry ones.
func set_stage(offset: float) -> Dictionary:
	var old := _solid.duplicate()
	var drained_foam := 0.0
	var newly_wet := 0
	var newly_dry := 0
	_level_offset=clampf(offset,-0.08,0.28)
	_rebuild_grid()
	for i in range(NX*NZ):
		if old[i]!=_solid[i]:
			if _solid[i]!=0:
				newly_dry+=1
				drained_foam+=_foam[i]*DX*DX
			else:
				newly_wet+=1
			_height[i]=0.0
			_velocity[i]=0.0
			_foam[i]=0.0
			_next_height[i]=0.0
			_next_velocity[i]=0.0
			_next_foam[i]=0.0
	flush_texture()
	return {"newly_wet":newly_wet,"newly_dry":newly_dry,"drained_foam":drained_foam}

func stage_diagnostics() -> Dictionary:
	var volume := 0.0
	var wet := 0
	var solid_foam := 0.0
	for i in range(NX*NZ):
		if _solid[i]==0:
			volume+=_depth[i]*DX*DX
			wet+=1
		else:
			solid_foam+=_foam[i]
	return {"offset":_level_offset,"wet_cells":wet,"estimated_volume_m3":volume,"solid_foam":solid_foam,"depth":depth_diagnostics()}
