extends Node3D
## Isolated visual comparison; no campaign state or gameplay changes.
const WATER := preload("res://assets/materials/canal_surface.tres")
const WATER_V13 := preload("res://cenas/prototipos/agua/canal_v13.gdshader")
const ATMOSPHERE := preload("res://cenas/prototipos/agua/canal_atmosphere.gdshader")
const BED_SHADER := preload("res://cenas/prototipos/agua/canal_bed.gdshader")
const GRAVEL_ALBEDO := preload("res://assets/residential_quality/textures/gravel/gravel_diff_1k.jpg")
const GRAVEL_NORMAL := preload("res://assets/residential_quality/textures/gravel/gravel_nor_gl_1k.jpg")
var _v14_surfaces: Array[MeshInstance3D] = []
var _v14_origin := Vector3.ZERO
var _impact_pos := Vector2.ZERO
var _impact_age := -1.0
const BANK_SHADER := preload("res://cenas/prototipos/agua/canal_bank.gdshader")
var _reflection: SubViewport
var _mirror_camera: Camera3D
var _geometry_reflection: SubViewport
var _geometry_camera: Camera3D
const FLOW_SIM := preload("res://cenas/prototipos/agua/local_water_sim.gd")
const FLOW_LEGACY := preload("res://cenas/prototipos/agua/local_water_sim_v10.gd")
var _sim: RefCounted
var _old_water: ShaderMaterial
var _old_sim: RefCounted
const SPLASHES := preload("res://cenas/prototipos/agua/water_splashes.gd")
var _splashes: Node3D
var _left_splashes: Node3D
var _left_origin := Vector3.ZERO
var _logs: Array[MeshInstance3D] = []
var _moving := true
var _motion_time := 0.0
var _motion_accum := 0.0
var _last_contact := Vector2.ZERO
var _reflection_frame := 0
var _reflection_interval := 1
var _reflection_scale := 0.75
var _legacy_solver := false
const CONTACT_DT := 1.0/30.0

