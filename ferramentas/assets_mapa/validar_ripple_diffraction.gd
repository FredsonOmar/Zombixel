extends SceneTree
const Diffraction = preload("res://assets/3d/mapas/colecao_vila_ripple_diffraction.gd")
var checks := 0
var failures := 0

func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var center := Vector2(-.10,0)
	var a := Vector2(0,-.08)
	var b := Vector2(0,.08)
	var wall := Diffraction.prepare(center,a,b)
	var wet := func(_p: Vector2):return true
	var target := Vector2(.12,0)
	check("finite wall produces geometric shadow",Diffraction.shadow(target,wall)==1.0)
	check("unobstructed ray retains direct wave",Diffraction.sample(Vector2(-.10,.20),wall,.25,wet).direct==1.0)
	var before := Diffraction.sample(target,wall,.10,wet)
	check("no diffraction before wave reaches edge",before.paths.is_empty() and before.direct==0.0)
	var field := Diffraction.sample(target,wall,.30,wet)
	check("two symmetric endpoint sources enter shadow",field.paths.size()==2 and field.direct==0.0 and is_equal_approx(float(field.paths[0].length),float(field.paths[1].length)) and is_equal_approx(float(field.paths[0].gain),float(field.paths[1].gain)))
	var length := center.distance_to(a)+target.distance_to(a)
	check("edge path length exceeds direct distance",absf(float(field.paths[0].length)-length)<.000001 and length>center.distance_to(target))
	check("diffracted crest arrives at delayed path length",Diffraction.height(target,wall,length,wet)>0.0 and absf(Diffraction.height(target,wall,center.distance_to(target),wet))<.00001)
	check("reverse endpoints preserve field",is_equal_approx(Diffraction.height(target,wall,length,wet),Diffraction.height(target,Diffraction.prepare(center,b,a),length,wet)))
	var gap := func(p: Vector2):return not (p.x<.02 and p.x>-.06 and p.y<-.035)
	var partial := Diffraction.sample(target,wall,.30,gap)
	check("dry incoming leg removes only blocked endpoint",partial.paths.size()==1 and partial.paths[0].edge==b)
	var dry := Diffraction.sample(target,wall,.30,func(p: Vector2):return p.x<.05)
	check("dry target receives no direct or secondary waves",dry.direct==0.0 and dry.paths.is_empty())
	var edge_ray := center+(b-center)*2.0
	var near := Diffraction.shadow(edge_ray-Vector2(0,.001),wall)
	check("shadow boundary fades smoothly near obstacle tip",near>0.0 and near<.005 and Diffraction.shadow(edge_ray+Vector2(0,.001),wall)==0.0)
	var bounded := true
	var count := 0
	var max_gain := 0.0
	for x in range(-20,31):
		for y in range(-25,26):
			var p := Vector2(x,y)*.01
			var f := Diffraction.sample(p,wall,.35,wet)
			var gain := 0.0
			for path in f.paths:
				gain += float(path.gain)
			max_gain = maxf(max_gain,gain)
			bounded = bounded and gain<=float(f.shadow)*Diffraction.MAX_EDGE_GAIN+.000001 and gain+float(f.direct)<=1.000001 and f.paths.size()<=2 and absf(Diffraction.height(p,wall,.35,wet))<=.012001
			count += 1
	check("2601 sample field stays within amplitude budget",bounded)
	check("invalid barrier or missing wet adapter rejects samples",Diffraction.prepare(center,a,a).is_empty() and Diffraction.prepare(center,a,Vector2.INF).is_empty() and Diffraction.sample(target,wall,.30,Callable()).paths.is_empty())
	var calls := [0]
	var counted := func(_p: Vector2):
		calls[0] += 1
		return true
	Diffraction.sample(target,wall,.30,counted)
	check("wet sampling bounded on two endpoint paths",calls[0]>2 and calls[0]<=48)
	print("RIPPLE_DIFFRACTION_V69 direct_distance=",center.distance_to(target)," delayed_distance=",length," gain=",field.paths[0].gain," max_gain=",max_gain," samples=",count," wet_queries=",calls[0])
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		await _render_field(wall,wet,args[0])
	print("RIPPLE_DIFFRACTION_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(14 if args.size()==1 else 13) else 1)

# CPU reference field, not the live ripple shader. Displace a small diagnostic
# mesh using the exact signed heights, then let Forward+ light its normals.
func _render_field(wall: Dictionary,wet: Callable,output: String) -> void:
	var world := Node3D.new()
	root.add_child(world)
	var environment := WorldEnvironment.new()
	environment.environment = Environment.new()
	environment.environment.background_mode = Environment.BG_COLOR
	environment.environment.background_color = Color("#202827")
	environment.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.environment.ambient_light_color = Color("#d4e4ed")
	environment.environment.ambient_light_energy = .55
	world.add_child(environment)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-45,-35,0)
	sun.light_energy = 1.7
	world.add_child(sun)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 1.02
	world.add_child(camera)
	camera.position = Vector3(.65,1.4,1.0)
	camera.look_at(Vector3.ZERO)
	camera.make_current()
	var n := 100
	var step := .84/float(n)
	var vertices := PackedVector3Array()
	var colors := PackedColorArray()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	for z in range(n+1):
		for x in range(n+1):
			var point := Vector2(x,z)*step-Vector2(.42,.42)
			var h := Diffraction.height(point,wall,.30,wet)
			vertices.append(Vector3(point.x,h,point.y))
			colors.append(Color("#39565b").lerp(Color("#739aa6"),clampf(absf(h)*90.0,0.0,.55)))
	for z in range(n+1):
		for x in range(n+1):
			var dx := vertices[z*(n+1)+mini(n,x+1)].y-vertices[z*(n+1)+maxi(0,x-1)].y
			var dz := vertices[mini(n,z+1)*(n+1)+x].y-vertices[maxi(0,z-1)*(n+1)+x].y
			normals.append(Vector3(-dx,2.0*step,-dz).normalized())
			if x<n and z<n:
				var index := z*(n+1)+x
				indices.append_array(PackedInt32Array([index,index+1,index+n+1,index+1,index+n+2,index+n+1]))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	var water := MeshInstance3D.new()
	water.mesh = mesh
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.roughness = .18
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	water.material_override = mat
	world.add_child(water)
	var barrier := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = Vector3(.014,.07,.16)
	barrier.mesh = box
	var wood := StandardMaterial3D.new()
	wood.albedo_color = Color("#80644a")
	wood.roughness = .8
	barrier.material_override = wood
	world.add_child(barrier)
	barrier.position.y = .035
	for i in range(5):
		await process_frame
	await RenderingServer.frame_post_draw
	check("diffraction reference mesh rendered",root.get_texture().get_image().save_png(output.path_join("cart_spill_diffraction_v69.png"))==OK)
	world.queue_free()
	await process_frame
