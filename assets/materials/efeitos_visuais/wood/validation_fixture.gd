extends SceneTree

const DIR = "res://assets/materials/efeitos_visuais/wood/"
const NAMES = ["wood_natural", "wood_varnished", "wood_weathered", "wood_rotten", "wood_painted", "wood_wet"]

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
	sky.sky_material = ProceduralSkyMaterial.new()
	env.environment.sky = sky
	world.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-28,-28,0)
	sun.light_energy = 1.4
	world.add_child(sun)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 3.7
	world.add_child(camera)
	camera.position = Vector3(0,0,8)
	camera.look_at(Vector3.ZERO)
	camera.current = true
	var objects: Array[MeshInstance3D] = []
	for i in range(NAMES.size()):
		var mat := load(DIR + NAMES[i] + ".tres") as ShaderMaterial
		assert(mat != null and mat.shader != null)
		for key in ["wood_color","wood_normal","wood_roughness"]:
			assert(mat.get_shader_parameter(key) is Texture2D)
		var obj := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = Vector3(1.6,1.4,0.14)
		# A UV-mapped panel uses the full plank scan.
		var quad := QuadMesh.new()
		quad.size = Vector2(1.6,1.4)
		obj.mesh = quad
		obj.position = Vector3((i%3-1)*1.85,(0.5-float(i/3))*1.65,0)
		obj.material_override = mat
		world.add_child(obj)
		objects.append(obj)
	await capture("presets")
	for obj in objects:
		obj.visible = false
	var control := objects[0]
	control.visible = true
	control.position = Vector3.ZERO
	camera.size = 1.7
	var mat := (control.material_override as ShaderMaterial).duplicate() as ShaderMaterial
	control.material_override = mat
	var phases := ["natural","varnish","worn_varnish","dry","split","rot","no_history","paint","chipped","wet","sealed_wet","combined","reset","near","near_split","board_region","normal_off"]
	var images: Array[Image] = []
	for k in range(phases.size()):
		camera.size = 0.45 if k in [13,14] else 1.7
		camera.position = Vector3(-0.48,0.37,8) if k in [13,14] else Vector3(0,0,8)
		mat.set_shader_parameter("varnish", 1.0 if k in [1,2,10] else 0.0)
		mat.set_shader_parameter("varnish_damage", 1.0 if k == 2 else 0.0)
		mat.set_shader_parameter("dryness", 0.9 if k in [3,4,11,13,14] else 0.0)
		mat.set_shader_parameter("splitting", 1.0 if k in [4,11,14] else 0.0)
		mat.set_shader_parameter("rot_amount", 1.0 if k in [5,6,11] else 0.0)
		mat.set_shader_parameter("damp_history", 0.0 if k == 6 else 0.9)
		mat.set_shader_parameter("paint_amount", 1.0 if k in [7,8,11] else 0.0)
		mat.set_shader_parameter("paint_damage", 0.85 if k in [8,11] else 0.0)
		mat.set_shader_parameter("wetness", 1.0 if k in [9,10,11] else 0.0)
		mat.set_shader_parameter("scan_region", Vector4(0.0,0.15,1.0,0.09) if k == 15 else Vector4(0,0,1,1))
		mat.set_shader_parameter("normal_strength", 0.0 if k == 16 else 0.65)
		images.append(await capture(phases[k]))
	var checks := [
		["varnish",0,1,0.001,1.0],
		["worn varnish",1,2,0.001,1.0],
		["dry fibres",0,3,0.001,1.0],
		["splits",3,4,0.000001,1.0],
		["rot",0,5,0.001,1.0],
		["zero damp history",0,6,0.0,0.0001],
		["paint",0,7,0.001,1.0],
		["chipped paint",7,8,0.001,1.0],
		["wet",0,9,0.001,1.0],
		["sealed wet",9,10,0.001,1.0],
		["combined",0,11,0.001,1.0],
		["reset",0,12,0.0,0.0001],
		["close splits",13,14,0.000001,1.0],
		["scan region",0,15,0.001,1.0],
		["normal map",0,16,0.00001,1.0]
	]
	var passed := 0
	for c in checks:
		var d := distance(images[c[1]],images[c[2]])
		print(c[0], " = ", d)
		if d >= c[3] and d <= c[4]:
			passed += 1
		else:
			push_error("Comparison failed: " + str(c[0]))
	print("WOOD_RESULT ", "PASS" if passed == checks.size() else "FAIL", " ", passed, "/", checks.size())
	quit(0 if passed == checks.size() else 1)

func capture(label: String) -> Image:
	for frame in range(18):
		await process_frame
		await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	assert(img != null and not img.is_empty())
	assert(img.save_png("res://" + label + ".png") == OK)
	return img

func distance(a: Image,b: Image) -> float:
	var total := 0.0
	var count := 0
	for y in range(105,435,2):
		for x in range(260,700,2):
			var c := a.get_pixel(x,y)
			var d := b.get_pixel(x,y)
			total += absf(c.r-d.r)+absf(c.g-d.g)+absf(c.b-d.b)
			count += 3
	return total/count