func _ready() -> void:
	_legacy_solver = "--legacy-runtime" in OS.get_cmdline_user_args()
	var solver: GDScript = FLOW_LEGACY if _legacy_solver else FLOW_SIM
	get_viewport().msaa_3d = Viewport.MSAA_DISABLED
	get_viewport().screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA
	var concrete := ShaderMaterial.new()
	concrete.shader = BANK_SHADER
	var ground := _material(Color("73774d"))
	WATER.set_shader_parameter("sun_direction", $Sun.global_basis.z.normalized())
	WATER.set_shader_parameter("sun_strength", $Sun.light_energy * 0.9)
	var old_water := ShaderMaterial.new()
	old_water.shader = WATER_V13
	# Use the exact V12 material overrides; both specimens share the sky.
	for key: String in ["absorption","scatter_color","flow_speed","wave_strength","refraction_strength","foam_strength","turbidity","suspended_sediment","contact_foam_strength","caustic_strength","roughness","reflection_softness","reflection_distortion","geometric_amplitude","sediment_strength","micro_strength"]:
		old_water.set_shader_parameter(key,WATER.get_shader_parameter(key))
	_old_water = old_water
	old_water.set_shader_parameter("sun_direction", $Sun.global_basis.z.normalized())
	old_water.set_shader_parameter("sun_strength", $Sun.light_energy * 0.9)
	var right := Vector3(1.0, 0.0, -1.0).normalized()
	_left_origin = -right * 8.5
	_build_channel(_left_origin, old_water, concrete, ground)
	_v14_origin = right * 8.5
	_build_channel(_v14_origin, WATER, concrete, ground)
	var center := Vector2(_v14_origin.x, _v14_origin.z)
	_sim = solver.new(Rect2(center-Vector2(4,8), Vector2(8,16)), center+Vector2(-0.55,-1.6), 0.42,true)
	WATER.set_shader_parameter("flow_field", _sim.texture)
	WATER.set_shader_parameter("flow_simulation_enabled", true)
	var left_center := Vector2(_left_origin.x, _left_origin.z)
	_old_sim = solver.new(Rect2(left_center-Vector2(4,8), Vector2(8,16)), left_center+Vector2(-0.55,-1.6), 0.42,true)
	old_water.set_shader_parameter("flow_field", _old_sim.texture)
	old_water.set_shader_parameter("flow_simulation_enabled", true)
	_splashes = SPLASHES.new()
	add_child(_splashes)
	_left_splashes = SPLASHES.new()
	add_child(_left_splashes)
	$Camera.look_at(Vector3.ZERO, Vector3.UP)
	var args := OS.get_cmdline_user_args()
	if "--balanced" in args:
		_reflection_interval = 2
		_reflection_scale = 0.55
		WATER.set_shader_parameter("refraction_steps",5)
		args.erase("--balanced")
	var capture_delay := 1.0
	if "--quick" in args:
		capture_delay = 0.22
		args.erase("--quick")
	if "--landscape" in args:
		ground.albedo_texture = load("res://assets/residential_quality/textures/grass_path_2/grass_path_2_diff_1k.jpg")
		ground.uv1_scale = Vector3(3.0,3.0,3.0)
		ground.albedo_color = Color(0.74,0.78,0.63)
		if not _build_landscape(_left_origin) or not _build_landscape(_v14_origin):
			push_error("Landscape asset missing")
			get_tree().quit(1)
			return
		args.erase("--landscape")
	if "--rain" in args:
		_set_weather(true)
		WATER.set_shader_parameter("rain_intensity",0.85)
		_old_water.set_shader_parameter("rain_intensity",0.85)
		args.erase("--rain")
	if "--overcast" in args:
		_set_weather(true)
		args.erase("--overcast")
	elif "--sunset" in args:
		_set_weather(false)
		args.erase("--sunset")
	if not "--plain-sky" in args:
		_install_atmosphere()
	args.erase("--plain-sky")
	_moving = not "--static" in args
	args.erase("--static")
	if _moving:
		_build_logs()
	if "--bridge" in args:
		var bridge_scene := load("res://assets/3d/mapas/environment_3d/pedestrian_footbridge/passarela_metalica.glb") as PackedScene
		if bridge_scene == null:
			push_error("Could not load campaign footbridge")
			get_tree().quit(1)
			return
		for origin: Vector3 in [-right * 8.5, _v14_origin]:
			var bridge := bridge_scene.instantiate() as Node3D
			add_child(bridge)
			bridge.position = origin + Vector3(0.0, 0.0, 2.8)
			for instance: Node in bridge.find_children("*", "MeshInstance3D", true, false):
				(instance as MeshInstance3D).layers = 3
		args.erase("--bridge")
	if "--lowangle" in args:
		$Camera.projection = Camera3D.PROJECTION_PERSPECTIVE
		$Camera.position = _v14_origin + Vector3(2.2, 1.6, 8.9)
		$Camera.look_at(_v14_origin + Vector3(0, -0.18, -2.2), Vector3.UP)
		$Camera.fov = 52.0
		$Legend.hide()
		args.erase("--lowangle")
	if "--closeup" in args:
		$Camera.position = _v14_origin + Vector3(10, 16, 10)
		$Camera.look_at(_v14_origin, Vector3.UP)
		$Camera.size = 12.5
		$Legend.hide()
		args.erase("--closeup")
	if "--check-depth" in args:
		var d: Dictionary = _sim.depth_diagnostics()
		print("DEPTH: ",d)
		var valid: bool = d.center_depth > d.shore_depth and d.center_speed > d.shore_speed and d.cfl < 0.707
		print("DEPTH CHECK ","PASS" if valid else "FAIL")
		get_tree().quit(0 if valid else 1)
		return
	if "--check-flow" in args:
		_sim.impact(center+Vector2(1.2,1.4))
		for i in range(30):
			_sim.advance(1.0/30.0)
		var first: Dictionary = _sim.diagnostics()
		for i in range(150):
			_sim.advance(1.0/30.0)
		var last: Dictionary = _sim.diagnostics()
		print("FLOW after 1s: ",first," after 6s: ",last)
		var ok: bool = first.peak > 0.001 and first.peak < 0.12 and first.foam > 0.0 and last.solid_peak == 0.0 and last.energy < first.energy
		print("FLOW CHECK ","PASS" if ok else "FAIL")
		get_tree().quit(0 if ok else 1)
		return
	if "--check-motion" in args:
		_splashes.burst(center,1.0,Vector2.ZERO,32)
		for i in range(30):
			_step_interaction(CONTACT_DT)
			_sim.advance(CONTACT_DT)
		var motion: Dictionary = _sim.diagnostics()
		var drops: Dictionary = _splashes.diagnostics()
		print("MOTION: ",motion," DROPS: ",drops)
		var pass_motion: bool = motion.peak > 0.001 and motion.peak < 0.12 and motion.foam > 0.0 and motion.solid_peak == 0.0 and drops.spawned >= 32 and drops.landed > 0
		print("MOTION CHECK ","PASS" if pass_motion else "FAIL")
		get_tree().quit(0 if pass_motion else 1)
		return
	_setup_reflection()
	# Orthographic sky projection stretches cloud directions; keep the mirrored sky intact.
	if $Camera.projection == Camera3D.PROJECTION_ORTHOGONAL:
		var camera_environment := $WorldEnvironment.environment.duplicate() as Environment
		camera_environment.background_mode = Environment.BG_COLOR
		camera_environment.background_color = Color(0.20,0.24,0.25)
		$Camera.environment = camera_environment
	if "--benchmark" in args:
		if "--v13-only" in args:
			for surface in _v14_surfaces:
				surface.material_override = _old_water
			# Keep the right domain's actual data independent from the left domain.
			var baseline := _old_water.duplicate() as ShaderMaterial
			baseline.set_shader_parameter("flow_field",_sim.texture)
			for surface in _v14_surfaces:
				surface.material_override = baseline
		for i in range(30):
			await RenderingServer.frame_post_draw
		var times: Array[float] = []
		var previous := Time.get_ticks_usec()
		for i in range(120):
			await RenderingServer.frame_post_draw
			var now := Time.get_ticks_usec()
			times.append(float(now-previous)/1000.0)
			previous = now
		times.sort()
		var sum := 0.0
		for ms in times:
			sum += ms
		print("BENCH wall frame ms mean=",sum/120.0," median=",times[60]," p95=",times[113]," frames=120")
		get_tree().quit(0)
		return
	if "--impact" in args:
		_trigger_impact(Vector2(_v14_origin.x, _v14_origin.z))
		args.erase("--impact")
	if args.size() >= 2 and args[0] == "--capture":
		for path: String in args.slice(1):
			await get_tree().create_timer(capture_delay).timeout
			await RenderingServer.frame_post_draw
			var result := get_viewport().get_texture().get_image().save_png(path)
			if path.ends_with("geometry_check.png") and is_instance_valid(_geometry_reflection):
				_geometry_reflection.get_texture().get_image().save_png(path.get_basename()+"_buffer.png")
			if path.ends_with("lowangle_hd.png"):
				var mirror_result := _reflection.get_texture().get_image().save_png(path.get_basename() + "_mirror.png")
				if mirror_result != OK:
					push_error("Mirror capture failed: %s" % mirror_result)
					get_tree().quit(mirror_result)
					return
			if result != OK:
				push_error("Water preview capture failed: %s" % result)
				get_tree().quit(result)
				return
		get_tree().quit(0)

