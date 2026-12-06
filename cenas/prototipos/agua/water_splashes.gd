extends Node3D
## Small ballistic droplets, pooled into one MultiMesh draw.
## Surface contact is approximate: horizontal mean water plane, not a rigid-body solver.
const MAX_DROPS := 192
const LEVEL := -0.3475
var _level := LEVEL

func set_water_level(value: float) -> void:
	_level=value
var _mesh: MultiMesh
var _position := PackedVector3Array()
var _velocity := PackedVector3Array()
var _size := PackedFloat32Array()
var _life := PackedFloat32Array()
var _rng := RandomNumberGenerator.new()
var _cursor := 0
var _spawned := 0
var _landed := 0
signal bank_contact(at: Vector3, strength: float)
var _bank_enabled := false
var _bank_center := Vector2.ZERO
var _bank_hits := 0

func configure_banks(center: Vector2) -> void:
	_bank_center = center
	_bank_enabled = true

func _ready() -> void:
	_rng.seed = 7317
	_position.resize(MAX_DROPS)
	_velocity.resize(MAX_DROPS)
	_size.resize(MAX_DROPS)
	_life.resize(MAX_DROPS)
	var drop := SphereMesh.new()
	drop.radius = 0.5
	drop.height = 1.0
	drop.radial_segments = 8
	drop.rings = 4
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.48,0.66,0.68)
	mat.roughness = 0.13
	mat.metallic_specular = 0.65
	drop.material = mat
	_mesh = MultiMesh.new()
	_mesh.transform_format = MultiMesh.TRANSFORM_3D
	_mesh.mesh = drop
	_mesh.instance_count = MAX_DROPS
	var renderer := MultiMeshInstance3D.new()
	renderer.multimesh = _mesh
	renderer.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	renderer.layers = 1
	add_child(renderer)
	for i in range(MAX_DROPS):
		_hide(i)

func burst(at: Vector2, strength: float, direction: Vector2 = Vector2.ZERO, count: int = 30) -> void:
	for j in range(count):
		var i := _cursor
		_cursor = (_cursor+1)%MAX_DROPS
		var angle := _rng.randf_range(0.0,TAU)
		var radial := Vector2(cos(angle),sin(angle))
		var r := _rng.randf_range(0.035,0.19)
		var p := at+radial*r
		_position[i] = Vector3(p.x,_level+0.025,p.y)
		var lateral := radial*_rng.randf_range(0.35,1.25)*strength+direction*0.24
		_velocity[i] = Vector3(lateral.x,_rng.randf_range(1.1,2.8)*strength,lateral.y)
		_size[i] = _rng.randf_range(0.012,0.036)*clampf(strength,0.6,1.5)
		_life[i] = 1.8
		_spawned += 1
		_show(i)

func step(delta: float) -> Array[Vector2]:
	var hits: Array[Vector2] = []
	for i in range(MAX_DROPS):
		if _life[i] <= 0.0:
			continue
		_life[i] -= delta
		_velocity[i] += Vector3(0.0,-9.81,0.0)*delta
		_velocity[i] *= exp(-0.45*delta)
		var previous := _position[i]
		_position[i] += _velocity[i]*delta
		if _bank_enabled:
			var hit: Variant = _bank_intersection(previous,_position[i])
			if hit is Vector3:
				_bank_hits += 1
				bank_contact.emit(hit,clampf(_velocity[i].length()*0.25,0.18,0.95))
				_life[i] = 0.0
				_hide(i)
				continue
		if _position[i].y <= _level or _life[i] <= 0.0:
			if _position[i].y <= _level:
				hits.append(Vector2(_position[i].x,_position[i].z))
				_landed += 1
			_life[i] = 0.0
			_hide(i)
		else:
			_show(i)
	return hits

func _show(i: int) -> void:
	var stretch := 1.0+minf(1.6,_velocity[i].length()*0.28)
	var s := _size[i]
	var axis := Basis.IDENTITY
	if _velocity[i].length_squared() > 0.0001:
		var y := _velocity[i].normalized()
		var x := Vector3.UP.cross(y).normalized()
		if x.length_squared() < 0.01:
			x = Vector3.RIGHT
		axis = Basis(x,y,x.cross(y).normalized())
	_mesh.set_instance_transform(i,Transform3D(axis.scaled(Vector3(s,s,s)) * Transform3D(Basis.from_scale(Vector3(1.0,stretch,1.0)),Vector3.ZERO).basis,_position[i]))

func _hide(i: int) -> void:
	_mesh.set_instance_transform(i,Transform3D(Basis.from_scale(Vector3.ZERO),Vector3(0,-100,0)))

func diagnostics() -> Dictionary:
	var active := 0
	var peak := 0.0
	for i in range(MAX_DROPS):
		if _life[i] > 0.0:
			active += 1
			peak = maxf(peak,_position[i].y-_level)
	return {"spawned":_spawned,"landed":_landed,"active":active,"peak":peak,"bank_hits":_bank_hits}

# Segment intersection with the inner concrete walls and adjacent horizontal shore.
func _bank_intersection(a: Vector3,b: Vector3) -> Variant:
	var best := 2.0
	var hit := Vector3.ZERO
	for side: float in [-1.0,1.0]:
		var plane_x := _bank_center.x+side*3.76
		if (a.x-plane_x)*side<=0.0 and (b.x-plane_x)*side>0.0:
			var t := (plane_x-a.x)/(b.x-a.x)
			var p := a.lerp(b,t)
			if p.y>=_level and p.y<=-0.01 and absf(p.z-_bank_center.y)<=8.0 and t<best:
				best=t
				hit=p
	if a.y>=0.0 and b.y<0.0:
		var t := a.y/(a.y-b.y)
		var p := a.lerp(b,t)
		if absf(p.x-_bank_center.x)>=4.0 and absf(p.x-_bank_center.x)<=5.8 and absf(p.z-_bank_center.y)<=8.0 and t<best:
			best=t
			hit=p
	return hit if best<=1.0 else null
