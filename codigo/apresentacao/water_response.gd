extends Node3D

# A single transient field per streamed world. No state in saves.
const STEP_INTERVAL := 0.24
const CHANNEL_LEVEL := -0.3475
var channel_steps: Dictionary = {}
var ford_steps: Dictionary = {}
var materials: Array[WeakRef] = []
var _river_materials: Array[WeakRef] = []
var _river_sun := Vector4(0.0, 1.0, 0.0, 0.0)
var _river_sun_color := Color(1.0, 0.76, 0.55)
var waves: Array[Vector4] = []
var cursor := 0
var splash_cursor := 0
var splash_cooldowns: Dictionary = {}
var drops: Array[MeshInstance3D] = []
var ages: Array[float] = []
var velocities: Array[Vector3] = []
var rain := 0.0
var wind := 0.0

func _init() -> void:
	waves.resize(8)
	waves.fill(Vector4.ZERO)

func bounds(rect: Rect2) -> Vector4:
	var mid := rect.get_center()
	return Vector4(mid.x,mid.y,rect.size.x*0.5,rect.size.y*0.5)

func bind(mat: ShaderMaterial, rect: Rect2, id: String, crossings: Array) -> void:
	mat.set_shader_parameter("center",rect.get_center())
	if not id.is_empty():
		mat.shader = preload("res://assets/shaders/channel_current.gdshader")
		mat.set_shader_parameter("river",true)
		mat.set_shader_parameter("inner_half_size",rect.size*0.5)
		var bridges: Array[Vector4] = []
		for item: Dictionary in crossings:
			if item.water != id:
				continue
			if item.type == "bridge":
				bridges.append(bounds(item.rect))
		bridges.resize(3)
		mat.set_shader_parameter("bridges",bridges)
		_river_materials.append(weakref(mat))
		_upload_river_sun(mat)
	materials.append(weakref(mat))
	_upload(mat)

func set_river_sun(sun: DirectionalLight3D) -> void:
	var direction := sun.global_basis.z.normalized()
	var elevation := direction.y
	var low_sun := smoothstep(0.0, 0.07, elevation) * (1.0 - smoothstep(0.20, 0.48, elevation))
	var sunlight := Vector4(direction.x, direction.y, direction.z, minf(sun.light_energy, 1.4) * low_sun)
	var tint := sun.light_color
	if _river_sun.is_equal_approx(sunlight) and _river_sun_color.is_equal_approx(tint):
		return
	_river_sun = sunlight
	_river_sun_color = tint
	for i in range(_river_materials.size() - 1, -1, -1):
		var mat := _river_materials[i].get_ref() as ShaderMaterial
		if mat == null:
			_river_materials.remove_at(i)
		else:
			_upload_river_sun(mat)

func _upload_river_sun(mat: ShaderMaterial) -> void:
	mat.set_shader_parameter("river_sun", _river_sun)
	mat.set_shader_parameter("river_sun_color", _river_sun_color)

func _upload(mat: ShaderMaterial) -> void:
	mat.set_shader_parameter("impacts",waves)
	mat.set_shader_parameter("rain",rain)
	mat.set_shader_parameter("wind",wind)

func _ripple(p: Vector2, power: float) -> void:
	waves[cursor] = Vector4(p.x,p.y,0,power)
	cursor = (cursor+1)%waves.size()

func _splash(at: Vector3, power: float) -> void:
	if drops.is_empty():
		var sphere := SphereMesh.new()
		sphere.radius = 0.022
		sphere.height = 0.075
		sphere.radial_segments = 6
		sphere.rings = 3
		var white := StandardMaterial3D.new()
		white.albedo_color = Color(0.78,0.92,0.96)
		sphere.material = white
		for i in 32:
			var node := MeshInstance3D.new()
			node.mesh = sphere
			node.visible = false
			add_child(node)
			drops.append(node)
			ages.append(-1.0)
			velocities.append(Vector3.ZERO)
	for j in 4:
		var index := splash_cursor*4+j
		var angle := splash_cursor*2.4+j*PI/2
		drops[index].position = at
		drops[index].visible = true
		ages[index] = 0.0
		velocities[index] = Vector3(cos(angle),1.3+j*0.19,sin(angle))*power
	splash_cursor = (splash_cursor+1)%waves.size()