func _setup_reflection() -> void:
	_reflection = SubViewport.new()
	_reflection.size = Vector2i(get_viewport().get_visible_rect().size * _reflection_scale)
	_reflection.world_3d = get_world_3d()
	_reflection.render_target_update_mode = SubViewport.UPDATE_ALWAYS if _reflection_interval == 1 else SubViewport.UPDATE_ONCE
	_reflection.use_hdr_2d = true
	_reflection.msaa_3d = Viewport.MSAA_2X
	add_child(_reflection)
	_mirror_camera = Camera3D.new()
	_mirror_camera.cull_mask = 2
	_reflection.add_child(_mirror_camera)
	_mirror_camera.current = true
	_sync_reflection()
	WATER.set_shader_parameter("planar_reflection", _reflection.get_texture())
	WATER.set_shader_parameter("planar_enabled", true)
	_old_water.set_shader_parameter("planar_reflection", _reflection.get_texture())
	_old_water.set_shader_parameter("planar_enabled", true)
	# Perspective already has a coherent planar sky. Isolate geometry only for orthographic views.
	if $Camera.projection != Camera3D.PROJECTION_ORTHOGONAL:
		WATER.set_shader_parameter("directional_sky",false)
		return
	_geometry_reflection = SubViewport.new()
	_geometry_reflection.size = _reflection.size
	_geometry_reflection.world_3d = get_world_3d()
	_geometry_reflection.transparent_bg = true
	_geometry_reflection.use_hdr_2d = false
	_geometry_reflection.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(_geometry_reflection)
	_geometry_camera = Camera3D.new()
	_geometry_camera.cull_mask = 2
	_geometry_reflection.add_child(_geometry_camera)
	var env := $WorldEnvironment.environment.duplicate() as Environment
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0,0,0,0)
	_geometry_camera.environment = env
	_geometry_camera.current = true
	_sync_reflection()
	WATER.set_shader_parameter("geometry_reflection",_geometry_reflection.get_texture())
	WATER.set_shader_parameter("directional_sky",true)
	var sky_mat = $WorldEnvironment.environment.sky.sky_material
	if sky_mat is ShaderMaterial:
		WATER.set_shader_parameter("sky_color",sky_mat.get_shader_parameter("zenith"))
		WATER.set_shader_parameter("horizon_color",sky_mat.get_shader_parameter("horizon"))
		for key: String in ["cloud_light","cloud_shadow","cloud_cover"]:
			WATER.set_shader_parameter(key,sky_mat.get_shader_parameter(key))
	else:
		WATER.set_shader_parameter("cloud_cover",0.0)

