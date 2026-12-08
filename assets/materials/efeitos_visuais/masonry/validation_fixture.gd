extends SceneTree

const DIR = "res://assets/materials/efeitos_visuais/masonry/"
const NAMES = ["brick_clean","brick_aged","plaster_clean","plaster_damaged","concrete_porous","wall_damp"]

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	root.size = Vector2i(960,540)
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
	sun.rotation_degrees = Vector3(-28,-38,0)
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
		var material := load(DIR + NAMES[i] + ".tres") as ShaderMaterial
		assert(material != null and material.shader != null)
		for key in ["base_color","base_normal","base_rough","plaster_color","plaster_normal","plaster_rough"]:
			assert(material.get_shader_parameter(key) is Texture2D)
		var obj := MeshInstance3D.new()
		var quad := QuadMesh.new()
		quad.size = Vector2(1.6,1.4)
		obj.mesh = quad
		obj.position = Vector3((i%3-1)*1.85,(0.5-float(i/3))*1.65,0)
		obj.material_override = material
		world.add_child(obj)
		objects.append(obj)
	await capture("presets")
	for obj in objects:
		obj.visible = false
	var control := objects[0]
	control.visible = true
	control.position = Vector3.ZERO
	var material := (control.material_override as ShaderMaterial).duplicate() as ShaderMaterial
	var concrete := load(DIR+"concrete_porous.tres") as ShaderMaterial
	var brick_maps: Array = []
	var concrete_maps: Array = []
	for key in ["base_color","base_normal","base_rough"]:
		brick_maps.append(material.get_shader_parameter(key))
		concrete_maps.append(concrete.get_shader_parameter(key))
	control.material_override = material
	var phases := ["brick","aged","mortar","plaster","damaged","damaged_no_relief","damp","salt","wet","wet_salt","dry_history","combined","reset","concrete","porous","normal_off","close_damaged","close_no_relief","plaster_mortar"]
	var images: Array[Image] = []
	for k in range(phases.size()):
		camera.size = 0.65 if k in [16,17] else 1.7
		camera.position = Vector3(-0.25,0.1,8) if k in [16,17] else Vector3(0,0,8)
		for j in range(3):
			material.set_shader_parameter(["base_color","base_normal","base_rough"][j],concrete_maps[j] if k in [13,14] else brick_maps[j])
		material.set_shader_parameter("ageing",0.85 if k in [1,11] else 0.0)
		material.set_shader_parameter("mortar_wear",1.0 if k in [2,11,18] else 0.0)
		material.set_shader_parameter("plaster_amount",1.0 if k in [3,4,5,16,17,18] else (0.85 if k==11 else 0.0))
		material.set_shader_parameter("plaster_damage",0.75 if k in [4,5,11,16,17] else 0.0)
		material.set_shader_parameter("coating_relief",0.0 if k in [5,17] else 0.005)
		material.set_shader_parameter("porosity",1.0 if k in [11,14] else 0.0)
		material.set_shader_parameter("damp_history",0.0 if k==10 else 0.9)
		material.set_shader_parameter("seepage",1.0 if k in [6,10,11] else 0.0)
		material.set_shader_parameter("mineral_amount",1.0 if k in [7,9,10,11] else 0.0)
		material.set_shader_parameter("wetness",1.0 if k in [8,9] else (0.5 if k==11 else 0.0))
		material.set_shader_parameter("normal_strength",0.0 if k==15 else 0.7)
		images.append(await capture(phases[k]))
	var checks := [
		["ageing",0,1,0.001,1.0],
		["mortar wear",0,2,0.00001,1.0],
		["plaster covers brick",0,3,0.01,1.0],
		["damaged plaster",3,4,0.001,1.0],
		["coating relief",4,5,0.000001,1.0],
		["seepage",0,6,0.001,1.0],
		["mineral deposits",0,7,0.001,1.0],
		["wetness",0,8,0.001,1.0],
		["wet mineral deposits",8,9,0.00001,1.0],
		["zero damp history",0,10,0.0,0.0001],
		["combined",0,11,0.001,1.0],
		["reset",0,12,0.0,0.0001],
		["concrete scan",0,13,0.001,1.0],
		["porosity",13,14,0.000001,1.0],
		["normal map",0,15,0.00001,1.0],
		["close coating relief",16,17,0.000001,1.0],
		["intact plaster shields mortar",3,18,0.0,0.0001]
	]
	var passed := 0
	for c in checks:
		var d := distance(images[c[1]],images[c[2]])
		print(c[0], " = ", d)
		if d >= c[3] and d <= c[4]:
			passed += 1
		else:
			push_error("Comparison failed: "+str(c[0]))
	var dry_salt := distance(images[0],images[7])
	var wet_salt := distance(images[8],images[9])
	print("dry vs wet salt ",dry_salt,"/",wet_salt)
	if wet_salt < dry_salt:
		passed += 1
	else:
		push_error("Wet salt suppression failed")
	var total := checks.size()+1
	print("MASONRY_RESULT ","PASS" if passed==total else "FAIL"," ",passed,"/",total)
	quit(0 if passed==total else 1)

func capture(label: String) -> Image:
	for frame in range(18):
		await process_frame
		await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	assert(img != null and not img.is_empty())
	assert(img.save_png("res://"+label+".png")==OK)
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