func _advance_channel(dt: float, samples: Array[Dictionary], layout: RefCounted) -> void:
	if not channel_steps.is_empty():
		for key in channel_steps.keys():
			channel_steps[key] -= dt
			if channel_steps[key] <= 0.0:
				channel_steps.erase(key)
	for sample in samples:
		var identity: String = sample.get("id", "")
		if channel_steps.has(identity):
			continue
		var foot: Vector3 = sample.foot
		if foot.y > CHANNEL_LEVEL + 0.15 or foot.y < CHANNEL_LEVEL - 0.15:
			continue
		var speed := Vector2(sample.velocity.x, sample.velocity.z).length()
		if speed < 0.25:
			continue
		var p := Vector2(foot.x, foot.z)
		for area: Dictionary in layout.water:
			if area.type != "drainage_channel" or not area.rect.has_point(p):
				continue
			var dry := false
			for crossing: Dictionary in layout.crossings:
				if crossing.water == area.id and crossing.type != "shallow" and crossing.rect.has_point(p):
					dry = true
					break
			if dry:
				continue
			var power := clampf(speed * 0.24, 0.38, 1.0)
			_splash(Vector3(p.x, CHANNEL_LEVEL, p.y), power)
			_ripple(p, power)
			channel_steps[identity] = STEP_INTERVAL
			break

func advance(dt: float, samples: Array[Dictionary], layout: RefCounted, gust: float, amount: float) -> void:
	wind = clampf(gust,0,1)
	rain = clampf(amount,0,1)
	for i in drops.size():
		if ages[i] < 0.0:
			continue
		ages[i] += dt
		drops[i].position += velocities[i]*dt - Vector3.UP*4.9*dt*dt
		velocities[i].y -= 9.8*dt
		if velocities[i].y < -4.9*ages[i]:
			drops[i].visible = false
			ages[i] = -1.0
	for i in waves.size():
		if waves[i].w > 0.0:
			waves[i].z += dt
			waves[i].w = maxf(0,waves[i].w-dt*0.85)
	_advance_channel(dt, samples, layout)
	for actor_id in splash_cooldowns.keys():
		splash_cooldowns[actor_id] -= dt
		if splash_cooldowns[actor_id] <= 0.0:
			splash_cooldowns.erase(actor_id)
	var next_steps: Dictionary = {}
	for sample in samples:
		var identity: String = sample.get("id","")
		if splash_cooldowns.has(identity):
			if ford_steps.has(identity):
				next_steps[identity] = ford_steps[identity]
			continue
		var foot: Vector3 = sample.foot
		var p := Vector2(foot.x,foot.z)
		var speed := Vector2(sample.velocity.x,sample.velocity.z).length()
		if speed < 0.25:
			continue
		for area: Dictionary in layout.water:
			if area.type != "river" or not area.rect.has_point(p):
				continue
			if area.type == "river" and layout.river_depth_at(p) <= 0.0:
				continue
			var y: float = layout.RIVER_LEVEL if area.type == "river" else -0.3475
			if foot.y > y + 0.15 or foot.y < y - (0.38 if area.type == "river" else 0.15):
				continue
			var dry := false
			var in_ford := false
			for crossing: Dictionary in layout.crossings:
				if crossing.water != area.id or not crossing.rect.has_point(p):
					continue
				if crossing.type != "shallow":
					dry = true
					break
				in_ford = area.type == "river"
			if dry:
				continue
			var power := clampf(speed*0.24,0.38,1.0)
			_splash(Vector3(p.x,y,p.y),power)
			# Below the splash minimum, keep slow ford ripples sensitive to speed.
			if in_ford:
				power *= 0.55 + 0.45 * smoothstep(0.25, 0.38 / 0.24, speed)
			_ripple(p,power)
			if in_ford:
				# A softer ring between consecutive wet steps, without extra drops.
				var previous: Vector2 = ford_steps.get(identity,p)
				var stride := previous.distance_to(p)
				if dt <= STEP_INTERVAL * 2.0 and stride >= 0.25 and stride <= 1.6 and layout.river_depth_at(previous.lerp(p,0.5)) > 0.0:
					_ripple(previous.lerp(p,0.5),power*0.75)
				next_steps[identity] = p
			splash_cooldowns[identity] = STEP_INTERVAL
			break
	ford_steps = next_steps
	for i in range(materials.size()-1,-1,-1):
		var mat := materials[i].get_ref() as ShaderMaterial
		if mat == null:
			materials.remove_at(i)
		else:
			_upload(mat)