func _sync_reflection() -> void:
	if not is_instance_valid(_mirror_camera):
		return
	var camera: Camera3D = $Camera
	var target_size := Vector2i(get_viewport().get_visible_rect().size * _reflection_scale)
	if _reflection.size != target_size:
		_reflection.size = target_size
	var pos := camera.global_position
	pos.y = 2.0 * -0.3475 - pos.y
	var forward := -camera.global_basis.z
	forward.y = -forward.y
	var up := camera.global_basis.y
	up.y = -up.y
	_mirror_camera.global_position = pos
	_mirror_camera.look_at(pos + forward, up)
	_mirror_camera.projection = camera.projection
	_mirror_camera.size = camera.size
	_mirror_camera.fov = camera.fov
	_mirror_camera.near = camera.near
	_mirror_camera.far = camera.far
	if is_instance_valid(_geometry_camera):
		_geometry_reflection.size = target_size
		_geometry_camera.global_transform = _mirror_camera.global_transform
		_geometry_camera.projection = camera.projection
		_geometry_camera.size = camera.size
		_geometry_camera.fov = camera.fov
		_geometry_camera.near = camera.near
		_geometry_camera.far = camera.far

func _trigger_impact(at: Vector2) -> void:
	_impact_pos = at
	_impact_age = 0.0
	if _sim != null:
		_sim.impact(at)
		var corresponding := at+Vector2(_left_origin.x-_v14_origin.x,_left_origin.z-_v14_origin.z)
		_old_sim.impact(corresponding)
		_splashes.burst(at,1.25,Vector2.ZERO,48)
		_left_splashes.burst(corresponding,1.25,Vector2.ZERO,48)

func _process(delta: float) -> void:
	_reflection_frame += 1
	_sync_reflection()
	if is_instance_valid(_reflection) and _reflection_interval > 1 and _reflection_frame % _reflection_interval == 0:
		_reflection.render_target_update_mode = SubViewport.UPDATE_ONCE
	_motion_accum = minf(_motion_accum+delta,CONTACT_DT*4.0)
	var stepped := false
	while _motion_accum >= CONTACT_DT:
		_step_interaction(CONTACT_DT)
		if _sim != null:
			if _legacy_solver:
				_sim.advance(CONTACT_DT)
				_old_sim.advance(CONTACT_DT)
			else:
				_sim.advance(CONTACT_DT,false)
				_old_sim.advance(CONTACT_DT,false)
				stepped = true
		_motion_accum -= CONTACT_DT
	if stepped:
		_sim.flush_texture()
		_old_sim.flush_texture()
	if _impact_age < 0.0:
		return
	_impact_age += delta
	for surface in _v14_surfaces:
		surface.set_instance_shader_parameter("ripple_event", Vector4(_impact_pos.x, _impact_pos.y, _impact_age, 1.0))
	if _impact_age > 5.0:
		_impact_age = -1.0

