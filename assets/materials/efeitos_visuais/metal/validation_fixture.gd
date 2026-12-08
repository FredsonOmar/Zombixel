extends SceneTree

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	root.size = Vector2i(960, 540)
	var world := Node3D.new()
	root.add_child(world)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color(0.19, 0.37, 0.66)
	sky_mat.sky_horizon_color = Color(0.77, 0.84, 0.94)
	sky.sky_material = sky_mat
	env.environment.sky = sky
	world.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-34, -38, 0)
	sun.light_energy = 1.8
	world.add_child(sun)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 4.5
	world.add_child(camera)
	camera.position = Vector3(0, 2.2, 8)
	camera.look_at(Vector3.ZERO)
	camera.current = true
	var materials: Array[ShaderMaterial] = []
	var objects: Array[MeshInstance3D] = []
	for i in range(4):
		var name_key: String = ["steel_clean","steel_painted","steel_weathered","steel_corroded"][i]
		var mat := load("res://assets/materials/efeitos_visuais/metal/" + name_key + ".tres") as ShaderMaterial
		assert(mat != null and mat.shader != null)
		materials.append(mat)
		for j in range(3):
			var obj := MeshInstance3D.new()
			if j == 0:
				var sphere := SphereMesh.new()
				sphere.radius = 0.58
				sphere.height = 1.16
				obj.mesh = sphere
			elif j == 1:
				var cube := BoxMesh.new()
				cube.size = Vector3(1.0,0.95,0.45)
				obj.mesh = cube
				obj.rotation_degrees.y = 22.0
			else:
				var cyl := CylinderMesh.new()
				cyl.top_radius = 0.42
				cyl.bottom_radius = 0.42
				cyl.height = 0.85
				obj.mesh = cyl
			obj.position = Vector3((i-1.5)*1.8, (1-j)*1.35, 0)
			obj.material_override = mat
			world.add_child(obj)
			objects.append(obj)
	var board := await capture("presets")
	assert(board != null)
	for obj in objects:
		obj.visible = false
	var control := objects[0]
	control.visible = true
	control.position = Vector3.ZERO
	camera.size = 1.7
	var material := materials[1].duplicate() as ShaderMaterial
	control.material_override = material
	var phases := ["paint","paint_corrosion","damaged","damaged_rust","bare","bare_rust","no_relief","reset"]
	var images: Array[Image] = []
	for k in range(phases.size()):
		material.set_shader_parameter("paint_coverage", 0.0 if k in [4,5] else 1.0)
		material.set_shader_parameter("paint_damage", 0.88 if k in [2,3,6] else 0.0)
		material.set_shader_parameter("corrosion", 0.9 if k in [1,3,5,6] else 0.0)
		material.set_shader_parameter("relief", 0.0 if k == 6 else 0.002)
		images.append(await capture(phases[k]))
	var checks := [
		["intact paint shields steel",0,1,0.0,0.0001],
		["paint chips",0,2,0.001,1.0],
		["rust on damaged paint",2,3,0.001,1.0],
		["bare steel",0,4,0.001,1.0],
		["bare corrosion",4,5,0.001,1.0],
		["relief toggle",3,6,0.000001,1.0],
		["reset",0,7,0.0,0.0001]
	]
	var passed := 0
	for c in checks:
		var d := distance(images[c[1]],images[c[2]])
		print(c[0], " = ", d)
		if d >= c[3] and d <= c[4]:
			passed += 1
		else:
			push_error("Comparison failed: " + str(c[0]))
	print("STEEL_RESULT ", "PASS" if passed == checks.size() else "FAIL", " ", passed, "/", checks.size())
	quit(0 if passed == checks.size() else 1)

func capture(label: String) -> Image:
	for frame in range(24):
		await process_frame
		await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	assert(img != null and not img.is_empty())
	assert(img.save_png("res://" + label + ".png") == OK)
	return img

func distance(a: Image,b: Image) -> float:
	var total := 0.0
	var count := 0
	for y in range(100,440,2):
		for x in range(290,670,2):
			var c := a.get_pixel(x,y)
			var d := b.get_pixel(x,y)
			total += absf(c.r-d.r)+absf(c.g-d.g)+absf(c.b-d.b)
			count += 3
	return total/count

