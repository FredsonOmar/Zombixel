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
	var phases := ["natural","varnish","worn_varnish","dry","split","rot","no_history","paint","chipped","wet","sealed_wet","combined","reset","near","near_split","board_region","normal_off","v13_combined","near_fibre","near_depth","moss","runoff","zero_history","interior","exterior","exposure_reset","edge_on","edge_off","black_mask","v14","irregular_split","broken_fibre","fungus","fungus_dry","sun","sun_interior","runoff_bent","runoff_off","all_new","new_reset","broken_intact","combined_baseline"]
	var images: Array[Image] = []
	var original_mesh := control.mesh
	var quad := QuadMesh.new()
	quad.size = Vector2(1.6,1.4)
	quad.subdivide_width = 8
	quad.subdivide_depth = 8
	var arrays := quad.surface_get_arrays(0)
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var colors := PackedColorArray()
	var black := PackedColorArray()
	for v in vertices:
		colors.append(Color(smoothstep(0.05,0.5,v.y),0,0,1))
		black.append(Color(0,0,0,1))
	arrays[Mesh.ARRAY_COLOR] = colors
	var marked := ArrayMesh.new()
	marked.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	arrays[Mesh.ARRAY_COLOR] = black
	var protected := ArrayMesh.new()
	protected.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	for k in range(phases.size()):
		control.mesh = marked if k in [26,27] else (protected if k == 28 else original_mesh)
		var maps := [mat.get_shader_parameter("wood_color"),mat.get_shader_parameter("wood_normal"),mat.get_shader_parameter("wood_roughness")]
		mat.shader = load("res://v13.gdshader") if k == 17 else (load("res://v14.gdshader") if k == 29 else load("res://assets/shaders/efeitos_visuais/weathered_wood.gdshader"))
		for j in range(3):
			mat.set_shader_parameter(["wood_color","wood_normal","wood_roughness"][j],maps[j])
		camera.size = 0.45 if k in [13,14,18,19,30,31,40] else 1.7
		camera.position = Vector3(-0.48,0.37,8) if k in [13,14,18,19,30,31,40] else Vector3(0,0,8)
		mat.set_shader_parameter("varnish", 1.0 if k in [1,2,10] else 0.0)
		mat.set_shader_parameter("varnish_damage", 1.0 if k == 2 else 0.0)
		mat.set_shader_parameter("dryness", 0.9 if k in [3,4,11,13,14,17,18,19,30,31,38,40,41] else 0.0)
		mat.set_shader_parameter("splitting", 1.0 if k in [4,11,14,17,19,30,31,38,41] else 0.0)
		mat.set_shader_parameter("rot_amount", 1.0 if k in [5,6,11,17] else 0.0)
		mat.set_shader_parameter("damp_history", 0.0 if k in [6,22,33] else 0.9)
		mat.set_shader_parameter("paint_amount", 1.0 if k in [7,8,11,17,26,27,28] else 0.0)
		mat.set_shader_parameter("paint_damage", 0.85 if k in [8,11,17] else 0.0)
		mat.set_shader_parameter("wetness", 1.0 if k in [9,10,11,17] else 0.0)
		mat.set_shader_parameter("scan_region", Vector4(0.0,0.15,1.0,0.09) if k == 15 else Vector4(0,0,1,1))
		mat.set_shader_parameter("normal_strength", 0.0 if k == 16 else 0.65)
		if k != 17:
			mat.set_shader_parameter("fibre_detail",1.0 if k == 18 else 0.0)
			mat.set_shader_parameter("split_relief",0.006 if k == 19 else 0.0)
			mat.set_shader_parameter("moss_amount",1.0 if k in [20,22,23,24,29,38,41] else 0.0)
			mat.set_shader_parameter("runoff_amount",1.0 if k in [21,22,23,24,29,36,38,41] else 0.0)
			mat.set_shader_parameter("exterior_exposure",0.0 if k in [23,35] else (1.0 if k in [24,29,34,38,41] else 0.5))
			mat.set_shader_parameter("edge_damage",0.9 if k in [26,28] else 0.0)
		if k not in [17,29]:
			mat.set_shader_parameter("split_irregularity",1.0 if k in [30,31,38] else 0.0)
			mat.set_shader_parameter("broken_fibres",1.0 if k in [31,38,40] else 0.0)
			mat.set_shader_parameter("fungus_amount",1.0 if k in [32,33,38] else 0.0)
			mat.set_shader_parameter("solar_bleaching",1.0 if k in [34,35,38] else 0.0)
			mat.set_shader_parameter("runoff_irregularity",1.0 if k in [36,37,38] else 0.0)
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
		["normal map",0,16,0.00001,1.0],
		["V13 combined identity",11,17,0.0,0.0001],
		["fibre detail",13,18,0.000001,1.0],
		["split relief",14,19,0.000001,1.0],
		["moss",0,20,0.001,1.0],
		["runoff",0,21,0.00001,1.0],
		["zero history deposits",0,22,0.0,0.0001],
		["interior exterior",23,24,0.001,1.0],
		["exposure reset",0,25,0.0,0.0001],
		["edge damage",26,27,0.001,1.0],
		["protected mask",27,28,0.0,0.0001],
		["V14 exterior identity",24,29,0.0,0.0001],
		["irregular split",14,30,0.00001,1.0],
		["broken fibre",30,31,0.000001,1.0],
		["fungus",0,32,0.001,1.0],
		["fungus no history",0,33,0.0,0.0001],
		["solar bleaching",0,34,0.001,1.0],
		["solar interior isolation",0,35,0.0,0.0001],
		["bent runoff",21,36,0.00001,1.0],
		["runoff disabled",0,37,0.0,0.0001],
		["combined new",41,38,0.001,1.0],
		["new reset",0,39,0.0,0.0001],
		["broken fibre intact",13,40,0.0,0.0001]
	]
	var passed := 0
	var upper := region_distance(images[26],images[27],100,230)
	var lower := region_distance(images[26],images[27],300,430)
	print("mask upper/lower ",upper,"/",lower)
	if upper > 0.001 and lower <= 0.0001:
		passed += 1
	else:
		push_error("Mask isolation failed")
	for c in checks:
		var d := distance(images[c[1]],images[c[2]])
		print(c[0], " = ", d)
		if d >= c[3] and d <= c[4]:
			passed += 1
		else:
			push_error("Comparison failed: " + str(c[0]))
	print("WOOD_RESULT ", "PASS" if passed == checks.size() + 1 else "FAIL", " ", passed, "/", checks.size()+1)
	quit(0 if passed == checks.size() + 1 else 1)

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

func region_distance(a: Image,b: Image,top: int,bottom: int) -> float:
	var total := 0.0
	var count := 0
	for y in range(top,bottom,2):
		for x in range(300,660,2):
			var c := a.get_pixel(x,y)
			var d := b.get_pixel(x,y)
			total += absf(c.r-d.r)+absf(c.g-d.g)+absf(c.b-d.b)
			count += 3
	return total/count