func _build_logs() -> void:
	var wood := _material(Color("604535"))
	wood.roughness = 0.88
	for origin: Vector3 in [_left_origin,_v14_origin]:
		var body := MeshInstance3D.new()
		var log_mesh := CylinderMesh.new()
		log_mesh.top_radius = 0.17
		log_mesh.bottom_radius = 0.20
		log_mesh.height = 0.92
		log_mesh.radial_segments = 12
		log_mesh.material = wood
		body.mesh = log_mesh
		body.rotation.z = PI*0.5
		body.position = origin+Vector3(1.4,-0.28,-3.7)
		body.layers = 3
		add_child(body)
		_logs.append(body)
	_last_contact = Vector2(_v14_origin.x+1.4,_v14_origin.z-3.7)

func _step_interaction(dt: float) -> void:
	_motion_time += dt
	if _moving and _logs.size() == 2:
		# A deterministic tow path, identical in the two samples.
		var z := -3.7+3.4*(1.0-cos(_motion_time*0.54))
		var x := 1.4+0.22*sin(_motion_time*0.86)
		for i in range(2):
			var origin := _left_origin if i == 0 else _v14_origin
			_logs[i].position = origin+Vector3(x,-0.28+sin(_motion_time*3.5)*0.013,z)
			_logs[i].rotation.x = sin(_motion_time*2.3)*0.045
		var contact := Vector2(_v14_origin.x+x,_v14_origin.z+z)
		var velocity := (contact-_last_contact)/dt
		_sim.moving_contact(contact,velocity,0.35,dt)
		_old_sim.moving_contact(contact+Vector2(_left_origin.x-_v14_origin.x,_left_origin.z-_v14_origin.z),velocity,0.35,dt)
		if velocity.length() > 0.7 and int(_motion_time*30.0)%5 == 0:
			_splashes.burst(contact+velocity.normalized()*0.25,0.55,velocity,5)
			_left_splashes.burst(contact+velocity.normalized()*0.25+Vector2(_left_origin.x-_v14_origin.x,_left_origin.z-_v14_origin.z),0.55,velocity,5)
		_last_contact = contact
	var hits: Array[Vector2] = _splashes.step(dt)
	_left_splashes.step(dt)
	# Secondary surface impacts are deliberately capped per step.
	for i in range(mini(hits.size(),6)):
		_sim.impact(hits[i],0.045)
		_old_sim.impact(hits[i]+Vector2(_left_origin.x-_v14_origin.x,_left_origin.z-_v14_origin.z),0.045)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var camera: Camera3D = $Camera
		var ray_origin := camera.project_ray_origin(event.position)
		var ray_dir := camera.project_ray_normal(event.position)
		var hit: Variant = Plane(Vector3.UP, -0.3475).intersects_ray(ray_origin, ray_dir)
		if hit is Vector3 and abs(hit.x - _v14_origin.x) < 3.7 and abs(hit.z - _v14_origin.z) < 7.7:
			_trigger_impact(Vector2(hit.x, hit.z))

func _material(color: Color) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = 0.96
	return mat

func _box(pos: Vector3, size: Vector3, mat: Material) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	instance.mesh = mesh
	instance.material_override = mat
	instance.position = pos
	add_child(instance)
	return instance

