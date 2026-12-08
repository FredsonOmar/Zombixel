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
	for name_key in ["steel_galvanized","steel_polished","steel_oily"]:
		var preset := load("res://assets/materials/efeitos_visuais/metal/" + name_key + ".tres") as ShaderMaterial
		assert(preset != null and preset.shader != null)
	var board := await capture("presets")
	assert(board != null)
	var extra_presets := ["steel_galvanized","steel_polished","steel_oily"]
	for i in range(3):
		var extra := load("res://assets/materials/efeitos_visuais/metal/" + extra_presets[i] + ".tres") as ShaderMaterial
		for j in range(3):
			objects[i * 3 + j].material_override = extra
	for j in range(3):
		objects[9+j].visible = false
	var extra_board := await capture("extra_presets")
	assert(extra_board != null)
	for obj in objects:
		obj.visible = false
	var control := objects[0]
	control.visible = true
	control.position = Vector3.ZERO
	camera.size = 1.7
	var material := materials[1].duplicate() as ShaderMaterial
	control.material_override = material
	var phases := ["paint","paint_corrosion","damaged","damaged_rust","bare","bare_rust","no_relief","reset","v10","legacy","no_scratch","brushed","unbrushed","edge_mask","edge_off","near_rust","near_no_relief","near_scratch","black_mask","v11","wet","oil","dirt","runoff","combined","exposure_reset","intact_runoff","no_corrosion_runoff","zinc","zinc_off","paint_zinc"]
	var images: Array[Image] = []
	var original_mesh := control.mesh
	var arrays := original_mesh.surface_get_arrays(0)
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var colors := PackedColorArray()
	var black := PackedColorArray()
	for v in vertices:
		colors.append(Color(smoothstep(0.12, 0.44, v.y), 0, 0, 1))
		black.append(Color(0,0,0,1))
	arrays[Mesh.ARRAY_COLOR] = colors
	var masked_mesh := ArrayMesh.new()
	masked_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	arrays[Mesh.ARRAY_COLOR] = black
	var black_mesh := ArrayMesh.new()
	black_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	for k in range(phases.size()):
		control.mesh = masked_mesh if k in [13,14] else (black_mesh if k == 18 else original_mesh)
		camera.size = 0.65 if k in [10,11,12,15,16,17] else 1.7
		material.shader = load("res://legacy.gdshader") if k == 8 else (load("res://v11.gdshader") if k == 19 else load("res://assets/shaders/efeitos_visuais/weathered_steel.gdshader"))
		material.set_shader_parameter("paint_coverage", 0.0 if k in [4,5,11,12,28,29] else 1.0)
		material.set_shader_parameter("paint_damage", 0.88 if k in [2,3,6,8,9,10,15,16,17,19,20,21,22,23,24,25,27] else 0.0)
		material.set_shader_parameter("corrosion", 0.9 if k in [1,3,5,6,8,9,10,15,16,17,19,20,21,22,23,24,25,26] else 0.0)
		material.set_shader_parameter("relief", 0.0 if k in [6,16] else 0.002)
		if k != 8:
			material.set_shader_parameter("finish_detail", 0.0 if k == 9 else 0.85)
			material.set_shader_parameter("scratch_amount", 0.0 if k in [9,10] else 0.30)
			material.set_shader_parameter("brushed_amount", 1.0 if k == 11 else 0.0)
			material.set_shader_parameter("edge_wear", 0.7 if k in [13,18] else 0.0)
		if k not in [8,19]:
			material.set_shader_parameter("metal_wetness", 0.85 if k in [20,24] else 0.0)
			material.set_shader_parameter("oil_amount", 0.85 if k in [21,24] else 0.0)
			material.set_shader_parameter("dirt_amount", 0.85 if k in [22,24] else 0.0)
			material.set_shader_parameter("rust_runoff", 1.0 if k in [23,24,26,27] else 0.0)
			material.set_shader_parameter("zinc_finish", 0.95 if k in [28,30] else 0.0)
		images.append(await capture(phases[k]))
	var checks := [
		["intact paint shields steel",0,1,0.0,0.0001],
		["paint chips",0,2,0.001,1.0],
		["rust on damaged paint",2,3,0.001,1.0],
		["bare steel",0,4,0.001,1.0],
		["bare corrosion",4,5,0.001,1.0],
		["relief toggle",3,6,0.000001,1.0],
		["reset",0,7,0.0,0.0001],
		["V10 legacy identity",8,9,0.0,0.0001],
		["V11 finish",8,3,0.001,1.0],
		["brushed finish",11,12,0.000001,1.0],
		["authored wear toggle",13,14,0.001,1.0],
		["close relief",15,16,0.000001,1.0],
		["scratch toggle",10,17,0.000001,1.0],
		["black wear mask",14,18,0.0,0.0001],
		["V11 identity",19,3,0.0,0.0001],
		["wet metal",3,20,0.001,1.0],
		["oil",3,21,0.001,1.0],
		["dirt",3,22,0.001,1.0],
		["rust runoff",3,23,0.00001,1.0],
		["combined",3,24,0.001,1.0],
		["exposure reset",3,25,0.0,0.0001],
		["intact runoff isolation",1,26,0.0,0.0001],
		["no corrosion runoff",2,27,0.0,0.0001],
		["zinc finish",28,29,0.001,1.0],
		["paint shields zinc",0,30,0.0,0.0001]
	]
	var passed := 0
	var upper := region_distance(images[13], images[14], 135, 250)
	var lower := region_distance(images[13], images[14], 295, 390)
	print("masked upper/lower ", upper, "/", lower)
	if upper > 0.001 and lower <= 0.0001:
		passed += 1
	else:
		push_error("Vertex mask region isolation failed")
	for c in checks:
		var d := distance(images[c[1]],images[c[2]])
		print(c[0], " = ", d)
		if d >= c[3] and d <= c[4]:
			passed += 1
		else:
			push_error("Comparison failed: " + str(c[0]))
	print("STEEL_RESULT ", "PASS" if passed == checks.size() + 1 else "FAIL", " ", passed, "/", checks.size() + 1)
	quit(0 if passed == checks.size() + 1 else 1)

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


func region_distance(a: Image, b: Image, top: int, bottom: int) -> float:
	var total := 0.0
	var count := 0
	for y in range(top, bottom, 2):
		for x in range(400, 560, 2):
			var c := a.get_pixel(x,y)
			var d := b.get_pixel(x,y)
			total += absf(c.r-d.r)+absf(c.g-d.g)+absf(c.b-d.b)
			count += 3
	return total/count
