extends SceneTree
const Preview = preload("res://assets/3d/mapas/colecao_vila_preview.gd")

func _initialize() -> void:
	call_deferred("_run")

func _box(parent: Node3D, pos: Vector3, size: Vector3, color: Color) -> void:
	var mesh := MeshInstance3D.new()
	var geometry := BoxMesh.new()
	geometry.size = size
	mesh.mesh = geometry
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = 0.95
	mesh.material_override = mat
	parent.add_child(mesh)
	mesh.position = pos

func _run() -> void:
	var world := Node3D.new()
	root.add_child(world)
	var preview := Preview.new()
	world.add_child(preview)
	if not preview.build():
		quit(1)
		return
	# Simple review environment, not a modification to the actual world layout.
	_box(world,Vector3(0,-0.12,0),Vector3(12,.24,10),Color("#777a70"))
	_box(world,Vector3(0,.04,-3.7),Vector3(10,.08,1.4),Color("#969487"))
	_box(world,Vector3(0,.04,3.7),Vector3(10,.08,1.4),Color("#969487"))
	for x in range(-4,5):
		_box(world,Vector3(x,.085,-3.7),Vector3(.018,.005,1.35),Color("#61645d"))
		_box(world,Vector3(x,.085,3.7),Vector3(.018,.005,1.35),Color("#61645d"))
	for z in [-3.0,3.0]:
		_box(world,Vector3(0,.042,z),Vector3(10,.084,.12),Color("#a5a397"))
	# Closed footprint collision verification via actual physics raycasts.
	await physics_frame
	await physics_frame
	var space := world.get_world_3d().direct_space_state
	var hits := 0
	var moving_rids: Array[RID] = []
	for entry in preview.moving_colliders:
		moving_rids.append(entry["body"].get_rid())
	for body in preview.colliders:
		var shape := body.get_child(0) as CollisionShape3D
		var center := shape.global_position
		var query := PhysicsRayQueryParameters3D.create(center+Vector3.UP*3,center-Vector3.UP*3,1)
		query.exclude = moving_rids
		var hit := space.intersect_ray(query)
		if not hit.is_empty() and hit.get("collider") == body:
			hits += 1
	print("PROPS=",preview.props.size()," COLLISION_HITS=",hits," ANIMATION_CLIPS=",preview.animations.size())
	if hits != 7 or preview.animations.size() != 4:
		push_error("Preview validation failed")
		quit(1)
		return
	print("PREVIEW_VALIDATION=PASS")
	var args := OS.get_cmdline_user_args()
	if args.is_empty():
		quit(0)
		return
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color("#333c43")
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color("#b4c4cd")
	env.environment.ambient_light_energy = .55
	world.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50,-30,0)
	sun.light_energy = 1.25
	sun.shadow_enabled = true
	world.add_child(sun)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 9.5
	world.add_child(camera)
	camera.position = Vector3(7,10,10)
	camera.look_at(Vector3(0,.3,0))
	camera.make_current()
	for shot in ["fechado","aberto"]:
		preview.set_preview_pose(shot == "aberto")
		await process_frame
		await process_frame
		RenderingServer.force_draw()
		if root.get_texture().get_image().save_png(args[0].path_join(shot+".png")) != OK:
			quit(1)
			return
	print("CAPTURE=PASS")
	quit(0)