func _build_channel(origin: Vector3, water: Material, concrete: Material, ground: Material) -> void:
	# Match the campaign's 8 m drainage channel dimensions and surface level.
	# Split into two meshes so the preview also exposes a possible seam.
	var bounds := Vector4(origin.x - 4.0, origin.z - 8.0, origin.x + 4.0, origin.z + 8.0)
	for z: float in [-4.0, 4.0]:
		var surface := _box(origin + Vector3(0.0, -0.3475, z), Vector3(8.0, 0.025, 8.0), water)
		var grid := PlaneMesh.new()
		grid.size = Vector2(8.0, 8.0)
		grid.subdivide_width = 95
		grid.subdivide_depth = 95
		surface.mesh = grid
		surface.extra_cull_margin = 0.15
		surface.set_instance_shader_parameter("bank_bounds", bounds)
		if water == WATER:
			_v14_surfaces.append(surface)
		surface.set_instance_shader_parameter("obstacle", Vector4(origin.x - 0.55, origin.z - 1.6, 0.42, 1.0))
	# Identical pier/obstacles and above-water structures in both samples.
	var pier := _box(origin + Vector3(-0.55, 0.05, -1.6), Vector3(0.7, 1.4, 0.7), concrete)
	pier.layers = 3
	var post_mat := _material(Color("66503a"))
	for z: float in [-4.0, 0.0, 4.0]:
		var post := _box(origin + Vector3(-4.65, 0.65, z), Vector3(0.14, 1.3, 0.14), post_mat)
		post.layers = 3
	var rail := _box(origin + Vector3(-4.65, 0.98, 0.0), Vector3(0.12, 0.12, 9.0), post_mat)
	rail.layers = 3
	var sediment := ShaderMaterial.new()
	sediment.shader = BED_SHADER
	sediment.set_shader_parameter("gravel_albedo",GRAVEL_ALBEDO)
	sediment.set_shader_parameter("gravel_normal",GRAVEL_NORMAL)
	_build_bed(origin,sediment)
	# Identical submerged gravel and shallows in both specimens.
	var rng := RandomNumberGenerator.new()
	rng.seed = 2203
	var clusters: Array[Vector2] = [Vector2(-2.7,-5.0),Vector2(2.5,-2.0),Vector2(-1.7,3.3),Vector2(2.9,6.2),Vector2(0.3,-0.6)]
	for i in range(185):
		var center := clusters[i%clusters.size()]
		var x := clampf(center.x+rng.randfn(0.0,0.78),-3.6,3.6)
		var z := clampf(center.y+rng.randfn(0.0,1.1),-7.6,7.6)
		var s := lerpf(0.055,0.48,pow(rng.randf(),2.1))
		var stone := _material(Color("4c4b40").lerp(Color("a99c80"), rng.randf()))
		stone.roughness = 0.83
		var pebble := _box(origin + Vector3(x, _bed_height(x,z)+s*0.08, z), Vector3(s, rng.randf_range(0.07, 0.22), s * rng.randf_range(0.6, 1.5)), stone)
		var rounded := SphereMesh.new()
		rounded.radius = s * 0.5
		rounded.height = s
		rounded.radial_segments = 12
		rounded.rings = 6
		pebble.mesh = rounded
		pebble.scale = Vector3(rng.randf_range(0.7,1.35),rng.randf_range(0.30,0.58),rng.randf_range(0.65,1.4))
		pebble.rotation.y = rng.randf_range(0.0, TAU)
	for side: float in [-1.0, 1.0]:
		var bank := _box(origin + Vector3(side * 3.88, -0.34, 0.0), Vector3(0.24, 0.66, 16.0), concrete)
		bank.layers = 3
		_box(origin + Vector3(side * 4.9, -0.12, 0.0), Vector3(1.8, 0.24, 16.0), ground)

func _bed_height(x: float,z: float) -> float:
	# Continuous shelf, no hard step at the edge. Both specimens share this relief.
	var edge := maxf(0.0,3.85-absf(x))
	var deep := smoothstep(0.0,2.25,edge)
	var ripples := sin(x*2.5+sin(z*0.7))*0.028+sin(z*1.91+x*0.8)*0.018
	return lerpf(-0.43,-1.02,deep)+ripples*deep

func _build_bed(origin: Vector3,material: Material) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for iz in range(80):
		for ix in range(40):
			var x := -4.0+ix*0.2
			var z := -8.0+iz*0.2
			var a := Vector3(x,_bed_height(x,z),z)
			var b := Vector3(x+0.2,_bed_height(x+0.2,z),z)
			var c := Vector3(x,_bed_height(x,z+0.2),z+0.2)
			var d := Vector3(x+0.2,_bed_height(x+0.2,z+0.2),z+0.2)
			for p: Vector3 in [a,b,c,b,d,c]:
				st.set_uv(Vector2(p.x,p.z))
				st.add_vertex(p)
	st.index()
	st.generate_normals()
	st.generate_tangents()
	var bed := MeshInstance3D.new()
	bed.mesh = st.commit()
	bed.material_override = material
	bed.position = origin
	add_child(bed)

func _set_weather(overcast: bool) -> void:
	var sky_mat: ProceduralSkyMaterial = $WorldEnvironment.environment.sky.sky_material
	if overcast:
		$Sun.light_energy = 0.22
		$Sun.light_color = Color(0.82,0.88,1.0)
		sky_mat.sky_top_color = Color(0.46,0.50,0.54)
		sky_mat.sky_horizon_color = Color(0.68,0.70,0.72)
		$WorldEnvironment.environment.ambient_light_energy = 0.85
	else:
		$Sun.rotation_degrees = Vector3(-18,-135,0)
		$Sun.light_energy = 1.15
		$Sun.light_color = Color(1.0,0.67,0.37)
		sky_mat.sky_top_color = Color(0.20,0.32,0.55)
		sky_mat.sky_horizon_color = Color(0.90,0.58,0.34)
		$WorldEnvironment.environment.ambient_light_energy = 0.48
	for material: ShaderMaterial in [WATER,_old_water]:
		material.set_shader_parameter("sun_direction",$Sun.global_basis.z.normalized())
		material.set_shader_parameter("sun_strength",$Sun.light_energy*0.9)
		material.set_shader_parameter("sky_color",sky_mat.sky_top_color)
		material.set_shader_parameter("horizon_color",sky_mat.sky_horizon_color)
	for material: ShaderMaterial in [WATER,_old_water]:
		material.set_shader_parameter("sun_tint",$Sun.light_color)
		material.set_shader_parameter("wind_exposure",0.85 if overcast else 0.36)

func _build_landscape(origin: Vector3) -> bool:
	var base := "res://assets/residential_quality/plants/"
	var shrubs := load(base+"shrub_02/shrub_02_1k.gltf") as PackedScene
	var grass := load(base+"grass_medium_02/grass_medium_02_1k.gltf") as PackedScene
	var rocks := load("res://assets/3d/mapas/environment_3d/nature_rocks/rock_rounded.glb") as PackedScene
	var trees := load(base+"searsia_lucida/searsia_lucida_1k.gltf") as PackedScene
	if shrubs == null or grass == null or rocks == null or trees == null:
		return false
	var shrub_mat := _plant_material("shrub_02")
	var grass_mat := _plant_material("grass_medium_02")
	var tree_mat := _plant_material("searsia_lucida")
	var rock_mat := _material(Color(0.62,0.60,0.54))
	rock_mat.vertex_color_use_as_albedo = true
	var rng := RandomNumberGenerator.new()
	rng.seed = 9402
	var terrain := StandardMaterial3D.new()
	terrain.albedo_color = Color(0.58,0.61,0.42)
	terrain.roughness = 0.94
	var tex := load("res://assets/residential_quality/textures/grass_path_2/grass_path_2_diff_1k.jpg") as Texture2D
	if tex != null:
		terrain.albedo_texture = tex
		terrain.uv1_scale = Vector3(3.0,3.0,3.0)
	for side: float in [-1.0,1.0]:
		var strip := _box(origin+Vector3(side*6.1,-0.24,0.0),Vector3(4.0,0.22,17.0),terrain)
		strip.layers = 3
		for j in range(9):
			var z := -7.5+j*1.8+rng.randf_range(-0.36,0.36)
			_place_nature(shrubs,origin+Vector3(side*rng.randf_range(5.1,6.8),0.015,z),rng.randf_range(0.85,1.65),rng.randf_range(0.0,TAU),shrub_mat)
		for j in range(20):
			_place_nature(grass,origin+Vector3(side*rng.randf_range(4.2,5.8),0.015,rng.randf_range(-7.6,7.6)),rng.randf_range(0.20,0.46),rng.randf_range(0.0,TAU),grass_mat)
		for j in range(4):
			_place_nature(rocks,origin+Vector3(side*rng.randf_range(4.4,5.5),0.015,rng.randf_range(-7.3,7.3)),rng.randf_range(0.25,0.65),rng.randf_range(0.0,TAU),rock_mat)
		for j in range(3):
			_place_nature(trees,origin+Vector3(side*7.2,0.0,-6.0+j*5.9),rng.randf_range(2.4,3.6),rng.randf_range(0.0,TAU),tree_mat,3)
	return true

func _plant_material(species: String) -> StandardMaterial3D:
	var base := "res://assets/residential_quality/plants/"+species+"/textures/"+species
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = load(base+"_albedo_alpha_1k.png")
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	mat.alpha_scissor_threshold = 0.10 if species == "grass_medium_02" else 0.42
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.roughness = 0.88
	mat.metallic_specular = 0.24
	mat.normal_enabled = true
	mat.normal_texture = load(base+"_nor_gl_1k.jpg")
	mat.vertex_color_use_as_albedo = true
	mat.backlight_enabled = true
	mat.backlight = Color(0.12,0.16,0.07)
	return mat

func _place_nature(scene: PackedScene, at: Vector3, height: float, angle: float, material: Material, first_variant: int = 0) -> void:
	# Original plant scenes contain multiple showroom variants. Use one mesh, not the entire showroom.
	var source := scene.instantiate() as Node3D
	var variants := source.find_children("*","MeshInstance3D",true,false)
	if variants.is_empty():
		source.free()
		return
	var start := mini(first_variant,variants.size()-1)
	var index := start+int(angle*100.0)%(variants.size()-start)
	var variant := variants[index] as MeshInstance3D
	var holder := Node3D.new()
	var instance := MeshInstance3D.new()
	instance.mesh = variant.mesh
	instance.basis = variant.basis
	instance.material_override = material
	instance.layers = 3
	var bounds := Transform3D(instance.basis,Vector3.ZERO)*instance.mesh.get_aabb()
	source.free()
	if bounds.size.y < 0.001:
		instance.free()
		holder.free()
		return
	add_child(holder)
	holder.add_child(instance)
	instance.position = -Vector3(bounds.get_center().x,bounds.position.y,bounds.get_center().z)
	holder.scale = Vector3.ONE*(height/bounds.size.y)
	holder.rotation.y = angle
	holder.position = at

func _install_atmosphere() -> void:
	var environment: Environment = $WorldEnvironment.environment
	var previous: ProceduralSkyMaterial = environment.sky.sky_material
	var sky := Sky.new()
	var mat := ShaderMaterial.new()
	mat.shader = ATMOSPHERE
	var overcast: bool = $Sun.light_energy < 0.4
	var sunset: bool = $Sun.rotation_degrees.x > -30.0
	mat.set_shader_parameter("zenith",previous.sky_top_color if overcast or sunset else Color(0.19,0.40,0.72))
	mat.set_shader_parameter("horizon",previous.sky_horizon_color)
	mat.set_shader_parameter("sun_direction",$Sun.global_basis.z.normalized())
	mat.set_shader_parameter("sunlight",$Sun.light_color)
	mat.set_shader_parameter("sun_energy",$Sun.light_energy)
	mat.set_shader_parameter("cloud_cover",0.90 if overcast else 0.57)
	if sunset:
		mat.set_shader_parameter("cloud_light",Color(0.98,0.74,0.51))
		mat.set_shader_parameter("cloud_shadow",Color(0.37,0.35,0.48))
	elif overcast:
		mat.set_shader_parameter("cloud_light",Color(0.72,0.75,0.78))
		mat.set_shader_parameter("cloud_shadow",Color(0.37,0.42,0.48))
	sky.sky_material = mat
	environment.sky = sky
